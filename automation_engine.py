"""Internal automation engine. No external I/O; one durable transactional step per claim."""
import time,uuid,datetime,json,logging
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import user_access as ua
from arc import tasks,store
import automation_adapters as adapters
import automation_webhooks as hooks

TRIGGERS={'task.created','task.status','task.assignee','task.priority','task.completed','manual','schedule','webhook'} | adapters.EXTRA_TRIGGERS
FIELDS={'state':int,'level':int,'uid':int,'has_doc':bool,'due':str}
OPS={'eq','ne','gt','lt','range','empty','present','changed'}
ACTIONS={'task.create','task.subtask','task.patch','wait','approval','branch','webhook.send'} | adapters.EXTRA_ACTIONS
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
    ALTER TABLE aut_versions ADD COLUMN IF NOT EXISTS created_at timestamptz;
    ALTER TABLE aut_versions ADD COLUMN IF NOT EXISTS created_by integer;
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
    hooks.ensure(c)
def project_ok(c,u,p,action='execute'):
    a=ua.actor(c,u)
    # Policies are incomplete for all automation trigger snapshots/adapters.
    # Until audited, never execute a restricted actor's queued rule.
    import user_enforce as ue
    if ue.engaged(c,a):return False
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
from automation_conditions import condition,evaluate
import automation_conditions as condcore
import automation_schedule as schedulecore
def validate(d):
    req(isinstance(d,dict) and set(d)<={'trigger','condition','actions','schedule','field','sheet','days_before','endpoint'})
    req(d.get('trigger') in TRIGGERS)
    condition(d.get('condition',{}))
    allfields=condcore.fields(d.get('condition',{}))
    acts=d.get('actions');req(isinstance(acts,list) and 0<len(acts)<=16)
    for i,a in enumerate(acts):
        req(isinstance(a,dict) and a.get('type') in ACTIONS)
        t=a['type']
        if t=='webhook.send':
            hooks.validate_action(a);req(i>0 and acts[i-1].get('type')=='approval')
        elif t in adapters.EXTRA_ACTIONS:adapters.validate(a)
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
            condition(a['condition']);allfields|=condcore.fields(a['condition'])
    if any(f.startswith('record.') for f in allfields):req(d['trigger'] in ('record.changed','field.changed'))
    if d['trigger']=='schedule':
        req(not any(a['type']=='task.patch' for a in acts))
        schedulecore.validate(d.get('schedule'))
    else:req('schedule' not in d)
    if d['trigger']=='field.changed':adapters.ident(d.get('field'));adapters.ident(d.get('sheet'))
    else:req('field' not in d and 'sheet' not in d)
    if d['trigger']=='webhook':hooks.slug(d.get('endpoint'))
    else:req('endpoint' not in d)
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
    c.execute('INSERT INTO aut_versions(rule,version,definition,created_at,created_by) VALUES(%s,%s,%s,clock_timestamp(),%s)',(rid,version,Jsonb(v),u['id']))
    if version>1:
        c.execute("UPDATE aut_runs SET status='cancelled',finished_at=clock_timestamp(),error='version_changed' WHERE rule=%s AND version<>%s AND status IN ('queued','retry','approval','delivery_wait')",(rid,version))
        hooks.cancel_pending(c,rid)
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
    if not active or archive:
        c.execute("UPDATE aut_runs SET status='cancelled',finished_at=clock_timestamp() WHERE rule=%s AND status IN ('queued','retry','approval','delivery_wait')",(rid,))
        hooks.cancel_pending(c,rid)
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
            wanted=condcore.fields(d.get('condition',{}))
            for a in acts:
                if a['type']=='branch':wanted|=condcore.fields(a['condition'])
            if any(k.startswith('record.') for k in wanted):
                bef, aft=condcore.record_context(c,u,r,wanted)
                snap={'before':{**snap['before'],**bef},'after':{**snap['after'],**aft}}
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
            if typ=='webhook.send':
                hooks.queue(c,u,r,act)
                step_record(c,r,typ,'queued')
                c.execute("UPDATE aut_runs SET status='delivery_wait' WHERE id=%s",(r['id'],))
                return True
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
    if not project_ok(c,u,p):raise PermissionError()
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
    if op=='restore_archive':
        req(r['archived']);set_active(c,u,rid,False,False)
    elif op=='activate':
        if r['archived']:raise ValueError()
        hooks.activation(r,define(c,r))
        set_active(c,u,rid,True)
    elif op=='disable':set_active(c,u,rid,False)
    elif op=='archive':set_active(c,u,rid,False,True)
    elif op=='version_info':return version_info(c,u,rid,body.get('version'))
    elif op=='restore_version':
        selected=version_info(c,u,rid,body.get('selected'))
        req(type(body.get('version')) is int and body['version']==r['version'])
        return save(c,u,{'name':r['name'],'description':r['description'],'project':r['project'],'version':r['version'],'definition':selected['definition']},rid)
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
    elif op in ('approve','reject','retry','retry_delivery'):
        run=c.execute('SELECT * FROM aut_runs WHERE rule=%s AND id=%s FOR UPDATE',(rid,body.get('run'))).fetchone()
        req(run and r['active'] and run['version']==r['version'])
        adapters.subject_allowed(c,u,r['project'],run['subject_kind'],run['subject_id'],run['subject_scope'],run['field'])
        if run['task'] and not task_ok(c,u,run['task'],r['project'],'view'):raise PermissionError()
        if op=='retry_delivery':
            hooks.retry_delivery(c,u,r,run)
        elif op=='retry':
            req(run['status']=='failed' and not c.execute('SELECT 1 FROM aut_hook_outbox WHERE run=%s AND step=%s',(run['id'],run['cursor'])).fetchone());c.execute("UPDATE aut_runs SET status='queued',attempt=0,due=clock_timestamp(),error=NULL,finished_at=NULL WHERE id=%s",(run['id'],))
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
        slot=schedulecore.slot(c,define(c,r)['schedule'],now,r['changed_at'])
        if slot:enqueue(c,r,slot)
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
            x['deliveries']=[dict(y) for y in c.execute('SELECT step,target,status,attempt,error FROM aut_hook_outbox WHERE run=%s ORDER BY step',(x['id'],))]
            runs.append(x)
        data=dict(r);data['changed_at']=r['changed_at'].isoformat();data['definition']=define(c,r);data['runs']=runs
        data['versions']=[v['version'] for v in c.execute('SELECT version FROM aut_versions WHERE rule=%s ORDER BY version DESC LIMIT 100',(r['id'],))]
        result.append(data)
    return {'rules':result,'webhooks':hooks.metadata(c,u)}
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
def detailed_dry(c,u,rid,t=None,record=None):
    import task_assignment as assignment
    r=getrule(c,u,rid);d=define(c,r);current=None;snap={}
    if t:
        if not task_ok(c,u,t,r['project'],'view'):raise PermissionError()
        current=store.one(c,'tasks',t)
        if not current or str(current.get('project'))!=str(r['project']):raise PermissionError()
        snap=snapshot(current)
    if record:
        req(d['trigger'] in ('record.changed','field.changed') and t is None and isinstance(record,dict) and set(record)=={'sheet','row','field'})
        sid=adapters.ident(record['sheet']);row=adapters.ident(record['row']);fid=adapters.ident(record['field'])
        if d['trigger']=='field.changed':req(sid==d['sheet'] and fid==d['field'])
        adapters.resolve(c,u,{'kind':'record','id':row,'scope':sid},r['project'])
        if not ua.allowed(c,u,'column',fid,action='view',project=r['project'],sheet=sid,base_allowed=True):raise PermissionError()
        import workbook
        f=next((x for x in workbook.defs(c,sid) if x['id']==fid),None);req(f is not None)
        v=c.execute('SELECT r.cells->>(f.ordinal-1) value FROM sheet_records r JOIN sheet_fields f USING(sheet) WHERE r.sheet=%s AND r.row_key=%s AND f.field_key=%s',(sid,row,fid)).fetchone()
        req(v is not None)
        typ=condcore.field_kind(f['type'])
        if typ:snap[typ]=condcore.cast_cell(typ,v['value'])
    match=evaluate(d.get('condition',{}),{},snap)
    details=[];i=0
    while i<len(d['actions']) and match:
        act=d['actions'][i];typ=act['type'];item={'action':typ,'index':i}
        try:
            if typ=='webhook.send':item.update(hooks.preflight(c,u,r['project'],act))
            elif typ in adapters.EXTRA_ACTIONS:item.update(adapters.preflight(c,u,r['project'],act,current))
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
    return {'matches':match,'task':t,'record':record,'steps':[x['action'] for x in details],'preview':details,'note':'Current snapshot only; no effects applied'}

def version_info(c,u,rid,v):
    r=getrule(c,u,rid);req(type(v) is int and 1<=v<=r['version'])
    row=c.execute('SELECT version,definition,created_at FROM aut_versions WHERE rule=%s AND version=%s',(rid,v)).fetchone()
    req(row is not None)
    return dict(version=row['version'],definition=row['definition'],created_at=row['created_at'] and row['created_at'].isoformat())
