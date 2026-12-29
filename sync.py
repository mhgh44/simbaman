import voice_core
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
def emit(c,uid,text,side='note',task=None,ephemeral=False):
    if not uid or not text:return
    status='queued' if side!='bale' and linked(c,uid) else 'local'
    inserted=c.execute('INSERT INTO events(uid,text,ts,side,status,task,ephemeral) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id',(uid,text,now(),side,status,task,ephemeral)).fetchone()['id']
    if side=='note' or status=='queued':
        c.execute("NOTIFY simba_delivery")
    if side=='note':
        c.execute('INSERT INTO phone_jobs(endpoint,event,due) SELECT endpoint,%s,%s FROM phone_subs WHERE uid=%s',(inserted,now(),uid))
    return inserted
def log_rule(c,pid,kind,actor,detail,task=None):
    c.execute('INSERT INTO project_rule_runs(project,kind,actor,detail,task,ts) VALUES(%s,%s,%s,%s,%s,%s)',(int(pid),kind,actor,detail,task,now()))

import task_runtime
def changed(c,old,new,actor,task_statuses=None,channel='unknown'):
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
        uid=t.get('uid')
        if p.get('uid') and p.get('uid')!=uid:
            emit(c,p['uid'],'تغییر مسئول • '+p['title'])
            c.execute("UPDATE events SET status='local' WHERE task=%s AND status IN ('queued','failed')",(t['id'],))
        if uid and p.get('uid')!=uid:emit(c,uid,'وظیفه جدید برای شما • '+t['title'],task=t['id'])
        if p and p['state']!=t['state']:
            recipients={uid,actor}
            if t['state']==2 and t.get('project'):
                watcher=c.execute("SELECT created_by FROM projects p JOIN users u ON p.created_by=u.id WHERE p.id=%s AND notify_done AND u.active=1 AND u.role IN ('owner','manager','admin')",(t['project'],)).fetchone()
                if watcher:
                    recipients.add(watcher['created_by'])
                    log_rule(c,t['project'],'notify',actor,'اعلان تکمیل برای سازنده ثبت شد',t['id'])
            for who in recipients:
                emit(c,who,t['title']+' • '+['برای انجام','در حال انجام','انجام شده'][t['state']],task=t['id'])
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
        c.execute('DELETE FROM reminders WHERE task=%s OR extra_task=%s',(k,k))
        c.execute("UPDATE events SET status='local' WHERE task=%s AND status='queued'",(k,))
    task_runtime.audit(c,old,new,actor,channel)
    return guard
def fire(c):
    for r in c.execute('SELECT * FROM reminders WHERE ts<=%s',(now(),)).fetchall():
        # Project-only reminders are not delivered after membership/account loss
        # or project removal. Personal and task-originated reminders are unchanged.
        if r.get('project') is not None and r['task'] is None and r['extra_task'] is None and not project_hub.can_access(c,r['uid'],r['project']):
            c.execute('DELETE FROM reminders WHERE id=%s',(r['id'],))
            continue
        emit(c,r['uid'],'یادآوری • '+r['text'],task=r['task'] or r['extra_task'])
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
    text=text.strip()
    if record:emit(c,uid,text,side)
    if side in ('bale','web'):
        lab=correlation_lab.handle(c,uid,text,side)
        if lab is not None:
            emit(c,uid,lab,'bot');return
    cmd=assistant.norm(text)
    identity=identity_answer(c,uid,text)
    if identity:emit(c,uid,identity,'bot');return
    security_control=(cmd in ('انصراف','فعال کردن gpt','خاموش کردن gpt','فعال کردن دستیار تیمی','خاموش کردن دستیار تیمی') or bool(re.fullmatch(r'(?:تایید|تأیید|انصراف) [0-9]{6}',cmd)))
    if side=='bale' and cmd in ('منو','نمایش منو','شروع مجدد','/start','شروع'):
        emit(c,uid,'منوی سیمبا • دستورات سریع در کیبورد پایین هستند.','bot')
        return
    if cmd in ('خاموش کردن gpt','خاموش کردن دستیار تیمی'):
        team_ai.set_enabled(c,uid,False);emit(c,uid,'دستیار تیمی برای حساب شما خاموش شد.','bot');return
    if cmd in ('فعال کردن gpt','فعال کردن دستیار تیمی'):
        team_ai.set_enabled(c,uid,True);emit(c,uid,'دستیار تیمی '+('فعال است؛ متن برای پردازش به OpenAI ارسال می‌شود.' if flow.ready() else 'پس از تنظیم کلید تیم فعال می‌شود.'),'bot');return
    if cmd=='انصراف':team_ai.cancel(c,uid)
    if side in ('bale','web') and cmd in ('اتصال chatgpt','دستیار chatgpt','دستیار gpt','/ai'):
        status='فعال · متن به OpenAI ارسال می‌شود' if team_ai.enabled(c,uid) else ('خاموش برای این حساب' if flow.ready() else 'پردازش محلی؛ اتصال شخصی اختیاری')
        emit(c,uid,'دستیار تیمی • '+status+'\n'+bridge.routing_report(c,uid),'bot')
        return
    explicit=cmd=='/gpt' or cmd.startswith('/gpt ')
    if explicit:
        emit(c,uid,bridge.queue(c,uid,text[4:].strip(),bridge.NAME),'bot')
        return
    local_menu=side in ('bale','web') and cmd in {assistant.norm(x) for row in assistant.KEYS for x in row}
    intent=assistant.local_intent(text)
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
            ans=flow.plan_batch(c,uid,[dict(command=command,arguments=args)]) if command_core.COMMANDS[command][2] else command_core.execute(c,uid,command,args)
            emit(c,uid,ans,'bot');return
    if cmd=='ثبت یادآوری':
        emit(c,uid,'مثلاً «یادم بنداز فردا ساعت ۹ جلسه».','bot');return
    if side in ('bale','web') and not local and not local_menu and not security_control and bridge.hooks(c,uid,bridge.MESSAGE):
        payload=text
        emit(c,uid,bridge.queue(c,uid,payload,bridge.MESSAGE),'bot')
        return
    if not local_menu and not security_control and not re.fullmatch(r'(?:جزئیات |شماره )?(اولی|دومی|سومی|[0-9]{1,3})(?: چی)?|تاریخچه|/history|حافظه|آخرین پیام|پیام قبلی',cmd):
        if side in ('bale','web') and not local and not cmd.startswith('/'):
            lab=correlation_lab.handle(c,uid,text,side,automatic=True)
            if lab is not None:
                emit(c,uid,lab,'bot');return
        emit(c,uid,'🤖 پاسخ دستیار\nاین درخواست را با اطمینان در سیمبا تشخیص ندادم. اگر اتصال شخصی ChatGPT فعال باشد، درخواست پیچیده خودکار بررسی می‌شود؛ یا از فرم کار جدید و گزینه‌های سریع استفاده کنید.','bot');return
    today=dt.datetime.now(TZ).date().isoformat()
    tasks=[x for x in json.loads(c.execute('SELECT body FROM workspace WHERE id=1').fetchone()['body'])['tasks'] if x.get('uid')==uid and x['state']!=2]
    cmd=assistant.norm(text)
    if cmd=='گزارش پروژه ها':
        rows=c.execute("SELECT CASE WHEN u.role='guest' THEN 'کارهای من' ELSE coalesce(p.title,'بدون پروژه') END AS title,count(*) AS total,count(*) FILTER(WHERE t.status=2) AS done FROM task_index t JOIN users u ON u.id=t.assignee LEFT JOIN projects p ON p.id=t.project WHERE t.assignee=%s GROUP BY 1 ORDER BY 1 LIMIT 25",(uid,))
        ans='\n'.join(f"{r['title']} · {r['done']} از {r['total']} انجام شده" for r in rows) or 'وظیفه‌ای به شما سپرده نشده است.'
    else:ans=flow.control(c,uid,cmd,None,channel=side if side in ('web','bale') else 'assistant')
    if ans:pass
    elif cmd in ('تاریخچه','/history','حافظه'):
        rows=c.execute("SELECT text,side FROM events WHERE uid=%s AND side IN ('bale','web') ORDER BY id DESC LIMIT 10 OFFSET 1",(uid,)).fetchall()
        ans='\n'.join(('بله' if r['side']=='bale' else 'سیمبا')+' • '+r['text'][:250] for r in reversed(rows)) or 'پیام قبلی ندارید.'
    elif cmd in ('یادآوری ها','/reminders'):
        rows=c.execute("SELECT ts,text FROM reminders WHERE uid=%s AND "+project_hub.VISIBLE_SQL+" ORDER BY ts LIMIT 15",(uid,)).fetchall()
        ans='\n'.join(dt.datetime.fromtimestamp(r['ts'],TZ).strftime('%Y-%m-%d %H:%M')+' • '+r['text'][:150] for r in rows) or 'یادآوری فعالی ندارید.'
    elif cmd in ('آخرین پیام' ,'پیام قبلی'):
        prev=c.execute("SELECT text FROM events WHERE uid=%s AND side IN ('bale','web') ORDER BY id DESC LIMIT 1 OFFSET 1",(uid,)).fetchone()
        ans=prev['text'] if prev else 'پیام قبلی ندارید.'
    else:ans=assistant.answer(c,uid,cmd,tasks)
    emit(c,uid,ans,'bot')
def unlink(c,uid,disconnect_ai=False):
    # Disconnecting Bale is not disconnecting the independently authenticated MCP app.
    if disconnect_ai:
        team_ai.cancel(c,uid)
        flow.clear(c,uid)
        c.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
    c.execute('DELETE FROM links WHERE uid=%s',(uid,))
    c.execute("UPDATE events SET status='local' WHERE uid=%s AND status='queued'",(uid,))

def chat_page(c,uid,before=None):
    cursor=' AND e.id<%s' if before is not None else ''
    params=(uid,before) if before is not None else (uid,)
    sql="SELECT e.id,e.side,e.text,e.ts,e.status,e.ephemeral,CASE WHEN a.event IS NOT NULL THEN e.id ELSE NULL END AS voice_id,a.duration AS voice_duration,a.waveform AS voice_waveform FROM events e LEFT JOIN web_voice_audio a ON e.id=a.event WHERE e.uid=%s AND e.side!='note' AND NOT e.dismissed"+cursor+' ORDER BY e.id DESC LIMIT 31'
    rows=[dict(x) for x in c.execute(sql,params)]
    return dict(messages=rows[:30][::-1],has_more=len(rows)>30)

def handle(c,u,path,d,check):
    uid=u['id']
    if path=='/feed':
        def rows(sql):return [dict(x) for x in c.execute(sql,(uid,))]
        bot=c.execute('SELECT bot FROM bale').fetchone()
        history=chat_page(c,uid)
        return dict(menu=assistant.KEYS,eventCount=len(bridge.hooks(c,uid)),voiceEnabled=len(bridge.hooks(c,uid,bridge.VOICE))==1,messageEnabled=len(bridge.hooks(c,uid,bridge.MESSAGE))==1,ai=flow.ready(),team_ai=team_ai.enabled(c,uid),bot=bot['bot'] if bot else '',linked=bool(linked(c,uid)),
          chat=history['messages'],chat_more=history['has_more'],
          notes=rows("SELECT id,text,ts,seen,status,task FROM events WHERE uid=%s AND side='note' ORDER BY id DESC LIMIT 100"),
          pending=rows("SELECT id,text,ts,period,project,(task IS NULL AND extra_task IS NULL) AS personal FROM reminders WHERE uid=%s AND "+project_hub.VISIBLE_SQL+" ORDER BY ts"))
    if path=='/pair':
        check(not linked(c,uid) and c.execute('SELECT id FROM bale').fetchone())
        code=secrets.token_hex(16)
        c.execute('INSERT INTO links(uid,code,expires) VALUES(%s,%s,%s) ON CONFLICT(uid) DO UPDATE SET code=excluded.code,expires=excluded.expires',(uid,hashlib.sha256(code.encode()).hexdigest(),now()+600))
        return dict(code=code)
    if path=='/unlink':unlink(c,uid)
    elif path=='/seen':
        c.execute("UPDATE events SET seen=1 WHERE uid=%s AND id=%s AND side='note'",(uid,d['id']))
    elif path=='/retry':
        check(linked(c,uid))
        check(c.execute("UPDATE events SET status='queued',tries=0,retry=0 WHERE uid=%s AND id=%s AND side='note' AND status='failed' AND task IS NULL",(uid,d['id'])).rowcount)
    elif path=='/read':c.execute("UPDATE events SET seen=1 WHERE uid=%s AND side='note'",(uid,))
    elif path=='/cancel':c.execute('DELETE FROM reminders WHERE uid=%s AND id=%s AND task IS NULL AND extra_task IS NULL AND '+project_hub.VISIBLE_SQL,(uid,d['id']))
    elif path=='/message':
        check(0<len(d['text'].strip())<=1500)
        message(c,uid,d['text'],'web')
    elif path=='/reminder':
        check(now()<d['ts'] and 0<len(d['text'].strip())<=500)
        period=d.get('period',0)
        check(type(period)==int and period in (0,1,7) and type(d['ts'])==int and d['ts']<253402214400)
        c.execute('INSERT INTO reminders(uid,text,ts,period) VALUES(%s,%s,%s,%s)',(uid,d['text'],d['ts'],period))
    elif path=='/ai-key':
        check(u['role']=='owner',403)
        flow.configure(d,check)
        if not d["key"].strip():
            team_ai.cancel(c)
            c.execute("DELETE FROM ai_jobs")
            c.execute("DELETE FROM ai_opt")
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
        msg=cb.get('message') or {}
        chat=msg.get('chat') or {}
        cid=str(chat.get('id'))
        action=assistant.callback_action(cb.get('data'))
        if action and chat.get('type')=='private' and cid==str((cb.get('from') or {}).get('id')):
            row=c.execute('SELECT uid FROM links JOIN users ON uid=id WHERE chat=%s AND active=1',(cid,)).fetchone()
            if row:message(c,row['uid'],action,'bale',local=True)
        if token and isinstance(cb.get('id'),str):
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
    if voice and not photo:
        uid=row['uid']
        emit(c,uid,'🎙️ پیام صوتی','bale')
        try:
            job=voice_core.voice_job(voice,msg.get('caption'))
        except ValueError:
            emit(c,uid,'شناسه فایل ویس از بله دریافت نشد؛ دوباره ویس بفرستید.','bot')
            return
        team_route=False
        # The local ASR engine does not require the sender to have a GPT subscription.
        # Return a bounded, sender-scoped job to tick after its transaction commits.
        progress=emit(c,uid,'⏳ در حال تبدیل صوت…','bot',ephemeral=True)
        job['team_route']=team_route
        return (uid,cid,job,progress)
    if photo:
        uid=row['uid']
        emit(c,uid,'عکس دریافت شد','bale')
        emit(c,uid,'تحلیل تصویر در اتصال فعلی سیمبا فعال نیست. عکس برای پردازش ارسال نشد. لطفاً درخواست را به صورت متن یا ویس بفرستید.','bot')
    elif text:message(c,row['uid'],text,'bale')
def tick(connect):
    with connect() as c:
        c.execute('SELECT pg_advisory_xact_lock(735126)')
        bot=c.execute('SELECT * FROM bale').fetchone()
    if not bot:return
    token=bot['token']
    try:
        updates=api(token,'getUpdates',offset=bot['update_offset'],timeout=1,limit=50)
        if updates:
            local_jobs=[]
            with connect() as c:
                c.execute('SELECT pg_advisory_xact_lock(735126)')
                for up in sorted(updates,key=lambda x:x['update_id']):
                    if up['update_id']<bot['update_offset']:continue
                    work=incoming(c,up,token)
                    if work is not None:local_jobs.append(work)
                    c.execute('UPDATE bale SET update_offset=%s',(up['update_id']+1,))
            for work in local_jobs:enqueue_local_bale_voice(connect,work)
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
        if progress is not None:
            c.execute("UPDATE events SET dismissed=TRUE WHERE id=%s AND uid=%s AND ephemeral",(progress,uid))
            c.execute("NOTIFY simba_delivery")
        if not _same_bale_sender(c,uid,cid):return
        if error:
            emit(c,uid,'🤖 پاسخ دستیار\n'+error,'bot');return
        tx=envelope.get('text','')
        if envelope.get('status')!='ok' or not isinstance(tx,str) or not tx.strip():
            emit(c,uid,'🤖 پاسخ دستیار\n'+('گفتار واضحی تشخیص داده نشد.' if envelope.get('status')=='no_speech' else 'تبدیل صوت کامل نشد؛ دوباره امتحان کنید.'),'bot');return
        for i in range(0,len(tx),2700):emit(c,uid,'🎙️ متن ویس شما:\n'+tx[i:i+2700],'bot')
        confident=float(envelope.get('mean_confidence',0))>=0.65
        if not confident:
            emit(c,uid,'🤖 پاسخ دستیار\nبخشی از ویس نامطمئن تشخیص داده شد؛ لطفاً متن را اصلاح کنید یا دوباره بفرستید.','bot');return
        if identity_answer(c,uid,tx) or assistant.local_intent(tx) or assistant.norm(tx) in _local_bale_read:
            message(c,uid,tx,'bale',local=True,record=False);return
        hooks=bridge.hooks(c,uid,bridge.VOICE)
        if len(hooks)==1:
            prepared=dict(kind='web_transcript',duration=max(0,round(float(envelope.get('duration_seconds',0)))),caption='',transcript=envelope)
            reply=bridge.queue(c,uid,json.dumps(prepared,ensure_ascii=False),bridge.VOICE,recognized_text=tx)
            if reply:emit(c,uid,reply,'bot')
        else:message(c,uid,tx,'bale',local=False,record=False)

def enqueue_local_bale_voice(connect,work):
    uid=work[0]
    with _local_bale_lock:
        t=time.monotonic()
        for key,times in list(_local_bale_recent.items()):
            fresh=[x for x in times if t-x<3600]
            if fresh:_local_bale_recent[key]=fresh
            else:_local_bale_recent.pop(key,None)
        times=_local_bale_recent.setdefault(uid,[])
        if len(times)>=20:problem='سقف تبدیل صوت در این ساعت پر شده است.'
        else:
            try:
                _local_bale_queue.put_nowait(work);times.append(t);return
            except queue.Full:problem='موتور تبدیل صوت مشغول است؛ کمی بعد دوباره امتحان کنید.'
    _finish_local_bale_voice(connect,work,error=problem)
def process_local_bale_voice(connect,work):
    uid,cid,job,progress=work
    with connect() as c:
        authorized=_same_bale_sender(c,uid,cid)
        bot=c.execute('SELECT token FROM bale WHERE id=1').fetchone() if authorized else None
    if not authorized:
        _finish_local_bale_voice(connect,work,error='نشست معتبر نیست.');return
    if not bot:
        _finish_local_bale_voice(connect,work,error='ربات بله در دسترس نیست.');return
    try:
        raw,_=voice_core.load_audio(bot['token'],job)
        envelope=json.loads(voice_core.transcribe_voice(raw)['content'][0]['text'])
    except Exception as e:
        logging.warning('Local Bale voice: %s',type(e).__name__)
        _finish_local_bale_voice(connect,work,error='دریافت یا تبدیل ویس کامل نشد؛ دوباره امتحان کنید.');return
    _finish_local_bale_voice(connect,work,envelope=envelope)
def local_bale_voice_worker(connect):
    while True:
        work=_local_bale_queue.get()
        try:process_local_bale_voice(connect,work)
        except Exception as e:logging.warning('Local Bale worker: %s',type(e).__name__)
        finally:_local_bale_queue.task_done()
def outbound(connect):
    with connect() as c:
        bot=c.execute('SELECT token FROM bale').fetchone()
        if not bot:return
        token=bot['token']
        cleanup=c.execute("SELECT e.id,e.remote_id,e.remote_chat FROM events e JOIN links l ON e.uid=l.uid AND l.chat::text=e.remote_chat JOIN users u ON e.uid=u.id AND u.active=1 WHERE e.ephemeral AND e.dismissed AND e.remote_id IS NOT NULL AND e.retry<=%s AND e.ts>%s ORDER BY e.id LIMIT 15",(now(),now()-172800)).fetchall()
        rows=c.execute("SELECT e.*,l.chat,u.name AS sender_name,u.role AS sender_role FROM events e JOIN links l ON e.uid=l.uid JOIN users u ON e.uid=u.id WHERE u.active=1 AND l.chat IS NOT NULL AND e.status='queued' AND NOT e.dismissed AND retry<=%s ORDER BY e.id LIMIT 15",(now(),)).fetchall()
    for r in cleanup:
        try:
            api(token,'deleteMessage',chat_id=int(r['remote_chat']),message_id=int(r['remote_id']))
            with connect() as c:c.execute('UPDATE events SET remote_id=NULL WHERE id=%s AND ephemeral AND dismissed',(r['id'],))
        except Exception as e:
            logging.warning('Progress cleanup: %s',type(e).__name__)
            with connect() as c:c.execute('UPDATE events SET retry=%s WHERE id=%s AND ephemeral AND dismissed',(now()+60,r['id']))
    for r in rows:
        try:
            name=' '.join(r['sender_name'].split())
            prefix={'web':f'🕵️‍♀️ {name} نوشت: ','bot':'','note':'🔔 '}[r['side']]
            payload=dict(chat_id=int(r['chat']),text=prefix+r['text'])
            markup=assistant.markup(r['side']=='note',r['text'] if r['side']=='bot' else '',r['task'])
            if markup is None and not r['ephemeral'] and r['side'] in ('web','bot'):
                markup=assistant.menu_keyboard()
            if markup is not None:payload['reply_markup']=markup
            result=api(token,'sendMessage',**payload)
            if r['ephemeral'] and isinstance(result,dict):
                mid=result.get('message_id')
                if isinstance(mid,(str,int)) and str(mid).isdigit():
                    with connect() as c:c.execute('UPDATE events SET remote_id=%s,remote_chat=%s WHERE id=%s AND ephemeral',(int(mid),str(r['chat']),r['id']))
            status='sent'
        except Exception as e:
            logging.warning('Delivery: %s',type(e).__name__)
            status='queued' if r['tries']<5 else 'failed'
        with connect() as c:
            c.execute('UPDATE events SET status=%s,tries=tries+1,retry=%s WHERE id=%s',(status,0 if status=='sent' and r['ephemeral'] else now()+15*2**r['tries'],r['id']))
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
    threading.Thread(target=correlation_lab.worker,args=(connect,emit),daemon=True).start()
    for job in (listen,outbound_worker,reminders,local_bale_voice_worker):
        threading.Thread(target=job,args=(connect,),daemon=True).start()
    while True:
        try:tick(connect)
        except Exception as e:logging.warning('Sync: %s',type(e).__name__)
        time.sleep(4)

def project_list(c,u):
    return list(c.execute("""SELECT id,title,restricted,promote,notify_done,created_by FROM projects p WHERE NOT restricted OR %s IN ('admin','owner') OR EXISTS(SELECT FROM project_members WHERE project=p.id AND uid=%s) ORDER BY id""",(u['role'],u['id'])))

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
