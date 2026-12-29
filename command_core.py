import user_access as ua
import user_enforce as ue
import json,datetime as dt
import bridge,flow,assistant,project_hub
COMMANDS={
 'form.draft':('پیشنهاد فقط برای فرم وب؛ عنوان، موعد، شناسه مسئول و پروژه، اولویت و ساعت یادآوری؛ بدون ایجاد وظیفه',('title','due','assignee','project','level','remind','text'),False),
 'batch.propose':('پیشنهاد چند عملیات تغییردهنده، با تأیید یکجای کاربر؛ operations',('operations',),True),
 'chat.reply':('پاسخ متنی عادی یا سؤال روشن‌کننده',('text',),False),
 'system.capabilities':('فهرست بخش‌ها و قابلیت‌های قابل استفاده با نقش فعلی',(),False),
 'task.list':('فهرست وظایف خودم؛ filter: all,today,next,late,hot,doing',('filter',),False),
 'project.summary':('خلاصه پروژه‌های مرتبط با وظایف خودم',(),False),
 'reminder.list':('یادآوری‌های شخصی فعال',(),False),
 'task.create':('پیشنهاد ایجاد وظیفه برای خودم؛ due میلادی YYYY-MM-DD یا خالی',('title','due'),True),
 'task.start':('پیشنهاد شروع وظیفه موجود با عنوان دقیق',('title',),True),
 'task.done':('پیشنهاد اتمام وظیفه موجود با عنوان دقیق',('title',),True),
 'reminder.create':('پیشنهاد یادآوری شخصی؛ when تاریخ و ساعت ISO با offset',('title','when'),True),
}
PROPS={x:{'type':'string'} for x in ('text','filter','title','due','when','assignee','project','level','remind')}
PROPS['operations']=dict(type='array',minItems=1,maxItems=8,items=bridge.obj(dict(command=dict(type='string',enum=['task.create','task.start','task.done','reminder.create']),arguments=dict(type='object',properties={k:{'type':'string'} for k in ('title','due','when')},additionalProperties=False))))
TOOL=dict(name='process_message',title='پردازش پیام سیمبا و پاسخ یا پیشنهاد',description='Process one simba.message_requested or simba.voice_requested event once for the authenticated sender. Choose one registered command, using batch.propose with operations for multiple changes. Read commands return to Bale; mutating commands only create proposals requiring the sender confirmation. Commands: '+ '; '.join(k+': '+v[0] for k,v in COMMANDS.items()),inputSchema=bridge.obj(dict(request_id=bridge.STR,command=dict(type='string',enum=list(COMMANDS)),arguments=dict(type='object',properties=PROPS,additionalProperties=False))),annotations=dict(readOnlyHint=False,destructiveHint=False,idempotentHint=True,openWorldHint=False),_meta=dict(securitySchemes=[dict(type='oauth2',scopes=['tasks.read'])]))
def validate(command,args):
    if command not in COMMANDS or not isinstance(args,dict) or set(args)!=set(COMMANDS[command][1]):return False
    if command=='batch.propose':
        ops=args['operations']
        return isinstance(ops,list) and 1<=len(ops)<=8 and all(isinstance(op,dict) and set(op)=={'command','arguments'} and op['command'] in ('task.create','task.start','task.done','reminder.create') and validate(op['command'],op['arguments']) for op in ops)
    if not all(isinstance(v,str) and len(v)<=1500 for v in args.values()):return False
    if command=='form.draft':return len(args['title'])<=300 and len(args['text'])<=500 and args['level'] in ('','0','1','2')
    if command=='task.list':return args['filter'] in ('all','today','next','late','hot','doing')
    if command=='chat.reply':return bool(args['text'].strip())
    if 'title' in args and not 1<=len(args['title'].strip())<=(500 if command=='reminder.create' else 300):return False
    try:
        if 'due' in args and args['due'] and dt.date.fromisoformat(args['due']).isoformat()!=args['due']:return False
        if 'when' in args:
            date=dt.datetime.fromisoformat(args['when'])
            if date.tzinfo is None or not bridge.now()<date.timestamp()<=bridge.now()+366*86400:return False
    except (ValueError,TypeError,OverflowError):return False
    return True
def execute(c,uid,command,args):
    if not c.execute('SELECT id FROM users WHERE id=%s AND active=1 FOR SHARE',(uid,)).fetchone():return 'مجوز دسترسی ندارید.'
    if ue.engaged(c,uid) and command not in ('task.list','project.summary'):
        return 'این فرمان برای محدوده دسترسی فعلی قابل اجرا نیست.'
    if COMMANDS[command][2]:
        ops=args['operations'] if command=='batch.propose' else [dict(command=command,arguments=args)]
        return flow.plan_batch(c,uid,ops)
    if command=='system.capabilities':
        person=flow.person(c,uid)
        if not person:return 'مجوز دسترسی ندارید.'
        role=person['role']
        modules=['امروز و کارهای شخصی','تقویم و یادآوری‌ها','صندوق اعلان','دستیار هوشمند']
        if role!='guest':modules[1:1]=['پروژه‌ها و گزارش پیشرفت','کاربرگ‌ها و رکوردها','اسناد و دانش تیم','تیم و تنظیمات حساب']
        if role in ('owner','admin'):modules+=['مدیریت اعضا و تنظیمات مدیریتی']
        note='امکان تغییر براساس نقش و مجوز شماست؛ دستیار پیش از تغییر داده تأیید می‌گیرد.'
        return 'بخش‌های سیمبا برای حساب شما:\n'+'\n'.join('• '+x for x in modules)+'\n'+note
    if command=='chat.reply':
        person=flow.person(c,uid)
        name=' '.join((person['name'] if person and isinstance(person['name'],str) else 'کاربر').split())[:120]
        return '🤖 پاسخ دستیار\n'+args['text'].strip().replace('{{user_name}}',name)
    if command=='task.list':
        tasks=ua.assigned_tasks(c,uid)
        return assistant.answer(c,uid,{'all':'کارهای من','today':'امروز','next':'فردا','late':'عقب افتاده','hot':'فوری ها','doing':'در حال انجام'}[args['filter']],tasks)
    if command=='project.summary':
        rows=ua.project_summary(c,uid)
        return '\n'.join(f"{r['title']} • {r['done']} از {r['total']} انجام شده" for r in rows) or 'وظیفه‌ای به شما سپرده نشده است.'
    if command=='reminder.list':
        rows=c.execute("SELECT ts,text FROM reminders WHERE uid=%s AND "+project_hub.VISIBLE_SQL+" AND "+ua.REMINDER_VISIBLE_SQL+" ORDER BY ts LIMIT 15",(uid,)).fetchall()
        return '\n'.join(dt.datetime.fromtimestamp(r['ts'],assistant.TZ).strftime('%Y-%m-%d %H:%M')+' • '+r['text'][:150] for r in rows) or 'یادآوری فعالی ندارید.'
    if command=='reminder.create':return flow.plan_reminder(c,uid,args['title'],args['when'])
    return flow.plan(c,uid,dict(action=command.split('.')[1],title=args['title'],due=args.get('due','')))
def process(c,u,p):
    from sync import emit
    def reply(t,err=True):return dict(content=[dict(type='text',text=t)],isError=err)
    if not isinstance(p,dict) or set(p)!={'request_id','command','arguments'} or not isinstance(p['request_id'],str) or not isinstance(p['command'],str) or not validate(p['command'],p['arguments']):return reply('Invalid command or arguments')
    r=c.execute("SELECT d.state,d.started_at FROM simba_dispatch d JOIN simba_hooks h ON h.id=d.hook WHERE d.id=%s AND h.uid=%s AND h.client=%s AND left(h.id,4) IN ('msg_','voc_') AND COALESCE(d.started_at,d.created)>%s AND "+bridge.ROUTE_OK+" FOR UPDATE OF d",(p['request_id'],u['id'],u['oauth_client'],bridge.now()-900)).fetchone()
    if not r or not (r['state'] in ('sent','sending','done') or r['state']=='queued' and r['started_at'] is not None):return reply('No authorized pending request')
    if r['state']=='done':return reply('Already processed',False)
    form=c.execute("SELECT 1 FROM simba_form_drafts WHERE request_id=%s AND uid=%s AND state='pending'",(p['request_id'],u['id'])).fetchone()
    if form:
        if p['command']!='form.draft':return reply('This is a form review; only form.draft is allowed')
        import quick_assist
        try:quick_assist.complete(c,u,p['request_id'],p['arguments'])
        except (ValueError,TypeError,OverflowError):return reply('Invalid form draft; select valid candidate IDs')
        c.execute("UPDATE simba_dispatch SET state='done',body='',finished_at=%s,claim_token=NULL WHERE id=%s",(bridge.now(),p['request_id']))
        return reply('Draft returned only to form. No task created.',False)
    if p['command']=='form.draft':return reply('No authorized pending form')
    try:ans=execute(c,u['id'],p['command'],p['arguments'])
    except (ValueError,TypeError,OverflowError):return reply('Invalid command values')
    if not ans.startswith(('🤖 پاسخ دستیار','📋 پیش‌نمایش دستیار')):
        ans='🤖 پاسخ دستیار\n'+ans
    bridge.dismiss_progress(c,p['request_id'])
    emit(c,u['id'],ans,'bot')
    c.execute("UPDATE simba_dispatch SET state='done',body='',reply_text=%s,finished_at=%s,claim_token=NULL WHERE id=%s",(ans.split('\nتا ۱۰ دقیقه بفرستید')[0],bridge.now(),p['request_id']))
    return reply('Processed for sender. Mutating commands require local confirmation.',False)
