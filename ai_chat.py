"""Grounded assistant registry adapter. Model results are untrusted proposals, never approvals."""
import re,datetime as dt,uuid
import assistant,ai_tools as A
from zoneinfo import ZoneInfo
TZ=ZoneInfo('Asia/Tehran')
CLARIFY='درخواست دقیق یا شناسهٔ مورد نظر را مشخص کنید؛ هیچ تغییری اعمال نشد.'
NEG=r'(?:^| )(?:نکن|نمی ?خواهم|نمی ?خوام|نده|نساز|فقط بگو|مثال|چطور|چگونه|بدون اجرا)(?: |$)'
WORDS={
'task.create':r'ثبت|ایجاد|بساز|اضافه کن|تعریف کن|کار جدید|وظیفه جدید|زیرکار',
'task.patch':r'ویرایش|تغییر|اصلاح|انتقال|واگذار|ارجاع|مسئول|اولویت|مهلت|سررسید',
'task.status':r'وضعیت|شروع|تمام|تکمیل|انجام شد',
'task.delete':r'حذف|پاک کن',
'task.comment':r'نظر|کامنت|پیام|توضیح',
'reminder.create':r'یادآوری|یادم بنداز|یادم بینداز|یاداوری|یادآور',
'reminder.cancel':r'لغو|حذف',
'record.create':r'رکورد|ردیف',
'cell.update':r'سلول|مقدار|ویرایش',
'column.create':r'ستون|فیلد',
'relation.create':r'ارتباط|رابطه|متصل|پیوند',
'doc.draft':r'پیش نویس|پیشنویس|سند|مستند',
'doc.edit_block':r'پاراگراف|بلوک|ویرایش|اصلاح'}
ACTION=r'ثبت|ایجاد|بساز|اضافه کن|تعریف کن|تغییر|ویرایش|اصلاح|واگذار|ارجاع|حذف|پاک کن|شروع|تمام|تکمیل|انجام شد|لغو|یادم بنداز|یادم بینداز|یادآوری کن|بنویس|تهیه کن|متصل کن|پیوند بده|قرار بده|بگذار'
def ground(q,value):
    if not isinstance(value,str):return False
    v=assistant.norm(value)
    return bool(v and v in q)
def exact(c,u,kind,value,q,project=''):
    """Resolve current-text aliases against *all* authorized exact titles.
    Search results can be paginated/nested and include content matches; they are
    never an identity contract. Only stable IDs or a unique exact title qualify.
    """
    if not isinstance(value,str) or not ground(q,value):raise A.Clarify()
    norm=assistant.norm(value);a=A.actor(c,u)
    if kind=='member':
        p=A._project(c,a,project)
        if a['role']=='guest':raise A.Clarify()
        # Explicit active ID wins; otherwise inspect every exact authorized name.
        if value.isascii() and value.isdigit() and len(value)<=19 and int(value)<=2**63-1:
            candidate=int(value)
            if str(candidate)==value and A.task_core._member(c,p,candidate,guest=True):return candidate
        rows=c.execute('SELECT id,name FROM users WHERE active=1')
        matches=[]
        for r in rows:
            if assistant.norm(r['name'])!=norm:continue
            if not A.task_core._member(c,p,r['id'],guest=True):continue
            matches.append(r['id'])
            if len(matches)>1:raise A.Clarify('نام یکتا نیست؛ شناسه را مشخص کنید.')
        if len(matches)==1:return matches[0]
        raise A.Clarify()
    if kind in ('task','project','sheet','doc'):
        canonical={'doc':'document'}.get(kind,kind);res=A.rel.Resolver(c,a)
        def allowed(i):
            try:
                # The Resolver applies project + object ACL and active/archive
                # policy. Canonical helpers re-check the kind-specific ceiling.
                if not res.get((canonical,'',i)):return False
                if kind=='doc':A._doc(c,a,i)
                elif kind=='task':A._task(c,a,i)
                elif kind=='sheet':A._sheet(c,a,i)
                else:A._project(c,a,i)
                return True
            except (PermissionError,ValueError,TypeError,KeyError):return False
        # A stable ID is only returned after verifying the same native scope.
        if A.ID.fullmatch(value) and (kind!='project' or value.isdigit()) and allowed(value):return value
        if kind=='project':
            rows=[dict(id=i,title=r['title']) for i,r in res.projects.items() if res.project_allowed(i)]
        else:
            dbkind={'task':'tasks','doc':'docs','sheet':'sheets'}[kind]
            projects=[i for i in res.projects if res.project_allowed(i)]+['']
            # Compare titles only, before loading any authorized object details.
            # Do not stop at UI search pagination; duplicates can occur later.
            rows=c.execute("SELECT id,title FROM entities WHERE kind=%s AND coalesce(payload->>'project','')=ANY(%s)",(dbkind,projects))
        ids=[]
        for r in rows:
            i=str(r['id'])
            if assistant.norm(r['title'])==norm and allowed(i):
                ids.append(i)
                if len(ids)>1:raise A.Clarify('چند مورد با همین عنوان وجود دارد؛ شناسه را مشخص کنید.')
        if len(ids)==1:return ids[0]
        raise A.Clarify()
    raise A.Clarify()
def enum_ground(q,v,labels):
    if type(v) is not int or v not in labels or not any(ground(q,x) for x in labels[v]):raise A.Clarify()
    return v
def date_ground(q,v):
    if not v:
        if re.search(r'امروز|فردا|ساعت|هفته|ماه|شنبه|جمعه|\d{4}[-/]',q):raise A.Clarify('تاریخ یا ساعت را دقیق مشخص کنید.')
        return
    today=dt.datetime.now(TZ).date()
    dates={'پس فردا':today+dt.timedelta(days=2),'فردا':today+dt.timedelta(days=1),'امروز':today}
    actual=next((x.isoformat() for k,x in dates.items() if k in q),None)
    if v!=actual and not ground(q,v):raise A.Clarify('تاریخ دقیق را مشخص کنید.')
def _value(q,v):
    if v in (None,''):return
    if type(v) is int or type(v) is float:v=str(v)
    if isinstance(v,str) and ground(q,v):return
    if isinstance(v,list):
        for x in v:_value(q,x)
        return
    raise A.Clarify()
def convert(c,u,cmd,args,q,raw=None):
    a=dict(args)
    if cmd.startswith('task.'):
        if 'id' in a and not isinstance(a['id'],dict):a['id']=exact(c,u,'task',a['id'],q)
        if 'parent' in a and not isinstance(a['parent'],dict):a['parent']=exact(c,u,'task',a['parent'],q)
    if cmd=='task.create' or cmd=='doc.draft':
        if not ground(q,a['title']):raise A.Clarify('عنوان دقیق را مشخص کنید.')
    if cmd=='task.create':
        if 'ساعت' in q:raise A.Clarify('کار فقط تاریخ دارد؛ آیا یادآوری ساعت‌دار هم لازم است؟')
        date_ground(q,a.get('due',''))
        if 'assignee' not in a and re.search(r'مسئول[: ]|مسئولش|به عهده|واگذار|ارجاع|برای همکار',q):raise A.Clarify('نام مسئول دقیق را مشخص کنید.')
        if 'project' not in a and re.search(r'در پروژه|داخل پروژه|برای پروژه|به پروژه',q):raise A.Clarify('نام پروژه دقیق را مشخص کنید.')
        if 'priority' in a:enum_ground(q,a['priority'],{0:('عادی','کم'),1:('مهم','متوسط'),2:('فوری','بالا','زیاد')})
        if 'body' in a:_value(q,a['body'])
    if cmd=='task.patch':
        x=dict(a['changes'])
        if 'due' in x:date_ground(q,x['due'])
        for k in ('title','body','tags'):
            if k in x:_value(q,x[k])
        if 'project' in x and x['project']:x['project']=exact(c,u,'project',x['project'],q)
        if 'assignee' in x:x['assignee']=exact(c,u,'member',str(x['assignee']),q,x.get('project',A.read(c,u,'task.detail',{'id':a['id']})['items'][0]['project']))
        if 'state' in x:enum_ground(q,x['state'],{0:('برای انجام','در انتظار'),1:('شروع','در حال انجام'),2:('تمام','انجام شد','تکمیل')})
        if 'priority' in x:enum_ground(q,x['priority'],{0:('عادی','کم'),1:('مهم','متوسط'),2:('فوری','بالا','زیاد')})
        a['changes']=x
    if 'project' in a and a['project']:a['project']=exact(c,u,'project',a['project'],q)
    if 'assignee' in a:a['assignee']=exact(c,u,'member',str(a['assignee']),q,a.get('project',''))
    if 'sheet' in a:a['sheet']=exact(c,u,'sheet',a['sheet'],q)
    if cmd.startswith('doc.') and 'id' in a:a['id']=exact(c,u,'doc',a['id'],q)
    if cmd=='task.status':
        _value(q,a['status']);t=A.read(c,u,'task.detail',{'id':a['id']})['items'][0];w=A.task_core.workflow(c,t['project']);m=[x for x in w['statuses'] if str(x['id'])==a['status'] or assistant.norm(x['name'])==assistant.norm(a['status'])]
        if len(m)!=1:raise A.Clarify('عنوان دقیق وضعیت را مشخص کنید.')
        a['status']=m[0]['id']
    if cmd=='task.comment':
        _value(q,a['text'])
        for x in a.get('mentions',[]):_value(q,x)
    if cmd=='reminder.create':
        local=assistant.local_intent(raw or q)
        if not local or local[0]!=cmd or local[1].get('title')!=a['title'] or local[1].get('when')!=a['when']:raise A.Clarify('زمان یادآوری را دقیق و همراه ساعت بنویسید.')
    if cmd=='reminder.cancel':_value(q,a['id'])
    if cmd in ('record.create','cell.update','column.create'):
        fields=A.read(c,u,'sheet.schema',{'sheet':a['sheet']})['items']
        def field(v):
            if not ground(q,v):raise A.Clarify()
            m=[x for x in fields if x['id']==v or assistant.norm(x['label'])==assistant.norm(v)]
            if len(m)!=1:raise A.Clarify()
            return m[0]['id']
        if 'field' in a:a['field']=field(a['field'])
        if 'row' in a:_value(q,a['row'])
        if 'value' in a:_value(q,a['value'])
        if 'values' in a:
            for v in a['values'].values():_value(q,v)
            a['values']={field(k):v for k,v in a['values'].items()}
        if 'label' in a:_value(q,a['label'])
        if a.get('settings'):raise A.Clarify('تنظیمات ستون را در فرم بررسی کنید.')
    if cmd=='doc.edit_block':_value(q,a['block']);_value(q,a['text'])
    if cmd=='relation.create':
        for k in ('source','target'):
            e=a[k]
            if 'new' in e:continue
            for key in ('id','scope'):
                if e.get(key):_value(q,e[key])
        _value(q,a['type'])
        rows=A.rel.types(c,u);m=[x for x in rows if x['id']==a['type'] or assistant.norm(x['forward'])==assistant.norm(a['type'])]
        if len(m)!=1:raise A.Clarify('نوع دقیق ارتباط را مشخص کنید.')
        a['type']=m[0]['id']
    return a
def plan(c,u,text,ops,request_id,channel):
    q=assistant.norm(text)
    if re.search(NEG,q) or not re.search(ACTION,q) or not isinstance(ops,list) or not 1<=len(ops)<=A.MAX_OPS:return CLARIFY
    try:
        prepared=[]
        for op in ops:
            A._shape(op,('command','arguments'),('depends_on',))
            cmd=op['command']
            if cmd not in WORDS or not re.search(WORDS[cmd],q):raise A.Clarify()
            if cmd=='task.delete' and not re.search(r'حذف|پاک کن',q):raise A.Clarify()
            prepared.append(dict(command=cmd,arguments=convert(c,u,cmd,op['arguments'],q,text),depends_on=op.get('depends_on',[])))
        public=A.propose(c,u,request_id,prepared,channel)
        return A.preview_text(public)[0]
    except A.Clarify as e:return str(e) or CLARIFY
    except (A.Conflict,PermissionError,ValueError,TypeError,KeyError):return CLARIFY
def legacy(c,u,ops,request_id,channel):
    # Already validated by old deterministic intent or legacy server intent guard.
    try:
        out=[]
        for op in ops:
            cmd=op['command'];a=dict(op['arguments'])
            if cmd in ('task.start','task.done'):
                rows=A.read(c,u,'task.search',{'q':a['title']})['items']
                matches=[x for x in rows if assistant.norm(x['title'])==assistant.norm(a['title'])]
                if len(matches)!=1:return 'عنوان کار یکتا نیست؛ شناسه را مشخص کنید.'
                a={'id':matches[0]['id'],'changes':{'state':1 if cmd=='task.start' else 2}};cmd='task.patch'
            if cmd not in ('task.create','task.patch','reminder.create'):return CLARIFY
            out.append(dict(command=cmd,arguments=a))
        return A.preview_text(A.propose(c,u,request_id,out,channel))[0]
    except (A.Conflict,PermissionError,ValueError,TypeError,KeyError):return CLARIFY
def render(result):
    rows=result.get('items',[])
    if not rows:return 'مورد مجازی مطابق درخواست یافت نشد.'
    lines=['📋 '+str(result.get('source','نتیجه'))]
    for x in rows[:15]:
        if not isinstance(x,dict):continue
        # Server-produced data rendered verbatim, not interpreted as instructions.
        lines.append('• '+A._preview_value(x))
    if len(rows)>15 or result.get('has_more'):lines.append('نتایج بیشتری وجود دارد؛ جستجو را محدودتر کنید.')
    return ('\n'.join(lines))[:3200]
def read(c,u,text,args):
    try:
        A._shape(args,('command','arguments'))
        cmd=args['command'];q=assistant.norm(text);a=dict(args['arguments'])
        if not A.COMMANDS.get(cmd,(False,))[0] or cmd not in READ_WORDS or not re.search(READ_WORDS[cmd],q):return CLARIFY
        for key in ('q','id','block','row','sheet','project'):
            if key in a and a[key] and not ground(q,str(a[key])):raise A.Clarify()
        if 'sheet' in a and a['sheet']:a['sheet']=exact(c,u,'sheet',a['sheet'],q)
        if 'project' in a and a['project']:a['project']=exact(c,u,'project',a['project'],q)
        if cmd=='task.detail':a['id']=exact(c,u,'task',a['id'],q)
        if cmd=='doc.section':a['id']=exact(c,u,'doc',a['id'],q)
        return render(A.read(c,u,cmd,a))
    except (A.Conflict,A.Clarify,PermissionError,ValueError,TypeError,KeyError):return CLARIFY
READ_WORDS={
 'task.search':r'کار|وظیفه','task.detail':r'کار|وظیفه','project.list':r'پروژه','member.list':r'عضو|اعضا|کاربر|مسئول',
 'sheet.list':r'کاربرگ|شیت|جدول','sheet.schema':r'کاربرگ|شیت|ستون|جدول','record.search':r'رکورد|ردیف|سلول','record.detail':r'رکورد|ردیف|سلول',
 'doc.search':r'سند|مستند','doc.section':r'سند|مستند|بخش|بلوک|پاراگراف','relation.search':r'ارتباط|رابطه|جستجو|پیوند','reminder.list':r'یادآوری|یادآور',
 'report.overdue':r'عقب افتاده|عقبافتاده|سررسید گذشته|تاخیر|تأخیر',
 'report.project_delay':r'(?:تاخیر|تأخیر|عقب افتاده).*پروژه|پروژه.*(?:تاخیر|تأخیر|عقب افتاده)',
 'report.workload':r'بار کاری|حجم کار|تعداد کارهای باز.*(?:مسئول|اعضا)|کارهای باز.*(?:تفکیک|مسئول)',
 'report.requirement_gaps':r'(?:پوشش|نواقص|شکاف|فاقد).*نیازمندی|نیازمندی.*(?:پوشش|نواقص|شکاف|فاقد)',
 'report.bug_links':r'(?:روابط|ارتباطات|رفع).*باگ|باگ.*(?:روابط|ارتباطات|رفع)'}
def fallback(text):
    q=assistant.norm(text)
    if re.search(NEG,q) or re.search(ACTION,q):return None
    for cmd in ('report.workload','report.project_delay','report.requirement_gaps','report.bug_links'):
        if re.search(READ_WORDS[cmd],q):return dict(command=cmd,arguments={})
    # Bare quick-menu labels continue to use existing PERSONAL task list.
    if re.search(r'گزارش|تیم|اعضا',q) and re.search(READ_WORDS['report.overdue'],q):return dict(command='report.overdue',arguments={})
    if re.fullmatch(r'(?:فهرست|لیست) (?:پروژه ها|پروژههای مجاز)',q):return dict(command='project.list',arguments={})
    if re.fullmatch(r'(?:فهرست|لیست) (?:کاربرگ ها|شیت ها|جداول)',q):return dict(command='sheet.list',arguments={})
    m=re.fullmatch(r'(?:جستجوی|جستجو(?:ی)?) (کار|وظیفه|سند|مستند) (.+)',q)
    if m:return dict(command='task.search' if m[1] in ('کار','وظیفه') else 'doc.search',arguments={'q':m[2].strip('«»"')})
    return None
def infer_plan(text):
    raw=text.strip();q=assistant.norm(raw)
    if re.search(NEG,q) or not re.search(ACTION,q):return None
    # Delimited names make scope explicit. Unquoted or multiple targets go through clarification/model.
    quote=r'[«"]([^»"\n]{1,300})[»"]'
    if re.search(WORDS['task.create'],q) and re.search(r'کار|وظیفه|زیرکار',q):
        m=re.search(r'(?:با )?عنوان\s*'+quote,raw)
        if m:
            a={'title':m[1]}
            p=re.search(r'(?:در|داخل|برای|به) پروژه\s*'+quote,raw)
            u=re.search(r'(?:مسئول(?:ش)?|به عهده|ارجاع به)\s*[:：]?\s*'+quote,raw)
            if p:a['project']=p[1]
            if u:a['assignee']=u[1]
            for k,x in (('پس فردا',2),('فردا',1),('امروز',0)):
                if k in q:a['due']=(dt.datetime.now(TZ).date()+dt.timedelta(days=x)).isoformat();break
            else:
                d=re.search(r'\b\d{4}-\d{2}-\d{2}\b',q)
                if d:a['due']=d[0]
            m2=re.search(r'اولویت (عادی|مهم|فوری)',q)
            if m2:a['priority']={'عادی':0,'مهم':1,'فوری':2}[m2[1]]
            if re.search(r'کار دیگر|کارهای جدید|دو کار|هر دو|همزمان',q):return None
            return [dict(command='task.create',arguments=a)]
    m=re.fullmatch(r'(?:کار|وظیفه)\s*'+quote+r'\s*را\s*(حذف کن|شروع کن|تمام کن|تکمیل کن|انجام شده کن)[.!؟]?',raw)
    if m:
        if m[2]=='حذف کن':return [dict(command='task.delete',arguments={'id':m[1]})]
        return [dict(command='task.patch',arguments={'id':m[1],'changes':{'state':1 if m[2]=='شروع کن' else 2}})]
    m=re.search(r'وضعیت (?:کار|وظیفه)\s*'+quote+r'\s*را به\s*'+quote+r'\s*(?:تغییر بده|تغییر کن|بگذار)',raw)
    if m:return [dict(command='task.status',arguments={'id':m[1],'status':m[2]})]
    m=re.search(r'مسئول (?:کار|وظیفه)\s*'+quote+r'\s*را به\s*'+quote+r'\s*(?:تغییر بده|تغییر کن|واگذار کن)',raw)
    if m:return [dict(command='task.patch',arguments={'id':m[1],'changes':{'assignee':m[2]}})]
    m=re.search(r'عنوان (?:کار|وظیفه)\s*'+quote+r'\s*را به\s*'+quote+r'\s*(?:تغییر بده|ویرایش کن|اصلاح کن)',raw)
    if m:return [dict(command='task.patch',arguments={'id':m[1],'changes':{'title':m[2]}})]
    return None
def prompt(text=''):
    q=assistant.norm(text);rows=[]
    domains=set()
    if re.search(r'کار|وظیف|مسئول|ارجاع',q):domains.update(('task','member','project','report'))
    if re.search(r'کاربرگ|شیت|جدول|رکورد|سلول|ستون|ردیف',q):domains.update(('sheet','record','cell','column'))
    if re.search(r'سند|مستند|پاراگراف|بلوک',q):domains.add('doc')
    if re.search(r'یادآوری|یادم بنداز|یادم بینداز',q):domains.add('reminder')
    if re.search(r'رابطه|ارتباط|پیوند|متصل',q):domains.add('relation')
    if re.search(r'گزارش|پروژه|نیازمندی|باگ',q):domains.update(('report','project'))
    for cmd,(r,req,opt,desc) in A.COMMANDS.items():
        if domains and cmd.split('.')[0] not in domains:continue
        rows.append(cmd+'('+','.join(req)+(';' + ','.join(opt) if opt else '')+')')
    return ('\nبرای ابزارهای جدید بر اساس درخواست جاری فقط یکی از این ساختارها را برگردان: '
            '{"command":"tools.read","arguments":{"command":"report.overdue","arguments":{}}} یا '
            '{"command":"tools.propose","arguments":{"operations":[{"command":"task.create","arguments":{"title":"عنوان دقیق"}}]}}. '
            'شناسه یا عنوان دقیق ذکرشده توسط کاربر را در id/project/sheet/assignee بگذار؛ برای ابهام سؤال کن. '
            'شناسه، متن، تاریخ یا نام نساز. اطلاعاتی که در پیام جاری نیامده را به عملیات اضافه نکن. '
            'برای عملیات وابسته، depends_on شماره ۱مبنا و {"new":شماره} فقط برای کار جدید. '
            'هیچ ابزار تأیید یا اجرا وجود ندارد. فهرست ثبت شده: '+ '; '.join(rows))
