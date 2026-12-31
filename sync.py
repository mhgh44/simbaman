import user_access as ua
import ntf_engine
import user_enforce as ue
import voice_core
import bale_status as bs
import personal_notice as pn
import urllib.error
import bridge
import assistant,flow,team_ai,project_hub,correlation_lab
import datetime as dt,time,json,secrets,hashlib,threading,urllib.request,re,logging,os
from zoneinfo import ZoneInfo
TZ=ZoneInfo('Asia/Tehran')
def now():return int(time.time())
def api(token,method,**payload):
    url='https://tapi.bale.ai/bot'+token+'/'+method
    with urllib.request.urlopen(urllib.request.Request(url,json.dumps(payload).encode(),{'Content-Type':'application/json'}),timeout=10) as r:
        result=json.load(r)
        if not result.get('ok'):raise ValueError()
        return result['result']
def linked(c,uid):
    r=c.execute('SELECT chat FROM links WHERE uid=%s',(uid,)).fetchone()
    return r and r['chat']
def ntf_ready(c):
    return bool(c.execute("SELECT to_regclass('simba_ntf_event') AS t").fetchone()['t'])
def emit(c,uid,text,side='note',task=None,ephemeral=False,progress=None,terminal=True):
    if not uid or not text:return
    if side=='note' and not ephemeral and ntf_ready(c):
        return ntf_engine.stage_note(c,uid,text,task)

    status='queued' if side!='bale' and linked(c,uid) else 'local'
    inserted=c.execute('INSERT INTO events(uid,text,ts,side,status,task,ephemeral) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id',(uid,text,now(),side,status,task,ephemeral)).fetchone()['id']
    if side=='note' or status=='queued':
        c.execute("NOTIFY simba_delivery")
    if side=='note':
        c.execute('INSERT INTO phone_jobs(endpoint,event,due) SELECT endpoint,%s,%s FROM phone_subs WHERE uid=%s',(inserted,now(),uid))
    if side=='bot' and not ephemeral:
        bs.register(c,inserted,uid,progress if progress is not None else bs.current(uid),terminal)
    return inserted
def log_rule(c,pid,kind,actor,detail,task=None):
    c.execute('INSERT INTO project_rule_runs(project,kind,actor,detail,task,ts) VALUES(%s,%s,%s,%s,%s,%s)',(int(pid),kind,actor,detail,task,now()))

import task_runtime
def changed(c,old,new,actor,task_statuses=None,channel='unknown'):
    from arc import store
    store.actor(c,actor)
    guard=task_runtime.guard(c,old,new,actor,task_statuses,channel)
    prior={x['id']:x for x in old['tasks']}
    private={str(x['id']) for x in c.execute('SELECT id FROM projects WHERE restricted')}
    rules={str(x['id']) for x in c.execute('SELECT id FROM projects WHERE promote')}
    links={k:{x['id']:str(x.get('project','')) for x in new[k]} for k in ('docs','sheets')}
    for item in new['tasks']:
        pid=item.get('project','')
        prev=prior.get(item['id'],{})
        if item==prev:continue
        if pid in rules and item['state']==1 and prev.get('state')!=1 and item['level']==0:
            item['level']=1
            log_rule(c,pid,'promote',actor,'اولویت از عادی به مهم تغییر کرد',item['id'])
        if pid in private and item.get('uid'):
            if not c.execute("SELECT id FROM users WHERE id=%s AND (role IN ('admin','owner') OR id IN (SELECT uid FROM project_members WHERE project=%s))",(item['uid'],pid)).fetchone():raise ValueError('assignment')
    for item in new['tasks']:
        pid=item.get('project','')
        for k in ('doc','sheet'):
            target=links[k+'s'].get(item.get(k))
            if target is not None and target!=pid and (target in private or pid in private):raise ValueError('link')
    for t in new['tasks']:
        p=prior.pop(t['id'],{})
        if t==p:continue
        if ntf_ready(c):ntf_engine.refresh_task(c,t,p or None)
        uid=t.get('uid')
        if p.get('uid') and p.get('uid')!=uid:
            emit(c,p['uid'],'تغییر مسئول • '+p['title'],task=t['id'])
            c.execute("UPDATE events SET status='local' WHERE task=%s AND status IN ('queued','failed')",(t['id'],))
        if uid and p.get('uid')!=uid:
            sender=c.execute('SELECT name FROM users WHERE id=%s',(actor,)).fetchone() if actor else None
            label=' '.join((sender['name'] or '').split())[:120] if sender else 'سیمبا'
            if channel=='automation':label='اتوماسیون سیمبا'
            text='وظیفه جدید برای شما از طرف '+(label or 'سیمبا')+' • '+t['title']
            if ntf_ready(c):pn.task(c,uid,t,'assignment',text,actor,channel)
            else:emit(c,uid,text,task=t['id'])
        elif not p and not uid and actor and ntf_ready(c):
            pn.task(c,actor,t,'assignment','وظیفه جدید برای شما ثبت شد.',actor,channel)
        elif p and uid and p.get('uid')==uid and p['state']==t['state'] and any(p.get(k)!=t.get(k) for k in ('title','due','level','body','tags','project','doc','sheet','remind','notifyBefore')) and ntf_ready(c):
            pn.task(c,uid,t,'task_update','اطلاعات یکی از وظایف شما به‌روز شد.',actor,channel)
        if p and p['state']!=t['state']:
            recipients={uid,actor}
            if t['state']==2 and t.get('project'):
                watcher=c.execute("SELECT created_by FROM projects p JOIN users u ON p.created_by=u.id WHERE p.id=%s AND notify_done AND u.active=1 AND u.role IN ('owner','manager','admin')",(t['project'],)).fetchone()
                if watcher:
                    recipients.add(watcher['created_by'])
                    log_rule(c,t['project'],'notify',actor,'اعلان تکمیل برای سازنده ثبت شد',t['id'])
            for who in recipients:
                if not who:continue
                # Assignment and status in the same mutation: one notice for the new assignee.
                if who==uid and p.get('uid')!=uid and t['state']!=2:continue
                text=t['title']+' • '+['برای انجام','در حال انجام','انجام شده'][t['state']]
                if ntf_ready(c):pn.task(c,who,t,'completed' if t['state']==2 else 'status',text,actor,channel)
                else:emit(c,who,text,task=t['id'])
        key=t['id']
        offsets=t.get('notifyBefore',[])
        if not isinstance(offsets,list) or len(offsets)>12 or any(type(i)!=int or not 1<=i<=525600 for i in offsets) or len(set(offsets))!=len(offsets):raise ValueError()
        if t['state']==2 or not uid or not t['due'] or not offsets:
            c.execute('DELETE FROM reminders WHERE extra_task=%s',(key,))
        elif any(t.get(k)!=p.get(k) for k in ('uid','due','remind','notifyBefore')) or p.get('state')==2:
            c.execute('DELETE FROM reminders WHERE extra_task=%s',(key,))
            anchor=int(dt.datetime.fromisoformat(t['due']+'T'+(t.get('remind') or '09:00')).replace(tzinfo=TZ).timestamp())
            for minutes in offsets:
                if anchor-minutes*60>now():
                    c.execute('INSERT INTO reminders(uid,text,ts,extra_task) VALUES(%s,%s,%s,%s)',(uid,t['title'],anchor-minutes*60,key))
        else:c.execute('UPDATE reminders SET text=%s WHERE extra_task=%s',(t['title'],key))
        r=t.get('remind')
        if r and (not uid or not t['due'] or not re.fullmatch('[0-2][0-9]:[0-5][0-9]',r)):raise ValueError()
        if t['state']==2 or not r:
            c.execute('DELETE FROM reminders WHERE task=%s',(key,))
        elif any(t.get(k)!=p.get(k) for k in ('uid','due','remind')) or p.get('state')==2:
            ts=int(dt.datetime.fromisoformat(t['due']+'T'+r).replace(tzinfo=TZ).timestamp())
            if ts<now()-60:
                if channel!='automation':raise ValueError()
            else:c.execute('INSERT INTO reminders(uid,text,ts,task) VALUES(%s,%s,%s,%s) ON CONFLICT(task) DO UPDATE SET uid=excluded.uid,text=excluded.text,ts=excluded.ts',(uid,t['title'],ts,key))
        else:c.execute('UPDATE reminders SET text=%s WHERE task=%s',(t['title'],key))
    for k in prior:
        if ntf_ready(c):c.execute('UPDATE simba_ntf_reminder SET active=false WHERE task=%s',(k,))
        c.execute('DELETE FROM reminders WHERE task=%s OR extra_task=%s',(k,k))
        c.execute("UPDATE events SET status='local' WHERE task=%s AND status='queued'",(k,))
    task_runtime.audit(c,old,new,actor,channel)
    return guard
def fire(c):
    import demo_guard
    for r in c.execute('SELECT * FROM reminders WHERE ts<=%s',(now(),)).fetchall():
        if demo_guard.quiet_reminder(c,r):
            c.execute('DELETE FROM reminders WHERE id=%s',(r['id'],))
            continue
        # Project-only reminders are not delivered after membership/account loss
        # or project removal. Personal and task-originated reminders are unchanged.
        if r.get('project') is not None and r['task'] is None and r['extra_task'] is None and not project_hub.can_access(c,r['uid'],r['project']):
            c.execute('DELETE FROM reminders WHERE id=%s',(r['id'],))
            continue
        bound=r['task'] or r['extra_task']
        if bound and not ua.native_task_allowed(c,r['uid'],bound):
            c.execute('DELETE FROM reminders WHERE id=%s',(r['id'],))
            continue
        if ntf_ready(c):
            ntf_engine.stage_note(c,r['uid'],'یادآوری • '+r['text'],bound,event_type='due' if bound else 'reminder',dedupe=f'legacy:reminder:{r["id"]}:{r["ts"]}',project=r.get('project'))
        else:emit(c,r['uid'],'یادآوری • '+r['text'],task=bound)
        if r['period']:
            interval=r['period']*86400
            due=r['ts']+((now()-r['ts'])//interval+1)*interval
            c.execute('UPDATE reminders SET ts=%s WHERE id=%s',(due,r['id']))
        else:c.execute('DELETE FROM reminders WHERE id=%s',(r['id'],))
def identity_answer(c,uid,text):
    # Only explicit first-person identity questions; no write, no other user's name.
    q=assistant.norm(text)
    q=re.sub(r'^سلام(?: و وقت بخیر)? ','',q)
    subject=r'(?:نام کاربری|نام حساب|یوزرنیم|اسم|نام) من'
    where=r'(?: (?:در|توی|داخل) (?:سامانه|سیمبا))?'
    question=r'(?: چی| چیه| چیست| چه هست| چه است)?'
    pattern=subject+where+question+(r'(?: یا '+subject+where+question+r')?')
    linked_account=r'(?:من )?با (?:چه|کدام|کدوم) (?:ا?کانت(?:ی)?|حساب(?:ی)?|نام کاربری)(?: (?:به|در|توی|داخل) (?:سامانه|سیمبا))? (?:وصل(?:م|ه| هستم| شده ام)?|متصل(?:م| هستم)?|وارد(?: شدم| شده ام| هستم)?)'
    if not (re.fullmatch(pattern,q) or re.fullmatch(linked_account,q) or re.fullmatch(r'(?:اسمم|نامم|نام کاربریم|یوزرنیمم) (?:چیه|چیست|چی)|من کی هستم|من کیم',q)):
        return None
    row=c.execute('SELECT name,username FROM users WHERE id=%s AND active=1',(uid,)).fetchone()
    if not row:return None
    name=' '.join((row['name'] or 'کاربر').split())
    username=row['username'] or 'ثبت نشده'
    return '🤖 پاسخ دستیار\n👤 نام شما در سیمبا: '+name+'\nنام کاربری: '+username
def message(c,uid,text,side,local=False,record=True):
    import ai_tools,ai_chat
    c.execute("SELECT pg_advisory_xact_lock(735126)")
    if not c.execute('SELECT id FROM users WHERE id=%s AND active=1 FOR SHARE',(uid,)).fetchone():return
    text=text.strip()
    if ue.engaged(c,uid):
        # Only exact read commands; no general AI, proposal or voice dispatch.
        if record and side in ('web','bale'):
            import protected_assistant as pa
            emit(c,uid,text,side);pa.message(c,uid,text)
        return
    if record:emit(c,uid,text,side)
    cmd=assistant.norm(text)
    if side in ("web","bale"):
        ans=ai_tools.route_user_text(c,uid,text,side)
        if ans is not None:emit(c,uid,ans,"bot");return
        if re.fullmatch(r"(?:تایید|تأیید|انصراف) [0-9]{6} .+",cmd):
            emit(c,uid,"کد یا شماره عملیات معتبر نیست.","bot");return
    if side in ('web','bale'):
        import public_web as pw
        if pw.source_request(text):
            emit(c,uid,pw.render_sources(pw.sources(c,uid)),'bot');return
    identity=identity_answer(c,uid,text)
    if identity:emit(c,uid,identity,'bot');return
    if side in ('web','bale'):
        from calendar_tools import clock_question
        clock_answer=clock_question(text)
        if clock_answer is not None:emit(c,uid,clock_answer,"bot");return
        import compact_llm as ca
        if ca.enabled():
            fast=ca.direct(c,uid,text)
            if fast is not None:emit(c,uid,fast,'bot');return
            if ca.split_steps(text):
                import local_llm
                emit(c,uid,local_llm.enqueue(c,uid,text,side,progress=bs.current(uid) if side=='bale' else None),'bot');return
        import product_capabilities as pc
        help_answer=pc.respond(c,uid,text)
        if help_answer is not None:emit(c,uid,help_answer,'bot');return
    security_control=(cmd=='انصراف' or bool(re.fullmatch(r'(?:تایید|تأیید|انصراف) [0-9]{6}',cmd)))
    if side=='bale' and cmd in ('منو','نمایش منو','شروع مجدد','/start','شروع'):
        emit(c,uid,'منوی سیمبا • دستورات سریع در کیبورد پایین هستند.','bot')
        return
    if cmd=='انصراف':
        import local_llm
        local_llm.cancel(c,uid)
        ai_tools.cancel_pending(c,uid)
        team_ai.cancel(c,uid)
    local_menu=side in ('bale','web') and cmd in {assistant.norm(x) for row in assistant.KEYS for x in row}
    intent=assistant.local_intent(text)
    det=ai_chat.fallback(text)
    if det and not security_control:emit(c,uid,ai_chat.read(c,uid,text,det),"bot");return
    deterministic_ops=ai_chat.infer_plan(text)
    if deterministic_ops and not security_control:
        emit(c,uid,ai_chat.plan(c,uid,text,deterministic_ops,"local-"+secrets.token_hex(16),side),"bot");return
    if intent and not security_control:
        import command_core
        command,args=intent
        if command=='workbook.list':
            user=flow.person(c,uid)
            if not user or user['role']=='guest':
                emit(c,uid,'کاربرگ قابل مشاهده‌ای ندارید.','bot');return
            user=dict(user,id=uid)
            permitted={str(p['id']) for p in project_list(c,user)}|{''}
            rows=c.execute("SELECT title FROM entities WHERE kind='sheets' AND coalesce(payload->>'project','')=ANY(%s) ORDER BY position LIMIT 25",(list(permitted),)).fetchall()
            ans='کاربرگ‌های قابل مشاهده:\n'+'\n'.join('• '+r['title'] for r in rows) if rows else 'کاربرگ قابل مشاهده‌ای ندارید.'
            emit(c,uid,ans,'bot');return
        if command_core.validate(command,args):
            ans=ai_chat.legacy(c,uid,[dict(command=command,arguments=args)],'local-'+secrets.token_hex(16),side) if command_core.COMMANDS[command][2] else command_core.execute(c,uid,command,args)
            emit(c,uid,ans,'bot');return
    if side in ('web','bale'):
        import public_web as pw
        if pw.explicit_query(text):
            if not pw.plan(text,model_uncertain=True):
                emit(c,uid,'موضوع عمومی پشتیبانی‌شده را بدون نام، شناسه یا اطلاعات سامانه بیان کنید.','bot');return
            import local_llm
            emit(c,uid,local_llm.enqueue(c,uid,text,side,progress=bs.current(uid) if side=='bale' else None),'bot');return
    if cmd=='ثبت یادآوری':
        emit(c,uid,'مثلاً «یادم بنداز فردا ساعت ۹ جلسه».','bot');return
    if not local_menu and not security_control and not re.fullmatch(r'(?:جزئیات |شماره )?(اولی|دومی|سومی|[0-9]{1,3})(?: چی)?|تاریخچه|/history|حافظه|آخرین پیام|پیام قبلی',cmd):
        import local_llm
        emit(c,uid,local_llm.enqueue(c,uid,text,side,progress=bs.current(uid) if side=='bale' else None),'bot');return
    today=dt.datetime.now(TZ).date().isoformat()
    tasks=ua.assigned_tasks(c,uid)
    cmd=assistant.norm(text)
    if cmd=='گزارش پروژه ها':
        rows=ua.project_summary(c,uid)
        ans='\n'.join(f"{r['title']} · {r['done']} از {r['total']} انجام شده" for r in rows) or 'وظیفه‌ای به شما سپرده نشده است.'
    else:ans=flow.control(c,uid,cmd,None,channel=side if side in ('web','bale') else 'assistant')
    if ans:pass
    elif cmd in ('تاریخچه','/history','حافظه'):
        rows=c.execute("SELECT e.text,e.side FROM events e WHERE e.uid=%s AND e.side IN ('bale','web') AND "+ua.EVENT_CONTEXT_SQL+" ORDER BY e.id DESC LIMIT 10 OFFSET 1",(uid,)).fetchall()
        ans='\n'.join(('بله' if r['side']=='bale' else 'سیمبا')+' • '+r['text'][:250] for r in reversed(rows)) or 'پیام قبلی ندارید.'
    elif cmd in ('یادآوری ها','/reminders'):
        rows=c.execute("SELECT ts,text FROM reminders WHERE uid=%s AND "+project_hub.VISIBLE_SQL+" AND "+ua.REMINDER_VISIBLE_SQL+" ORDER BY ts LIMIT 15",(uid,)).fetchall()
        ans='\n'.join(dt.datetime.fromtimestamp(r['ts'],TZ).strftime('%Y-%m-%d %H:%M')+' • '+r['text'][:150] for r in rows) or 'یادآوری فعالی ندارید.'
    elif cmd in ('آخرین پیام' ,'پیام قبلی'):
        prev=c.execute("SELECT e.text FROM events e WHERE e.uid=%s AND e.side IN ('bale','web') AND "+ua.EVENT_CONTEXT_SQL+" ORDER BY e.id DESC LIMIT 1 OFFSET 1",(uid,)).fetchone()
        ans=prev['text'] if prev else 'پیام قبلی ندارید.'
    else:ans=assistant.answer(c,uid,cmd,tasks)
    emit(c,uid,ans,'bot')
def unlink(c,uid,disconnect_ai=False):
    c.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(uid,))
    # Disconnecting Bale is not disconnecting other independently managed account services.
    if disconnect_ai:
        team_ai.cancel(c,uid)
        flow.clear(c,uid)
        c.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
    c.execute('UPDATE simba_bale_status SET abandoned=true WHERE uid=%s AND progress IN (SELECT id FROM events WHERE uid=%s AND NOT dismissed)',(uid,uid))
    c.execute('DELETE FROM links WHERE uid=%s',(uid,))
    c.execute("UPDATE events SET status='local' WHERE uid=%s AND status='queued'",(uid,))

def chat_page(c,uid,before=None):
    import protected_assistant as pa
    if ue.engaged(c,uid):return pa.chat_page(c,uid,before)
    cursor=' AND e.id<%s' if before is not None else ''
    params=(uid,before) if before is not None else (uid,)
    ready=ntf_ready(c)
    side="CASE WHEN e.side='note' THEN 'bot' ELSE e.side END AS side" if ready else 'e.side'
    join=" LEFT JOIN simba_ntf_event ne ON ne.legacy_id=e.id AND ne.uid=e.uid" if ready else ''
    extra=",ne.id AS ntf_id" if ready else ''
    restriction="(e.side!='note' OR (ne.event_type IN ('assignment','mention','meeting','due','late','completed') OR ne.urgent))" if ready else "e.side!='note'"
    sql="SELECT e.id,"+side+",e.text,e.ts,e.status,e.ephemeral,CASE WHEN a.event IS NOT NULL THEN e.id ELSE NULL END AS voice_id,a.duration AS voice_duration,a.waveform AS voice_waveform,v.request_id AS voice_request_id"+extra+" FROM events e LEFT JOIN web_voice_audio a ON e.id=a.event LEFT JOIN web_voice_request v ON v.event=e.id AND v.uid=e.uid AND v.state='done'"+join+" WHERE e.uid=%s AND "+restriction+" AND NOT e.dismissed AND "+ua.EVENT_VISIBLE_SQL+cursor+' ORDER BY e.id DESC LIMIT '+('100' if ready else '31')
    rows=[dict(x) for x in c.execute(sql,params)]
    rows=[r for r in rows if pa.event_allowed(c,uid,r['id']) is not False]
    if ready:
        rows=[r for r in rows if not r.get('ntf_id') or ntf_engine.event_payload(c,uid,r['ntf_id'])]
        for r in rows:
            if r.get('ntf_id'):r['text']='🔔 '+r['text']
    return dict(messages=rows[:30][::-1],has_more=len(rows)>30)

def handle(c,u,path,d,check):
    uid=u['id']
    if path=='/feed':
        def rows(sql):return [dict(x) for x in c.execute(sql,(uid,))]
        bot=c.execute('SELECT bot FROM bale').fetchone()
        history=chat_page(c,uid)
        import protected_assistant as pa
        # Only the effective user's current work state, never job contents or IDs.
        work=c.execute("SELECT state FROM simba_local_llm_queue WHERE uid=%s AND state IN ('pending','running') ORDER BY state DESC LIMIT 1",(uid,)).fetchone()
        return dict(assistant_work=work['state'] if work else 'idle',guard_epoch=pa.epoch(c,uid),menu=assistant.KEYS,ai=False,team_ai=False,bot=bot['bot'] if bot else '',linked=bool(linked(c,uid)),
          chat=history['messages'],chat_more=history['has_more'],
          notes=ntf_engine.visible_legacy_notes(c,uid,rows("SELECT e.id,e.text,e.ts,e.seen,e.viewed_at,e.status,e.task FROM events e WHERE e.uid=%s AND e.side='note' AND "+ua.EVENT_VISIBLE_SQL+" ORDER BY e.id DESC LIMIT 100")),
          pending=rows("SELECT id,text,ts,period,project,(task IS NULL AND extra_task IS NULL) AS personal FROM reminders WHERE uid=%s AND "+project_hub.VISIBLE_SQL+" AND "+ua.REMINDER_VISIBLE_SQL+" ORDER BY ts"))
    if path=='/pair':
        check(not linked(c,uid) and c.execute('SELECT id FROM bale').fetchone())
        code=secrets.token_hex(16)
        c.execute('INSERT INTO links(uid,code,expires) VALUES(%s,%s,%s) ON CONFLICT(uid) DO UPDATE SET code=excluded.code,expires=excluded.expires',(uid,hashlib.sha256(code.encode()).hexdigest(),now()+600))
        return dict(code=code)
    if path=='/unlink':unlink(c,uid)
    elif path=='/seen':
        c.execute("UPDATE events SET seen=1 WHERE uid=%s AND id=%s AND side='note'",(uid,d['id']))
        if ntf_ready(c):ntf_engine.read_legacy_note(c,uid,d['id'])
    elif path=='/retry':
        check(linked(c,uid))
        check(c.execute("UPDATE events SET status='queued',tries=0,retry=0 WHERE uid=%s AND id=%s AND side='note' AND status='failed' AND task IS NULL",(uid,d['id'])).rowcount)
    elif path=='/read':
        c.execute("UPDATE events SET seen=1 WHERE uid=%s AND side='note'",(uid,))
        if ntf_ready(c):ntf_engine.read_all_legacy(c,uid)
    elif path=='/cancel':c.execute('DELETE FROM reminders WHERE uid=%s AND id=%s AND task IS NULL AND extra_task IS NULL AND '+project_hub.VISIBLE_SQL,(uid,d['id']))
    elif path=='/message':
        check(0<len(d['text'].strip())<=1500)
        message(c,uid,d['text'],'web')
    elif path=='/reminder':
        check(now()<d['ts'] and 0<len(d['text'].strip())<=500)
        period=d.get('period',0)
        check(type(period)==int and period in (0,1,7) and type(d['ts'])==int and d['ts']<253402214400)
        rid=c.execute('INSERT INTO reminders(uid,text,ts,period) VALUES(%s,%s,%s,%s) RETURNING id',(uid,d['text'],d['ts'],period)).fetchone()['id']
        pn.reminder(c,uid,rid,actor=uid)
    elif path=='/bot':
        check(u['role']=='owner',403)
        token=d['token'].strip()
        check(re.fullmatch('[0-9]+:[a-zA-Z0-9_-]+',token))
        try:bot=api(token,'getMe')['username']
        except Exception:check(False,502)
        check(bot.lower()=='simbamanbot')
        c.execute('INSERT INTO bale(id,token,bot) VALUES(1,%s,%s) ON CONFLICT(id) DO UPDATE SET token=excluded.token',(token,bot))
    else:check(False,404)
    return {}
def incoming(c,up,token=None):
    cb=up.get('callback_query')
    if isinstance(cb,dict):
        if isinstance(cb.get('data'),str) and cb['data'].startswith('ntf:') and ntf_ready(c):
            try:
                with c.transaction():
                    result=ntf_engine.callback(c,cb)
                    if result:
                        uid=result['uid'];action=result['action']
                        if action=='read':pass
                        elif action in ('start','done'):
                            ans=flow.plan_batch(c,uid,[dict(command='task.'+action,arguments={'title':result['title']})])
                            emit(c,uid,ans,'bot')
                        elif action=='snooze':
                            ntf_engine.snooze(c,uid,result['event'],'10');emit(c,uid,'یادآوری مجدد ۱۰ دقیقه دیگر تنظیم شد.','bot')
                        elif action=='comment':emit(c,uid,'برای ثبت توضیح وظیفه را باز کنید: '+result['url'],'bot')
                        else:emit(c,uid,'جزئیات وظیفه: '+result['url'],'bot')
            except (ValueError,TypeError,KeyError,PermissionError):
                logging.warning('Notification callback rejected')
            if token and isinstance(cb.get('id'),str) and __import__('demo_guard').allow_bale(c):
                try:api(token,'answerCallbackQuery',callback_query_id=cb['id'])
                except Exception:logging.warning('Notification callback acknowledgement failed')
            return
        msg=cb.get('message') or {}
        chat=msg.get('chat') or {}
        cid=str(chat.get('id'))
        action=assistant.callback_action(cb.get('data'))
        if action and chat.get('type')=='private' and cid==str((cb.get('from') or {}).get('id')):
            row=c.execute('SELECT uid FROM links JOIN users ON uid=id WHERE chat=%s AND active=1',(cid,)).fetchone()
            if row:message(c,row['uid'],action,'bale',local=True)
        if token and isinstance(cb.get('id'),str) and __import__('demo_guard').allow_bale(c):
            try:api(token,'answerCallbackQuery',callback_query_id=cb['id'])
            except Exception as e:logging.warning('Callback acknowledgement: %s',type(e).__name__)
        return
    msg=up.get('message') or {}
    chat=msg.get('chat') or {}
    text=(msg.get('text') or '').strip()[:1500]
    cid=str(chat.get('id'))
    if chat.get('type')!='private' or cid!=str((msg.get('from') or {}).get('id')):return
    if text.startswith('/start '):
        key=hashlib.sha256(text[7:].strip().encode()).hexdigest()
        if c.execute('SELECT uid FROM links WHERE chat=%s',(cid,)).fetchone():return
        updated=c.execute('UPDATE links SET chat=%s,code=NULL,expires=NULL WHERE code=%s AND expires>%s AND uid IN (SELECT id FROM users WHERE active=1)',(cid,key,now()))
        if updated.rowcount:
            uid=c.execute('SELECT uid FROM links WHERE chat=%s',(cid,)).fetchone()['uid']
            emit(c,uid,'حساب بله به سیمبا متصل شد. برای شروع بنویسید «کارهای من».','bot')
        return
    row=c.execute('SELECT uid FROM links JOIN users ON uid=id WHERE chat=%s AND active=1',(cid,)).fetchone()
    if not row:return
    photo=msg.get('photo') or []
    voice=msg.get('voice') or msg.get('audio')
    if not (photo or voice or text):return
    uid=row['uid']
    progress=bs.start(c,uid,cid,bs.key(up,msg,cid),'photo' if photo else 'voice' if voice else 'text')
    if progress is None:return
    if not c.execute('UPDATE simba_bale_status SET processed=true WHERE progress=%s AND NOT processed AND NOT abandoned AND final_event IS NULL',(progress,)).rowcount:return
    with bs.scope(uid,progress):
        if (voice or photo) and ue.engaged(c,uid):
            import protected_assistant as pa
            emit(c,uid,'پیام رسانه‌ای','bale');pa.message(c,uid,'راهنما')
            return
        if voice and not photo:
            uid=row['uid']
            emit(c,uid,'🎙️ پیام صوتی','bale')
            try:
                job=voice_core.voice_job(voice,msg.get('caption'))
            except ValueError:
                emit(c,uid,'شناسه فایل ویس از بله دریافت نشد؛ دوباره ویس بفرستید.','bot')
                return
            team_route=False
            # The local ASR engine runs independently on the local server.
            # Return a bounded, sender-scoped job to tick after its transaction commits.
            job['team_route']=team_route
            return (uid,cid,job,progress)
        if photo:
            uid=row['uid']
            import image_ocr
            emit(c,uid,'🖼️ عکس دریافت شد','bale')
            try:job=image_ocr.photo_job(photo)
            except image_ocr.OCRError as e:
                emit(c,uid,image_ocr.ERRORS.get(str(e),'تصویر قابل پردازش نیست.'),'bot');return
            return (uid,cid,job,progress)
        elif text:message(c,row['uid'],text,'bale')
def _prepare_bale_status(c,up):
    # Persist the status before potentially slow routing/ASR. No processing,
    # mutation, or acceptance offset occurs in this first transaction.
    if isinstance(up.get('callback_query'),dict):return
    msg=up.get('message') or {};chat=msg.get('chat') or {};cid=str(chat.get('id'))
    if chat.get('type')!='private' or cid!=str((msg.get('from') or {}).get('id')):return
    text=(msg.get('text') or '').strip()[:1500]
    if text.startswith('/start '):return
    photo=msg.get('photo') or []; voice=msg.get('voice') or msg.get('audio')
    if not (text or photo or voice):return
    row=c.execute('SELECT uid FROM links JOIN users ON uid=id WHERE chat=%s AND active=1',(cid,)).fetchone()
    if row:bs.start(c,row['uid'],cid,bs.key(up,msg,cid),'photo' if photo else 'voice' if voice else 'text')

def tick(connect):
    with connect() as c:
        c.execute('SELECT pg_advisory_xact_lock(735126)')
        bot=c.execute('SELECT * FROM bale').fetchone()
    if not bot:return
    token=bot['token']
    try:
        updates=api(token,'getUpdates',offset=bot['update_offset'],timeout=1,limit=50)
        for up in sorted(updates or [],key=lambda x:x['update_id']):
            with connect() as c:
                c.execute('SELECT pg_advisory_xact_lock(735126)')
                cursor=c.execute('SELECT update_offset FROM bale WHERE id=1').fetchone()['update_offset']
                if up['update_id']<cursor:continue
                _prepare_bale_status(c,up)
            # Status transaction committed and delivery listener notified.
            with connect() as c:
                c.execute('SELECT pg_advisory_xact_lock(735126)')
                cursor=c.execute('SELECT update_offset FROM bale WHERE id=1').fetchone()['update_offset']
                if up['update_id']<cursor:continue
                work=incoming(c,up,token)
                c.execute('UPDATE bale SET update_offset=%s',(up['update_id']+1,))
            if work is not None:enqueue_local_bale_voice(connect,work)
    except Exception as e:logging.warning('Polling: %s',type(e).__name__)
# One bounded worker; no database lock during download or recognition.
import queue
_local_bale_queue=queue.Queue(maxsize=12)
_local_bale_recent={}
_local_bale_lock=threading.Lock()
_local_bale_read={'کارهای من','امروز','فردا','عقب افتاده','فوری ها','خلاصه','گزارش پروژه ها','یادآوری ها','راهنما'}
def _same_bale_sender(c,uid,cid):
    return bool(flow.person(c,uid) and str(linked(c,uid))==str(cid))
def _finish_local_bale_voice(connect,work,envelope=None,error=None):
    uid,cid,job,progress=work
    with connect() as c:
        c.execute('SELECT pg_advisory_xact_lock(735126)')
        if not bs.open_request(c,progress,uid,cid):return
        if not _same_bale_sender(c,uid,cid) or ue.engaged(c,uid):return
        with bs.scope(uid,progress):
            if error:
                emit(c,uid,'🤖 پاسخ دستیار\n'+error,'bot');return
            tx=envelope.get('text','')
            if job.get('kind')=='photo':
                if envelope.get('status')!='ok' or not isinstance(tx,str) or not tx.strip():
                    emit(c,uid,'متن خوانایی در تصویر شناسایی نشد؛ عکس واضح‌تر بفرستید.','bot');return
                for i in range(0,len(tx),2500):emit(c,uid,'🖼️ متن استخراج‌شده از تصویر (OCR):\n'+tx[i:i+2500],'bot',terminal=False)
                emit(c,uid,'استخراج تصویر فقط متن را تشخیص می‌دهد و ممکن است اشتباه کند. متن را بررسی کنید و درخواست خود را جداگانه بفرستید؛ هیچ تغییری خودکار انجام نشد.','bot')
                return
            if envelope.get('status')!='ok' or not isinstance(tx,str) or not tx.strip():
                emit(c,uid,'🤖 پاسخ دستیار\n'+('گفتار واضحی تشخیص داده نشد.' if envelope.get('status')=='no_speech' else 'تبدیل صوت کامل نشد؛ دوباره امتحان کنید.'),'bot');return
            bs.phase(c,progress,bs.REVIEW)
            for i in range(0,len(tx),2700):emit(c,uid,'🎙️ متن ویس شما:\n'+tx[i:i+2700],'bot',terminal=False)
            confident=voice_core.transcript_confident(envelope)
            if not confident:
                emit(c,uid,'🤖 پاسخ دستیار\nبخشی از ویس نامطمئن تشخیص داده شد؛ لطفاً متن را اصلاح کنید یا دوباره بفرستید.','bot');return
            if identity_answer(c,uid,tx) or assistant.local_intent(tx) or assistant.norm(tx) in _local_bale_read:
                message(c,uid,tx,'bale',local=True,record=False);return
            message(c,uid,tx,'bale',local=False,record=False)

def enqueue_local_bale_voice(connect,work):
    uid=work[0]
    if work[2].get('kind')=='photo':
        import image_ocr
        if not image_ocr.reserve(uid):
            _finish_local_bale_voice(connect,work,error='سقف استخراج تصویر در این ساعت پر شده است.');return
    with _local_bale_lock:
        t=time.monotonic()
        for key,times in list(_local_bale_recent.items()):
            fresh=[x for x in times if t-x<3600]
            if fresh:_local_bale_recent[key]=fresh
            else:_local_bale_recent.pop(key,None)
        times=_local_bale_recent.setdefault(uid,[])
        if len(times)>=20:problem='سقف پردازش رسانه در این ساعت پر شده است.'
        else:
            try:
                _local_bale_queue.put_nowait(work);times.append(t);return
            except queue.Full:problem='موتور پردازش رسانه مشغول است؛ کمی بعد دوباره امتحان کنید.'
    _finish_local_bale_voice(connect,work,error=problem)
def process_local_bale_voice(connect,work):
    uid,cid,job,progress=work
    with connect() as c:
        authorized=_same_bale_sender(c,uid,cid) and not ue.engaged(c,uid)
        bot=c.execute('SELECT token FROM bale WHERE id=1').fetchone() if authorized else None
    if not authorized:
        _finish_local_bale_voice(connect,work,error='نشست معتبر نیست.');return
    if not bot:
        _finish_local_bale_voice(connect,work,error='ربات بله در دسترس نیست.');return
    try:
        if job.get('kind')=='photo':
            import image_ocr
            raw=image_ocr.bale_photo(bot['token'],job)
            envelope=image_ocr.recognize(raw)
        else:
            raw,_=voice_core.load_audio(bot['token'],job)
            envelope=json.loads(voice_core.transcribe_voice(raw)['content'][0]['text'])
    except Exception as e:
        logging.warning('Local Bale voice: %s',type(e).__name__)
        if job.get('kind')=='photo':
            import image_ocr
            problem=image_ocr.ERRORS.get(str(e),'دریافت یا استخراج متن تصویر کامل نشد.')
        else:problem='دریافت یا تبدیل ویس کامل نشد؛ دوباره امتحان کنید.'
        _finish_local_bale_voice(connect,work,error=problem);return
    _finish_local_bale_voice(connect,work,envelope=envelope)
def local_bale_voice_worker(connect):
    while True:
        work=_local_bale_queue.get()
        try:process_local_bale_voice(connect,work)
        except Exception as e:logging.warning('Local Bale worker: %s',type(e).__name__)
        finally:_local_bale_queue.task_done()
def outbound(connect):
    import demo_guard
    with connect() as gate:
        if not demo_guard.allow_bale(gate):return
        return _outbound(connect)

def _outbound(connect):
    bs.recover_media(connect)
    with connect() as c:
        bot=c.execute('SELECT token FROM bale').fetchone()
        if not bot:return
        token=bot['token']
        cleanup=c.execute("SELECT e.id,e.remote_id,e.remote_chat FROM events e JOIN links l ON e.uid=l.uid AND l.chat::text=e.remote_chat JOIN users u ON e.uid=u.id AND u.active=1 WHERE e.ephemeral AND e.dismissed AND e.remote_id IS NOT NULL AND e.retry<=%s AND e.ts>%s ORDER BY e.id LIMIT 15",(now(),now()-172800)).fetchall()
        rows=c.execute("SELECT e.*,l.chat,u.name AS sender_name,u.role AS sender_role FROM events e JOIN links l ON e.uid=l.uid JOIN users u ON e.uid=u.id WHERE u.active=1 AND l.chat IS NOT NULL AND e.status='queued' AND NOT e.dismissed AND e.retry<=%s AND NOT EXISTS(SELECT 1 FROM simba_bale_status_reply b JOIN events p ON p.id=b.progress WHERE b.event=e.id AND p.status='queued' AND p.retry>%s) ORDER BY e.id LIMIT 15",(now(),now())).fetchall()
        edits=c.execute("SELECT progress FROM simba_bale_status s JOIN events e ON e.id=s.progress WHERE NOT s.abandoned AND NOT e.dismissed AND e.status='sent' AND e.remote_id IS NOT NULL AND s.desired IS DISTINCT FROM s.sent_text AND s.edit_retry<=%s ORDER BY progress LIMIT 15",(now(),)).fetchall()
    for r in cleanup:
        with connect() as c:
            # Reauthorize current owner/link and lock the exact progress row.
            owner=c.execute("SELECT uid FROM events WHERE id=%s",(r['id'],)).fetchone()
            if not owner:continue
            account=c.execute("SELECT active FROM users WHERE id=%s FOR SHARE",(owner['uid'],)).fetchone()
            if not account or account['active']!=1:continue
            fresh=c.execute("SELECT remote_id,remote_chat,uid FROM events WHERE id=%s AND ephemeral AND dismissed AND remote_id IS NOT NULL AND retry<=%s FOR UPDATE",(r['id'],now())).fetchone()
            if not fresh or not bs.same(c,fresh['uid'],fresh['remote_chat']):continue
            try:
                if api(token,'deleteMessage',chat_id=int(fresh['remote_chat']),message_id=int(fresh['remote_id'])) is not True:raise ValueError('delete rejected')
                c.execute('UPDATE events SET remote_id=NULL WHERE id=%s AND ephemeral AND dismissed',(r['id'],))
            except Exception as e:
                logging.warning('Progress cleanup: %s',type(e).__name__)
                c.execute('UPDATE events SET retry=%s WHERE id=%s AND ephemeral AND dismissed',(now()+60,r['id']))
    for r in edits:
        with connect() as c:
            bs.edit(c,bs.state(c,r['progress']),token,api,now())
    for r in rows:
        # Membership/role revocation and outgoing transmission serialize on
        # this account's row. Never send a prefetched stale event.
        with connect() as c:
            fresh=ua.delivery_event(c,r['uid'],r['id'],chat=r['chat'])
            if not fresh:
                c.execute("UPDATE events SET status='local' WHERE id=%s AND uid=%s AND status='queued'",(r['id'],r['uid']))
                continue
            locked=c.execute("SELECT status,dismissed,retry FROM events WHERE id=%s AND uid=%s FOR UPDATE",(r['id'],r['uid'])).fetchone()
            if not locked or locked['status']!='queued' or locked['dismissed'] or locked['retry']>now():continue
            tracked=bs.state(c,r['id'])
            if tracked:
                if tracked['chat']!=str(r['chat']) or not bs.authorized(c,tracked):
                    c.execute("UPDATE events SET status='local' WHERE id=%s",(r['id'],));continue
                if tracked['progress']!=r['id']:
                    if tracked['progress_status']=='queued':continue
                    if tracked['progress_status']=='local':
                        c.execute("UPDATE events SET status='local' WHERE id=%s",(r['id'],));continue
                    bs.edit(c,tracked,token,api,now())
            uncertain=False
            try:
                current=c.execute("SELECT name FROM users WHERE id=%s",(r['uid'],)).fetchone()
                name=' '.join(current['name'].split())
                prefix={'web':f'🕵️‍♀️ {name} نوشت: ','bot':'','note':'🔔 '}[fresh['side']]
                payload=dict(chat_id=int(r['chat']),text=prefix+fresh['text'])
                markup=assistant.markup(fresh['side']=='note',fresh['text'] if fresh['side']=='bot' else '',fresh['task'])
                if markup is None and not fresh['ephemeral'] and fresh['side'] in ('web','bot'):
                    markup=assistant.menu_keyboard()
                if markup is not None:payload['reply_markup']=markup
                result=api(token,'sendMessage',**payload)
                mid=result.get('message_id') if isinstance(result,dict) else None
                if tracked and (type(mid) not in (int,str) or not str(mid).isdigit() or int(mid)<=0):
                    # Server response missing the accepted message ID: outcome
                    # uncertain. Never retry a potentially accepted send blindly.
                    raise RuntimeError('missing accepted message id')
                if fresh['ephemeral'] and type(mid) in (str,int) and str(mid).isdigit():
                    c.execute('UPDATE events SET remote_id=%s,remote_chat=%s WHERE id=%s AND ephemeral',(int(mid),str(r['chat']),r['id']))
                status='sent'
            except Exception as e:
                logging.warning('Delivery: %s',type(e).__name__)
                if tracked:
                    rejected=type(e) is ValueError or isinstance(e,urllib.error.HTTPError) and e.code==429
                    terminal_http=isinstance(e,urllib.error.HTTPError) and e.code in (400,401,403,404)
                    uncertain=not (rejected or terminal_http)
                    limit=1 if tracked['progress']==r['id'] else 5
                    status='queued' if rejected and fresh['tries']<limit else 'failed'
                else:status='queued' if fresh['tries']<5 else 'failed'
            c.execute('UPDATE events SET status=%s,tries=tries+1,retry=%s WHERE id=%s',(status,0 if status=='sent' and fresh['ephemeral'] else now()+15*2**fresh['tries'],r['id']))
            if tracked:
                if status=='sent':bs.sent(c,tracked,r['id'],mid)
                elif status=='failed':
                    bs.failure(c,tracked,r['id'],uncertain)
                    c.execute("NOTIFY simba_delivery")

bale_ready=threading.Event()
def listen(connect):
    import phone
    while True:
        try:
            with connect() as c:
                c.autocommit=True
                c.execute('LISTEN simba_delivery')
                for _ in c.notifies():
                    bale_ready.set()
                    phone.ready.set()
        except Exception as e:
            logging.warning('Delivery listener: %s',type(e).__name__)
            time.sleep(5)

def outbound_worker(connect):
    while True:
        bale_ready.clear()
        try:outbound(connect)
        except Exception as e:logging.warning('Bale send: %s',type(e).__name__)
        bale_ready.wait(4)

def reminders(connect):
    while True:
        try:
            with connect() as c:
                if c.execute('SELECT 1 FROM reminders WHERE ts<=%s LIMIT 1',(now(),)).fetchone():
                    c.execute('SELECT pg_advisory_xact_lock(735126)')
                    fire(c)
        except Exception as e:logging.warning('Reminder: %s',type(e).__name__)
        time.sleep(2)

def worker(connect):
    for job in (listen,outbound_worker,reminders,local_bale_voice_worker):
        threading.Thread(target=job,args=(connect,),daemon=True).start()
    while True:
        try:tick(connect)
        except Exception as e:logging.warning('Sync: %s',type(e).__name__)
        time.sleep(4)

def project_list(c,u):
    rows=list(c.execute("""SELECT id,title,restricted,promote,notify_done,created_by FROM projects p WHERE NOT restricted OR %s IN ('admin','owner') OR EXISTS(SELECT FROM project_members WHERE project=p.id AND uid=%s) ORDER BY id""",(u['role'],u['id'])))
    return ue.filter_projects(c,u,rows)

def visible(obj,projects):
    ids={str(p['id']) for p in projects}|{''}
    return {k:[x for x in rows if str(x.get('project','')) in ids] for k,rows in obj.items()}

def merge_visible(c,u,old,d):
    projects=project_list(c,u)
    ids={str(p['id']) for p in projects}|{''}
    if set(old)!=set(d):return False
    for k in old:
        hidden=[x for x in old[k] if str(x.get('project','')) not in ids]
        if any(x.get('project','') not in ids for x in d[k]):return False
        if hidden:
            reserved={x['id'] for x in hidden}
            if any(x['id'] in reserved for x in d[k]):return False
            for i,x in enumerate(old[k]):
                if x['id'] in reserved:d[k].insert(i,x)
    return True
