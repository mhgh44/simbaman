"""Authorized local assistant tools. Model surface reads and prepares ONLY.
User-confirmation functions are deliberately absent from the model catalog.
All writes use authenticated server-side user context; caller owns transaction.
"""
import copy,datetime as dt,hashlib,hmac,html,json,re,secrets,time,uuid
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
from psycopg import IntegrityError
from arc import store,tasks as task_service,cells
from arc.validation import Bad
import task_assignment
import user_access as ua,relation_engine as rel,workbook as wb,task_core,task_runtime,task_discussion,doc_tree,doc_knowledge,native_docs,doc_collab,project_hub
TZ=ZoneInfo('Asia/Tehran');WRITE={'owner','admin','manager','member'};DELETE={'owner','admin','manager'}
LOCK=735126;MAX_OPS=20;TTL=600
ID=re.compile(r'^[A-Za-z0-9_-]{1,64}$')
REQUEST=re.compile(r'^[A-Za-z0-9_-]{8,128}$')
class Conflict(ValueError):pass
class Clarify(ValueError):pass
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS ai_tool_proposal(
      id text PRIMARY KEY,uid bigint NOT NULL,request_id text NOT NULL,fingerprint text NOT NULL,
      channel text NOT NULL CHECK(channel IN ('web','bale','assistant')),
      state text NOT NULL CHECK(state IN ('pending','accepted','rejected','expired','failed')),
      rev int NOT NULL DEFAULT 1,code text NOT NULL,created bigint NOT NULL,expires bigint NOT NULL,
      operations jsonb NOT NULL,selected jsonb,result jsonb,decided bigint,UNIQUE(uid,request_id));
    CREATE UNIQUE INDEX IF NOT EXISTS ai_tool_proposal_code ON ai_tool_proposal(uid,code) WHERE state='pending';
    CREATE INDEX IF NOT EXISTS ai_tool_proposal_owner ON ai_tool_proposal(uid,state,created DESC);
    CREATE TABLE IF NOT EXISTS ai_tool_proposal_history(id bigserial PRIMARY KEY,proposal text NOT NULL,
       uid bigint NOT NULL,action text NOT NULL,rev int NOT NULL,operations jsonb NOT NULL,created bigint NOT NULL);""")
def now():return int(time.time())
def actor(c,uid):
    if isinstance(uid,dict):uid=uid.get('id')
    if type(uid) is not int or uid<1:raise PermissionError()
    v=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1 FOR SHARE',(uid,)).fetchone()
    if not v:raise PermissionError('حساب فعال نیست.')
    import user_enforce as ue
    if ue.engaged(c,v):raise PermissionError('ابزارهای دستیار در محدوده دسترسی فعلی فعال نیستند.')
    return dict(v)
def ident(v):
    if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError('شناسه نامعتبر است.')
    return v
def text(v,n,empty=False):
    if not isinstance(v,str) or len(v)>n or '\x00' in v or (not empty and not v.strip()):raise ValueError('متن نامعتبر است.')
    return v.strip() if not empty else v
def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError('عدد نامعتبر است.')
    return v
def date(v):
    if v=='':return ''
    if not isinstance(v,str) or dt.date.fromisoformat(v).isoformat()!=v:raise ValueError('تاریخ میلادی ISO لازم است.')
    return v
def timestamp(v):
    if not isinstance(v,str):raise ValueError('زمان نامعتبر است.')
    d=dt.datetime.fromisoformat(v)
    if d.tzinfo is None or d.utcoffset() is None:raise ValueError('زمان با منطقه زمانی لازم است.')
    t=int(d.timestamp())
    if not now()<t<=now()+366*86400:raise ValueError('زمان آینده و حداکثر یک سال.')
    return t
def _serialize(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def _hash(x):return hashlib.sha256(_serialize(x).encode()).hexdigest()
def _shape(d,required,optional=()):
    if not isinstance(d,dict) or not set(required)<=set(d) or set(d)-set(required)-set(optional):raise ValueError('پارامترهای فرمان نامعتبرند.')
def _project(c,u,p,action='view'):
    if p is None:p=''
    if p=='':return ''
    p=ident(p)
    if not p.isdigit():raise ValueError('شناسه پروژه نامعتبر است.')
    res=rel.Resolver(c,u);res.need(('project','',p),write=action!='view')
    ua.check(c,u,'project',p,action=action,project=p,base_allowed=True)
    return p
def _permit(c,u,k,i,action,p='',sheet=None,document=None,base=True):
    if not ua.allowed(c,u,k,i,action=action,project=p or None,sheet=sheet,document=document,base_allowed=base):raise PermissionError('مجوز کافی نیست.')
def _meta(c,u,r,write=False):return rel.Resolver(c,u).need(rel.ref(r),write)
def _task(c,u,i,action='view'):
    i=ident(i);meta=_meta(c,u,dict(kind='task',id=i),action!='view')
    _permit(c,u,'task',i,action,meta['project'])
    t=store.one(c,'tasks',i)
    if not t:raise PermissionError()
    v=store.version(c,'tasks',i)
    if not v or v['deleted_at']:raise PermissionError()
    return t,meta,v['version']
def _assignee(c,u,p,v):
    if v is None:return None,''
    v=integer(v,1,2**63-1)
    person=task_core._member(c,p,v,guest=True)
    if not person:raise PermissionError('مسئول فعال و مجاز نیست.')
    return v,person['name']
def _sheet(c,u,s,action='view'):
    s=ident(s);m=_meta(c,u,dict(kind='sheet',id=s),action!='view')
    _permit(c,u,'sheet',s,action,m['project'],sheet=s)
    fields=wb.defs(c,s);v=store.version(c,'sheets',s)
    if not v or v['deleted_at']:raise PermissionError()
    return m,fields,v['version']
def _record(c,u,s,r,action='view'):
    s=ident(s);r=ident(r);m,fs,sv=_sheet(c,u,s,'edit' if action!='view' else 'view')
    _meta(c,u,dict(kind='record',scope=s,id=r),action!='view')
    _permit(c,u,'record',r,action,m['project'],sheet=s)
    row=c.execute('SELECT cells FROM sheet_records WHERE sheet=%s AND row_key=%s',(s,r)).fetchone();v=store.version(c,'records',r,s)
    if not row or not v or v['deleted_at']:raise PermissionError()
    return m,fs,row['cells'],v['version'],sv
def _field(c,u,s,f,fields,p,action='view'):
    f=ident(f);x=next((x for x in fields if x['id']==f),None)
    if not x:raise PermissionError()
    _permit(c,u,'column',f,action,p,sheet=s)
    return x
def _doc(c,u,i,action='view'):
    i=ident(i);m=_meta(c,u,dict(kind='document',id=i),action!='view')
    _permit(c,u,'doc',i,action,m['project'],document=i)
    d=doc_knowledge.scope(c,u,i,write=action!='view',active=True)
    state=native_docs.get(c,d,False)
    return d,m,state
def _literal_type(f):return f['type'] not in ('relation','lookup','rollup','formula','attachment','image','user')
# Schemas are deliberately explicit; optional keys never create undocumented tools.
# k=(read_only,required,optional,description). Approval/reject/revise NOT registered.
COMMANDS={
 'task.search':(True,('q',),('filter',),'جست‌وجوی عنوان/شرح کارهای مجاز، شناسه دقیق را انتخاب کن.'),
 'task.detail':(True,('id',),(),'جزئیات کار با شناسه پایدار.'),
 'project.list':(True,(),(),'پروژه‌های مجاز.'),
 'member.list':(True,(),('project',),'مسئولان فعال مجاز در پروژه انتخابی.'),
 'sheet.list':(True,(),(),'کاربرگ‌های مجاز.'),
 'sheet.schema':(True,('sheet',),(),'فهرست ستون‌های مجاز با شناسه پایدار.'),
 'record.search':(True,('q',),('sheet','offset','limit'),'جست‌وجوی متن رکوردهای مجاز.'),
 'record.detail':(True,('sheet','row'),(),'مقادیر لفظی ستون‌های مجاز.'),
 'doc.search':(True,('q',),('offset','limit'),'جست‌وجوی متن واقعی سند.'),
 'doc.section':(True,('id','block'),(),'متن بخش مشخص با شناسه پایدار بلوک.'),
 'relation.search':(True,('q',),('kind','offset','limit'),'موجودیت‌های مجاز برای ایجاد رابطه.'),
 'reminder.list':(True,(),(),'یادآوری‌های شخصی فعال.'),
 'report.overdue':(True,(),(),'کارهای عقب‌افتاده مجاز و تاریخ مرجع.'),
 'report.project_delay':(True,(),(),'شمارش کار عقب‌افتاده بر اساس پروژه مجاز.'),
 'report.workload':(True,(),(),'تعداد کار باز قابل مشاهده به تفکیک مسئول.'),
 'report.requirement_gaps':(True,(),(),'نیازمندی‌های قابل مشاهده فاقد ارتباط قابل مشاهده با سند/تست.'),
 'report.bug_links':(True,(),(),'باگ‌های قابل مشاهده و رابطه رفع باگ؛ عدم استنتاج وضعیت حل.'),
 'task.create':(False,('title',),('project','assignee','due','priority','body','parent'),'ایجاد کار؛ parent شناسه کار یا {new:شماره عملیات قبلی}.'),
 'task.patch':(False,('id','changes'),(),'ویرایش کار دقیق؛ changes از title/assignee/project/due/priority/state/body/tags.'),
 'task.status':(False,('id','status'),(),'تغییر وضعیت سفارشی با شناسه واقعی گردش کار.'),
 'task.delete':(False,('id',),(),'حذف صریح کار، مشروط به نقش/وابستگی.'),
 'task.comment':(False,('id','text'),('mentions',),'نظر روی کار موجود یا تازه پیشنهادی.'),
 'reminder.create':(False,('title','when'),('project','period'),'یادآوری شخصی، زمان ISO دارای offset.'),
 'reminder.cancel':(False,('id',),(),'لغو یادآوری شخصی دقیق.'),
 'record.create':(False,('sheet','values'),(),'ایجاد رکورد با سلول‌های دارای شناسه ستون.'),
 'cell.update':(False,('sheet','row','field','value'),(),'ویرایش یک سلول، مقدار قدیم و نسخه سمت سرور خوانده می‌شود.'),
 'column.create':(False,('sheet','label','type'),('settings',),'ایجاد ستون جدید ساده؛ فرمول/پیوست پرخطر پذیرفته نیست.'),
 'relation.create':(False,('source','target','type'),('description',),'۲ انتهای دقیق REL، یا مرجع کار جدید وابسته.'),
 'doc.draft':(False,('title','text'),('project',),'ساخت پیش‌نویس سند متنی با تأیید کاربر.'),
 'doc.edit_block':(False,('id','block','text'),(),'جایگزینی متن یک پاراگراف موجود؛ حفظ سایر بلوک‌ها و نسخه.')
}
STR={'type':'string'};INT={'type':'integer'};OBJ={'type':'object'}
TASK_REF={'oneOf':[STR,{'type':'object','properties':{'new':INT},'required':['new'],'additionalProperties':False}]}
ENTITY_REF={'oneOf':[{'type':'object','properties':{'kind':{'type':'string','enum':sorted(rel.KINDS)},'id':STR,'scope':STR},'required':['kind','id'],'additionalProperties':False},{'type':'object','properties':{'kind':{'const':'task'},'new':INT},'required':['kind','new'],'additionalProperties':False}]}
TYPES={
 'q':STR,'id':STR,'title':STR,'text':STR,'project':STR,'sheet':STR,'row':STR,'field':STR,'block':STR,'status':STR,
 'kind':STR,'filter':{'type':'string','enum':['all','today','next','late','hot','doing']},'offset':INT,'limit':INT,
 'assignee':{'type':['integer','null']},'due':STR,'priority':{'type':'integer','enum':[0,1,2]},'body':STR,
 'parent':TASK_REF,'mentions':{'type':'array','items':INT,'maxItems':20},'when':STR,'period':{'type':'integer','enum':[0,1,7]},
 'changes':{'type':'object','properties':{'title':STR,'assignee':{'type':['integer','null']},'project':STR,'due':STR,'priority':{'type':'integer','enum':[0,1,2]},'state':{'type':'integer','enum':[0,1,2]},'body':STR,'tags':STR},'additionalProperties':False},
 'values':OBJ,'value':{},'label':STR,'type':STR,'settings':OBJ,'source':ENTITY_REF,'target':ENTITY_REF,'description':STR}
def catalog():
    out=[]
    for k,v in COMMANDS.items():
        fields={x:copy.deepcopy(TYPES[x]) for x in v[1]+v[2]}
        if k=='task.comment':fields['id']=TASK_REF
        if k=='reminder.cancel':fields['id']=INT
        out.append(dict(command=k,read_only=v[0],required=list(v[1]),optional=list(v[2]),description=v[3],
            schema=dict(type='object',properties=fields,required=list(v[1]),additionalProperties=False)))
    return out
def validate(cmd,args,read_only=None):
    if cmd not in COMMANDS or not isinstance(args,dict):raise ValueError('فرمان نامعتبر است.')
    ro,required,optional,_=COMMANDS[cmd]
    if read_only is not None and ro!=read_only:raise ValueError('نوع فرمان نامعتبر است.')
    _shape(args,required,optional)
    if len(_serialize(args).encode())>32000:raise ValueError('حجم فرمان بیش از حد است.')
    return True
def _visible_tasks(c,u):
    resolver=rel.Resolver(c,u);allowed=list(resolver.projects)+[''];out=[]
    for row in c.execute("""SELECT id,payload FROM entities WHERE kind='tasks' AND coalesce(payload->>'project','')=ANY(%s) ORDER BY position,id""",(allowed,)):
        t=row['payload'];m=resolver.get(('task','',row['id']))
        if m:out.append((t,m))
    return out
def _task_meta(t,m):
    return dict(id=t['id'],title=t['title'],project=m['project'],assignee=m['owner'],state=t.get('state'),priority=t.get('level'),due=t.get('due') or '',href=m['href'])
def _result(items,source,**extra):return dict(items=items,source=source,as_of=dt.datetime.now(TZ).isoformat(timespec='seconds'),**extra)
def _limit(a,base=40):return integer(a.get('offset',0),0,100000),integer(a.get('limit',base),1,100)
def _record_values(c,u,s,r):
    m,fields,vals,v,sv=_record(c,u,s,r);out=[]
    for f in fields:
        try:_field(c,u,s,f['id'],fields,m['project'])
        except PermissionError:continue
        if _literal_type(f):
            value=vals[f['ordinal']-1] if f['ordinal']<=len(vals) else ''
            out.append(dict(id=f['id'],label=f['label'],type=f['type'],value=str(value)[:1000]))
    return dict(sheet=s,row=r,version=v,values=out)
def read(c,uid,command,args):
    validate(command,args,True);u=actor(c,uid);resolver=rel.Resolver(c,u);a=args
    if command=='task.search':
        q=text(a['q'],180,True);terms=rel.tokens(q,optional=True);f=a.get('filter','all')
        if f not in ('all','today','next','late','hot','doing'):raise ValueError('فیلتر نامعتبر است.')
        today=dt.datetime.now(TZ).date().isoformat();tomorrow=(dt.datetime.now(TZ).date()+dt.timedelta(days=1)).isoformat();out=[]
        for t,m in _visible_tasks(c,u):
            due=t.get('due','');state=t.get('state');ok={'all':True,'today':due==today and state!=2,'next':due==tomorrow and state!=2,'late':bool(due and due<today and state!=2),'hot':t.get('level')==2 and state!=2,'doing':state==1}[f]
            if ok and all(x in rel.normalize(t['title']+' '+(t.get('body') or '')+' '+(t.get('tags') or '')) for x in terms):out.append(_task_meta(t,m))
        exact=[x['id'] for x in out if q and rel.normalize(x['title'])==rel.normalize(q)]
        return _result(out[:60],'وظایف مجاز',has_more=len(out)>60,exact_title_matches=exact[:60],requires_selection=len(exact)>1)
    if command=='task.detail':
        t,m,v=_task(c,u,a['id']);out=_task_meta(t,m);out.update(body=(t.get('body') or '')[:5000],tags=(t.get('tags') or '')[:300],version=v)
        return _result([out],'جزئیات وظیفه')
    if command=='project.list':
        return _result([resolver.get(('project','',p)) for p in resolver.projects if resolver.get(('project','',p))][:100],'پروژه‌های مجاز')
    if command=='member.list':
        p=_project(c,u,a.get('project',''));items=[]
        if u['role']=='guest':raise PermissionError()
        for v in c.execute('SELECT id,name,role FROM users WHERE active=1 ORDER BY name,id'):
            if task_core._member(c,p,v['id'],guest=True):items.append(dict(id=v['id'],name=v['name'],role=v['role']))
            if len(items)>=100:break
        return _result(items,'اعضای فعال مجاز')
    if command=='sheet.list':
        return _result([m for r in rel._candidate_refs(resolver,'sheet') if (m:=resolver.get(r))][:100],'کاربرگ‌ها')
    if command=='sheet.schema':
        m,fs,v=_sheet(c,u,a['sheet']);out=[]
        for f in fs:
            try:_field(c,u,a['sheet'],f['id'],fs,m['project'])
            except PermissionError:continue
            # Only public field metadata, not internal formula/target identifiers.
            out.append(dict(id=f['id'],label=f['label'],type=f['type'],required=bool(f['settings'].get('required'))))
        return _result(out,'ساختار کاربرگ',sheet=m,version=v)
    if command=='record.detail':return _result([_record_values(c,u,a['sheet'],a['row'])],'سلول‌های لفظی مجاز')
    if command in ('doc.search','record.search','relation.search'):
        off,lim=_limit(a);q=text(a['q'],180,command=='relation.search')
        kind={'doc.search':'document','record.search':'record'}.get(command,a.get('kind'))
        if command=='record.search' and 'sheet' in a:
            # Filter inside authorized sheet, before output pagination.
            s=ident(a['sheet']);m,fs,_=_sheet(c,u,s);terms=rel.tokens(q);out=[];seen=0
            for r in c.execute('SELECT row_key FROM sheet_records WHERE sheet=%s ORDER BY ordinal,row_key',(s,)):
                ref=('record',s,r['row_key']);meta=resolver.get(ref)
                if not meta:continue
                parts=rel._search_parts(resolver,ref,meta);normalized=[(k,rel.normalize(v)) for k,v in parts];joined=' '.join(v for _,v in normalized)
                if not all(t in joined for t in terms):continue
                seen+=1
                if seen<=off:continue
                reasons=[dict(field=k,snippet=v[:240]) for k,v in normalized if any(t in v for t in terms)][:4]
                out.append(dict(entity=meta,reasons=reasons))
                if len(out)>lim:break
            return _result(out[:lim],'متن رکوردهای مجاز',has_more=len(out)>lim,offset=off)
        result=rel.search(c,u,q,kind,off,lim,names_only=command=='relation.search');return _result(result['items'],'جست‌وجوی مجاز سیمبا',has_more=result['has_more'],offset=off)
    if command=='doc.section':
        d,m,state=_doc(c,u,a['id']);bid=ident(a['block'])
        if state['source']!='native' or state['conflict']:raise Conflict('ابتدا وضعیت سند را بررسی کنید.')
        r=_meta(c,u,dict(kind='block',scope=d['id'],id=bid))
        b=next((x for x in state['blocks'] if x.get('id')==bid),None)
        if not b:raise PermissionError()
        return _result([dict(entity=r,content=doc_knowledge.block_text(b)[:6000],rev=state['rev'])],'متن بلوک سند مجاز')
    if command=='reminder.list':
        rows=c.execute("SELECT id,text,ts,period,project FROM reminders WHERE uid=%s AND "+project_hub.VISIBLE_SQL+" AND "+ua.REMINDER_VISIBLE_SQL+" AND ts>%s ORDER BY ts LIMIT 60",(u['id'],now()))
        return _result([dict(id=r['id'],title=r['text'],when=dt.datetime.fromtimestamp(r['ts'],TZ).isoformat(),period=r['period'],project=str(r['project'] or '')) for r in rows],'یادآوری‌های شخصی فعال')
    today=dt.datetime.now(TZ).date().isoformat()
    if command.startswith('report.'):_permit(c,u,'report',command,'view',base=(u['role']!='guest' or command=='report.overdue'))
    if command in ('report.overdue','report.project_delay','report.workload'):
        rows=_visible_tasks(c,u);open_=[(t,m) for t,m in rows if t.get('state')!=2]
        late=[(t,m) for t,m in open_ if t.get('due') and t['due']<today]
        if command=='report.overdue':return _result([_task_meta(t,m) for t,m in late[:100]],'وظایف مجاز، موعد پیش از امروز، وضعیت باز',date=today,total=len(late))
        groups={}
        for t,m in late if command=='report.project_delay' else open_:
            if command=='report.project_delay':
                p=m['project'];k=p or '';label=(resolver.projects.get(p) or {}).get('title','بدون پروژه');href='/#project='+p if p else '/#tasks'
            else:
                k=t.get('uid');label=m['owner'] or 'بدون مسئول';href='/#member='+str(k) if k else '/#tasks'
            g=groups.setdefault(k,dict(label=label,count=0,href=href));g['count']+=1
        return _result(sorted(groups.values(),key=lambda x:(-x['count'],x['label'])),'شمارش کارهای قابل مشاهده؛ سایر کارها لحاظ نشده‌اند',date=today)
    if command in ('report.requirement_gaps','report.bug_links'):
        kind='requirement' if command.endswith('gaps') else 'bug';out=[]
        for r in rel._candidate_refs(resolver,kind):
            m=resolver.get(r)
            if not m:continue
            peers=[]
            for e in rel._adj(c,r):
                p=rel._pack(resolver,e,r)
                if p:peers.append(p)
            if kind=='requirement':
                docs=any(x['peer']['kind']=='document' for x in peers);tests=any(x['peer']['semantic']=='test' for x in peers)
                if not docs or not tests:out.append(dict(entity=m,visible_document=docs,visible_test=tests,note='فقط ارتباطات قابل مشاهده'))
            else:
                fixes=[x['peer'] for x in peers if x['type']=='fixes' and x['peer']['kind']=='task']
                out.append(dict(entity=m,visible_fixes=fixes,note='عدم رابطه رفع، اثبات باز بودن باگ نیست.'))
            if len(out)>=100:break
        return _result(out,'رکوردهای معنایی و ارتباطات قابل مشاهده؛ عدم دسترسی به معنی فقدان واقعی نیست.',date=today)
    raise ValueError('فرمان نامعتبر است.')
def _new_id(pid,index,suffix='task'):return uuid.uuid5(uuid.NAMESPACE_URL,'simba:ai:'+pid+':'+str(index)+':'+suffix).hex
def _task_ref(c,u,value,virtual,deps,action='view',allow_new=False):
    if isinstance(value,dict):
        if not allow_new or set(value)!={'new'} or type(value['new']) is not int or value['new'] not in deps or value['new'] not in virtual:raise ValueError('مرجع به عملیات قبلی نامعتبر است.')
        t=virtual[value['new']]
        _permit(c,u,'task',t['id'],action,t.get('project',''))
        return t,dict(id=t['id'],title=t['title'],project=t.get('project',''),kind='task',semantic='subtask' if t.get('_parent') else 'task',href='/#task='+t['id']),None
    return _task(c,u,value,action)
def _relation_ref(c,u,value,virtual,deps):
    if isinstance(value,dict) and set(value)=={'kind','new'} and value['kind']=='task':
        t,m,v=_task_ref(c,u,{'new':value['new']},virtual,deps,'edit',True);return dict(kind='task',id=t['id'],scope=''),m,v
    r=rel.ref(value);m=rel.Resolver(c,u).need(r,True)
    _permit(c,u,{'document':'doc','block':'doc'}.get(r[0],r[0]),r[1] if r[0]=='block' else r[2],'edit',m['project'],sheet=r[1] if r[0]=='record' else r[2] if r[0]=='sheet' else None,document=r[1] if r[0]=='block' else r[2] if r[0]=='document' else None) if r[0]!='user' else None
    return rel.obj(r),m,None
def _validate_rel_values(c,u,s,f,raw,p):
    if f['type']!='relation' and not _literal_type(f):raise ValueError('نوع ستون پشتیبانی نمی‌شود.')
    val=wb.normalized(f,raw);wb.validate_reference(c,u,s,f,val)
    if f['type']=='relation':
        target=f['settings'].get('target_sheet') or f['settings'].get('sheet')
        _sheet(c,u,target)
        for rid in wb.relation_ids(val):_meta(c,u,dict(kind='record',scope=target,id=rid))
    elif not _literal_type(f):raise ValueError('این نوع ستون برای تغییر دستیار پشتیبانی نمی‌شود.')
    return val
def _draft_blocks(pid,index,value):
    raw=text(value,10000,True);parts=raw.split('\n')
    if not raw.strip() or len(parts)>200:raise ValueError('متن پیش‌نویس نامعتبر است.')
    blocks=[dict(id=_new_id(pid,index,'paragraph-'+str(i)),type='paragraph',data={'text':html.escape(line,quote=False)}) for i,line in enumerate(parts)]
    return blocks,doc_collab.plain_blocks(blocks)
def _prepare_one(c,u,pid,index,op,virtual):
    _shape(op,('command','arguments'),('depends_on',));cmd=op['command'];a=op['arguments'];validate(cmd,a,False)
    deps=op.get('depends_on',[])
    if not isinstance(deps,list) or len(deps)>MAX_OPS or any(type(x) is not int or not 1<=x<index for x in deps) or len(set(deps))!=len(deps):raise ValueError('وابستگی عملیات نامعتبر است.')
    item=dict(index=index,command=cmd,arguments=a,depends_on=deps,before=None,after=None,expected={},call={},resource=None)
    if u['role'] not in WRITE:raise PermissionError('مجوز تغییر ندارید.')
    p=item['expected'];call=item['call']
    if cmd=='task.create':
        title=text(a['title'],300);tid=_new_id(pid,index);parent=None
        if 'parent' in a:
            parent,pm,pv=_task_ref(c,u,a['parent'],virtual,deps,'edit',True)
            if pv is not None:p['parent_version']=pv
        project=_project(c,u,a.get('project',parent.get('project','') if parent else ''),'create')
        if parent and str(parent.get('project',''))!=project:raise ValueError('زیرکار باید در همان پروژه والد باشد.')
        _permit(c,u,'task',tid,'create',project)
        assignee,owner=_assignee(c,u,project,a.get('assignee',u['id']))
        if not task_assignment.allows(c,u,assignee,project,create=True):raise PermissionError('مجوز ایجاد یا تعیین مسئول را ندارید.')
        if assignee!=u['id']:_permit(c,u,'task',tid,'assign',project)
        t=dict(id=tid,title=title,project=project,uid=assignee,owner=owner,state=0,level=integer(a.get('priority',0),0,2),due=date(a.get('due','')),doc='',sheet='',body=text(a.get('body',''),5000,True),tags='',steps='',remind='')
        if store.version(c,'tasks',tid):raise Conflict('شناسه عملیات از قبل استفاده شده است.')
        virtual[index]=dict(t,**({'_parent':parent['id']} if parent else {}));call.update(task=t,parent=parent['id'] if parent else None)
        item['after']=dict(t,parent=call['parent'],project_title=(c.execute('SELECT title FROM projects WHERE id=%s',(int(project),)).fetchone()['title'] if project else 'بدون پروژه'));item['resource']='task:'+tid
    elif cmd in ('task.patch','task.status','task.delete'):
        t,m,v=_task(c,u,a['id'],'delete' if cmd=='task.delete' else 'status' if cmd=='task.status' else 'edit');p['version']=v
        call['id']=t['id'];item['resource']='task:'+t['id']
        if cmd=='task.delete':
            if u['role'] not in DELETE:raise PermissionError('مجوز حذف ندارید.')
            # Restrict without revealing inaccessible link count/title.
            if any(not e['native'] and e['delete_policy']=='restrict' for e in rel._adj(c,('task','',t['id']))):raise Conflict('حذف مجاز نیست؛ وابستگی‌ها را بررسی کنید.')
            item['before']=_task_meta(t,m);item['after']=None
        elif cmd=='task.status':
            target=ident(a['status']);w=task_core.workflow(c,m['project']);status=next((x for x in w['statuses'] if x['id']==target),None)
            if not status:raise ValueError('شناسه وضعیت معتبر نیست.')
            current=task_core.get(c,u,task_id=t['id'])['tasks'][0]
            p.update(workflow_rev=w['rev'],prior_status=current['workflow_status']);call['status']=target
            item['before']={'id':t['id'],'title':t['title'],'status':current['status_label']};item['after']={'id':t['id'],'title':t['title'],'status':status['name']}
        else:
            changes=a['changes'];_shape(changes,(),('title','assignee','project','due','priority','state','body','tags'))
            if not changes:raise ValueError('تغییری مشخص نشده است.')
            d={}
            if 'title' in changes:d['title']=text(changes['title'],300)
            if 'body' in changes:d['body']=text(changes['body'],5000,True)
            if 'tags' in changes:d['tags']=text(changes['tags'],200,True)
            if 'due' in changes:d['due']=date(changes['due'])
            if 'priority' in changes:d['level']=integer(changes['priority'],0,2)
            if 'state' in changes:
                _permit(c,u,'task',t['id'],'status',m['project']);d['state']=integer(changes['state'],0,2)
            project=_project(c,u,changes.get('project',m['project']),'edit')
            if 'project' in changes:
                _permit(c,u,'task',t['id'],'assign',m['project']);_permit(c,u,'task',t['id'],'edit',project);d['project']=project
            if 'assignee' in changes or 'project' in changes:
                _permit(c,u,'task',t['id'],'assign',m['project']);x,name=_assignee(c,u,project,changes.get('assignee',t.get('uid')))
                if (x!=t.get("uid") or project!=m["project"]) and not task_assignment.allows(c,u,x,project,change=True,current=t.get("uid")):raise PermissionError("مجوز تعیین مسئول را ندارید.")
                d.update(uid=x,owner=name)
            call['patch']=d;item['before']=dict(id=t['id'],title=t['title'],**{k:t.get(k) for k in d if k not in ('id','title')});item['after']=dict(item['before'],**d)
            if 'project' in d:
                item['before']['project_title']=m['project'] and c.execute('SELECT title FROM projects WHERE id=%s',(int(m['project']),)).fetchone()['title'] or 'بدون پروژه'
                item['after']['project_title']=project and c.execute('SELECT title FROM projects WHERE id=%s',(int(project),)).fetchone()['title'] or 'بدون پروژه'
    elif cmd=='task.comment':
        t,m,v=_task_ref(c,u,a['id'],virtual,deps,'comment',True)
        if v is not None:p['version']=v
        body=text(a['text'],5000);mentions=a.get('mentions',[])
        if not isinstance(mentions,list) or len(mentions)>20 or any(type(x) is not int for x in mentions) or len(set(mentions))!=len(mentions):raise ValueError('فهرست اشاره نامعتبر است.')
        if any(not task_core._member(c,m['project'],x,guest=False) for x in mentions):raise PermissionError()
        if v is not None:
            sc=task_discussion.scope(c,u,t['id'],write=True)
            task_discussion._mention_ids(c,sc,sc['project'],mentions)
        else:_permit(c,u,'task',t['id'],'comment',m['project'])
        call.update(id=t['id'],body=body,mentions=mentions);item['after']=dict(task=t['title'],id=t['id'],text=body,mentions=[task_core._member(c,m['project'],x,guest=False)['name'] for x in mentions])
    elif cmd=='reminder.create':
        title=text(a['title'],500);ts=timestamp(a['when']);project=_project(c,u,a.get('project',''),'create');_permit(c,u,'workspace','workspace','create',project)
        period=integer(a.get('period',0),0,7)
        if period not in (0,1,7):raise ValueError('تکرار نامعتبر است.')
        call.update(title=title,ts=ts,project=project,period=period)
        item['after']=dict(title=title,when=dt.datetime.fromtimestamp(ts,TZ).isoformat(),project=project,period=period,recipient=u['name'])
    elif cmd=='reminder.cancel':
        i=integer(a['id'],1,2**63-1)
        r=c.execute("SELECT id,text,ts,period,project,task,extra_task FROM reminders WHERE id=%s AND uid=%s AND "+project_hub.VISIBLE_SQL+" AND "+ua.REMINDER_VISIBLE_SQL,(i,u['id'])).fetchone()
        if not r:raise PermissionError()
        p['reminder']=dict(r);call['id']=i;item['before']=dict(r);item['resource']='reminder:'+str(i)
    elif cmd=='record.create':
        s=ident(a['sheet']);m,fs,sv=_sheet(c,u,s,'create');values=a['values']
        if not isinstance(values,dict) or not values or len(values)>30:raise ValueError('مقادیر رکورد نامعتبر است.')
        norm={};preview=[]
        for k,v in values.items():
            f=_field(c,u,s,k,fs,m['project'],'edit');nv=_validate_rel_values(c,u,s,f,v,m['project'])
            norm[k]=v;preview.append(dict(field=f['label'],field_id=k,value=nv))
        for f in fs:
            if f['id'] in norm:continue
            default=f['settings'].get('default')
            if 'default' in f['settings'] and default is not None and default!='' and default!=[]:
                _field(c,u,s,f['id'],fs,m['project'],'edit');nv=_validate_rel_values(c,u,s,f,default,m['project']);preview.append(dict(field=f['label'],field_id=f['id'],value=nv))
        p['sheet_version']=sv;p['field_hash']=_hash(fs);call.update(sheet=s,values=norm);item['after']=dict(sheet=m['title'],values=preview)
    elif cmd=='cell.update':
        s=ident(a['sheet']);r=ident(a['row']);m,fs,vals,v,sv=_record(c,u,s,r,'edit');f=_field(c,u,s,a['field'],fs,m['project'],'edit')
        old=vals[f['ordinal']-1];nv=_validate_rel_values(c,u,s,f,a['value'],m['project'])
        if f['type']=='relation':
            target=f['settings'].get('target_sheet') or f['settings'].get('sheet')
            for rid in wb.relation_ids(old):_meta(c,u,dict(kind='record',scope=target,id=rid))
        p.update(row_version=v,field_hash=_hash(f),expected=old);call.update(sheet=s,row=r,field=f['id'],value=a['value'],expected=old)
        item['before']=dict(sheet=m['title'],row=r,field=f['label'],value=old);item['after']=dict(item['before'],value=nv);item['resource']='cell:'+s+':'+r+':'+f['id']
    elif cmd=='column.create':
        s=ident(a['sheet']);m,fs,v=_sheet(c,u,s,'edit');_permit(c,u,'sheet',s,'create',m['project'],sheet=s)
        label=text(a['label'],120);typ=a['type']
        if typ not in ('text','long_text','number','currency','percentage','date','datetime','checkbox','single_select','multiple_select','relation'):raise ValueError('نوع ستون پشتیبانی نمی‌شود.')
        if any(rel.normalize(x['label'])==rel.normalize(label) for x in fs):raise Conflict('ستون هم‌نام وجود دارد.')
        settings=a.get('settings',{})
        if not isinstance(settings,dict):raise ValueError('تنظیمات ستون نامعتبر است.')
        canonical=wb.field_setting(c,u,s,fs,dict(type=typ,settings=settings))
        if 'default' in canonical and canonical['default'] is not None and canonical['default']!='' and canonical['default']!=[]:raise ValueError('ستون دارای مقدار پیش‌فرض را جداگانه تنظیم کنید.')
        if typ=='relation':_sheet(c,u,canonical.get('target_sheet') or canonical.get('sheet'))
        p.update(sheet_version=v,field_hash=_hash(fs));call.update(sheet=s,label=label,type=typ,settings=settings);item['after']=dict(sheet=m['title'],label=label,type=typ,settings=canonical);item['resource']='column:'+s
    elif cmd=='relation.create':
        left,lm,lv=_relation_ref(c,u,a['source'],virtual,deps);right,rm,rv=_relation_ref(c,u,a['target'],virtual,deps)
        typ=rel._type(c,a['type'],True);ra,rb=rel._ordered(typ,rel.ref(left),rel.ref(right))
        if ra!=rel.ref(left):lm,rm=rm,lm
        if not rel._fits(typ,lm,rm):raise ValueError('نوع رابطه برای این دو موجودیت مجاز نیست.')
        eid=rel._stable(typ['id'],ra,rb)
        if rel._edge(c,eid):raise Conflict('این ارتباط وجود دارد یا در دسترس نیست.')
        p['type_rev']=typ['rev'];desc=text(a.get('description',''),1000,True);call.update(source=rel.obj(ra),target=rel.obj(rb),type=typ['id'],description=desc)
        item['after']=dict(source=lm['title'],target=rm['title'],type=typ['forward'],description=desc);item['resource']='relation:'+eid
    elif cmd=='doc.draft':
        title=text(a['title'],300);project=_project(c,u,a.get('project',''),'create');_permit(c,u,'doc',_new_id(pid,index,'doc'), 'create',project)
        blocks,plain=_draft_blocks(pid,index,a['text']);call.update(title=title,project=project,blocks=blocks,plain=plain)
        item['after']=dict(title=title,project=project,text=plain)
    elif cmd=='doc.edit_block':
        d,m,state=_doc(c,u,a['id'],'edit');bid=ident(a['block'])
        if state['source']!='native' or state['conflict']:raise Conflict('ابتدا وضعیت سند را در ویرایشگر حل کنید.')
        blocks=copy.deepcopy(state['blocks']);b=next((x for x in blocks if x.get('id')==bid),None)
        if not b or b.get('type')!='paragraph' or not isinstance(b.get('data',{}).get('text'),str):raise ValueError('فقط پاراگراف متنی موجود پشتیبانی می‌شود.')
        if doc_collab.plain_blocks(blocks)[:50000]!=d['body']:raise Conflict('متن مرجع سند قابل تطبیق نیست.')
        old=doc_knowledge.block_text(b);new=text(a['text'],5000,True);b['data']['text']=html.escape(new,quote=False)
        plain=doc_collab.plain_blocks(blocks)
        p.update(rev=state['rev'],legacy_rev=state['legacy_rev'],base=state['base'],body_sha=state['body_sha'],blocks_sha=_hash(state['blocks']))
        call.update(id=d['id'],block=bid,text=new,title=d['title']);item['before']=dict(document=d['title'],block=bid,text=old);item['after']=dict(document=d['title'],block=bid,text=new);item['resource']='doc:'+d['id']
    else:raise ValueError('عملیات ناشناخته است.')
    return item
def _prepare(c,u,pid,ops,selected=None):
    if not isinstance(ops,list) or not 1<=len(ops)<=MAX_OPS or len(_serialize(ops).encode())>64000:raise ValueError('تعداد یا حجم عملیات بیش از حد است.')
    virtual={};prepared=[];resources=set();seen=set();column_sheets=set();other_sheets=set();deleted=set();touched_tasks=set()
    wanted=set(selected) if selected is not None else set(range(1,len(ops)+1))
    for i,op in enumerate(ops,1):
        if i not in wanted:continue
        fingerprint=_hash({'command':op['command'],'arguments':op['arguments']})
        if fingerprint in seen:raise Conflict('دو عملیات پیشنهادی کاملاً یکسان هستند.')
        seen.add(fingerprint)
        item=_prepare_one(c,u,pid,i,op,virtual)
        if not set(item['depends_on'])<=wanted:raise Conflict('پیش‌نیاز انتخاب نشده است.')
        resource=item.get('resource')
        if resource:
            if resource in resources:raise Conflict('دو تغییر ناسازگار روی یک موجودیت.')
            resources.add(resource)
        cmd=item['command'];call=item['call']
        if cmd=='column.create':column_sheets.add(call['sheet'])
        if cmd in ('record.create','cell.update'):other_sheets.add(call['sheet'])
        if cmd=='task.delete':deleted.add(call['id'])
        if cmd in ('task.patch','task.status','task.comment'):touched_tasks.add(call['id'])
        if cmd=='task.create' and call.get('parent'):touched_tasks.add(call['parent'])
        if cmd=='relation.create':
            for endpoint in (call['source'],call['target']):
                if endpoint['kind']=='task':touched_tasks.add(endpoint['id'])
        prepared.append(item)
    if column_sheets&other_sheets:raise Conflict('تغییر ساختار کاربرگ را جدا از مقادیر تأیید کنید.')
    if deleted&touched_tasks:raise Conflict('حذف و تغییر همزمان یک کار مجاز نیست.')
    return prepared
def _event(c,p,action):
    c.execute('INSERT INTO ai_tool_proposal_history(proposal,uid,action,rev,operations,created) VALUES(%s,%s,%s,%s,%s,%s)',
      (p['id'],p['uid'],action,p['rev'],Jsonb(p['operations']),now()))
def _code(c,uid):
    # Avoid ambiguity with existing ai_plan confirmation codes.
    for _ in range(50):
        code=str(100000+secrets.randbelow(900000))
        if not c.execute("SELECT 1 FROM ai_tool_proposal WHERE uid=%s AND code=%s UNION ALL SELECT 1 FROM ai_plan WHERE uid=%s AND code=%s LIMIT 1",(uid,code,uid,code)).fetchone():return code
    raise Conflict('کد تأیید در دسترس نیست.')
def _row(c,uid,pid,lock=False):
    r=c.execute('SELECT * FROM ai_tool_proposal WHERE uid=%s AND id=%s'+(' FOR UPDATE' if lock else ''),(uid,ident(pid))).fetchone()
    if not r:raise PermissionError('پیشنهاد در دسترس نیست.')
    return dict(r)
def _ops(r):return [dict(command=x['command'],arguments=x['arguments'],depends_on=x['depends_on']) for x in r['operations']]
def _same_prepared(a,b):return _hash(a)==_hash(b)
def _public(r,include=True,offset=0,limit=10,stale=False):
    out=dict(id=r['id'],request_id=r['request_id'],rev=r['rev'],state=r['state'],created=r['created'],expires=r['expires'],total=len(r['operations']),result=([dict(index=x.get('index'),status=x.get('status')) for x in (r['result'] or [])] if r['state'] in ('accepted','failed','rejected') else None))
    if include and not stale and r['state']=='pending':
        out['code']=r['code'];out['items']=[{k:x[k] for k in ('index','command','arguments','depends_on','before','after')} for x in r['operations'][offset:offset+limit]]
        out['offset']=offset;out['has_more']=offset+limit<len(r['operations'])
    elif stale:out['state']='stale';out['items']=[]
    return out
def _fresh(c,u,r,selected=None):
    ops=_ops(r);current=_prepare(c,u,r['id'],ops,selected)
    saved={x['index']:x for x in r['operations']}
    for x in current:
        if not _same_prepared(x,saved[x['index']]):raise Conflict('اطلاعات یا نسخه تغییر کرده است؛ پیش‌نمایش جدید لازم است.')
    return current
def propose(c,uid,request_id,operations,channel='assistant'):
    u=actor(c,uid)
    if not isinstance(request_id,str) or not REQUEST.fullmatch(request_id) or channel not in ('web','bale','assistant'):raise ValueError('شناسه درخواست نامعتبر است.')
    if u['role'] not in WRITE:raise PermissionError()
    # Canonicalize absence vs empty dependency list; no model-supplied result fields.
    if not isinstance(operations,list):raise ValueError('عملیات نامعتبر است.')
    raw=[]
    for op in operations:
        _shape(op,('command','arguments'),('depends_on',))
        raw.append(dict(command=op['command'],arguments=op['arguments'],depends_on=op.get('depends_on',[])))
    fingerprint=_hash(raw)
    c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
    c.execute("UPDATE ai_tool_proposal SET state='expired',decided=%s WHERE uid=%s AND state='pending' AND expires<=%s",(now(),u['id'],now()))
    old=c.execute('SELECT * FROM ai_tool_proposal WHERE uid=%s AND request_id=%s FOR UPDATE',(u['id'],request_id)).fetchone()
    if old:
        if not hmac.compare_digest(old['fingerprint'],fingerprint):raise Conflict('شناسه درخواست قبلاً با محتوای دیگری استفاده شده است.')
        return get(c,u['id'],old['id'])
    if c.execute("SELECT count(*) AS n FROM ai_tool_proposal WHERE uid=%s AND state='pending'",(u['id'],)).fetchone()['n']>=5:raise Conflict('ابتدا پیشنهادهای در انتظار را بررسی کنید.')
    pid=uuid.uuid4().hex;prepared=_prepare(c,u,pid,raw)
    if len(_serialize(prepared).encode())>180000:raise ValueError('جزئیات پیشنهاد زیاد است؛ درخواست را به بخش‌های کوچک تقسیم کنید.')
    r=dict(c.execute("""INSERT INTO ai_tool_proposal(id,uid,request_id,fingerprint,channel,state,code,created,expires,operations)
      VALUES(%s,%s,%s,%s,%s,'pending',%s,%s,%s,%s) RETURNING *""",(pid,u['id'],request_id,fingerprint,channel,_code(c,u['id']),now(),now()+TTL,Jsonb(prepared))).fetchone())
    _event(c,r,'propose');return _public(r)
def get(c,uid,pid,offset=0,limit=10):
    u=actor(c,uid);r=_row(c,u['id'],pid);offset=integer(offset,0,MAX_OPS);limit=integer(limit,1,MAX_OPS)
    if r['state']=='pending':
        if r['expires']<=now():
            out=_public(r,False);out['state']='expired';return out
        try:_fresh(c,u,r)
        except (Conflict,PermissionError,ValueError,TypeError,KeyError,Bad,store.Conflict,task_core.TaskError,doc_tree.DocTreeError,doc_collab.MergeError,rel.ConflictError):return _public(r,False,stale=True)
    # Completed results contain only operation IDs/status, never old content.
    return _public(r,True,offset,limit)
def list_proposals(c,uid):
    u=actor(c,uid)
    return [_public(dict(r),False) for r in c.execute("SELECT * FROM ai_tool_proposal WHERE uid=%s ORDER BY created DESC,id DESC LIMIT 50",(u['id'],))]
def _check(ok,status=400):
    if not ok:raise Conflict('ذخیره معتبر نیست.' if status!=409 else 'نسخه یا محتوا تغییر کرده است.')
def _save_doc(c,u,d,blocks,plain):
    state=native_docs.get(c,d,False)
    payload=dict(rev=state['rev'],legacy_rev=state['legacy_rev'],base=state['base'],body_sha=state['body_sha'],title=d['title'],blocks=blocks,plain=plain)
    doc_knowledge.check_embeds(c,u,d,blocks)
    out=doc_collab.save(c,d,u,payload,_check)
    if out.get('merge_conflict'):raise Conflict('نسخه سند تغییر کرده است.')
    return out
def _execute(c,u,item,channel):
    cmd=item['command'];x=item['call'];p=item['expected']
    if cmd=='task.create':
        task=x['task'];patch={k:v for k,v in task.items() if k!='id'}
        if c.execute('SELECT count(*) AS n FROM task_index').fetchone()['n']>=task_core.MAX_TASKS or store.version(c,'tasks',task['id']):raise Conflict('ایجاد کار در دسترس نیست.')
        task_service.transition(c,u,[],[task],channel)
        if x['parent']:
            task_runtime.core_action(c,u,dict(op='parent_set',id=task['id'],parent=x['parent']))
        return dict(id=task['id'],kind='task')
    if cmd=='task.patch':
        before,m,v=_task(c,u,x['id'],'edit')
        if v!=p['version']:raise Conflict('وظیفه تغییر کرده است.')
        after=dict(before,**x['patch']);task_service.transition(c,u,[before],[after],channel)
        return dict(id=x['id'],kind='task')
    if cmd=='task.status':
        task_runtime.core_action(c,u,dict(op='status_set',id=x['id'],status=x['status']))
        return dict(id=x['id'],kind='task')
    if cmd=='task.delete':
        before,m,v=_task(c,u,x['id'],'delete')
        if v!=p['version']:raise Conflict('وظیفه تغییر کرده است.')
        task_service.transition(c,u,[before],[],channel)
        return dict(id=x['id'],kind='task',deleted=True)
    if cmd=='task.comment':
        _task(c,u,x['id'],'comment')
        out=task_discussion.action(c,u,dict(op='create',task=x['id'],text=x['body'],mentions=x['mentions']),channel=channel)
        return dict(id=out['id'],task=x['id'],kind='comment')
    if cmd=='reminder.create':
        if not now()<x['ts']:raise Conflict('زمان یادآوری گذشته است.')
        if x['project']:
            out=project_hub.act(c,u,dict(action='create',project=x['project'],title=x['title'],ts=x['ts'],period=x['period']),channel=channel)
            return dict(id=out['id'],kind='reminder')
        # Personal reminders use the same self-owned canonical table as existing flow.
        r=c.execute('INSERT INTO reminders(uid,text,ts,period) VALUES(%s,%s,%s,%s) RETURNING id',(u['id'],x['title'],x['ts'],x['period'])).fetchone()
        import personal_notice as pn
        pn.reminder(c,u['id'],r['id'],actor=u['id'],channel=channel)
        return dict(id=r['id'],kind='reminder')
    if cmd=='reminder.cancel':
        r=c.execute('DELETE FROM reminders WHERE id=%s AND uid=%s RETURNING id',(x['id'],u['id'])).fetchone()
        if not r:raise Conflict('یادآوری تغییر کرده است.')
        return dict(id=r['id'],kind='reminder',deleted=True)
    if cmd=='record.create':
        out=wb.action(c,u,dict(action='addrow',sheet=x['sheet'],values=x['values']))
        if out.get('error') or not out.get('rows'):raise Conflict('ثبت رکورد انجام نشد.')
        return dict(id=out['rows'][0],kind='record',scope=x['sheet'])
    if cmd=='cell.update':
        # Selected operations preflighted under the same advisory lock. If
        # another selected cell in this row already changed its version, verify
        # exact old cell CAS with current version rather than erroneously retry.
        v=store.version(c,'records',x['row'],x['sheet'])
        if not v or v['deleted_at']:raise Conflict('رکورد تغییر کرده است.')
        out=cells.edit(c,u,dict(**x,version=v['version']),True)
        from relation_lifecycle import refresh
        f=next((a for a in wb.defs(c,x['sheet']) if a['id']==x['field']),None)
        if f and f['type']=='relation':refresh(c)
        return dict(id=x['row'],kind='record',scope=x['sheet'])
    if cmd=='column.create':
        out=wb.action(c,u,dict(action='field_save',sheet=x['sheet'],label=x['label'],type=x['type'],settings=x['settings']))
        if out.get('error') or not out.get('id'):raise Conflict('ایجاد ستون انجام نشد.')
        return dict(id=out['id'],kind='column',scope=x['sheet'])
    if cmd=='relation.create':
        out=rel.action(c,u,dict(op='create',**x))
        return dict(id=out['id'],kind='relation')
    if cmd=='doc.draft':
        out=doc_tree.action(c,u,dict(op='document_create',project=x['project'],title=x['title'],parent=None));d=store.one(c,'docs',out['id'])
        _save_doc(c,u,d,x['blocks'],x['plain'])
        return dict(id=d['id'],kind='document')
    if cmd=='doc.edit_block':
        d,m,state=_doc(c,u,x['id'],'edit')
        if _hash(state['blocks'])!=p['blocks_sha']:raise Conflict('نسخه سند تغییر کرده است.')
        blocks=copy.deepcopy(state['blocks']);b=next((b for b in blocks if b.get('id')==x['block']),None)
        if not b or b['type']!='paragraph':raise Conflict('بلوک تغییر کرده است.')
        b['data']['text']=html.escape(x['text'],quote=False);_save_doc(c,u,d,blocks,doc_collab.plain_blocks(blocks))
        return dict(id=d['id'],kind='document',block=x['block'])
    raise ValueError('عملیات نامعتبر است.')
def approve(c,uid,pid,rev,code,selected=None,*,channel='assistant'):
    """Authenticated USER confirmation only, never registered as a model tool."""
    u=actor(c,uid)
    if channel not in ('web','bale','assistant') or not isinstance(code,str) or not re.fullmatch(r'[0-9]{6}',code):raise ValueError('کد تأیید نامعتبر است.')
    c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
    u=actor(c,uid);r=_row(c,u['id'],pid,True)
    if not hmac.compare_digest(r['code'],code):raise PermissionError('کد تأیید نامعتبر است.')
    if r['state']!='pending':return _public(r,False)
    if r['expires']<=now():
        c.execute("UPDATE ai_tool_proposal SET state='expired',decided=%s WHERE id=%s",(now(),r['id']));r['state']='expired';return _public(r,False)
    if type(rev) is not int or rev!=r['rev']:raise Conflict('پیشنهاد تغییر کرده است؛ پیش‌نمایش جدید را بررسی کنید.')
    if u['role'] not in WRITE:raise PermissionError()
    n=len(r['operations'])
    if selected is None:selected=list(range(1,n+1))
    if not isinstance(selected,list) or not selected or len(selected)>n or any(type(i) is not int or not 1<=i<=n for i in selected) or len(set(selected))!=len(selected):raise ValueError('انتخاب عملیات نامعتبر است.')
    selected=sorted(selected);wanted=set(selected)
    for x in r['operations']:
        if x['index'] in wanted and not set(x['depends_on'])<=wanted:raise Conflict('پیش‌نیاز انتخاب نشده است.')
    try:
        # Everything selected is re-derived from live data, current ACL and
        # exact versions BEFORE canonical mutation. A savepoint rolls back every
        # selected operation if any one fails. No remote messages are sent here.
        with c.transaction():
            prepared=_fresh(c,u,r,selected);store.actor(c,u['id'])
            results=[]
            for x in prepared:
                v=_execute(c,u,x,channel);results.append(dict(index=x['index'],status='applied',**v))
    except (Conflict,PermissionError,ValueError,TypeError,KeyError,OverflowError,IntegrityError,Bad,store.Conflict,task_core.TaskError,doc_tree.DocTreeError,doc_collab.MergeError,rel.ConflictError):
        results=[dict(index=i,status='failed') for i in selected]
        state='failed'
    else:state='accepted'
    results+= [dict(index=i,status='skipped') for i in range(1,n+1) if i not in wanted]
    results.sort(key=lambda x:x['index'])
    r=dict(c.execute("UPDATE ai_tool_proposal SET state=%s,selected=%s,result=%s,decided=%s WHERE id=%s RETURNING *",
       (state,Jsonb(selected),Jsonb(results),now(),r['id'])).fetchone())
    _event(c,r,state)
    out=_public(r,False)
    # Only immediate successful confirmation returns created identifiers;
    # later replay returns status only, so revoked ACL cannot expose results.
    if state=='accepted':out['result']=results
    return out
def reject(c,uid,pid,rev,code):
    u=actor(c,uid);c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,));r=_row(c,u['id'],pid,True)
    if not isinstance(code,str) or not hmac.compare_digest(code,r['code']):raise PermissionError()
    if r['state']!='pending':return _public(r,False)
    if type(rev) is not int or rev!=r['rev']:raise Conflict('نسخه پیشنهاد تغییر کرده است.')
    state='expired' if r['expires']<=now() else 'rejected'
    results=[dict(index=i['index'],status='rejected') for i in r['operations']]
    r=dict(c.execute('UPDATE ai_tool_proposal SET state=%s,decided=%s,result=%s WHERE id=%s RETURNING *',(state,now(),Jsonb(results),r['id'])).fetchone());_event(c,r,state)
    return _public(r,False)
def revise(c,uid,pid,rev,code,operations):
    u=actor(c,uid);c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,));r=_row(c,u['id'],pid,True)
    if u['role'] not in WRITE or not isinstance(code,str) or not hmac.compare_digest(code,r['code']):raise PermissionError()
    if r['state']!='pending' or r['expires']<=now() or type(rev) is not int or rev!=r['rev']:raise Conflict('پیشنهاد دیگر قابل اصلاح نیست.')
    prepared=_prepare(c,u,pid,operations)
    if len(_serialize(prepared).encode())>180000:raise ValueError('حجم بیش از حد.')
    _event(c,r,'before_revision')
    r=dict(c.execute('UPDATE ai_tool_proposal SET operations=%s,rev=rev+1,code=%s,expires=%s WHERE id=%s RETURNING *',
       (Jsonb(prepared),_code(c,u['id']),now()+TTL,pid)).fetchone());_event(c,r,'revise')
    return _public(r)
LABELS={'task.create':'ایجاد وظیفه','task.patch':'ویرایش وظیفه','task.status':'تغییر وضعیت','task.delete':'حذف وظیفه','task.comment':'ثبت نظر',
 'reminder.create':'ثبت یادآوری','reminder.cancel':'لغو یادآوری','record.create':'ایجاد رکورد','cell.update':'ویرایش سلول',
 'column.create':'ایجاد ستون','relation.create':'افزودن ارتباط','doc.draft':'ایجاد پیش‌نویس سند','doc.edit_block':'اصلاح پاراگراف'}
FIELD_LABELS={'id':'شناسه','field_id':'شناسه ستون','project_title':'نام پروژه','doc':'سند','title':'عنوان','owner':'مسئول','uid':'شناسه مسئول','project':'پروژه','due':'مهلت','level':'اولویت','state':'وضعیت','body':'توضیحات','text':'متن','description':'توضیح','task':'کار','document':'سند','block':'بلوک','field':'ستون','value':'مقدار','sheet':'کاربرگ','row':'رکورد','status':'وضعیت','source':'مبدأ','target':'مقصد','type':'نوع','parent':'والد','when':'زمان','recipient':'دریافت‌کننده','period':'تکرار','tags':'برچسب'}
def _preview_value(v):
    if v is None or v=='':return '—'
    if isinstance(v,dict):
        hidden={'scope','steps','remind'}
        return '\n'.join(f'  • {FIELD_LABELS.get(k,k)}: {_preview_value(x)}' for k,x in v.items() if k not in hidden)
    if isinstance(v,list):return '، '.join(_preview_value(x) for x in v)
    return str(v)
def preview_text(public):
    if public.get('state')!='pending':return ('اطلاعات پیشنهاد تغییر کرده؛ درخواست جدید بفرستید.' if public.get('state')=='stale' else 'این پیشنهاد دیگر در انتظار تأیید نیست.'),False
    lines=['📋 پیش‌نمایش عملیات','هیچ تغییری اعمال نشده است.']
    for x in public.get('items',[]):
        lines.append(f"{x['index']}. {LABELS.get(x['command'],x['command'])}")
        if x['before'] is not None:lines.append('قبل:\n'+_preview_value(x['before']))
        if x['after'] is not None:lines.append('بعد:\n'+_preview_value(x['after']))
        if x['depends_on']:lines.append('وابسته به: '+', '.join(map(str,x['depends_on'])))
    body='\n\n'.join(lines)
    complete=not public.get('has_more') and len(body)<=3200 and public.get('offset',0)==0
    code=public.get('code','')
    if complete:return body+f'\n\nتا ۱۰ دقیقه بفرستید «تأیید {code}» یا «انصراف {code}». برای انتخاب، شماره عملیات را بعد از کد بنویسید.',True
    return body[:2700]+f'\n\nپیشنهاد {public.get("total",0)} عملیات دارد. برای حفظ جزئیات، در پنل پیشنهادهای دستیار همه مقادیر را بررسی و تأیید کنید. کد: {code}',False
def result_text(out):
    state=out.get('state')
    if state=='accepted':
        applied=[x for x in out.get('result',[]) if x.get('status')=='applied'];return '✅ '+str(len(applied))+' عملیات تأییدشده ثبت شد. موارد انتخاب‌نشده اجرا نشدند.'
    if state=='failed':return 'هیچ‌یک از عملیات انتخاب‌شده ثبت نشد؛ داده، مجوز یا نسخه تغییر کرده است. پیشنهاد جدید لازم است.'
    if state=='rejected':return '❌ پیشنهاد رد شد؛ هیچ تغییری اعمال نشد.'
    if state=='expired':return 'اعتبار پیشنهاد پایان یافت؛ درخواست جدید بفرستید.'
    return 'پیشنهاد در دسترس نیست.'
def route_user_text(c,uid,value,channel='assistant'):
    """Call ONLY on current authenticated user's plain message, never model output.
    Returns None if no exact proposal code matches so existing flow can handle it.
    """
    if not isinstance(value,str):return None
    s=value.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')).strip()
    match=re.fullmatch(r'(تأیید|تایید|انصراف)\s+([0-9]{6})(?:\s+([0-9,،\s]+))?',s)
    if not match:return None
    u=actor(c,uid);code=match[2]
    r=c.execute('SELECT * FROM ai_tool_proposal WHERE uid=%s AND code=%s ORDER BY created DESC LIMIT 1',(u['id'],code)).fetchone()
    if not r:return None
    if c.execute('SELECT 1 FROM ai_plan WHERE uid=%s AND code=%s AND expires>%s',(u['id'],code,now())).fetchone():return 'کد با یک پیشنهاد دیگر مشترک است؛ از فرم تأیید استفاده کنید.'
    if match[1]=='انصراف':
        if match[3]:return 'برای انصراف فقط همان کد را بفرستید.'
        return result_text(reject(c,u['id'],r['id'],r['rev'],code))
    if r['state']!='pending':return result_text(_public(dict(r),False))
    public=get(c,u['id'],r['id'])
    if public.get('state')!='pending':return 'پیشنهاد تغییر کرده یا منقضی شده است؛ درخواست جدید بفرستید.'
    _,complete=preview_text(public)
    if not complete:return 'جزئیات پیشنهاد طولانی است؛ تأیید فقط از پنل پیشنهادها انجام می‌شود.'
    selected=[int(x) for x in re.findall(r'[0-9]+',match[3])] if match[3] else None
    try:return result_text(approve(c,u['id'],r['id'],r['rev'],code,selected,channel=channel))
    except (ValueError,PermissionError):return 'شماره عملیات یا پیش‌نیاز معتبر نیست؛ پیش‌نمایش را بررسی کنید.'
def cancel_pending(c,uid):
    u=actor(c,uid)
    c.execute("UPDATE ai_tool_proposal SET state='rejected',decided=%s WHERE uid=%s AND state='pending'",(now(),u['id']))
