"""Private task workbench. Filters never broaden access; provenance is not inferred."""
import datetime as dt,re,uuid,unicodedata
from decimal import Decimal,InvalidOperation
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import task_core as core,task_planning as planning,user_access,workbook_types as types
import user_enforce as ue
TZ=ZoneInfo('Asia/Tehran')
MISSING=object()
BASE_FIELDS={'title':'text','creator':'person','assigner':'person','assignee':'person','created':'date','completed':'date','start':'date','due':'date','end':'date','overdue':'bool','open':'bool','semantic':'choice','status':'choice','type':'choice','priority':'choice','tags':'array','project':'choice'}
OPS={'text':{'eq','ne','contains','not_contains','empty','not_empty'},'person':{'eq','ne','in','not_in','empty','not_empty'},'date':{'eq','ne','gt','gte','lt','lte','between','last_week','this_week','today','empty','not_empty'},'bool':{'eq','ne'},'choice':{'eq','ne','in','not_in','empty','not_empty'},'array':{'contains','not_contains','empty','not_empty'},'number':{'eq','ne','gt','gte','lt','lte','between','empty','not_empty'}}
CUSTOM={'text':'text','long_text':'text','rich_text':'text','url':'text','email':'text','phone':'text','number':'number','currency':'number','percentage':'number','duration':'number','date':'date','datetime':'date','checkbox':'bool','single_select':'choice','multiple_select':'array','user':'person'}
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_task_filter_preset(
      id text PRIMARY KEY, uid bigint NOT NULL, name text NOT NULL,
      config jsonb NOT NULL, rev bigint NOT NULL DEFAULT 1,
      changed timestamptz NOT NULL DEFAULT now(),
      UNIQUE(uid,name))""")
def norm(x):
    return ' '.join(unicodedata.normalize('NFKC',str(x or '')).lower().translate(str.maketrans('يك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک01234567890123456789')).replace('\u200c',' ').replace('\u200d',' ').split())
def clean_string(x,n=400):
    if not isinstance(x,str) or len(x)>n:raise ValueError('invalid text')
    return x.strip()
def date(x):
    if not isinstance(x,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',x):raise ValueError('invalid Gregorian date')
    return dt.date.fromisoformat(x)
def due_filter(raw):
    if raw is None:return None
    if not isinstance(raw,dict) or set(raw)-{'mode','from','to'}:raise ValueError('invalid due filter')
    mode=raw.get('mode')
    if mode in ('today','this_week','undated','overdue'):
        if set(raw)!={'mode'}:raise ValueError('invalid due preset')
        return {'mode':mode}
    if mode not in ('date','range'):raise ValueError('invalid due mode')
    start=date(raw.get('from'));end=date(raw.get('to')) if mode=='range' else start
    if end<start or (mode=='date' and 'to' in raw):raise ValueError('invalid due range')
    return {'mode':mode,'from':start.isoformat(),**({'to':end.isoformat()} if mode=='range' else {})}
def due_matches(spec,due,sem,today):
    if not spec:return True
    mode=spec['mode']
    if mode=='undated':return due is None
    if mode=='overdue':return bool(sem!=2 and due and due<today)
    if not due:return False
    if mode=='today':return due==today
    if mode=='this_week':
        start=today-dt.timedelta(days=(today.weekday()+2)%7)
        return start<=due<=start+dt.timedelta(days=6)
    return date(spec['from'])<=due<=date(spec.get('to',spec['from']))
def day(x):
    if x is None or x=='':return None
    if isinstance(x,dt.datetime):return x.astimezone(TZ).date()
    if isinstance(x,dt.date):return x
    if type(x) is int:return dt.datetime.fromtimestamp(x,TZ).date()
    if isinstance(x,str) and 'T' in x:
        d=dt.datetime.fromisoformat(x.replace('Z','+00:00'))
        return d.astimezone(TZ).date() if d.tzinfo else None
    try:return date(x)
    except ValueError:return None
def active(c,u):
    a=core.actor(c,u)
    return a
def project_visibility(c,a):
    return {p:r for p,r in core.projects(c,a).items() if a['role']!='guest' and user_access.allowed(c,a,'project',p,base_allowed=True)}
def metainfo(c,a):
    projects=project_visibility(c,a)
    people=[dict(r) for r in c.execute('SELECT id,name FROM users WHERE active=1 ORDER BY name,id')] if a['role']!='guest' else [{'id':a['id'],'name':a['name']}]
    fields={}
    if a['role']!='guest' and not ue.engaged(c,a):
        for f in c.execute('SELECT id,project,label,kind,settings,active FROM simba_task_field_def WHERE active ORDER BY label,id'):
            pid=str(f['project'] or '')
            if pid and pid not in projects:continue
            category=CUSTOM.get(f['kind'])
            if not category:continue
            opts=f['settings'].get('options',[]) if category in ('choice','array') else []
            choices=[]
            for o in opts:
                if isinstance(o,str):choices.append({'id':o,'label':o})
                elif isinstance(o,dict) and 'id'in o and 'label'in o:choices.append({'id':str(o['id']),'label':str(o['label'])})
            fields['custom:'+f['id']]=dict(id=f['id'],project=pid,label=f['label'],kind=f['kind'],category=category,options=choices,settings=f['settings'])
    workflows={p:core.workflow(c,p) for p in list(projects)+['']} if a['role']!='guest' else {}
    statuses=[dict(id=p+':'+s['id'],label=s['name'],project=p,semantic=s['semantic']) for p,w in workflows.items() for s in w['statuses']]
    return projects,people,fields,workflows,statuses
def metadata(c,u):
    a=active(c,u);projects,people,fields,wf,statuses=metainfo(c,a)
    # Only relevant whitelisted metadata returned, not custom defaults or restricted values.
    f=[{k:v for k,v in x.items() if k!='settings'} for x in fields.values()]
    return dict(projects=[{'id':k,'title':v['title']} for k,v in projects.items()],people=people,custom=f,statuses=statuses,guest=a['role']=='guest')
def base_config(a,b,projects,people,strict_owner=True):
    """Stable-ID OR groups; legacy scalar filters remain valid for older presets."""
    if not isinstance(b,dict):raise ValueError('invalid base')
    p=b.get('project','');scope=b.get('scope','all');owner=clean_string(b.get('owner',''),200);q=clean_string(b.get('q',''),500)
    if not isinstance(p,str) or (p not in ('','-') and p not in projects) or a['role']=='guest' and p:raise PermissionError('project unavailable')
    if scope not in ('all','mine','late'):date(scope)
    if strict_owner and owner and owner not in {x['name'] for x in people}:raise PermissionError('owner unavailable')
    out=dict(project=p,scope=scope,owner=owner,q=q)
    def group(key,allowed):
        v=b[key]
        if not isinstance(v,list) or len(v)>1000 or any(not isinstance(x,str) or not x or len(x)>64 for x in v):raise ValueError('invalid filter group')
        if any(x not in allowed for x in v):raise PermissionError('filter option unavailable')
        return sorted(set(v))
    if 'projects' in b:
        ps=group('projects',set(projects)|{'-'})
        if a['role']=='guest' and ps:raise PermissionError('project unavailable')
        if p and p not in ps:raise ValueError('conflicting project filters')
        out['projects']=ps
    if 'members' in b:
        ms=group('members',{str(x['id']) for x in people}|{'-'})
        out['members']=ms
        if ms and owner:raise ValueError('conflicting member filters')
    if 'mine' in b:
        if type(b['mine']) is not bool:raise ValueError('invalid scope')
        out['mine']=b['mine']
    due=due_filter(b.get('due'))
    if due is not None:out['due']=due
    return out

def config(c,a,raw,meta=None):
    if not isinstance(raw,dict):raise ValueError('invalid filter')
    projects,people,fields,wf,statuses=meta or metainfo(c,a)
    allowed_fields=dict(BASE_FIELDS)
    if a['role']=='guest':
        for k in ('creator','assigner','project','status','type','start','end'):allowed_fields.pop(k,None)
    allowed_fields.update({k:v['category'] for k,v in fields.items()})
    peopleids={str(x['id']) for x in people}
    statusids={x['id'] for x in statuses}
    n=0
    def val(field,category,x):
        if category=='person':
            if x=='$me':return x
            if type(x) is int:x=str(x)
            if x not in peopleids:raise PermissionError('person unavailable')
            return x
        if category=='date':return date(x).isoformat()
        if category=='number':
            if type(x) not in (str,int,float) or len(str(x))>40:raise ValueError('invalid number')
            try:z=Decimal(str(x))
            except InvalidOperation:raise ValueError('invalid number')
            if not z.is_finite():raise ValueError('invalid number')
            return str(z)
        if category=='bool':
            if type(x) is not bool:raise ValueError('boolean required')
            return x
        if category=='choice':
            if field in ('semantic','priority'):
                if type(x) is str and x in ('0','1','2'):x=int(x)
                if type(x) is not int or x not in (0,1,2):raise ValueError('invalid choice')
                return x
            if field=='project':
                if x not in projects and x!='':raise PermissionError('project unavailable')
                return x
            if field=='status':
                if x not in statusids:raise PermissionError('status unavailable')
                return x
            if field=='type':
                if x not in ('task','subtask'):raise ValueError('invalid task type')
                return x
            if field in fields:
                if str(x) not in {o['id'] for o in fields[field]['options']}:raise ValueError('invalid option')
                return str(x)
        if category=='array' and field in fields:
            if str(x) not in {o['id'] for o in fields[field]['options']}:raise ValueError('invalid option')
            return str(x)
        return clean_string(x,400)
    def walk(x,depth=0):
        nonlocal n
        n+=1
        if depth>5 or n>100 or not isinstance(x,dict):raise ValueError('filter too complex')
        if 'conditions'in x:
            op=x.get('op');conditions=x['conditions']
            if op not in ('and','or') or not isinstance(conditions,list) or len(conditions)>40:raise ValueError('invalid group')
            return dict(op=op,conditions=[walk(y,depth+1) for y in conditions])
        field=x.get('field');op=x.get('op')
        if field not in allowed_fields:raise PermissionError('field unavailable')
        category=allowed_fields[field]
        if op not in OPS[category]:raise ValueError('invalid operator')
        out=dict(field=field,op=op)
        if op in ('empty','not_empty','last_week','this_week','today'):return out
        v=x.get('value')
        if op in ('between','in','not_in'):
            if not isinstance(v,list) or not 1<=len(v)<=40 or (op=='between' and len(v)!=2):raise ValueError('invalid values')
            v=[val(field,category,z) for z in v]
            if op=='between' and ((Decimal(v[0])>Decimal(v[1])) if category=='number' else v[0]>v[1]):raise ValueError('range reversed')
        else:v=val(field,category,v)
        out['value']=v
        return out
    expr=walk(raw.get('filter',{'op':'and','conditions':[]}))
    if 'conditions' not in expr:raise ValueError('root group required')
    sort=raw.get('sort','due');direction=raw.get('direction','asc')
    if sort not in ('due','created','completed','start','end','priority','semantic','title','position','owner_name','project_name') or (a['role']=='guest' and sort in ('created','start','end')) or direction not in ('asc','desc'):raise ValueError('invalid sort')
    result=dict(filter=expr,sort=sort,direction=direction)
    if 'base' in raw:result['base']=base_config(a,raw['base'],projects,people)
    if 'view' in raw:
        if raw['view'] not in ('board','list','table','calendar','timeline','gantt'):raise ValueError('invalid view')
        result['view']=raw['view']
    return result
def empty(x):return x is None or x=='' or x==[]
def match(node,row,a,now,fields):
    if 'conditions'in node:
        cs=node['conditions']
        return True if not cs else (all(match(x,row,a,now,fields) for x in cs) if node['op']=='and' else any(match(x,row,a,now,fields) for x in cs))
    k=node['field'];op=node['op'];x=row.get(k,MISSING);v=node.get('value')
    if x is MISSING:return False
    if op=='empty':return empty(x)
    if op=='not_empty':return not empty(x)
    if empty(x) and not (k=='project' and x==''):return False
    category=BASE_FIELDS.get(k) or fields[k]['category']
    if category=='person':
        x=str(x);v=[str(a['id']) if i=='$me' else i for i in v] if isinstance(v,list) else str(a['id']) if v=='$me' else v
    elif category=='date':
        x=day(x)
        if x is None:return False
        if op in ('today','last_week','this_week'):
            if op=='today':return x==now
            start=now-dt.timedelta(days=(now.weekday()+2)%7+(7 if op=='last_week' else 0))
            return start<=x<=start+dt.timedelta(days=6)
        v=[date(i) for i in v] if isinstance(v,list) else date(v)
    elif category=='number':
        try:x=Decimal(str(x));v=[Decimal(i) for i in v] if isinstance(v,list) else Decimal(v)
        except (InvalidOperation,TypeError):return False
    elif category=='text':x=norm(x);v=norm(v)
    elif category=='array':
        if not isinstance(x,list):return False
        if k=='tags':x=[norm(i) for i in x];v=norm(v)
        else:x=list(map(str,x));v=str(v)
        return (v in x) if op=='contains' else (v not in x)
    if op=='eq':return x==v
    if op=='ne':return x!=v
    if op=='contains':return v in x
    if op=='not_contains':return v not in x
    if op=='in':return x in v
    if op=='not_in':return x not in v
    if op=='between':return v[0]<=x<=v[1]
    if op=='gt':return x>v
    if op=='gte':return x>=v
    if op=='lt':return x<v
    if op=='lte':return x<=v
    raise ValueError('invalid comparison')
def query(c,u,raw,clock=None):
    a=active(c,u);meta=metainfo(c,a);projects,people,fields,workflows,statuses=meta
    conf=config(c,a,raw,meta);base=raw.get('base',{})
    if not isinstance(base,dict):raise ValueError('invalid base filter')
    b=base_config(a,base,projects,people,False);project=b['project'];scope=b['scope'];owner=b['owner'];search=norm(b['q'])
    project_set={'' if x=='-' else x for x in b.get('projects',([project] if project else []))}
    member_set=set(b.get('members',[]));mine=bool(b.get('mine',False) or scope=='mine')
    allowed=core.allowed_projects(c,a) if a['role']=='guest' else set(projects)|{''}
    if project and project!='-' and project not in allowed:raise PermissionError('project unavailable')
    if a['role']=='guest' and project:raise PermissionError('project unavailable')
    if scope not in ('all','mine','late'):date(scope)
    offset=raw.get('offset',0);limit=raw.get('limit',25)
    if type(offset) is not int or not 0<=offset<=core.MAX_TASKS or type(limit) is not int or not 1<=limit<=100:raise ValueError('invalid pagination')
    today=(clock or dt.datetime.now(TZ)).astimezone(TZ).date()
    due_spec=due_filter(base.get('due'))
    # Read a consistent snapshot in caller transaction; SQL prefilters native project ACL.
    records=list(c.execute("""SELECT e.id,e.payload,e.position,m.task AS meta_id,m.project AS meta_project,m.parent,m.status_id,m.status_explicit,m.assigner,m.created_by,m.created_at,m.deleted,
        p.planned_start,p.planned_end,p.origin_project
        FROM entities e LEFT JOIN simba_task_meta m ON m.task=e.id LEFT JOIN simba_task_planning p ON p.task=e.id
        WHERE e.kind='tasks' AND coalesce(e.payload->>'project','')=ANY(%s) ORDER BY e.position,e.id""",(list(allowed),)))
    native={r['id']:r['payload'] for r in records}
    if len(records)>core.MAX_TASKS:raise ValueError('too many tasks')
    visible=[]
    workspace_allowed=user_access.allowed(c,a,'workspace','workspace',base_allowed=True)
    task_policy=bool(c.execute("SELECT EXISTS(SELECT 1 FROM simba_access_rule WHERE kind IN ('task','subtask') UNION ALL SELECT 1 FROM simba_access_scope WHERE kind IN ('task','subtask')) AS yes").fetchone()['yes'])
    for r in records:
        t=r['payload'];pid=core._project(t)
        if a['role']=='guest' and (t.get('uid')!=a['id'] or pid and not user_access.allowed(c,a,'project',pid,base_allowed=True)):continue
        parent=native.get(r['parent']) if r['meta_id'] and not r['deleted'] and r['meta_project']==pid else None
        if parent is not None and core._project(parent)!=pid:parent=None
        parents=(('task',parent['id']),) if parent else ()
        if not workspace_allowed or ue.engaged(c,a) and not ue.task_payload(c,a,t):continue
        if task_policy and not user_access.allowed(c,a,'task',r['id'],project=pid,base_allowed=True,parents=parents):continue
        if parent and task_policy and not user_access.allowed(c,a,'subtask',r['id'],project=pid,base_allowed=True,parents=parents):continue
        visible.append((r,parent))
    ids=[r['id'] for r,_ in visible]
    # Completion provenance only explicit audited state transition to current done state.
    # No migration/default/due date substitute. Ignore transitions with inaccessible former project.
    completions={}
    if ids:
        for x in c.execute("""SELECT DISTINCT ON(task) task,created,project_before,project_after,changes->'state' AS transition
            FROM tsk_disc_audit WHERE task=ANY(%s) AND kind IN ('task.create','task.update')
            AND changes ? 'state' ORDER BY task,id DESC""",(ids,)):
            tr=x['transition']
            if tr.get('after')==2 and tr.get('before')!=2 and (x['project_before'] is None or x['project_before'] in allowed) and x['project_after'] in allowed:
                completions[x['task']]=x['created']
    values={}
    if fields and ids:
        for x in c.execute("""SELECT task,field,value,origin_project FROM simba_task_field_value WHERE task=ANY(%s) AND field=ANY(%s)""",(ids,[f['id'] for f in fields.values()])):
            values[(x['task'],x['field'])]=x
    options={str(p['id']):p['name'] for p in people}
    matched=[];counts={'0':0,'1':0,'2':0};unknown={'created':0,'completed':0,'creator':0,'assigner':0}
    # Bulk person policy checks cache by (project,user); unknown is not a negative match.
    member_cache={}
    def person(pid,uid):
        if uid is None:return None
        k=(pid,uid)
        if k not in member_cache:
            member_cache[k]=core._member(c,pid,uid,guest=True) if str(uid) in options else None
        return str(uid) if member_cache[k] else None
    for r,parent in visible:
        t=r['payload'];pid=core._project(t);sem=t['state'];uid=t.get('uid');due=day(t.get('due'))
        if project_set and pid not in project_set:continue
        if member_set and ('-' if uid is None else str(uid)) not in member_set:continue
        if mine and uid!=a['id']:continue
        if scope=='mine' and uid!=a['id'] or scope=='late' and not (sem!=2 and due and due<today) or scope not in ('all','mine','late') and t.get('due')!=scope:continue
        if not due_matches(due_spec,due,sem,today):continue
        name=options.get(str(uid),t.get('owner',''))
        if owner and name!=owner:continue
        if search and not any(search in norm(t.get(k,'')) for k in ('title','body','tags','steps')) and search not in norm(name):continue
        safe_plan=r['origin_project'] is None or str(r['origin_project']) in allowed
        row=dict(id=r['id'],title=t['title'],position=r['position'],creator=person(pid,r['created_by']),assigner=person(pid,r['assigner']),assignee=str(uid) if uid is not None else None,
            created=day(r['created_at']),completed=day(completions.get(r['id'])) if sem==2 else None,
            start=r['planned_start'] if safe_plan else None,end=r['planned_end'] if safe_plan else None,due=due,
            overdue=bool(sem!=2 and due and due<today),open=sem!=2,semantic=sem,type='subtask' if parent else 'task',priority=t['level'],
            owner_name=name,project_name=projects[pid]['title'] if pid in projects else '',tags=[v.strip() for v in re.split('[,،]',t.get('tags') or '') if v.strip()],project=pid)
        if a['role']!='guest':
            w=workflows[pid];m=dict(r,project=r['meta_project']) if r['meta_id'] and not r['deleted'] else None
            row['status']=pid+':'+core._status(w,t,m)
            for k,f in fields.items():
                if f['project'] not in ('',pid):continue
                saved=values.get((r['id'],f['id']))
                if saved and saved['origin_project'] is not None and str(saved['origin_project']) not in allowed:continue
                v=saved['value'] if saved else f['settings'].get('default')
                if f['kind']=='user':
                    try:v=person(pid,int(v)) if v is not None else None
                    except (ValueError,TypeError):v=None
                row[k]=v
        else:
            for k in ('creator','assigner','project','status','type','start','end'):row.pop(k,None)
        if match(conf['filter'],row,a,today,fields):
            for k in unknown:
                if (k!='completed' or sem==2) and k in row and row[k] is None:unknown[k]+=1
            counts[str(sem)]+=1;matched.append(row)
    key=conf['sort'];direction=conf['direction']=='desc'
    # Stable ID tie-break, unknown sorted last in either direction.
    valid=[r for r in matched if not empty(r.get(key))]
    absent=[r for r in matched if empty(r.get(key))]
    valid.sort(key=lambda r:r['id']);valid.sort(key=lambda r:norm(r[key]) if key in ('title','owner_name','project_name') else r[key],reverse=direction);absent.sort(key=lambda r:r['id'])
    result=(valid+absent)[offset:offset+limit]
    return dict(ids=[r['id'] for r in result],total=len(matched),offset=offset,limit=limit,counts=counts,unknown=unknown,rev=c.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev'],
        details=[{k:(v.isoformat() if isinstance(v,dt.date) else v) for k,v in r.items() if k in ('id','created','completed','creator','assigner','assignee','type','status','start','end','due','semantic')} for r in result])
def presets(c,u):
    a=active(c,u)
    # Private by SQL ownership. Stale filter definitions are not returned if they now
    # refer to an inaccessible project/field/status; name remains visible to owner.
    meta=metainfo(c,a);out=[]
    for r in c.execute('SELECT id,name,config,rev FROM simba_task_filter_preset WHERE uid=%s ORDER BY name,id',(a['id'],)):
        try:cfg=config(c,a,r['config'],meta);invalid=False
        except (ValueError,PermissionError,TypeError,KeyError):cfg=None;invalid=True
        out.append(dict(id=r['id'],name=r['name'],config=cfg,rev=r['rev'],invalid=invalid))
    return dict(rows=out)
def preset_action(c,u,d):
    a=active(c,u);op=d.get('op')
    if op not in ('save','delete'):raise ValueError('invalid preset action')
    # Serialize per user to enforce the bounded number of saved presets.
    c.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(a['id'],))
    ident=d.get('id');r=None
    if ident:
        if not isinstance(ident,str) or not re.fullmatch('[a-f0-9]{32}',ident):raise ValueError('invalid preset')
        r=c.execute('SELECT * FROM simba_task_filter_preset WHERE uid=%s AND id=%s FOR UPDATE',(a['id'],ident)).fetchone()
        if not r:raise PermissionError('preset unavailable')
        if type(d.get('rev')) is not int or r['rev']!=d['rev']:raise planning.ConflictError('preset changed')
    if op=='delete':
        if not r:raise ValueError('preset required')
        c.execute('DELETE FROM simba_task_filter_preset WHERE uid=%s AND id=%s',(a['id'],ident));return dict(ok=True)
    name=clean_string(d.get('name'),100)
    if not name:raise ValueError('preset name required')
    cfg=config(c,a,d.get('config'))
    if not r:
        if c.execute('SELECT count(*) n FROM simba_task_filter_preset WHERE uid=%s',(a['id'],)).fetchone()['n']>=100:raise ValueError('too many presets')
        ident=uuid.uuid4().hex;c.execute('INSERT INTO simba_task_filter_preset(id,uid,name,config) VALUES(%s,%s,%s,%s)',(ident,a['id'],name,Jsonb(cfg)))
        return dict(ok=True,id=ident,rev=1)
    c.execute('UPDATE simba_task_filter_preset SET name=%s,config=%s,rev=rev+1,changed=now() WHERE uid=%s AND id=%s',(name,Jsonb(cfg),a['id'],ident))
    return dict(ok=True,id=ident,rev=r['rev']+1)
