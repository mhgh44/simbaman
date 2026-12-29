"""Additive canonical-task hierarchy, workflow, relationships, and progress.

No task IDs/checklists/canonical rows are migrated. All task writes still use
workspace JSON and its existing projection trigger. The sidecar guard must be
called exactly once from sync.changed BEFORE any notification/rule side effects,
while caller holds workspace FOR UPDATE. Standalone actions serialize with the same workspace row only; they never
request advisory locks (outer legacy routes may already hold them). No commit/emit/network calls here.
"""
import copy,json,re,time,math,uuid
from decimal import Decimal
import task_temporal as temporal
import user_enforce as ue
import task_assignment as assignment
from psycopg.types.json import Jsonb
WRITE={'owner','admin','manager','member'}
MANAGE={'owner','admin','manager'}
ID=re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
SEMANTICS=('برای انجام','در حال انجام','انجام شده')
LIMIT_DEPTH=128
MAX_TASKS=50000
MODES={'manual','subtasks','checklist','time'}
WEIGHTS={'equal','manual','estimate'}

class TaskError(ValueError):
    def __init__(self,status,message):
        super().__init__(message);self.status=status;self.message=message

def require(ok,status=400,message='درخواست نامعتبر است.'):
    if not ok:raise TaskError(status,message)
def ident(v):
    require(isinstance(v,str) and ID.fullmatch(v),400,'شناسه معتبر لازم است.');return v
def pid(v):
    if v is None or v=='':return ''
    v=str(v);require(re.fullmatch(r'[1-9]\d{0,18}',v) and int(v)<=9223372036854775807,400,'پروژه نامعتبر است.');return v
def label(v,n=120):
    require(isinstance(v,str) and 0<len(v.strip())<=n and '\x00' not in v and not any(0xD800<=ord(c)<=0xDFFF for c in v),400,'عنوان نامعتبر است.')
    return v.strip()
def uid(v):
    require(type(v) is int and 1<=v<=9223372036854775807,400,'عضو نامعتبر است.');return v
def now():return int(time.time())

def ensure(db):
    temporal.ensure(db)
    assignment.ensure(db)
    db.execute("""CREATE TABLE IF NOT EXISTS simba_task_workflows(
        project TEXT PRIMARY KEY, rev BIGINT NOT NULL DEFAULT 1,
        statuses JSONB NOT NULL, transitions JSONB, blocked_policy TEXT NOT NULL DEFAULT 'prevent'
          CHECK(blocked_policy IN ('prevent','warn')),
        changed_by BIGINT NOT NULL, changed_at BIGINT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS simba_task_meta(
        task TEXT PRIMARY KEY, project TEXT NOT NULL DEFAULT '', parent TEXT,
        position INTEGER NOT NULL DEFAULT 0 CHECK(position>=0),
        status_id TEXT, status_explicit BOOLEAN NOT NULL DEFAULT FALSE, assigner BIGINT, created_by BIGINT, created_at BIGINT,
        progress_mode TEXT CHECK(progress_mode IN ('manual','subtasks','checklist','time')),
        manual_progress NUMERIC(5,2) CHECK(manual_progress BETWEEN 0 AND 100),
        weight NUMERIC(12,2) DEFAULT 1 CHECK(weight>0),
        weight_mode TEXT NOT NULL DEFAULT 'equal' CHECK(weight_mode IN ('equal','manual','estimate')),
        deleted BOOLEAN NOT NULL DEFAULT FALSE, changed_at BIGINT NOT NULL,
        CHECK(parent IS NULL OR parent<>task))""")
    db.execute('ALTER TABLE simba_task_meta ADD COLUMN IF NOT EXISTS status_explicit BOOLEAN NOT NULL DEFAULT FALSE')
    db.execute("CREATE INDEX IF NOT EXISTS simba_task_parent ON simba_task_meta(project,parent,position) WHERE NOT deleted")
    db.execute("CREATE INDEX IF NOT EXISTS simba_task_status ON simba_task_meta(project,status_id) WHERE NOT deleted")
    db.execute("""CREATE TABLE IF NOT EXISTS simba_task_relations(
        project TEXT NOT NULL, source TEXT NOT NULL, target TEXT NOT NULL,
        kind TEXT NOT NULL CHECK(kind IN ('blocks','related')),
        created_by BIGINT NOT NULL, created_at BIGINT NOT NULL,
        PRIMARY KEY(project,source,target,kind),CHECK(source<>target),
        CHECK(kind<>'related' OR source<target))""")
    db.execute("CREATE INDEX IF NOT EXISTS simba_task_relation_target ON simba_task_relations(project,target,kind)")
    db.execute("""CREATE TABLE IF NOT EXISTS simba_task_people(
        task TEXT NOT NULL, project TEXT NOT NULL, uid BIGINT NOT NULL,
        kind TEXT NOT NULL CHECK(kind IN ('collaborator','follower')),
        added_by BIGINT NOT NULL, added_at BIGINT NOT NULL,
        PRIMARY KEY(task,uid,kind))""")
    db.execute("CREATE INDEX IF NOT EXISTS simba_task_people_uid ON simba_task_people(uid,kind,project)")

def actor(db,u):
    v=u.get('id') if isinstance(u,dict) else u
    r=db.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1',(uid(v),)).fetchone()
    require(r,403,'دسترسی ندارید.');return dict(r)
def projects(db,u):
    return {str(r['id']):dict(r) for r in db.execute("""SELECT id,title,restricted,created_by FROM projects p
        WHERE NOT restricted OR %s IN ('owner','admin') OR EXISTS(
        SELECT 1 FROM project_members WHERE project=p.id AND uid=%s)""",(u['role'],u['id']))}
def allowed_projects(db,u):return set(projects(db,u))|{''}
def _project(t):return str(t.get('project') or '')
def scope(db,u,task,write=False):
    """Authenticated exact canonical payload; no inaccessible title disclosure."""
    a=actor(db,u);tid=ident(task.get('id') if isinstance(task,dict) else task)
    r=db.execute("SELECT payload FROM entities WHERE kind='tasks' AND id=%s",(tid,)).fetchone()
    require(r,404,'کار پیدا نشد.');t=r['payload']
    require(_project(t) in allowed_projects(db,a),404,'کار پیدا نشد.')
    require(a['role']!='guest' or t.get('uid')==a['id'],404,'کار پیدا نشد.')
    require(not write or a['role'] in WRITE,403,'مجوز ویرایش ندارید.')
    if ue.engaged(db,a):require(ue.task_payload(db,a,t,'edit' if write else 'view'),403,'دسترسی ندارید.')
    return t

def _member(db,project,person,guest=False):
    person=uid(person)
    r=db.execute("""SELECT id,name,role FROM users u WHERE id=%s AND active=1 AND
        (%s OR role<>'guest') AND (%s='' OR EXISTS(SELECT 1 FROM projects p WHERE p.id::text=%s
        AND (NOT p.restricted OR (u.role<>'guest' AND (u.role IN ('owner','admin') OR EXISTS(
        SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=u.id))))))""",
        (person,guest,project,project)).fetchone()
    return dict(r) if r else None

def default_workflow(project):
    return dict(project=project,rev=0,blocked_policy='prevent',transitions=None,statuses=[
       dict(id='todo',name=SEMANTICS[0],semantic=0,color='#8792a8',default=True,allow_create=True,description=''),
       dict(id='doing',name=SEMANTICS[1],semantic=1,color='#f4b52e',default=True,allow_create=True,description=''),
       dict(id='done',name=SEMANTICS[2],semantic=2,color='#1d7044',default=True,allow_create=True,description='')])
def workflow(db,project):
    r=db.execute('SELECT project,rev,statuses,transitions,blocked_policy FROM simba_task_workflows WHERE project=%s',(project,)).fetchone()
    return dict(r) if r else default_workflow(project)
def _status_map(w):return {x['id']:x for x in w['statuses']}
def _default(w,semantic):
    for x in w['statuses']:
        if x['semantic']==semantic and x['default']:return x['id']
    raise TaskError(409,'گردش کار ناسازگار است.')
def _status(w,t,m=None):
    if m and m.get('status_explicit') and m.get('project')==_project(t) and m.get('status_id') in _status_map(w):
        s=_status_map(w)[m['status_id']]
        if s['semantic']==t['state']:return s['id']
    return _default(w,t['state'])
def _transition(w,old,new,role):
    if old==new:return
    if w['transitions'] is None:return
    require(any(x['from']==old and x['to']==new and (x.get('roles') is None or role in x['roles']) for x in w['transitions']),409,'این تغییر وضعیت در گردش کار مجاز نیست.')
def _validate_workflow(project,d):
    st=d.get('statuses');require(isinstance(st,list) and 3<=len(st)<=30,400,'حداقل یک وضعیت در هر گروه لازم است.')
    out=[];seen=set();names=set()
    for x in st:
        require(isinstance(x,dict),400);sid=ident(x.get('id') or uuid.uuid4().hex)
        name=label(x.get('name',x.get('label')));sem=x.get('semantic')
        require(type(sem) is int and sem in (0,1,2),400,'گروه وضعیت نامعتبر است.')
        color=x.get('color',['#8792a8','#f4b52e','#1d7044'][sem]);require(isinstance(color,str) and re.fullmatch(r'#[0-9A-Fa-f]{6}',color),400,'رنگ وضعیت نامعتبر است.')
        require(sid not in seen and name not in names,400,'شناسه یا عنوان وضعیت تکراری است.')
        de=x.get('default',False);ac=x.get('allow_create',True)
        require(type(de) is bool and type(ac) is bool,400)
        description=x.get('description','')
        require(isinstance(description,str) and len(description.strip())<=500 and '\x00' not in description and not any(0xD800<=ord(c)<=0xDFFF for c in description),400,'توضیحات وضعیت نامعتبر است.')
        out.append(dict(id=sid,name=name,semantic=sem,color=color,default=de,allow_create=ac,description=description.strip()));seen.add(sid);names.add(name)
    for sem in (0,1,2):
        group=[x for x in out if x['semantic']==sem];require(group,400,'هر سه گروه وضعیت باید موجود باشند.')
        defaults=[x for x in group if x['default']];require(len(defaults)<=1,400,'هر گروه فقط یک وضعیت پیش‌فرض دارد.')
        if not defaults:group[0]['default']=True
    require(any(x['semantic']==0 and x['allow_create'] for x in out),400,'یک وضعیت آغازین قابل ایجاد لازم است.')
    edges=d.get('transitions')
    if edges is not None:
        require(isinstance(edges,list) and len(edges)<=900,400,'قواعد انتقال نامعتبرند.')
        norm=[];used=set()
        for e in edges:
            require(isinstance(e,dict) and e.get('from') in seen and e.get('to') in seen and e['from']!=e['to'],400,'انتقال نامعتبر است.')
            pair=(e['from'],e['to']);require(pair not in used,400,'انتقال تکراری است.');used.add(pair)
            roles=e.get('roles')
            if roles is not None:require(isinstance(roles,list) and bool(roles) and len(roles)==len(set(roles)) and all(r in WRITE for r in roles),400,'نقش انتقال نامعتبر است.')
            norm.append(dict(**{'from':e['from'],'to':e['to'],'roles':roles}))
        edges=norm
    policy=d.get('blocked_policy','prevent');require(policy in ('prevent','warn'),400,'سیاست انسداد نامعتبر است.')
    return dict(project=project,statuses=out,transitions=edges,blocked_policy=policy)

def _meta(db,tasks=None):
    if tasks is None:rows=db.execute('SELECT * FROM simba_task_meta')
    else:rows=db.execute('SELECT * FROM simba_task_meta WHERE task=ANY(%s)',(list(tasks),))
    return {r['task']:dict(r) for r in rows}
def _mdefault(t,actor_id=None,created=False):
    return dict(task=t['id'],project=_project(t),parent=None,position=0,status_id=None,status_explicit=False,assigner=None,
        created_by=actor_id if created else None,created_at=now() if created else None,progress_mode=None,
        manual_progress=None,weight=Decimal(1),weight_mode='equal',deleted=False,changed_at=now())
def _putmeta(db,m):
    db.execute("""INSERT INTO simba_task_meta(task,project,parent,position,status_id,status_explicit,assigner,created_by,created_at,
       progress_mode,manual_progress,weight,weight_mode,deleted,changed_at)
       VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
       ON CONFLICT(task) DO UPDATE SET project=excluded.project,parent=excluded.parent,position=excluded.position,
       status_id=excluded.status_id,status_explicit=excluded.status_explicit,assigner=excluded.assigner,progress_mode=excluded.progress_mode,
       manual_progress=excluded.manual_progress,weight=excluded.weight,weight_mode=excluded.weight_mode,
       deleted=excluded.deleted,changed_at=excluded.changed_at""",
       tuple(m.get(k) for k in ('task','project','parent','position','status_id','status_explicit','assigner','created_by','created_at',
       'progress_mode','manual_progress','weight','weight_mode','deleted','changed_at')))
def _map(obj):
    rows=obj.get('tasks',[]);require(isinstance(rows,list) and len(rows)<=MAX_TASKS,400,'تعداد کارها بیش از اندازه است.')
    d={}
    for t in rows:
        require(isinstance(t,dict),400);tid=ident(t.get('id'))
        require(tid not in d and type(t.get('state')) is int and t['state'] in (0,1,2),400,'وضعیت یا شناسه کار نامعتبر است.')
        d[tid]=t
    return d
def _edges(db,projects_=None):
    q="SELECT project,source,target,kind FROM simba_task_relations"
    rows=db.execute(q+" WHERE project=ANY(%s)",(list(projects_),)) if projects_ is not None else db.execute(q)
    return [dict(x) for x in rows]+temporal.edges(db,projects_)
def _people(db,ids):
    out={}
    for r in db.execute("SELECT task,project,uid,kind FROM simba_task_people WHERE task=ANY(%s)",(list(ids),)):
        out.setdefault(r['task'],[]).append(dict(r))
    return out
def _parent_for(m,tasks,meta):
    if not m or m.get('deleted') or not m.get('parent'):return None
    t=tasks.get(m['task']);p=tasks.get(m['parent'])
    return p['id'] if t and p and _project(t)==_project(p)==m['project'] else None
def _children(tasks,meta):
    ch={}
    for t in tasks.values():
        p=_parent_for(meta.get(t['id']),tasks,meta)
        if p:ch.setdefault(p,[]).append(t['id'])
    for p in ch:ch[p].sort(key=lambda i:(meta.get(i,{}).get('position',0),i))
    return ch
def _check_parent(tasks,meta,task,parent):
    if parent is None:return
    require(parent in tasks and parent!=task and _project(tasks[parent])==_project(tasks[task]),409,'والد باید کار دیگری در همان پروژه باشد.')
    seen={task};cur=parent;depth=0
    while cur:
        require(cur not in seen,409,'انتقال حلقه ایجاد می‌کند.')
        seen.add(cur);depth+=1;require(depth<LIMIT_DEPTH,409,'عمق درخت بیش از اندازه است.')
        cur=_parent_for(meta.get(cur),tasks,meta)
    stack=[(task,0)];ch=_children(tasks,meta);seen=set()
    while stack:
        x,n=stack.pop()
        require(x not in seen and depth+n<LIMIT_DEPTH,409,'عمق یا حلقه نامعتبر است.');seen.add(x)
        stack.extend((k,n+1) for k in ch.get(x,[]))
def _blocks(edges,tasks,tid):
    return [e['source'] for e in edges if e['kind']=='blocks' and e['target']==tid and e['source'] in tasks and tid in tasks and
        e['project']==_project(tasks[tid])==_project(tasks[e['source']]) and tasks[e['source']]['state']!=2]
def _cycle(edges,source,target,project):
    graph={}
    for e in edges:
        if temporal.directed(e) and e['project']==project:graph.setdefault(e['source'],[]).append(e['target'])
    todo=[target];seen=set()
    while todo:
        n=todo.pop()
        if n==source:return True
        if n not in seen:seen.add(n);todo.extend(graph.get(n,[]))
        require(len(seen)<=MAX_TASKS,400,'شبکه وابستگی بیش از اندازه است.')
    return False

def guard_workspace_change(db,old,new,actor_id,task_statuses=None,audit=None,channel='unknown'):
    """Unified legacy+explicit guard and sidecar update, same caller transaction.

    Caller already holds canonical workspace row FOR UPDATE. No advisory lock here
    (legacy flow may have row lock before reaching sync.changed). Must run before
    push/event/rules. For explicit same-semantic status change pass task_statuses.
    """
    explicit=task_statuses or {}
    if old.get('tasks')==new.get('tasks') and not explicit:return {'changed':[],'warnings':[]}
    before,after=_map(old),_map(new)
    require(isinstance(explicit,dict) and set(explicit)<=set(after),400,'وضعیت صریح نامعتبر است.')
    changed={i for i in set(before)|set(after) if before.get(i)!=after.get(i)}|set(explicit)
    if not changed:return {'changed':[],'warnings':[]}
    # Assignment configuration and mutations serialize on the same row.
    db.execute('SELECT id FROM workspace WHERE id=1 FOR UPDATE')
    a=actor(db,actor_id);require(a['role'] in WRITE,403,'مجوز ویرایش ندارید.')
    allowed=allowed_projects(db,a);meta=_meta(db,set(before)|set(after));edges=_edges(db)
    children=_children(before,meta);persons=_people(db,changed);wf={};pending=[];moves=[];warnings=[];audits=[]
    private={str(x['id']) for x in db.execute('SELECT id FROM projects WHERE restricted')}
    linked_projects={k:{x['id']:_project(x) for x in new.get(k,[])} for k in ('docs','sheets')}
    def getwf(proj):
        if proj not in wf:wf[proj]=workflow(db,proj)
        return wf[proj]
    for tid in sorted(changed):
        prev,t=before.get(tid),after.get(tid);m=meta.get(tid)
        if ue.engaged(db,a):
            if channel=='automation':require(ue.task_payload(db,a,prev or t,'execute'),403,'مجوز اجرای خودکار ندارید.')
            if not prev and t.get('uid') not in (None,a['id']):require(ue.task_payload(db,a,t,'assign'),403,'مجوز تعیین مسئول ندارید.')
            if prev and not t:require(ue.task_payload(db,a,prev,'delete'),403,'دسترسی ندارید.')
            elif not prev:require(ue.task_payload(db,a,t,'create'),403,'دسترسی ندارید.')
            else:
                require(ue.task_payload(db,a,prev,'edit') and ue.task_payload(db,a,t,'edit'),403,'دسترسی ندارید.')
                if prev.get('state')!=t.get('state') or tid in explicit:require(ue.task_payload(db,a,prev,'status'),403,'دسترسی ندارید.')
                if prev.get('uid')!=t.get('uid'):require(ue.task_payload(db,a,prev,'assign'),403,'دسترسی ندارید.')

        if prev:require(_project(prev) in allowed,403,'مجوز تغییر کار ندارید.')
        if not t:
            require(a['role'] in MANAGE,403,'مجوز حذف ندارید.')
            linked=_parent_for(m,before,meta) or children.get(tid) or any(tid in (e['source'],e['target']) for e in edges)
            require(not linked,409,'ابتدا زیرکارها و وابستگی‌ها را جدا کنید؛ هیچ مورد دیگری حذف نمی‌شود.')
            m=dict(m or _mdefault(prev));m.update(deleted=True,parent=None,changed_at=now());pending.append(m);continue
        project=_project(t);require(project in allowed,403,'به پروژه دسترسی ندارید.')
        require(not m or not m['deleted'],409,'شناسه یک کار حذف‌شده قابل استفاده مجدد نیست.')
        if not prev or prev.get('uid')!=t.get('uid') or project!=_project(prev):
            require(assignment.allows(db,a,t.get('uid'),project,create=not prev,change=bool(prev),current=prev.get('uid') if prev else None),403,'مجوز ایجاد یا تعیین مسئول را ندارید.')
        if prev and project!=_project(prev):
            require(not _parent_for(m,before,meta) and not children.get(tid) and not any(tid in (e['source'],e['target']) for e in edges),
                    409,'برای تغییر پروژه ابتدا والد، زیرکارها و وابستگی‌ها را جدا کنید.')
            for p in persons.get(tid,[]):require(_member(db,project,p['uid']),409,'عضو همکار یا دنبال‌کننده به پروژه مقصد دسترسی ندارد.')
            moves.append((project,tid))
        for key in ('doc','sheet'):
            if ue.engaged(db,a) and t.get(key) and (not prev or prev.get(key)!=t.get(key)):
                require((ue.document if key=='doc' else ue.sheet)(db,a,t[key]),403,'به پیوند دسترسی ندارید.')
            dest=linked_projects[key+'s'].get(t.get(key))
            require(dest is None or dest==project or dest not in private and project not in private,403,'پیوند خصوصی بین پروژه‌ها مجاز نیست.')
        w=getwf(project);oldwf=getwf(_project(prev)) if prev else None
        if prev and m and m.get('status_explicit') and m.get('project')==_project(prev) and oldwf['rev']>0:
            previous=_status_map(oldwf).get(m.get('status_id'))
            require(previous and previous['semantic']==prev['state'],409,'وضعیت اختصاصی کار با گردش فعلی ناسازگار است.')
        current=_status(oldwf,prev,m) if prev else None
        target=explicit.get(tid)
        if target is not None:
            require(isinstance(target,str) and target in _status_map(w) and _status_map(w)[target]['semantic']==t['state'],400,'وضعیت با گروه کار سازگار نیست.')
        elif prev and _project(prev)==project and t['state']==prev['state']:
            target=current
        else:target=_default(w,t['state'])
        if prev and project==_project(prev):_transition(w,current,target,a['role'])
        if not prev:require(_status_map(w)[target]['allow_create'],409,'ایجاد مستقیم در این وضعیت مجاز نیست.')
        if (not prev or t['state']!=prev['state'] or target!=current) and t['state'] in (1,2):
            blockers=list(dict.fromkeys(_blocks(edges,after,tid)+temporal.blockers(edges,after,tid,t['state'])))
            if blockers:
                require(w['blocked_policy']!='prevent',409,'ابتدا کارهای مسدودکننده را تکمیل کنید.')
                warnings.append(dict(id=tid,blocked_by=blockers))
        if t.get('uid') is not None and (not prev or t.get('uid')!=prev.get('uid') or project!=_project(prev) or t.get('owner')!=prev.get('owner')):
            person=_member(db,project,t['uid'],guest=True);require(person,403,'مسئول به پروژه دسترسی ندارد.')
            if not prev or (t.get('uid'),t.get('owner'))!=(prev.get('uid'),prev.get('owner')):t['owner']=person['name']
        if t.get('uid') is None and (not prev or prev.get('uid') is not None or t.get('owner')!=prev.get('owner')):t['owner']=''
        m=dict(m or _mdefault(t,a['id'],created=prev is None))
        old_assigner=m.get('assigner')
        was_explicit=m.get('status_explicit',False)
        selected=tid in explicit or bool(prev and _project(prev)==project and t['state']==prev['state'] and was_explicit)
        m.update(project=project,status_id=target,status_explicit=selected,changed_at=now())
        if not prev or t.get('uid')!=prev.get('uid'):
            m['assigner']=a['id'] if t.get('uid') is not None else None
        if prev and project!=_project(prev):m['parent']=None
        if audit:
            fields={}
            if current!=target or was_explicit!=selected:fields['workflow_status']={'before':current,'after':target}
            if old_assigner!=m.get('assigner'):fields['assigner']={'before':old_assigner,'after':m.get('assigner')}
            if fields:audits.append((tid,_project(prev) if prev else None,project,fields))
        pending.append(m)
    # No sidecar changes before all validations succeed.
    for m in pending:_putmeta(db,m)
    for project,tid in moves:db.execute('UPDATE simba_task_people SET project=%s WHERE task=%s',(project,tid))
    if audit:
        for tid,oldp,newp,fields in audits:audit(db,tid,oldp,newp,a['id'],channel,'task_status',fields)
    return {'changed':sorted(changed),'warnings':warnings}

def _percent(v):
    require(type(v) in (int,float) and 0<=v<=100 and math.isfinite(v),400,'پیشرفت باید بین صفر و صد باشد.')
    return Decimal(str(v)).quantize(Decimal('.01'))
def _weight(v):
    require(type(v) in (int,float) and .01<=v<=100000000 and math.isfinite(v),400,'وزن نامعتبر است.')
    return Decimal(str(v)).quantize(Decimal('.01'))
def _time_provider(db,t,provider):
    if provider is None:
        try:
            from task_schedule import totals
            provider=totals
        except ImportError:return None
    x=provider(db,t['id'])
    if not isinstance(x,dict) or any(type(x.get(k)) is not int or x[k]<0 for k in ('estimate_seconds','total_seconds')):return None
    return x
def _progress(db,tid,tasks,meta,ch,provider,cache,active):
    if tid in cache:return cache[tid]
    if tid in active or len(active)>=LIMIT_DEPTH:return dict(mode='subtasks',value=None,reason='cycle')
    active.add(tid);t=tasks[tid];m=meta.get(tid,{})
    mode=m.get('progress_mode') or 'status';out=dict(mode=mode,value=None,reason=None)
    if mode=='manual':
        if m.get('manual_progress') is not None:out['value']=float(m['manual_progress'])
        else:out['reason']='manual_unset'
    elif mode=='checklist':
        rows=[l for l in (t.get('steps') or '').split('\n') if l.strip()]
        done=sum(bool(re.match(r'^\[x\]',l)) for l in rows)
        out.update(done=done,total=len(rows))
        if rows:out['value']=round(100*done/len(rows),2)
        else:out['reason']='no_checklist'
    elif mode=='time':
        x=_time_provider(db,t,provider)
        if not x:out['reason']='time_unavailable'
        else:
            out.update(x);est=x['estimate_seconds']
            if est:
                out.update(value=round(min(100,100*x['total_seconds']/est),2),over_estimate=x['total_seconds']>est)
            else:out['reason']='no_estimate'
    elif mode=='subtasks':
        kids=ch.get(tid,[]);weighted=[];weight_mode=m.get('weight_mode','equal')
        out.update(total=len(kids),done=sum(tasks[x]['state']==2 for x in kids),weight_mode=weight_mode)
        for k in kids:
            p=_progress(db,k,tasks,meta,ch,provider,cache,active)
            value=p['value']
            if value is None:
                # A child with no explicitly calculated value contributes
                # completion only; do not infer 50% merely from "doing".
                value=100 if tasks[k]['state']==2 else 0
            if weight_mode=='estimate':
                q=_time_provider(db,tasks[k],provider);w=q['estimate_seconds'] if q else 0
                if not w:out['reason']='missing_child_estimate';weighted=[];break
            elif weight_mode=='manual':w=float(meta.get(k,{}).get('weight') or 1)
            else:w=1
            if not math.isfinite(w) or w<=0:out['reason']='invalid_weight';weighted=[];break
            weighted.append((value,w))
        den=sum(w for _,w in weighted)
        if den:out['value']=round(sum(v*w for v,w in weighted)/den,2)
        elif not out['reason']:out['reason']='no_subtasks'
    else:
        if t['state']==2:out['value']=100
        else:out['reason']='not_measured'
    active.remove(tid);cache[tid]=out;return out

def _task_set(db,allowed):
    return {r['id']:r['payload'] for r in db.execute("""SELECT id,payload FROM entities
        WHERE kind='tasks' AND coalesce(payload->>'project','')=ANY(%s) ORDER BY position""",(list(allowed),))}
def get(db,u,project=None,task_id=None,time_totals=None):
    a=actor(db,u);authorized=projects(db,a);allowed=set(authorized)|{''}
    if task_id is not None:
        t=scope(db,a,task_id);project=_project(t)
    if project is not None:
        project=pid(project);require(project in allowed,403,'به پروژه دسترسی ندارید.');allowed={project}
    tasks=_task_set(db,allowed);require(len(tasks)<=MAX_TASKS,400,'تعداد کارها بیش از اندازه است.')
    protected=ue.engaged(db,a)
    if protected:tasks={i:t for i,t in tasks.items() if ue.task_payload(db,a,t)}
    if a['role']=='guest':
        return dict(tasks=[dict(id=t['id'],title=t['title'],semantic=t['state'],status_label=SEMANTICS[t['state']],
           project='',editable=False) for t in tasks.values() if t.get('uid')==a['id'] and (not task_id or t['id']==task_id)],workflows=[])
    meta=_meta(db,tasks);ch=_children(tasks,meta);edges=_edges(db,allowed);persons=_people(db,tasks)
    planned=temporal.plans(db,edges,tasks)
    if protected:allowed={p for p in allowed if ue.project(db,a,p)}|{_project(t) for t in tasks.values()}
    wf={p:workflow(db,p) for p in allowed};cache={};out=[];edge_index={};member_cache={}
    for e in edges:
        source,target=e['source'],e['target']
        if source in tasks and target in tasks and e['project']==_project(tasks[source])==_project(tasks[target]):
            edge_index.setdefault(source,[]).append(e);edge_index.setdefault(target,[]).append(e)
    def person(project,who):
        key=(project,who)
        if key not in member_cache:member_cache[key]=_member(db,project,who)
        return member_cache[key]
    for tid,t in tasks.items():
        if task_id and tid!=task_id:continue
        p=_project(t);m=meta.get(tid,{})
        sid=_status(wf[p],t,m);st=_status_map(wf[p])[sid]
        relations=edge_index.get(tid,[])
        blocked=[e['source'] for e in relations if e['kind']=='blocks' and e['target']==tid and tasks[e['source']]['state']!=2]
        temporal_rows=[temporal.describe(e,tasks,planned) for e in relations if temporal.valid(e,tasks)]
        start_blocked=temporal.blockers(relations,tasks,tid,1);finish_blocked=temporal.blockers(relations,tasks,tid,2)
        blocked=list(dict.fromkeys(blocked+start_blocked))
        people={'collaborator':[],'follower':[]}
        for x in persons.get(tid,[]):
            if x['project']==p:
                member=person(p,x['uid'])
                if member:people[x['kind']].append({'id':member['id'],'name':member['name']})
        assigner=person(p,m['assigner']) if m.get('assigner') else None
        out.append(dict(id=tid,title=t['title'],project=p,semantic=t['state'],workflow_status=sid,status_label=st['name'],
            status_color=st['color'],parent=_parent_for(m,tasks,meta),children=ch.get(tid,[]),position=m.get('position',0),
            blocked=bool(blocked),blocked_by=blocked,blockers=[e['source'] for e in relations if e['kind']=='blocks' and e['target']==tid],
            blocks=[e['target'] for e in relations if e['kind']=='blocks' and e['source']==tid],
            temporal_relations=temporal_rows,temporal_blocked_by_start=list(dict.fromkeys(start_blocked)),temporal_blocked_by_finish=list(dict.fromkeys(finish_blocked)),
            related=[e['target'] if e['source']==tid else e['source'] for e in relations if e['kind']=='related'],
            assignee=t.get('uid'),assigner={'id':assigner['id'],'name':assigner['name']} if assigner else None,
            created_by=m.get('created_by'),created_at=m.get('created_at'),collaborators=people['collaborator'],followers=people['follower'],
            progress={'mode':m.get('progress_mode'),'value':None,'reason':'not_measured'} if protected and m.get('progress_mode')=='subtasks' else _progress(db,tid,tasks,meta,ch,time_totals,cache,set()),weight=float(m.get('weight') or 1),
            weight_mode=m.get('weight_mode','equal'),editable=a['role'] in WRITE))
    return dict(tasks=out,workflows=[wf[p] for p in sorted(wf)],rev=db.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev'])

def _place_parent(db,tasks,meta,tid,parent,position):
    t=tasks[tid];old=_parent_for(meta.get(tid),tasks,meta)
    if parent is not None:_check_parent(tasks,meta,tid,parent)
    def siblings(p):
        return sorted([i for i,x in tasks.items() if i!=tid and _project(x)==_project(t)
            and _parent_for(meta.get(i),tasks,meta)==p],key=lambda i:(meta.get(i,{}).get('position',0),i))
    if parent is None:
        require(position is None or type(position) is int and position==0,400,'ترتیب کارهای اصلی در فهرست اصلی تنظیم می‌شود.')
        m=dict(meta.get(tid) or _mdefault(t));m.update(parent=None,position=0,changed_at=now());_putmeta(db,m)
        if old is not None:
            for i,k in enumerate(siblings(old)):
                m=dict(meta.get(k) or _mdefault(tasks[k]))
                if m['position']!=i:m.update(position=i,changed_at=now());_putmeta(db,m)
        return 0
    dest=siblings(parent)
    if position is None:position=len(dest)
    require(type(position) is int and 0<=position<=len(dest),400,'موقعیت نامعتبر است.')
    dest.insert(position,tid)
    for i,k in enumerate(dest):
        m=dict(meta.get(k) or _mdefault(tasks[k]))
        if k==tid or m['position']!=i:
            m.update(parent=parent,position=i,changed_at=now());_putmeta(db,m)
    if old is not None and old!=parent:
        for i,k in enumerate(siblings(old)):
            # Exclude moved ID; other task records untouched.
            m=dict(meta.get(k) or _mdefault(tasks[k]))
            if m['position']!=i:m.update(position=i,changed_at=now());_putmeta(db,m)
    return position

def _bump(db,rev):
    db.execute('UPDATE workspace SET rev=rev+1 WHERE id=1');return rev+1

def _audit(audit,db,tid,project,a,channel,kind,changes):
    if audit and changes:audit(db,tid,project,project,a['id'],channel,kind,changes)

def _commit(db,old,new,a,rev,changed,explicit=None,audit=None,channel='web'):
    if changed:
        # Adapter must accept keyword task_statuses and call guard exactly once.
        result=changed(db,old,new,a['id'],task_statuses=explicit,channel=channel)
    else:result=guard_workspace_change(db,old,new,a['id'],explicit,audit=audit,channel=channel)
    if old!=new:
        from arc import store
        rev=store.apply(db,old,new)
    elif explicit:rev=_bump(db,rev)
    return dict(rev=rev,warnings=result.get('warnings',[]) if isinstance(result,dict) else [])

def action(db,u,d,changed=None,time_totals=None,audit=None,channel='web'):
    """Explicit write API; caller commits/rolls back, never auto-commits."""
    require(isinstance(d,dict) and isinstance(d.get('op'),str),400)
    a=actor(db,u);op=d['op'];require(a['role']!='guest',403,'دسترسی ندارید.')
    require(a['role'] in WRITE or op=='follow',403,'مجوز ویرایش ندارید.')
    # Do NOT acquire advisory 735126 here. A template or recurrence caller
    # may already hold workspace; legacy HTTP can hold advisory while waiting
    # for workspace. Asking for advisory after the row would invert lock order.
    # This row lock alone serializes every canonical/sidecar task mutation.
    row=db.execute('SELECT rev,body FROM arc_workspace WHERE id=1 FOR UPDATE').fetchone()
    require(row,409,'فضای کاری آماده نیست.')
    old=json.loads(row['body']);rev=row['rev'];tasks=_map(old)
    if 'rev' in d:require(type(d['rev']) is int and d['rev']==rev,409,'فضای کاری تغییر کرده؛ دوباره بارگیری کنید.')
    allowed=projects(db,a)
    if op=='workflow_set':
        p=pid(d.get('project'));require(p=='' or p in allowed,403,'به پروژه دسترسی ندارید.')
        require(a['role'] in ('owner','admin') or p and a['role']=='manager' and allowed[p]['created_by']==a['id'],403,'مجوز مدیریت گردش کار ندارید.')
        prior=workflow(db,p);require(type(d.get('expected_rev')) is int and d['expected_rev']==prior['rev'],409,'گردش کار تغییر کرده است.')
        w=_validate_workflow(p,d);previous=_status_map(prior);newmap=_status_map(w)
        allmeta=_meta(db,tasks)
        for t in tasks.values():
            if _project(t)!=p:continue
            # Explicitly selected custom statuses cannot disappear/change group.
            m=allmeta.get(t['id'])
            if m and m.get('status_explicit') and m.get('project')==p and m.get('status_id') in previous:
                s=m['status_id'];require(s in newmap and newmap[s]['semantic']==previous[s]['semantic'],409,'ابتدا کارهای دارای وضعیت حذف‌شونده را منتقل کنید.')
        nr=prior['rev']+1
        db.execute("""INSERT INTO simba_task_workflows(project,rev,statuses,transitions,blocked_policy,changed_by,changed_at)
          VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(project) DO UPDATE SET rev=excluded.rev,statuses=excluded.statuses,
          transitions=excluded.transitions,blocked_policy=excluded.blocked_policy,changed_by=excluded.changed_by,changed_at=excluded.changed_at""",
          (p,nr,Jsonb(w['statuses']),Jsonb(w['transitions']) if w['transitions'] is not None else None,w['blocked_policy'],a['id'],now()))
        return {'workflow':dict(w,rev=nr),'rev':_bump(db,rev)}
    tid=ident(d.get('id'));t=scope(db,a,tid,write=op!='follow')
    require(tid in tasks and tasks[tid]==t,409,'کار تغییر کرده است.')
    p=_project(t);meta=_meta(db,tasks);m=dict(meta.get(tid) or _mdefault(t))
    if op in ('parent_set','parent_move','detach'):
        parent=None if op=='detach' else d.get('parent')
        if parent is not None and parent!='':
            px=scope(db,a,ident(parent),True);require(_project(px)==p,409,'والد باید در همان پروژه باشد.')
        else:parent=None
        oldparent=_parent_for(m,tasks,meta);oldpos=m.get('position',0)
        pos=_place_parent(db,tasks,meta,tid,parent,d.get('position'))
        _audit(audit,db,tid,p,a,channel,'task_parent',{'parent':{'before':oldparent,'after':parent},'position':{'before':oldpos,'after':pos}})
        return dict(id=tid,parent=parent,position=pos,rev=_bump(db,rev))
    if op in ('temporal_add','temporal_update','temporal_remove'):
        relations=_edges(db,[p])
        if op=='temporal_add':target=ident(d.get('target'))
        else:
            rid=ident(d.get('relation_id'))
            existing=next((e for e in relations if e.get('id')==rid and e['source']==tid and e['project']==p),None)
            require(existing is not None,404,'وابستگی زمانی در دسترس نیست.')
            target=existing['target']
        other=scope(db,a,target,True)
        require(target!=tid and _project(other)==p,409,'وابستگی باید به کار دیگری در همان پروژه باشد.')
        was,present=temporal.mutate(db,op,d,p,tid,target,a['id'],now(),relations,_cycle,require,ident)
        if was!=present:
            changes={'relation':{'before':was,'after':present}}
            for endpoint in (tid,target):_audit(audit,db,endpoint,p,a,channel,'task_temporal_dependency',changes)
            rev=_bump(db,rev)
        result=temporal.describe(present,tasks,temporal.plans(db,[present],tasks)) if present else None
        return dict(id=tid,relation_id=(present or was)['id'],relation=result,rev=rev)
    if op in ('dependency_add','dependency_remove'):
        target=ident(d.get('target'));other=scope(db,a,target,True)
        require(target!=tid and _project(other)==p,409,'وابستگی باید به کار دیگری در همان پروژه باشد.')
        kind=d.get('kind','blocks');require(kind in ('blocks','blocked_by','related'),400,'نوع ارتباط نامعتبر است.')
        src,dst=tid,target
        if kind=='blocked_by':src,dst=target,tid;kind='blocks'
        if kind=='related':src,dst=sorted((src,dst))
        edges=_edges(db,[p]);was=any(e['source']==src and e['target']==dst and e['kind']==kind for e in edges)
        if op=='dependency_add':
            require(kind!='blocks' or not _cycle(edges,src,dst,p),409,'وابستگی حلقه ایجاد می‌کند.')
            db.execute("INSERT INTO simba_task_relations(project,source,target,kind,created_by,created_at) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",(p,src,dst,kind,a['id'],now()))
        else:db.execute("DELETE FROM simba_task_relations WHERE project=%s AND source=%s AND target=%s AND kind=%s",(p,src,dst,kind))
        present=op=='dependency_add'
        if present!=was:
            relation=dict(source=src,target=dst,kind=kind)
            _audit(audit,db,tid,p,a,channel,'task_dependency',{'relation':{'before':relation if was else None,'after':relation if present else None}})
            rev=_bump(db,rev)
        return dict(id=tid,source=src,target=dst,kind=kind,rev=rev)
    if op=='status_set':
        w=workflow(db,p);target=ident(d.get('status'));require(target in _status_map(w),400,'وضعیت نامعتبر است.')
        new=copy.deepcopy(old);nx=_map(new)[tid];nx['state']=_status_map(w)[target]['semantic']
        result=_commit(db,old,new,a,rev,changed,{tid:target},audit=audit,channel=channel)
        return dict(id=tid,workflow_status=target,semantic=nx['state'],**result)
    if op=='project_move':
        dest=pid(d.get('project'));require(dest=='' or dest in allowed,403,'به پروژه دسترسی ندارید.')
        new=copy.deepcopy(old);nx=_map(new)[tid];nx['project']=dest
        return dict(id=tid,project=dest,**_commit(db,old,new,a,rev,changed,audit=audit,channel=channel))
    if op in ('people_set','follow'):
        if op=='follow':
            enabled=d.get('enabled');require(type(enabled) is bool,400)
            was=bool(db.execute("SELECT 1 FROM simba_task_people WHERE task=%s AND uid=%s AND kind='follower'",(tid,a['id'])).fetchone())
            if enabled:db.execute("INSERT INTO simba_task_people(task,project,uid,kind,added_by,added_at) VALUES(%s,%s,%s,'follower',%s,%s) ON CONFLICT DO NOTHING",(tid,p,a['id'],a['id'],now()))
            else:db.execute("DELETE FROM simba_task_people WHERE task=%s AND uid=%s AND kind='follower'",(tid,a['id']))
            if was!=enabled:
                _audit(audit,db,tid,p,a,channel,'task_people',{'following':{'before':was,'after':enabled}});rev=_bump(db,rev)
            return dict(id=tid,following=enabled,rev=rev)
        proposed={}
        for key,kind in [('collaborators','collaborator'),('followers','follower')]:
            if key not in d:continue
            xs=d[key];require(isinstance(xs,list) and len(xs)<=100 and all(type(x) is int for x in xs) and len(xs)==len(set(xs)),400,'فهرست اعضا نامعتبر است.')
            require(all(_member(db,p,x) for x in xs),403,'عضو به پروژه دسترسی ندارد.')
            proposed[kind]=xs
        result=dict(rev=rev,warnings=[])
        if 'assignee' in d:
            assignee=d['assignee'];person=_member(db,p,assignee,guest=True) if assignee is not None else None
            require(assignee is None or person,403,'مسئول به پروژه دسترسی ندارد.')
            new=copy.deepcopy(old);nx=_map(new)[tid];nx['uid']=assignee;nx['owner']=person['name'] if person else ''
            if nx!=t:result=_commit(db,old,new,a,rev,changed,audit=audit,channel=channel)
        before_people=_people(db,[tid]).get(tid,[]);fields={}
        for kind,xs in proposed.items():
            oldids=sorted(x['uid'] for x in before_people if x['kind']==kind)
            if oldids!=sorted(xs):fields[kind]={'before':oldids,'after':sorted(xs)}
            db.execute("DELETE FROM simba_task_people WHERE task=%s AND kind=%s AND NOT (uid=ANY(%s))",(tid,kind,xs))
            for x in xs:db.execute("INSERT INTO simba_task_people(task,project,uid,kind,added_by,added_at) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",(tid,p,x,kind,a['id'],now()))
        if fields:
            _audit(audit,db,tid,p,a,channel,'task_people',fields)
            if result['rev']==rev:result['rev']=_bump(db,rev)
        return dict(id=tid,**result)
    if op=='progress_set':
        mode=d.get('mode');require(mode in MODES,400,'روش پیشرفت نامعتبر است.')
        wm=d.get('weight_mode',m.get('weight_mode','equal'));require(wm in WEIGHTS,400,'روش وزن‌دهی نامعتبر است.')
        before_progress=dict(mode=m.get('progress_mode'),manual=float(m['manual_progress']) if m.get('manual_progress') is not None else None,weight=float(m.get('weight') or 1),weight_mode=m.get('weight_mode','equal'))
        m.update(progress_mode=mode,weight_mode=wm,changed_at=now())
        if mode=='manual':m['manual_progress']=_percent(d.get('manual'))
        if 'weight' in d:m['weight']=_weight(d['weight'])
        _putmeta(db,m);updated=dict(meta);updated[tid]=m
        after_progress=dict(mode=m.get('progress_mode'),manual=float(m['manual_progress']) if m.get('manual_progress') is not None else None,weight=float(m.get('weight') or 1),weight_mode=m['weight_mode'])
        _audit(audit,db,tid,p,a,channel,'task_progress',{'progress':{'before':before_progress,'after':after_progress}})
        return dict(id=tid,rev=_bump(db,rev),progress=_progress(db,tid,tasks,updated,_children(tasks,updated),time_totals,{},set()))
    raise TaskError(400,'عملیات ناشناخته است.')
