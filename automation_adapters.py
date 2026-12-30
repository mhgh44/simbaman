"""Server-internal adapters. Actions only via existing services; no external calls here."""
import datetime,re
from zoneinfo import ZoneInfo
import user_access as ua
from arc import store
import relation_engine as rel
ID=re.compile(r'[A-Za-z0-9_:.@-]{1,128}\Z')
EXTRA_ACTIONS={'notification','reminder','comment','record.create','document.create','relation.create'}
EXTRA_TRIGGERS={'task.comment','task.mention','task.due','task.late','document.changed','record.created','record.changed','field.changed','relation.created','meeting.created'}
def require(ok):
    if not ok:raise ValueError('invalid adapter')
def ident(x):
    require(isinstance(x,str) and ID.fullmatch(x));return x
def txt(x,maxlen=1500):
    require(isinstance(x,str) and 0<len(x.strip())<=maxlen)
def validate(act):
    t=act['type']
    if t in ('notification','reminder'):
        require(set(act)<={'type','uid','text','minutes','urgent'})
        require(type(act.get('uid')) is int and act['uid']>0);txt(act.get('text'))
        if t=='reminder':require(type(act.get('minutes')) is int and 1<=act['minutes']<=525600 and 'urgent' not in act)
        else:require('minutes' not in act and type(act.get('urgent',False)) is bool)
    elif t=='comment':
        require(set(act)=={'type','text'});txt(act['text'],2000)
    elif t=='record.create':
        require(set(act)=={'type','sheet','values'});ident(act['sheet'])
        v=act['values'];require(isinstance(v,dict) and len(v)<=50)
        for k,x in v.items():ident(k);require(isinstance(x,str) and len(x)<=1000)
    elif t=='document.create':
        require(set(act)=={'type','template','title'});ident(act['template']);txt(act['title'],300)
    elif t=='relation.create':
        require(set(act)=={'type','relation_type','source','target'});ident(act['relation_type'])
        for r in (act['source'],act['target']):
            k,s,i=rel.ref(r);require(k in {'task','document','sheet','record','project'});ident(i)
    else:raise ValueError()
def resolve(c,u,ref,p,action='view'):
    k,s,i=rel.ref(ref);data=rel.Resolver(c,u).need((k,s,i),write=action!='view')
    if str(data['project'])!=str(p):raise PermissionError()
    kind={'document':'doc','task':'task','record':'record','sheet':'sheet','project':'project'}[k]
    if not ua.allowed(c,u,kind,i,action=action,project=p,sheet=s or None,base_allowed=True):raise PermissionError()
    return data
def project_permission(c,u,p,action='create'):
    if not ua.allowed(c,u,'project',str(p),action=action,project=p,base_allowed=ua.native_project_allowed(c,u,p)):raise PermissionError()
def recipient(c,u,p,uid,task=None):
    if task:resolve(c,uid,{'kind':'task','id':task},p)
    else:project_permission(c,uid,p,'view')
    if not ua.native_project_allowed(c,u,p):raise PermissionError()
def preflight(c,u,p,act,current):
    t=act['type'];tid=current and current['id']
    if t in ('notification','reminder'):
        recipient(c,u,p,act['uid'],tid);project_permission(c,u,p,'create')
        return {'recipient':act['uid'],'action':t}
    if t=='comment':
        if not tid:raise PermissionError()
        resolve(c,u,{'kind':'task','id':tid},p,'comment')
        return {'task':tid,'action':t}
    if t=='record.create':
        resolve(c,u,{'kind':'sheet','id':act['sheet']},p,'create')
        import workbook
        defs={f['id']:f for f in workbook.defs(c,act['sheet'])}
        for fid,v in act['values'].items():
            if fid not in defs or not ua.allowed(c,u,'column',fid,action='edit',project=p,sheet=act['sheet'],base_allowed=True):raise PermissionError()
            workbook.normalized(defs[fid],v)
        return {'sheet':act['sheet'],'action':t,'fields':list(act['values'])}
    if t=='document.create':
        import doc_tree
        project_permission(c,u,p)
        template=doc_tree.get_template(c,u,act['template'])
        if template['scope']=='project' and str(template['project'])!=str(p):raise PermissionError()
        return {'template':act['template'],'action':t}
    if t=='relation.create':
        resolve(c,u,act['source'],p,'edit');resolve(c,u,act['target'],p,'edit')
        return {'source':act['source'],'target':act['target'],'action':t}
    raise ValueError()
def execute(c,u,r,act,current):
    p=r['project'];t=act['type'];tid=current and current['id']
    import user_enforce as ue
    if ue.engaged(c,u):raise PermissionError()
    preflight(c,u,p,act,current)
    if t=='notification':
        import ntf_engine
        eid=str(tid or p);kind='task' if tid else 'project'
        # NTF selects app/Bale/push according to current verified user's policy.
        # An action never calls external network directly.
        result=ntf_engine.publish(c,act['uid'],'generic',kind,eid,act['text'],
             'aut:'+r['id']+':'+str(r['cursor']),urgent=act.get('urgent',False),source_project=str(p))
        if not result:raise PermissionError()
    elif t=='reminder':
        due=int(datetime.datetime.now(datetime.timezone.utc).timestamp())+act['minutes']*60
        rid=c.execute('INSERT INTO reminders(uid,text,ts,extra_task,project) VALUES(%s,%s,%s,%s,%s) RETURNING id',(act['uid'],act['text'],due,tid,p)).fetchone()['id']
        import personal_notice as pn
        pn.reminder(c,act['uid'],rid,channel='automation',project=p,task_id=tid)
    elif t=='comment':
        import task_discussion
        task_discussion.action(c,u,{'op':'create','task':tid,'text':act['text'],'mentions':[]},channel='automation')
    elif t=='record.create':
        import workbook
        out=workbook.action(c,u,{'sheet':act['sheet'],'action':'addrow','values':act['values']})
        if out.get('error'):raise ValueError()
    elif t=='document.create':
        import doc_tree
        doc_tree.action(c,u,{'op':'document_create','project':str(p),'title':act['title'],'template':act['template']})
    elif t=='relation.create':
        rel.action(c,u,{'op':'create','type':act['relation_type'],'source':act['source'],'target':act['target']})
    else:raise ValueError()
def subject_allowed(c,u,p,kind,entity,scope=None,field=None):
    if kind=='meeting':
        import calendar_module
        if not calendar_module.meeting_access(c,u['id'],entity):raise PermissionError()
        m=c.execute("SELECT payload->>'project' p FROM cal_meetings WHERE id=%s AND NOT deleted",(entity.split(':')[0],)).fetchone()
        if not m or m['p']!=str(p):raise PermissionError()
    elif kind=='relation':
        e=c.execute("SELECT * FROM rel_edge WHERE id=%s AND state='active'",(entity,)).fetchone()
        if not e:raise PermissionError()
        if str(e['source_project'])!=str(p) or str(e['target_project'])!=str(p):raise PermissionError()
        for k,s,i in rel.endpoints(e):
            resolve(c,u,dict(kind=k,scope=s,id=i),p)
    elif kind:
        resolve(c,u,dict(kind=kind,scope=scope or '',id=entity),p)
        if field and not ua.allowed(c,u,'column',field,action='view',project=p,sheet=scope,base_allowed=True):raise PermissionError()
def jalali_month_end(now):
    import workbook_types as wt
    y,m,_=map(int,wt.gregorian_to_jalali(now.date()).split('-'))
    end=wt.jalali_to_gregorian(y+(m==12),1 if m==12 else m+1,1)-datetime.timedelta(days=1)
    return end==now.date()
def install(c):
    c.execute("""
    ALTER TABLE aut_runs ADD COLUMN IF NOT EXISTS subject_kind text;
    ALTER TABLE aut_runs ADD COLUMN IF NOT EXISTS subject_id text;
    ALTER TABLE aut_runs ADD COLUMN IF NOT EXISTS subject_scope text;
    ALTER TABLE aut_runs ADD COLUMN IF NOT EXISTS field text;
    CREATE OR REPLACE FUNCTION aut_external_queue(p text, tag text, eid text, tid text, kind text, sid text, sc text, fld text) RETURNS void LANGUAGE plpgsql AS $$
    DECLARE trail jsonb; r record; snap jsonb:='{}'; src text;
    BEGIN
      IF p IS NULL OR p !~ '^[0-9]+$' THEN RETURN; END IF;
      trail:=coalesce(nullif(current_setting('simba.aut_chain',true),''),'[]')::jsonb;
      IF jsonb_array_length(trail)>=8 THEN RETURN; END IF;
      src:=coalesce(nullif(current_setting('simba.aut_origin',true),''),gen_random_uuid()::text);
      IF tid IS NOT NULL THEN SELECT jsonb_build_object('state',payload->'state','level',payload->'level','uid',payload->'uid','has_doc',coalesce(payload->>'doc','')<>'','due',nullif(payload->>'due','')) INTO snap FROM entities e WHERE e.kind='tasks' AND e.id=tid; END IF;
      FOR r IN SELECT a.id,a.version FROM aut_rules a JOIN aut_versions b ON b.rule=a.id AND b.version=a.version
        WHERE a.project::text=p AND a.active AND NOT a.archived AND b.definition->>'trigger'=tag
        AND NOT(trail ? a.id)
        AND (tag<>'field.changed' OR (b.definition->>'field'=fld AND b.definition->>'sheet'=sc))
      LOOP
        IF NOT aut_reserve(src) THEN EXIT; END IF;
        INSERT INTO aut_runs(id,rule,version,event,task,chain,snapshot,subject_kind,subject_id,subject_scope,field,origin)
        VALUES(gen_random_uuid()::text,r.id,r.version,eid,tid,trail||to_jsonb(r.id),jsonb_build_object('before','{}'::jsonb,'after',coalesce(snap,'{}')),kind,sid,sc,fld,src)
        ON CONFLICT(rule,version,event) DO NOTHING;
      END LOOP;
    END $$;
    CREATE OR REPLACE FUNCTION aut_capture_more() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE p text; t text; v text; s text; fld text;
    BEGIN
      CASE TG_TABLE_NAME
      WHEN 'tsk_disc_comment' THEN
        SELECT task,project INTO t,p FROM tsk_disc_thread WHERE id=NEW.thread;
        PERFORM aut_external_queue(p,'task.comment','comment:'||NEW.id,t,NULL,NULL,NULL,NULL);
        IF jsonb_array_length(NEW.mentions)>0 THEN PERFORM aut_external_queue(p,'task.mention','mention:'||NEW.id,t,NULL,NULL,NULL,NULL); END IF;
      WHEN 'wb_record' THEN
        IF NEW.created_at IS NOT NULL THEN
          SELECT payload->>'project' INTO p FROM entities WHERE kind='sheets' AND id=NEW.sheet;
          PERFORM aut_external_queue(p,'record.created','record:'||NEW.sheet||':'||NEW.row_key,NULL,'record',NEW.row_key,NEW.sheet,NULL);
        END IF;
      WHEN 'wb_history' THEN
        IF NEW.field IS NULL OR NEW.before_value IS NOT DISTINCT FROM NEW.after_value THEN RETURN NEW; END IF;
        SELECT payload->>'project' INTO p FROM entities WHERE kind='sheets' AND id=NEW.sheet;
        PERFORM aut_external_queue(p,'record.changed','cell:'||NEW.id,NULL,'record',NEW.row_key,NEW.sheet,NEW.field);
        PERFORM aut_external_queue(p,'field.changed','cell:'||NEW.id,NULL,'record',NEW.row_key,NEW.sheet,NEW.field);
      WHEN 'entities' THEN
        IF NEW.kind='docs' AND (OLD.payload IS DISTINCT FROM NEW.payload) THEN
          PERFORM aut_external_queue(NEW.payload->>'project','document.changed','doc:'||gen_random_uuid(),NULL,'document',NEW.id,'',NULL);
        END IF;
      WHEN 'rel_edge' THEN
        IF NOT NEW.native AND NEW.source_project=NEW.target_project THEN
          PERFORM aut_external_queue(NEW.source_project,'relation.created','relation:'||NEW.id,NULL,'relation',NEW.id,'',NULL);
        END IF;
      WHEN 'cal_meetings' THEN
        IF NEW.payload->>'scope'='project' THEN
          PERFORM aut_external_queue(NEW.payload->>'project','meeting.created','meeting:'||NEW.id,NULL,'meeting',NEW.id||':'||left(NEW.payload->>'start',10),'',NULL);
        END IF;
      END CASE;
      RETURN NEW;
    END $$;
    """)
    for table,event in [('tsk_disc_comment','INSERT'),('wb_record','INSERT'),('wb_history','INSERT'),('entities','UPDATE OF payload'),('rel_edge','INSERT'),('cal_meetings','INSERT')]:
        if c.execute('SELECT to_regclass(%s) AS name',(table,)).fetchone()['name']:
            c.execute('DROP TRIGGER IF EXISTS aut_capture_more ON '+table)
            c.execute('CREATE TRIGGER aut_capture_more AFTER '+event+' ON '+table+' FOR EACH ROW EXECUTE FUNCTION aut_capture_more()')
def workday(c,date):
    import calendar_module
    cfg=calendar_module.config(c)
    return (date.weekday()+2)%7 in cfg['days'] and date.isoformat() not in {h['date'] for h in cfg['holidays']}
