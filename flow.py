import user_access as ua
import task_assignment as assignment
from arc.validation import Bad as ArcBad
import os,re,json,time,datetime as dt,base64,secrets,logging,urllib.request,urllib.parse
from pathlib import Path
from assistant import TZ,norm
def ready():return False
def call(*args,**kwargs):raise RuntimeError('External model service is disabled')
def configure(*args,**kwargs):raise RuntimeError('External model service is disabled')
def interpret(*args,**kwargs):raise RuntimeError('External model service is disabled')
def now():return int(time.time())
def opted(c,uid):
    return bool(c.execute('SELECT uid FROM ai_opt WHERE uid=%s',(uid,)).fetchone())
def clear(c,uid):
    for table in ('ai_jobs','ai_plan','ai_opt'):c.execute('DELETE FROM '+table+' WHERE uid=%s',(uid,))
def control(c,uid,t,job,channel='assistant'):
    if re.fullmatch(r'انصراف [0-9]{6}',t):
        n=c.execute('DELETE FROM ai_plan WHERE uid=%s AND code=%s',(uid,t.split()[-1])).rowcount
        return '❌ پیشنهاد لغو شد.' if n else 'این پیشنهاد دیگر معتبر نیست.'
    if t=='انصراف':
        c.execute('DELETE FROM ai_plan WHERE uid=%s',(uid,))
        c.execute('DELETE FROM ai_jobs WHERE uid=%s',(uid,))
        return 'درخواست‌های در انتظار لغو شدند.'
    if t.startswith(('تایید ','تأیید ')):return apply(c,uid,t.split()[-1],channel=channel)
    if not job:return
    return 'در حال حاضر تحلیل رسانه در دستیار محلی پشتیبانی نمی‌شود.'
def person(c,uid):
    return c.execute('SELECT name,role FROM users WHERE id=%s AND active=1 FOR SHARE',(uid,)).fetchone()
def plan(c,uid,p):
    from assistant import answer
    a=p['action']
    if a=='reply':return 'پیشنهاد دستیار • '+p['reply'][:900]
    tasks=ua.assigned_tasks(c,uid)
    if a=='list':return answer(c,uid,'کارهای من',tasks)
    title=p['title'].strip()
    if not title or len(title)>300 or a not in ('create','done','start'):return 'عنوان دقیق یک وظیفه را بفرستید.'
    if person(c,uid)['role'] not in ('admin','owner','member','manager'):return 'مجوز تغییر ندارید.'
    if a=='create' and not assignment.allows(c,ua.actor(c,uid),uid,'',create=True):return 'مجوز ایجاد این کار را ندارید.'
    item=dict(action=a,title=title,due='')
    if a!='create':
        matches=[x for x in tasks if norm(x['title'])==norm(title)]
        if len(matches)!=1:return 'یک کار باز با این عنوان دقیق پیدا نشد. عنوان را از «کارهای من» انتخاب کنید.'
        item['old']=matches[0]
    elif p['due']:item['due']=dt.date.fromisoformat(p['due']).isoformat()
    code=str(100000+secrets.randbelow(900000))
    c.execute('INSERT INTO ai_plan VALUES(%s,%s,%s,%s) ON CONFLICT(uid) DO UPDATE SET code=excluded.code,expires=excluded.expires,plan=excluded.plan',(uid,code,now()+600,json.dumps(item)))
    return dict(create='ایجاد برای خودم',done='اتمام',start='شروع')[a]+' • '+title+' '+item['due']+'\nتا ۱۰ دقیقه بفرستید «تأیید '+code+'» یا «انصراف».'
def plan_reminder(c,uid,title,when):
    if person(c,uid)['role'] not in ('admin','owner','member','manager'):
        return 'مجوز تغییر ندارید.'
    date=dt.datetime.fromisoformat(when)
    if date.tzinfo is None or date.utcoffset() is None:raise ValueError()
    ts=int(date.timestamp())
    if not now()<ts<=now()+366*86400 or not 1<=len(title.strip())<=500:raise ValueError()
    code=str(100000+secrets.randbelow(900000))
    item=dict(action='reminder',title=title.strip(),ts=ts)
    c.execute('INSERT INTO ai_plan VALUES(%s,%s,%s,%s) ON CONFLICT(uid) DO UPDATE SET code=excluded.code,expires=excluded.expires,plan=excluded.plan',(uid,code,now()+600,json.dumps(item)))
    return 'پیشنهاد یادآوری • '+item['title']+' • '+date.astimezone(TZ).strftime('%Y-%m-%d ساعت %H:%M')+'\nتا ۱۰ دقیقه بفرستید «تأیید '+code+'» یا «انصراف».'
def _approved_scope(c,items):
    ids=[p['old']['id'] for p in items if p.get('old')]
    rows=c.execute("SELECT payload FROM entities WHERE kind='tasks' AND id=ANY(%s) ORDER BY id FOR UPDATE",(ids,)).fetchall()
    return {'tasks':[x['payload'] for x in rows]}

def apply(c,uid,code,channel='assistant'):
    import sync,copy
    user=person(c,uid)
    if not user or user['role'] not in ('admin','owner','member','manager'):return 'مجوز تغییر ندارید.'
    r=c.execute('DELETE FROM ai_plan WHERE uid=%s AND code=%s AND expires>%s RETURNING plan',(uid,code,now())).fetchone()
    if not r:return 'درخواست معتبر نیست یا منقضی شده است.'
    p=json.loads(r['plan'])
    if p.get('action')=='batch':
        return apply_batch(c,uid,user,p,channel=channel)
    if p.get('action')=='reminder':
        if not now()<p['ts']:return 'زمان یادآوری گذشته است.'
        rid=c.execute('INSERT INTO reminders(uid,text,ts) VALUES(%s,%s,%s) RETURNING id',(uid,p['title'],p['ts'])).fetchone()['id']
        import personal_notice as pn
        pn.reminder(c,uid,rid,actor=uid,channel=channel)
        return 'یادآوری ثبت شد • '+p['title']
    obj=_approved_scope(c,[p])
    old=copy.deepcopy(obj)
    if p['action']=='create':
        obj['tasks'].append(dict(id=secrets.token_hex(12),title=p['title'],uid=uid,owner=user['name'],state=0,level=0,due=p['due'],sheet='',doc='',body=''))
    else:
        task=next((x for x in obj['tasks'] if x==p['old'] and x.get('uid')==uid),None)
        if not task:return 'وظیفه تغییر کرده است. دوباره درخواست بدهید.'
        task['state']=2 if p['action']=='done' else 1
    import task_runtime,task_core,task_planning
    try:
        with c.transaction():
            from arc import tasks as service
            service.transition(c,dict(user,id=uid),old['tasks'],obj['tasks'],channel)
    except (ValueError,PermissionError,ArcBad) as e:
        return 'ثبت نشد؛ وضعیت، وابستگی یا دسترسی پروژه را بررسی کنید.'
    return 'ثبت شد • '+p['title']
def process(connect):
    from sync import emit
    with connect() as c:
        c.execute('DELETE FROM ai_jobs WHERE ts<%s',(now()-3600,))
        c.execute('DELETE FROM ai_plan WHERE expires<%s',(now(),))
        r=c.execute('SELECT j.* FROM ai_jobs j JOIN ai_opt o USING(uid) JOIN users u ON u.id=j.uid WHERE u.active=1 AND request IS NOT NULL AND ts>%s ORDER BY j.id LIMIT 1',(now()-600,)).fetchone()
        if not r:return False
        bot=c.execute('SELECT token FROM bale').fetchone()
    uid=r['uid']
    try:
        job=json.loads(r['request'])
        p=interpret(job,bot['token'] if bot else '')
    except Exception as e:
        logging.warning('Assistant %s %s',type(e).__name__,getattr(e,'code',''))
        p=None
    with connect() as c:
        if c.execute('UPDATE ai_jobs SET request=NULL WHERE id=%s RETURNING uid',(r['id'],)).fetchone() and person(c,uid) and opted(c,uid):
            try:
                with c.transaction():ans=plan(c,uid,p) if p else 'پردازش انجام نشد. فرمت فایل، کلید یا اعتبار API را بررسی کنید.'
            except Exception:ans='نتوانستم یک تغییر معتبر استخراج کنم. درخواست را واضح‌تر بفرستید.'
            emit(c,uid,ans,'bot')
    return True
def worker(connect):
    while True:
        try:
            if ready() and process(connect):continue
        except Exception as e:logging.warning('Assistant worker %s',type(e).__name__)
        time.sleep(4)

def display_date(value):
    if not value:return 'بدون موعد'
    day=dt.date.fromisoformat(value)
    # Gregorian date explicitly labelled, with local weekday.
    return ['دوشنبه','سه‌شنبه','چهارشنبه','پنجشنبه','جمعه','شنبه','یکشنبه'][day.weekday()]+'، '+day.isoformat()+' (میلادی)'

def plan_batch(c,uid,ops):
    user=c.execute('SELECT name,role FROM users WHERE id=%s AND active=1 FOR UPDATE',(uid,)).fetchone()
    if not user or user['role'] not in ('admin','owner','member','manager'):
        return '🤖 پاسخ دستیار\nمجوز تغییر ندارید.'
    if c.execute('SELECT 1 FROM ai_plan WHERE uid=%s AND expires>%s',(uid,now())).fetchone():
        return '🤖 پاسخ دستیار\nیک پیشنهاد در انتظار تأیید دارید؛ ابتدا آن را تأیید یا لغو کنید.'
    tasks=ua.assigned_tasks(c,uid)
    items=[];lines=[];seen=set();targets=set()
    owner=' '.join(user['name'].split())[:120]
    for i,op in enumerate(ops,1):
        command=op['command'];a=op['arguments'];title=' '.join(a['title'].split())
        key=(command,title,a.get('due',''),a.get('when',''))
        if key in seen:return '🤖 پاسخ دستیار\nدو عملیات یکسان هستند؛ لطفاً درخواست را روشن کنید.'
        seen.add(key)
        if command=='reminder.create':
            date=dt.datetime.fromisoformat(a['when']).astimezone(TZ);ts=int(date.timestamp())
            if not now()<ts<=now()+366*86400:raise ValueError()
            items.append(dict(action='reminder',title=title,ts=ts))
            lines.append(f'{i}. 🔔 ثبت یادآوری\n• عنوان: {title}\n• دریافت‌کننده: {owner}\n• زمان: {display_date(date.date().isoformat())} ساعت {date:%H:%M} تهران')
        else:
            action=command.split('.')[1];item=dict(action=action,title=title,due='')
            if action=='create':
                if not assignment.allows(c,ua.actor(c,uid),uid,'',create=True):return '🤖 پاسخ دستیار\nمجوز ایجاد این کار را ندارید.'
                item['due']=a.get('due','')
                lines.append(f'{i}. 📝 ایجاد وظیفه\n• عنوان: {title}\n• مسئول: {owner}\n• موعد: {display_date(item["due"])}\n• وضعیت: برای انجام')
            else:
                matches=[x for x in tasks if norm(x['title'])==norm(title)]
                if len(matches)!=1:return '🤖 پاسخ دستیار\nوظیفهٔ باز با عنوان «'+title+'» یکتا نیست؛ عنوان دقیق را بفرستید.'
                task=matches[0]
                if task['id'] in targets:return '🤖 پاسخ دستیار\nبرای یک وظیفه دو تغییر وضعیت همزمان نمی‌توان پیشنهاد کرد.'
                if action=='start' and task['state']==1:return '🤖 پاسخ دستیار\nوظیفهٔ «'+title+'» همین حالا در حال انجام است.'
                targets.add(task['id']);item['old']=task
                status='در حال انجام' if action=='start' else 'انجام شده'
                lines.append(f'{i}. 🔄 تغییر وضعیت وظیفه\n• عنوان: {title}\n• مسئول: {owner}\n• وضعیت جدید: {status}\n• موعد فعلی: {display_date(task.get("due",""))}')
            items.append(item)
    code=str(100000+secrets.randbelow(900000))
    preview='🤖 پاسخ دستیار\n📋 پیش‌نمایش عملیات\n'+str(len(items))+' عملیات آمادهٔ تأیید است:\n\n'+'\n\n'.join(lines)+'\n\n⚠️ هنوز هیچ تغییری اعمال نشده است.\nتا ۱۰ دقیقه بفرستید «تأیید '+code+'» یا «انصراف».'
    if len(preview)>3800:return '🤖 پاسخ دستیار\nجزئیات عملیات برای یک پیام زیاد است؛ لطفاً به چند درخواست کوچک‌تر تقسیم کنید.'
    c.execute('INSERT INTO ai_plan VALUES(%s,%s,%s,%s) ON CONFLICT(uid) DO UPDATE SET code=excluded.code,expires=excluded.expires,plan=excluded.plan',(uid,code,now()+600,json.dumps(dict(action='batch',items=items),ensure_ascii=False)))
    return preview

def apply_batch(c,uid,user,plan,channel='assistant'):
    import sync,copy
    items=plan.get('items')
    if not isinstance(items,list) or not 1<=len(items)<=8:return '❌ پیشنهاد نامعتبر است؛ درخواست جدید بفرستید.'
    # Verify everything before writing a single task or reminder.
    obj=_approved_scope(c,items)
    old=copy.deepcopy(obj);targets=[];reminders=[];result=[]
    for p in items:
        action=p['action']
        if action=='reminder':
            if not now()<p['ts']:return '⚠️ زمان یکی از یادآوری‌ها گذشته است؛ هیچ عملیاتی انجام نشد.'
            reminders.append(p);result.append('• 🔔 یادآوری: '+p['title']);continue
        if action=='create':
            obj['tasks'].append(dict(id=secrets.token_hex(12),title=p['title'],uid=uid,owner=user['name'],state=0,level=0,due=p['due'],sheet='',doc='',body=''))
            result.append('• 📝 وظیفه: '+p['title']);continue
        if action not in ('start','done'):return '❌ پیشنهاد نامعتبر است.'
        task=next((x for x in obj['tasks'] if x==p['old'] and x.get('uid')==uid),None)
        if not task or task['id'] in targets:return '⚠️ یکی از وظایف تغییر کرده است؛ هیچ عملیاتی انجام نشد.'
        targets.append(task['id']);task['state']=2 if action=='done' else 1
        result.append('• 🔄 '+p['title']+' ← '+('انجام شده' if action=='done' else 'در حال انجام'))
    # All mutations are in the same DB transaction as confirmation.
    import task_runtime
    try:
        with c.transaction():
            if obj!=old:
                from arc import tasks as service
                service.transition(c,dict(user,id=uid),old['tasks'],obj['tasks'],channel)
            import personal_notice as pn
            for p in reminders:
                rid=c.execute('INSERT INTO reminders(uid,text,ts) VALUES(%s,%s,%s) RETURNING id',(uid,p['title'],p['ts'])).fetchone()['id']
                pn.reminder(c,uid,rid,actor=uid,channel=channel)
    except (ValueError,PermissionError,ArcBad):
        return 'هیچ عملیاتی ثبت نشد؛ وضعیت، وابستگی یا دسترسی پروژه را بررسی کنید.'
    return '✅ پاسخ دستیار\n'+str(len(items))+' عملیات ثبت شد:\n'+'\n'.join(result)
