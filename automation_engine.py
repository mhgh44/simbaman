"""Internal automation engine. No external I/O; one durable transactional step per claim."""
import time,uuid,datetime,json,logging
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import user_access as ua
from arc import tasks,store
import automation_adapters as adapters

TRIGGERS={'task.created','task.status','task.assignee','task.priority','task.completed','manual','schedule'} | adapters.EXTRA_TRIGGERS
FIELDS={'state':int,'level':int,'uid':int,'has_doc':bool,'due':str}
OPS={'eq','ne','gt','lt','range','empty','present','changed'}
ACTIONS={'task.create','task.subtask','task.patch','wait','approval','branch'} | adapters.EXTRA_ACTIONS
def req(ok):
    if not ok:raise ValueError('invalid automation definition')
def ensure(c):
    c.execute("""
    CREATE TABLE IF NOT EXISTS aut_rules(
     id text PRIMARY KEY,owner integer NOT NULL,project integer NOT NULL,name text NOT NULL,
     description text NOT NULL DEFAULT '',version int NOT NULL DEFAULT 1,active boolean NOT NULL DEFAULT false,
     archived boolean NOT NULL DEFAULT false,changed_at timestamptz NOT NULL DEFAULT clock_timestamp());
    CREATE TABLE IF NOT EXISTS aut_versions(rule text REFERENCES aut_rules(id),version int,definition jsonb NOT NULL,
      PRIMARY KEY(rule,version));
    CREATE TABLE IF NOT EXISTS aut_runs(id text PRIMARY KEY, rule text NOT NULL,version int NOT NULL,event text NOT NULL,
      task text,chain jsonb NOT NULL DEFAULT '[]',snapshot jsonb NOT NULL DEFAULT '{}',status text NOT NULL DEFAULT 'queued',
      cursor int NOT NULL DEFAULT 0,attempt int NOT NULL DEFAULT 0,due timestamptz NOT NULL DEFAULT clock_timestamp(),
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(),finished_at timestamptz,error text,
      UNIQUE(rule,version,event),FOREIGN KEY(rule,version) REFERENCES aut_versions(rule,version));
    CREATE TABLE IF NOT EXISTS aut_steps(run text REFERENCES aut_runs(id),idx int,action text,status text,
      at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(run,idx));
    ALTER TABLE aut_runs ADD COLUMN IF NOT EXISTS origin text;
    CREATE TABLE IF NOT EXISTS aut_origin_budget(origin text PRIMARY KEY,used int NOT NULL CHECK(used BETWEEN 1 AND 64),created_at timestamptz NOT NULL DEFAULT clock_timestamp());
    CREATE OR REPLACE FUNCTION aut_reserve(src text) RETURNS boolean LANGUAGE plpgsql AS $$
    BEGIN
      INSERT INTO aut_origin_budget(origin,used) VALUES(src,1)
      ON CONFLICT(origin) DO UPDATE SET used=aut_origin_budget.used+1 WHERE aut_origin_budget.used<64;
      RETURN FOUND;
    END $$;
    CREATE INDEX IF NOT EXISTS aut_runnable ON aut_runs(due) WHERE status IN ('queued','retry');
    """)
def project_ok(c,u,p,action='execute'):
    a=ua.actor(c,u)
    import task_planning
    if task_planning.is_archived(c,p):return False
    return a['role'] in tasks.WRITE and ua.allowed(c,a,'project',str(p),action=action,project=p,base_allowed=ua.native_project_allowed(c,a,p))
def task_ok(c,u,t,p,action='edit'):
    return ua.allowed(c,u,'task',t,action=action,project=p,base_allowed=ua.native_task_allowed(c,u,t,write=action!='view'))
def getrule(c,u,rid):
    r=c.execute('SELECT * FROM aut_rules WHERE id=%s',(rid,)).fetchone()
    if not r or r['owner']!=u['id'] or not project_ok(c,u,r['project']) or not ua.allowed(c,u,'automation',rid,action='execute',project=r['project'],base_allowed=True):raise PermissionError()
    return r
def text(v,n):
    req(isinstance(v,str) and 0<len(v.strip())<=n)
    return v.strip()
def condition(v,depth=0,counter=None):
    if counter is None:counter=[0]
    counter[0]+=1;req(counter[0]<=64 and depth<=4 and isinstance(v,dict))
    if not v:return
    if set(v)=={'and'} or set(v)=={'or'}:
        items=next(iter(v.values()));req(isinstance(items,list) and 0<len(items)<=16)
        for a in items:condition(a,depth+1,counter)
        return
    req(set(v)<={'field','op','value','old','upper'} and v.get('field') in FIELDS and v.get('op') in OPS)
    op=v['op'];typ=FIELDS[v['field']]
    if op in ('eq','ne','lt','gt','changed','range'):req(type(v.get('value')) is typ)
    if typ is str and v.get('value') is not None:req(datetime.date.fromisoformat(v['value']).isoformat()==v['value'])
    if op in ('lt','gt','range'):req(typ in (int,str))
    if op=='range':
        req(type(v.get('upper')) is typ and v['upper']>=v['value'])
        if typ is str:req(datetime.date.fromisoformat(v['upper']).isoformat()==v['upper'])
    if op=='changed':req(type(v.get('old')) is typ)
    if op=='changed' and typ is str:req(datetime.date.fromisoformat(v['old']).isoformat()==v['old'])
    req(op!='contains')
def evaluate(v,before,after):
    if not v:return True
    if 'and' in v:return all(evaluate(x,before,after) for x in v['and'])
    if 'or' in v:return any(evaluate(x,before,after) for x in v['or'])
    if v['field'] not in after:return False
    x=after.get(v['field']);y=v.get('value');op=v['op']
    if op=='eq':return x==y
    if op=='ne':return x!=y
    if op=='empty':return x is None
    if op=='present':return x is not None
    if op=='gt':return x is not None and x>y
    if op=='range':return x is not None and y<=x<=v['upper']
    if op=='lt':return x is not None and x<y
    return before.get(v['field'])==v.get('old') and x==y and x!=v.get('old')
def validate(d):
    req(isinstance(d,dict) and set(d)<={'trigger','condition','actions','schedule','field','sheet','days_before'})
    req(d.get('trigger') in TRIGGERS)
    condition(d.get('condition',{}))
    acts=d.get('actions');req(isinstance(acts,list) and 0<len(acts)<=16)
    for i,a in enumerate(acts):
        req(isinstance(a,dict) and a.get('type') in ACTIONS)
        t=a['type']
        if t in adapters.EXTRA_ACTIONS:adapters.validate(a)
        elif t in ('task.create','task.subtask'):
            req(set(a)<={'type','title','uid'});text(a.get('title'),300)
            req(a.get('uid') is None or type(a['uid']) is int)
        elif t=='task.patch':
            req(set(a)=={'type','patch'} and isinstance(a['patch'],dict) and 0<len(a['patch']) and set(a['patch'])<={'state','level','uid'})
            for k,v in a['patch'].items():
                req((k=='uid' and (v is None or type(v) is int)) or (k!='uid' and type(v) is int and v in (0,1,2)))
        elif t=='wait':
            req(set(a)=={'type','seconds'} and type(a['seconds']) is int and 1<=a['seconds']<=604800)
        elif t=='approval':req(set(a)=={'type'})
        elif t=='branch':
            req(set(a)=={'type','condition','skip'} and type(a['skip']) is int and 1<=a['skip']<=len(acts)-i-1)
            condition(a['condition'])
    if d['trigger']=='schedule':
        req(not any(a['type']=='task.patch' for a in acts))
        s=d.get('schedule');req(isinstance(s,dict) and set(s)<={'hour','minute','days','monthly_end','workday'} and {'hour','minute','days'}<=set(s) and type(s.get('monthly_end',False)) is bool and type(s.get('workday',False)) is bool)
        req(type(s['hour']) is int and 0<=s['hour']<24 and type(s['minute']) is int and 0<=s['minute']<60)
        req(isinstance(s['days'],list) and 0<len(s['days'])<=7 and all(type(i) is int and 0<=i<=6 for i in s['days']))
    else:req('schedule' not in d)
    if d['trigger']=='field.changed':adapters.ident(d.get('field'));adapters.ident(d.get('sheet'))
    else:req('field' not in d and 'sheet' not in d)
    if d['trigger']=='task.due':req(type(d.get('days_before')) is int and 0<=d['days_before']<=30)
    else:req('days_before' not in d)
    req(len(json.dumps(d,ensure_ascii=False))<=12000)
    return d
def save(c,u,d,rid=None):
    v=validate(d['definition']);name=text(d['name'],120);description=d.get('description','')
    req(isinstance(description,str) and len(description)<=500 and type(d['project']) is int and d['project']>0)
    if not project_ok(c,u,d['project'],'execute'):raise PermissionError()
    if rid:
        r=getrule(c,u,rid); req(r['project']==d['project'])
        r=c.execute('SELECT * FROM aut_rules WHERE id=%s FOR UPDATE',(rid,)).fetchone();req(r['version']==d['version'])
        version=r['version']+1
        c.execute('UPDATE aut_rules SET name=%s,description=%s,version=%s,active=false,changed_at=clock_timestamp() WHERE id=%s',(name,description,version,rid))
    else:
        req(c.execute('SELECT count(*) n FROM aut_rules WHERE owner=%s',(u['id'],)).fetchone()['n']<100)
        rid=uuid.uuid4().hex;version=1
        c.execute('INSERT INTO aut_rules(id,owner,project,name,description) VALUES(%s,%s,%s,%s,%s)',(rid,u['id'],d['project'],name,description))
    c.execute('INSERT INTO aut_versions VALUES(%s,%s,%s)',(rid,version,Jsonb(v)))
    return {'id':rid,'version':version}
def snapshot(t):
    return {'state':t.get('state'),'level':t.get('level'),'uid':t.get('uid'),'has_doc':bool(t.get('doc')),'due':t.get('due') or None}
def enqueue(c,r,event,task=None,before=None,after=None,chain=None):
    chain=chain or []
    if r['id'] in chain or len(chain)>=8:return False
    oid=uuid.uuid4().hex
    inserted=bool(c.execute("""INSERT INTO aut_runs(id,rule,version,event,task,chain,snapshot,origin)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(rule,version,event) DO NOTHING""",
      (uuid.uuid4().hex,r['id'],r['version'],event,task,Jsonb(chain+[r['id']]),Jsonb({'before':before or {},'after':after or {}}),oid)).rowcount)
    if inserted:c.execute('SELECT aut_reserve(%s)',(oid,))
    return inserted
def define(c,r):return c.execute('SELECT definition FROM aut_versions WHERE rule=%s AND version=%s',(r['id'],r['version'])).fetchone()['definition']
def set_active(c,u,rid,active,archive=False):
    r=getrule(c,u,rid);req(type(active) is bool and type(archive) is bool)
    c.execute('UPDATE aut_rules SET active=%s,archived=%s,changed_at=clock_timestamp() WHERE id=%s',(active and not archive,archive,rid))
    if not active or archive:c.execute("UPDATE aut_runs SET status='cancelled',finished_at=clock_timestamp() WHERE rule=%s AND status IN ('queued','retry','approval')",(rid,))
def dry(c,u,rid,t=None):
    r=getrule(c,u,rid);d=define(c,r)
    if t:
        if not task_ok(c,u,t,r['project'],'view'):raise PermissionError()
        data=store.one(c,'tasks',t)
        if str(r['project'])!=str(data.get('project')):raise PermissionError()
        snap=snapshot(data)
    else:snap={}
    return {'matches':evaluate(d.get('condition',{}),{},snap),'task':t,'steps':[a['type'] for a in d['actions']]}
def install_capture(c):
    c.execute("""
    CREATE OR REPLACE FUNCTION aut_capture_task() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE prev jsonb := '{}'; cur jsonb; tags text[] := ARRAY[]::text[]; r record; trail jsonb; p text;
    DECLARE eventkey text; src text;
    BEGIN
      IF NEW.kind<>'tasks' THEN RETURN NEW; END IF;
      p:=NEW.payload->>'project';
      IF p IS NULL OR p !~ '^[0-9]+$' THEN RETURN NEW; END IF;
      trail:=coalesce(nullif(current_setting('simba.aut_chain',true),''),'[]')::jsonb;
      IF jsonb_array_length(trail)>=8 THEN RETURN NEW; END IF;
      cur:=jsonb_build_object('state',NEW.payload->'state','level',NEW.payload->'level','uid',NEW.payload->'uid','has_doc',coalesce(NEW.payload->>'doc','')<>'','due',nullif(NEW.payload->>'due',''));
      IF TG_OP='INSERT' THEN tags:=ARRAY['task.created'];
      ELSE
       prev:=jsonb_build_object('state',OLD.payload->'state','level',OLD.payload->'level','uid',OLD.payload->'uid','has_doc',coalesce(OLD.payload->>'doc','')<>'','due',nullif(OLD.payload->>'due',''));
       IF OLD.payload->>'project' IS DISTINCT FROM p THEN RETURN NEW; END IF;
       IF prev->'state' IS DISTINCT FROM cur->'state' THEN tags:=array_append(tags,'task.status'); IF cur->>'state'='2' THEN tags:=array_append(tags,'task.completed'); END IF; END IF;
       IF prev->'uid' IS DISTINCT FROM cur->'uid' THEN tags:=array_append(tags,'task.assignee'); END IF;
       IF prev->'level' IS DISTINCT FROM cur->'level' THEN tags:=array_append(tags,'task.priority'); END IF;
      END IF;
      IF cardinality(tags)=0 THEN RETURN NEW; END IF;
      eventkey:=gen_random_uuid()::text; src:=coalesce(nullif(current_setting('simba.aut_origin',true),''),eventkey);
      FOR r IN SELECT a.id,a.version FROM aut_rules a JOIN aut_versions b ON b.rule=a.id AND b.version=a.version
        WHERE a.project::text=p AND a.active AND NOT a.archived AND b.definition->>'trigger'=ANY(tags)
        AND NOT (trail ? a.id)
      LOOP
        IF NOT aut_reserve(src) THEN EXIT; END IF;
        INSERT INTO aut_runs(id,rule,version,event,task,chain,snapshot,origin)
        VALUES(gen_random_uuid()::text,r.id,r.version,eventkey,NEW.id,trail||to_jsonb(r.id),jsonb_build_object('before',prev,'after',cur),src)
        ON CONFLICT(rule,version,event) DO NOTHING;
      END LOOP;
      RETURN NEW;
    END $$;
    DROP TRIGGER IF EXISTS aut_capture_task ON entities;
    CREATE TRIGGER aut_capture_task AFTER INSERT OR UPDATE OF payload ON entities FOR EACH ROW EXECUTE FUNCTION aut_capture_task();
    """)
    adapters.install(c)
def run_record(c,r,status,error=None):
    c.execute("UPDATE aut_runs SET status=%s,error=%s,finished_at=clock_timestamp() WHERE id=%s",(status,error,r['id']))
def step_record(c,r,act,status='done'):
    c.execute("INSERT INTO aut_steps(run,idx,action,status) VALUES(%s,%s,%s,%s) ON CONFLICT(run,idx) DO UPDATE SET status=excluded.status",(r['id'],r['cursor'],act,status))
def next_step(c,r,n=1,seconds=0):
    c.execute("UPDATE aut_runs SET cursor=cursor+%s,attempt=0,status='queued',due=clock_timestamp()+(%s*interval '1 second'),error=NULL WHERE id=%s",(n,seconds,r['id']))
def step(c):
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    r=c.execute("""SELECT x.*,a.owner,a.project,a.active,a.archived,a.version current_version,b.definition
        FROM aut_runs x JOIN aut_rules a ON a.id=x.rule JOIN aut_versions b ON b.rule=x.rule AND b.version=x.version
        WHERE x.status IN ('queued','retry') AND x.due<=clock_timestamp()
        ORDER BY x.due,x.id LIMIT 1 FOR UPDATE OF x SKIP LOCKED""").fetchone()
    if not r:return False
    d=r['definition'];snap=r['snapshot'];acts=d['actions'];i=r['cursor']
    try:
        with c.transaction():
            c.execute('SELECT id FROM users WHERE id=%s FOR SHARE',(r['owner'],))
            u=ua.actor(c,r['owner'])
            lock=c.execute('SELECT active,archived,version FROM aut_rules WHERE id=%s FOR SHARE',(r['rule'],)).fetchone()
            if not lock['active'] or lock['archived'] or lock['version']!=r['version'] or not project_ok(c,u,r['project'],'execute') or not ua.allowed(c,u,'automation',r['rule'],action='execute',project=r['project'],base_allowed=True):raise PermissionError()
            if r['task']:
                if not task_ok(c,u,r['task'],r['project'],'view'):raise PermissionError()
                current=store.one(c,'tasks',r['task'])
                if not current or str(current.get('project'))!=str(r['project']):raise PermissionError()
            else:current=None
            adapters.subject_allowed(c,u,r['project'],r['subject_kind'],r['subject_id'],r['subject_scope'],r['field'])
            if i==0 and not evaluate(d.get('condition',{}),snap['before'],snap['after']):
                run_record(c,r,'skipped');return True
            if i>=len(acts):
                run_record(c,r,'succeeded');return True
            act=acts[i];typ=act['type']
            if typ=='approval':
                step_record(c,r,typ,'waiting')
                c.execute("UPDATE aut_runs SET status='approval' WHERE id=%s",(r['id'],));return True
            if typ=='wait':
                step_record(c,r,typ);next_step(c,r,seconds=act['seconds']);return True
            if typ=='branch':
                skip=0 if evaluate(act['condition'],snap['before'],snap['after']) else act['skip']
                step_record(c,r,typ);next_step(c,r,1+skip);return True
            store.actor(c,u['id'])
            c.execute("SELECT set_config('simba.aut_chain',%s,true)",(json.dumps(r['chain']),))
            c.execute("SELECT set_config('simba.aut_origin',%s,true)",(r['origin'] or r['id'],))
            if typ in adapters.EXTRA_ACTIONS:
                if typ in ('notification','reminder') and r['subject_kind']:
                    # Generic source ACL must be retained for queued delivery; do not
                    # downgrade a private record/document to a project notification.
                    raise PermissionError()
                adapters.execute(c,u,r,act,current)
            else:apply_task(c,u,r,act,current)
            step_record(c,r,typ);next_step(c,r)
            c.execute("SELECT set_config('simba.aut_chain','[]',true),set_config('simba.aut_origin','',true)")
    except PermissionError:
        run_record(c,r,'failed','permission_revoked')
    except Exception:
        attempt=r['attempt']+1
        if attempt>=4:run_record(c,r,'failed','action_failed')
        else:c.execute("UPDATE aut_runs SET status='retry',attempt=%s,error='action_failed',due=clock_timestamp()+(%s*interval '1 second') WHERE id=%s",(attempt,15*2**(attempt-1),r['id']))
    return True
def apply_task(c,u,r,act,current):
    import copy,hashlib,task_core,task_assignment as assignment
    p=r['project'];typ=act['type']
    if typ in ('task.create','task.subtask'):
        if typ=='task.subtask' and (not current or not task_ok(c,u,current['id'],p,'edit')):raise PermissionError()
        if not ua.allowed(c,u,'project',str(p),action='create',project=p,base_allowed=ua.native_project_allowed(c,u,p)):raise PermissionError()
        if not assignment.allows(c,ua.actor(c,u),act.get('uid'),str(p),create=True):raise PermissionError()
        req(c.execute('SELECT count(*) n FROM task_index').fetchone()['n']<task_core.MAX_TASKS)
        tid='aut-'+hashlib.sha256((r['id']+':'+str(r['cursor'])).encode()).hexdigest()[:40]
        new=dict(id=tid,title=act['title'],owner='',uid=act.get('uid'),state=0,level=0,due='',project=str(p),sheet='',doc='',body='')
        if new['uid'] and not ua.allowed(c,new['uid'],'task',tid,action='view',project=p,base_allowed=ua.native_project_allowed(c,new['uid'],p)):raise PermissionError()
        tasks.transition(c,u,[],[new],channel='automation')
        if typ=='task.subtask':
            import task_discussion,task_schedule,sync,relation_lifecycle
            task_core.action(c,u,{'op':'parent_set','id':tid,'parent':current['id']},changed=sync.changed,audit=task_discussion.audit_event,time_totals=task_schedule.totals,channel='automation')
            relation_lifecycle.refresh(c)
    else:
        if not current:raise PermissionError()
        c.execute("SELECT id FROM entities WHERE kind='tasks' AND id=%s FOR UPDATE",(current['id'],))
        current=store.one(c,'tasks',current['id'])
        if not current or str(current.get('project'))!=str(p):raise PermissionError()
        for k in act['patch']:
            if not task_ok(c,u,current['id'],p,{'state':'status','uid':'assign','level':'edit'}[k]):raise PermissionError()
        if act['patch'].get('uid') and not task_ok(c,act['patch']['uid'],current['id'],p,'view'):raise PermissionError()
        if 'uid' in act['patch'] and act['patch']['uid']!=current.get('uid') and not assignment.allows(c,ua.actor(c,u),act['patch']['uid'],str(p),change=True,current=current.get('uid')):raise PermissionError()
        new=copy.deepcopy(current);new.update(act['patch'])
        tasks.transition(c,u,[current],[new],channel='automation')
def control(c,u,rid,op,body):
    r=getrule(c,u,rid)
    if op=='activate':
        if r['archived']:raise ValueError()
        set_active(c,u,rid,True)
    elif op=='disable':set_active(c,u,rid,False)
    elif op=='archive':set_active(c,u,rid,False,True)
    elif op=='copy':return save(c,u,{'name':r['name'][:110]+' (copy)','description':r['description'],'project':r['project'],'definition':define(c,r)})
    elif op=='manual':
        req(r['active'] and not r['archived'] and define(c,r)['trigger']=='manual')
        token=store.key(body.get('key')); t=body.get('task');data={}
        if t:
            if not task_ok(c,u,t,r['project'],'view'):raise PermissionError()
            x=store.one(c,'tasks',t)
            if str(x.get('project'))!=str(r['project']):raise PermissionError()
            data=snapshot(x)
        return {'queued':enqueue(c,r,'manual:'+token,t,after=data)}
    elif op in ('approve','reject','retry'):
        run=c.execute('SELECT * FROM aut_runs WHERE rule=%s AND id=%s FOR UPDATE',(rid,body.get('run'))).fetchone()
        req(run and r['active'] and run['version']==r['version'])
        adapters.subject_allowed(c,u,r['project'],run['subject_kind'],run['subject_id'],run['subject_scope'],run['field'])
        if run['task'] and not task_ok(c,u,run['task'],r['project'],'view'):raise PermissionError()
        if op=='retry':
            req(run['status']=='failed');c.execute("UPDATE aut_runs SET status='queued',attempt=0,due=clock_timestamp(),error=NULL,finished_at=NULL WHERE id=%s",(run['id'],))
        else:
            req(run['status']=='approval')
            if op=='reject':run_record(c,run,'cancelled')
            else:step_record(c,run,'approval');next_step(c,run)
    else:raise ValueError()
    return {'ok':True}
def scheduler(c,now=None):
    now=now or datetime.datetime.now(ZoneInfo('Asia/Tehran'))
    now=now.astimezone(ZoneInfo('Asia/Tehran'))
    for r in c.execute("""SELECT a.* FROM aut_rules a JOIN aut_versions b ON b.rule=a.id AND b.version=a.version WHERE a.active AND NOT a.archived AND b.definition->>'trigger'='schedule'"""):
        s=define(c,r)['schedule']
        if s.get('monthly_end') and not adapters.jalali_month_end(now):continue
        if s.get('workday') and not adapters.workday(c,now.date()):continue
        if now.weekday() not in s['days'] or (now.hour,now.minute)<(s['hour'],s['minute']):continue
        if r['changed_at'].astimezone(ZoneInfo('Asia/Tehran'))>now.replace(hour=s['hour'],minute=s['minute'],second=0,microsecond=0):continue
        enqueue(c,r,'slot:'+now.date().isoformat())
    due_late(c,now)
def worker(connect):
    while True:
        try:
            with connect() as c:scheduler(c)
            for _ in range(10):
                with connect() as c:more=step(c)
                if not more:break
            time.sleep(3)
        except Exception:
            logging.exception('automation worker');time.sleep(10)
def overview(c,u):
    result=[]
    for r in c.execute('SELECT * FROM aut_rules WHERE owner=%s ORDER BY changed_at DESC LIMIT 100',(u['id'],)):
        if not project_ok(c,u,r['project'],'execute') or not ua.allowed(c,u,'automation',r['id'],action='view',project=r['project'],base_allowed=True):continue
        runs=[]
        for x in c.execute('SELECT id,task,status,cursor,attempt,error,created_at,finished_at,subject_kind,subject_id,subject_scope,field FROM aut_runs WHERE rule=%s ORDER BY created_at DESC LIMIT 30',(r['id'],)):
            if x['task'] and not task_ok(c,u,x['task'],r['project'],'view'):continue
            try:adapters.subject_allowed(c,u,r['project'],x['subject_kind'],x['subject_id'],x['subject_scope'],x['field'])
            except (PermissionError,ValueError):continue
            x=dict(x)
            for k in ('task','subject_kind','subject_id','subject_scope','field'):x.pop(k)
            x.update(created_at=x['created_at'].isoformat(),finished_at=x['finished_at'] and x['finished_at'].isoformat())
            x['steps']=[dict(s,at=s['at'].isoformat()) for s in c.execute('SELECT idx,action,status,at FROM aut_steps WHERE run=%s ORDER BY idx',(x['id'],))]
            runs.append(x)
        data=dict(r);data['changed_at']=r['changed_at'].isoformat();data['definition']=define(c,r);data['runs']=runs
        data['versions']=[v['version'] for v in c.execute('SELECT version FROM aut_versions WHERE rule=%s ORDER BY version DESC LIMIT 100',(r['id'],))]
        result.append(data)
    return {'rules':result}
def due_late(c,now):
    day=now.date()
    for r in c.execute("""SELECT a.* FROM aut_rules a JOIN aut_versions b ON b.rule=a.id AND b.version=a.version WHERE a.active AND NOT a.archived AND b.definition->>'trigger' IN ('task.due','task.late')"""):
        d=define(c,r);before=d.get('days_before',0)
        if d['trigger']=='task.due':target=day+datetime.timedelta(days=before)
        else:target=day-datetime.timedelta(days=1)
        # One event per task/deadline. No retrospective flood for old overdue work.
        for t in c.execute("""SELECT e.payload,t.id,t.due FROM task_index t JOIN entities e ON e.kind='tasks' AND e.id=t.id
          WHERE t.project=%s AND t.status<>2 AND t.due=%s ORDER BY t.id LIMIT 1000""",(r['project'],target)):
            enqueue(c,r,'due:'+t['id']+':'+t['due'].isoformat(),t['id'],after=snapshot(t['payload']))
def detailed_dry(c,u,rid,t=None):
    import task_assignment as assignment
    r=getrule(c,u,rid);d=define(c,r);current=None;snap={}
    if t:
        if not task_ok(c,u,t,r['project'],'view'):raise PermissionError()
        current=store.one(c,'tasks',t)
        if not current or str(current.get('project'))!=str(r['project']):raise PermissionError()
        snap=snapshot(current)
    match=evaluate(d.get('condition',{}),{},snap)
    details=[];i=0
    while i<len(d['actions']) and match:
        act=d['actions'][i];typ=act['type'];item={'action':typ,'index':i}
        try:
            if typ in adapters.EXTRA_ACTIONS:item.update(adapters.preflight(c,u,r['project'],act,current))
            elif typ in ('task.create','task.subtask'):
                if not assignment.allows(c,ua.actor(c,u),act.get('uid'),str(r['project']),create=True):raise PermissionError()
                adapters.project_permission(c,u,r['project']);item.update(title=act['title'],recipient=act.get('uid'))
                if typ=='task.subtask':
                    if not current or not task_ok(c,u,t,r['project'],'edit'):raise PermissionError()
                    item['parent']=t
                if act.get('uid'):adapters.recipient(c,u,r['project'],act['uid'])
            elif typ=='task.patch':
                if not current:raise PermissionError()
                for k in act['patch']:
                    if not task_ok(c,u,t,r['project'],{'state':'status','uid':'assign','level':'edit'}[k]):raise PermissionError()
                if 'uid' in act['patch'] and act['patch']['uid']!=current.get('uid') and not assignment.allows(c,ua.actor(c,u),act['patch']['uid'],str(r['project']),change=True,current=current.get('uid')):raise PermissionError()
                item.update(task=t,patch=act['patch'])
                if act['patch'].get('uid'):adapters.recipient(c,u,r['project'],act['patch']['uid'],t)
            elif typ=='branch':
                skip=0 if evaluate(act['condition'],{},snap) else act['skip']
                item['skipped']=skip;i+=skip
            elif typ=='wait':item['seconds']=act['seconds']
            item['permitted']=True
        except (ValueError,PermissionError,KeyError):item={'action':typ,'index':i,'permitted':False}
        details.append(item);i+=1
    return {'matches':match,'task':t,'steps':[x['action'] for x in details],'preview':details,'note':'Current snapshot only; no effects applied'}
