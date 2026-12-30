"""Additive access policy: native authorization is a hard ceiling.
Never use a user-supplied scope. Caller resolves entity and all parent IDs first.
"""
import re,time,uuid
from psycopg.types.json import Jsonb
ROLES=('owner','admin','manager','member','viewer','guest')
KINDS={'workspace','project','task','subtask','sheet','record','column','doc','folder','attachment','report','dashboard','automation','settings'}
ACTIONS={'view','create','edit','delete','restore','assign','status','comment','upload','download','export','share','manage_permissions','execute'}
READ={'view','download','export'}
WRITE={'view','create','edit','assign','status','comment','upload','download','export'}
MANAGE=WRITE|{'delete','restore','share','execute'}
CEILING={'owner':ACTIONS,'admin':ACTIONS,'manager':MANAGE,'member':WRITE,'viewer':READ,'guest':{'view'}}
ID=re.compile(r'[A-Za-z0-9_.:@-]{1,160}\Z')
def require(ok,message='درخواست نامعتبر است.'):
    if not ok:raise ValueError(message)
def actor(c,u):
    uid=u.get('id') if isinstance(u,dict) else u
    require(type(uid) is int and uid>0)
    a=c.execute('SELECT id,role,active FROM users WHERE id=%s',(uid,)).fetchone()
    if not a or a['active']!=1 or a['role'] not in ROLES:raise PermissionError('حساب در دسترس نیست.')
    return dict(a)
def owner(c,u):
    a=actor(c,u)
    if a['role']!='owner':raise PermissionError('فقط مالک می‌تواند مجوزها را مدیریت کند.')
    return a
def key(v):
    require(isinstance(v,str) and ID.fullmatch(v),'شناسه نامعتبر است.');return v
def text(v,n=120,empty=False):
    require(isinstance(v,str) and (empty or v.strip()) and len(v.strip())<=n and not any(ord(ch)<32 or 0xD800<=ord(ch)<=0xDFFF for ch in v))
    return v.strip()
def now():return int(time.time())
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_role(
       id TEXT PRIMARY KEY,name TEXT NOT NULL UNIQUE,description TEXT NOT NULL,
       base_role TEXT NOT NULL CHECK(base_role IN ('manager','member','viewer','guest')),
       actions JSONB NOT NULL,active BOOLEAN NOT NULL DEFAULT TRUE,revision BIGINT NOT NULL DEFAULT 1,
       created_by BIGINT NOT NULL,created_at BIGINT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_role_user(
       uid BIGINT PRIMARY KEY REFERENCES users(id),role_id TEXT NOT NULL REFERENCES simba_access_role(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_group(
       id TEXT PRIMARY KEY,name TEXT NOT NULL UNIQUE,description TEXT NOT NULL,manager BIGINT REFERENCES users(id),
       active BOOLEAN NOT NULL DEFAULT TRUE,revision BIGINT NOT NULL DEFAULT 1,created_by BIGINT NOT NULL,created_at BIGINT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_group_member(
       group_id TEXT NOT NULL REFERENCES simba_access_group(id),uid BIGINT NOT NULL REFERENCES users(id),PRIMARY KEY(group_id,uid))""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_scope(
       kind TEXT NOT NULL,entity TEXT NOT NULL,action TEXT NOT NULL,restricted BOOLEAN NOT NULL DEFAULT FALSE,
       PRIMARY KEY(kind,entity,action))""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_rule(
       kind TEXT NOT NULL,entity TEXT NOT NULL,action TEXT NOT NULL,subject_kind TEXT NOT NULL CHECK(subject_kind IN ('user','group','role')),
       subject TEXT NOT NULL,effect TEXT NOT NULL CHECK(effect IN ('allow','deny')),created_by BIGINT NOT NULL,created_at BIGINT NOT NULL,
       PRIMARY KEY(kind,entity,action,subject_kind,subject))""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_session(
       token TEXT PRIMARY KEY REFERENCES sessions(token) ON DELETE CASCADE,
       id TEXT NOT NULL UNIQUE,uid BIGINT NOT NULL REFERENCES users(id),browser TEXT NOT NULL,
       login_at BIGINT,last_seen BIGINT NOT NULL)""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_access_session_uid ON simba_access_session(uid,last_seen)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_activity(
       id BIGSERIAL PRIMARY KEY,actor BIGINT NOT NULL,operation TEXT NOT NULL,kind TEXT NOT NULL,
       entity TEXT NOT NULL,ts BIGINT NOT NULL,result TEXT NOT NULL,channel TEXT NOT NULL,request_id TEXT NOT NULL,
       changes JSONB NOT NULL DEFAULT '{}')""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_access_activity_actor ON simba_access_activity(actor,id DESC)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_access_cutoff(
        uid BIGINT PRIMARY KEY REFERENCES users(id),event_id BIGINT NOT NULL,changed_at BIGINT NOT NULL)""")
def scope_keys(kind,entity_id,project=None,sheet=None,document=None,parents=()):
    require(kind in KINDS);entity=key(str(entity_id));out=[('workspace','workspace')]
    if project not in (None,''):out.append(('project',key(str(project))))
    if sheet not in (None,''):out.append(('sheet',key(str(sheet))))
    if document not in (None,''):out.append(('doc',key(str(document))))
    for k,i in parents:
        require(k in KINDS);out.append((k,key(str(i))))
    if kind in ('record','column'):
        require(sheet not in (None,''),'شناسه کاربرگ لازم است.')
        entity=key(str(sheet)+':'+entity)
    if kind=='attachment' and document not in (None,''):entity=key(str(document)+':'+entity)
    out.append((kind,entity))
    return list(dict.fromkeys(out))
def groups(c,uid):
    return {r['group_id'] for r in c.execute("""SELECT m.group_id FROM simba_access_group_member m JOIN simba_access_group g ON g.id=m.group_id WHERE m.uid=%s AND g.active""",(uid,))}
def decision(c,u,kind,entity_id,action='view',project=None,sheet=None,document=None,base_allowed=False,parents=()):
    require(action in ACTIONS)
    if base_allowed is not True:return {'allowed':False,'reason':'native_denied'}
    try:a=actor(c,u)
    except PermissionError:return {'allowed':False,'reason':'inactive'}
    needed={'view',action}
    if not needed<=CEILING[a['role']]:return {'allowed':False,'reason':'role_ceiling'}
    if a['role']=='owner':return {'allowed':True,'reason':'owner'}
    custom=c.execute("""SELECT r.id,r.base_role,r.active,r.actions FROM simba_access_role_user x JOIN simba_access_role r ON r.id=x.role_id WHERE x.uid=%s""",(a['id'],)).fetchone()
    if custom and (not custom['active'] or custom['base_role']!=a['role'] or not needed<=set(custom['actions'])):
        return {'allowed':False,'reason':'custom_role'}
    subjects={('user',str(a['id'])),('role',a['role'])}|{('group',g) for g in groups(c,a['id'])}
    if custom:subjects.add(('role',custom['id']))
    # Every inherited scope independently restricts. Deny wins.
    for k,i in scope_keys(kind,entity_id,project,sheet,document,parents):
      for permission in needed:
        rules=list(c.execute("SELECT subject_kind,subject,effect FROM simba_access_rule WHERE kind=%s AND entity=%s AND action=%s",(k,i,permission)))
        matches=[r for r in rules if (r['subject_kind'],r['subject']) in subjects]
        if any(r['effect']=='deny' for r in matches):return {'allowed':False,'reason':'explicit_deny'}
        restriction=c.execute("SELECT restricted FROM simba_access_scope WHERE kind=%s AND entity=%s AND action=%s",(k,i,permission)).fetchone()
        if restriction and restriction['restricted'] and not any(r['effect']=='allow' for r in matches):return {'allowed':False,'reason':'restricted'}
    return {'allowed':True,'reason':'native_and_policy'}
def allowed(c,u,kind,entity_id,action='view',project=None,sheet=None,document=None,base_allowed=False,parents=()):
    return decision(c,u,kind,entity_id,action,project,sheet,document,base_allowed,parents)['allowed']
def check(*args,**kw):
    if not allowed(*args,**kw):raise PermissionError('دسترسی ندارید.')
    return True
def mark_access_revoked(c,uid):
    # Serialize with delivery for this person; no network under global lock.
    c.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(uid,))
    c.execute("""INSERT INTO simba_access_cutoff(uid,event_id,changed_at)
      SELECT %s,coalesce(max(id),0),%s FROM events WHERE uid=%s
      ON CONFLICT(uid) DO UPDATE SET event_id=greatest(simba_access_cutoff.event_id,excluded.event_id),changed_at=excluded.changed_at""",(uid,now(),uid))
    for tbl in ('ai_plan','ai_jobs'):
        if c.execute("SELECT to_regclass(%s) AS present",(tbl,)).fetchone()['present']:c.execute("DELETE FROM "+tbl+" WHERE uid=%s",(uid,))
    if c.execute("SELECT to_regclass('ai_tool_proposal') AS present").fetchone()['present']:
        c.execute("UPDATE ai_tool_proposal SET state='rejected',decided=%s WHERE uid=%s AND state='pending'",(now(),uid))
    c.execute("UPDATE events SET status='local' WHERE uid=%s AND status='queued'",(uid,))
def revoke_all(c,uid):
    mark_access_revoked(c,uid)
    if c.execute("SELECT to_regclass('simba_delegate_session') AS present").fetchone()['present']:
        import impersonation
        impersonation.revoke(c,uid,'access_revoked')
    c.execute("DELETE FROM sessions WHERE uid=%s",(uid,))
    for table in ('simba_hooks','grants','phone_subs'):
        if c.execute("SELECT to_regclass(%s) AS present",(table,)).fetchone()['present']:
            c.execute("DELETE FROM "+table+" WHERE uid=%s",(uid,))
    # Suppress already queued task-related outgoing messages; later events
    # require the current ACL, not a stale permission snapshot.
    c.execute("UPDATE events SET status='local' WHERE uid=%s AND task IS NOT NULL AND status='queued'",(uid,))
def audit(c,uid,operation,kind,entity,result='ok',channel='web',request_id=None,changes=None):
    # Accept only stable IDs, bounded enum/bool/integer metadata. Never log text,
    # credentials, tokens, message contents, names or document payload.
    safe={}
    for k,v in (changes or {}).items():
        if k not in ('active','role','base_role','member','group','permission','effect','restricted','revoked','count','revision'):continue
        def value(x):
            if type(x) in (bool,int) or x is None:return x
            if isinstance(x,str) and x in set(ROLES)|ACTIONS|{'allow','deny'}:return x
            return None
        if isinstance(v,dict):safe[k]={q:value(v.get(q)) for q in ('before','after')}
        else:safe[k]=value(v)
    require(channel in ('web','bale','mcp','automation','api','system') and result in ('ok','denied','error'))
    require(isinstance(operation,str) and re.fullmatch('[a-z_.]{1,60}',operation))
    require(kind in KINDS|{'user','role','group','session','invite'})
    c.execute("INSERT INTO simba_access_activity(actor,operation,kind,entity,ts,result,channel,request_id,changes) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",(uid,operation,kind,key(str(entity)),now(),result,channel,key(request_id) if request_id else uuid.uuid4().hex,Jsonb(safe)))
def activity(c,u,limit=50,before=None,actor_id=None,kind=None):
    a=owner(c,u);require(type(limit) is int and 1<=limit<=100)
    clauses=['TRUE'];args=[]
    if before is not None:require(type(before) is int and before>0);clauses.append('id<%s');args.append(before)
    if actor_id is not None:require(type(actor_id) is int and actor_id>0);clauses.append('actor=%s');args.append(actor_id)
    if kind is not None:require(kind in KINDS|{'user','role','group','session','invite'});clauses.append('kind=%s');args.append(kind)
    args.append(limit)
    return [dict(r) for r in c.execute("SELECT id,actor,operation,kind,entity,ts,result,channel,request_id,changes FROM simba_access_activity WHERE "+" AND ".join(clauses)+" ORDER BY id DESC LIMIT %s",args)]
def _lock(c):c.execute("SELECT id FROM workspace WHERE id=1 FOR UPDATE")
def _uid(c,value):
    require(type(value) is int and value>0)
    u=c.execute("SELECT id,role,active FROM users WHERE id=%s",(value,)).fetchone()
    require(bool(u),'عضو در دسترس نیست.');return dict(u)
def role_action(c,u,d):
    a=owner(c,u);_lock(c);op=d.get('op')
    if op=='assign':
        target=_uid(c,d.get('uid'))
        if target['role'] in ('owner','admin'):raise PermissionError('نقش مالک و مدیر اصلی تغییر نمی‌کند.')
        rid=d.get('role_id')
        if rid is None:c.execute('DELETE FROM simba_access_role_user WHERE uid=%s',(target['id'],))
        else:
            r=c.execute('SELECT base_role,active FROM simba_access_role WHERE id=%s',(key(rid),)).fetchone()
            require(r and r['active'] and r['base_role']==target['role'],'نقش باید با نقش پایه فعلی سازگار باشد.')
            c.execute("INSERT INTO simba_access_role_user(uid,role_id) VALUES(%s,%s) ON CONFLICT(uid) DO UPDATE SET role_id=excluded.role_id",(target['id'],rid))
        revoke_all(c,target['id']);audit(c,a['id'],'role.assign','user',target['id']);return {'ok':True}
    rid=key(d.get('id')) if op!='create' else uuid.uuid4().hex
    prior=c.execute('SELECT * FROM simba_access_role WHERE id=%s FOR UPDATE',(rid,)).fetchone()
    if op=='create':
        base=d.get('base_role');require(base in CEILING and base not in ('owner','admin'))
        actions=d.get('actions',sorted(CEILING[base]))
        require(isinstance(actions,list) and all(isinstance(x,str) for x in actions) and set(actions)<=CEILING[base])
        c.execute('INSERT INTO simba_access_role(id,name,description,base_role,actions,created_by,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s)',(rid,text(d.get('name')),text(d.get('description',''),500,True),base,Jsonb(sorted(set(actions))),a['id'],now()))
    elif op in ('edit','disable','enable'):
        require(prior and type(d.get('revision')) is int and d['revision']==prior['revision'],'نقش تغییر کرده است.')
        members=[r['uid'] for r in c.execute('SELECT uid FROM simba_access_role_user WHERE role_id=%s',(rid,))]
        if op=='disable':require(not members,'ابتدا کاربران را به نقش دیگری منتقل کنید.')
        active=op!='disable' if op!='edit' else prior['active']
        actions=d.get('actions',prior['actions']);require(isinstance(actions,list) and all(isinstance(x,str) for x in actions) and set(actions)<=CEILING[prior['base_role']])
        c.execute('UPDATE simba_access_role SET name=%s,description=%s,actions=%s,active=%s,revision=revision+1 WHERE id=%s',(text(d.get('name',prior['name'])),text(d.get('description',prior['description']),500,True),Jsonb(sorted(set(actions))),active,rid))
        for uid in members:revoke_all(c,uid)
    else:require(False)
    audit(c,a['id'],'role.'+op,'role',rid)
    return dict(c.execute('SELECT id,name,description,base_role,actions,active,revision FROM simba_access_role WHERE id=%s',(rid,)).fetchone())
def group_action(c,u,d):
    a=owner(c,u);_lock(c);op=d.get('op');rid=uuid.uuid4().hex if op=='create' else key(d.get('id'))
    prior=c.execute('SELECT * FROM simba_access_group WHERE id=%s FOR UPDATE',(rid,)).fetchone()
    if op=='create':
        manager=d.get('manager')
        if manager is not None:require(_uid(c,manager)['active']==1)
        c.execute('INSERT INTO simba_access_group(id,name,description,manager,created_by,created_at) VALUES(%s,%s,%s,%s,%s,%s)',(rid,text(d.get('name')),text(d.get('description',''),500,True),manager,a['id'],now()))
    elif op in ('edit','disable','enable'):
        require(prior and type(d.get('revision')) is int and d['revision']==prior['revision'],'گروه تغییر کرده است.')
        manager=d.get('manager',prior['manager'])
        if manager is not None:require(_uid(c,manager)['active']==1)
        active=op!='disable' if op!='edit' else prior['active']
        c.execute('UPDATE simba_access_group SET name=%s,description=%s,manager=%s,active=%s,revision=revision+1 WHERE id=%s',(text(d.get('name',prior['name'])),text(d.get('description',prior['description']),500,True),manager,active,rid))
        for x in c.execute('SELECT m.uid FROM simba_access_group_member m JOIN users u ON u.id=m.uid WHERE m.group_id=%s AND u.role<>\'owner\'',(rid,)):revoke_all(c,x['uid'])
    elif op in ('add_member','remove_member'):
        require(prior and prior['active'],'گروه در دسترس نیست.');m=_uid(c,d.get('uid'))
        if op=='add_member':
            require(m['active']==1);c.execute('INSERT INTO simba_access_group_member(group_id,uid) VALUES(%s,%s) ON CONFLICT DO NOTHING',(rid,m['id']))
        else:c.execute('DELETE FROM simba_access_group_member WHERE group_id=%s AND uid=%s',(rid,m['id']))
        if m['role']!='owner':revoke_all(c,m['id'])
    else:require(False)
    audit(c,a['id'],'group.'+op,'group',rid)
    return dict(c.execute('SELECT id,name,description,manager,active,revision FROM simba_access_group WHERE id=%s',(rid,)).fetchone())
def policy_action(c,u,d,scope):
    """scope must be a server-resolved (kind, canonical_id) tuple, not payload."""
    a=owner(c,u);_lock(c);kind,entity=scope;require(kind in KINDS);entity=key(entity)
    action=d.get('action');require(action in ACTIONS)
    op=d.get('op')
    if op=='restrict':
        val=d.get('restricted');require(type(val) is bool)
        c.execute('INSERT INTO simba_access_scope(kind,entity,action,restricted) VALUES(%s,%s,%s,%s) ON CONFLICT(kind,entity,action) DO UPDATE SET restricted=excluded.restricted',(kind,entity,action,val))
    elif op in ('set','remove'):
        sk=d.get('subject_kind');sub=d.get('subject')
        require(sk in ('user','group','role'))
        if sk=='user':
            user=_uid(c,sub);require(user['role']!='owner','دسترسی مالک محدود نمی‌شود.');sub=str(user['id'])
        else:
            sub=key(sub)
            require((sk=='group' and c.execute('SELECT 1 FROM simba_access_group WHERE id=%s',(sub,)).fetchone()) or (sk=='role' and (sub in ROLES[1:] or c.execute('SELECT 1 FROM simba_access_role WHERE id=%s',(sub,)).fetchone())))
        if op=='set':
            effect=d.get('effect');require(effect in ('allow','deny'))
            c.execute("""INSERT INTO simba_access_rule(kind,entity,action,subject_kind,subject,effect,created_by,created_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(kind,entity,action,subject_kind,subject) DO UPDATE SET effect=excluded.effect,created_by=excluded.created_by,created_at=excluded.created_at""",(kind,entity,action,sk,sub,effect,a['id'],now()))
        else:c.execute('DELETE FROM simba_access_rule WHERE kind=%s AND entity=%s AND action=%s AND subject_kind=%s AND subject=%s',(kind,entity,action,sk,sub))
    else:require(False)
    # Conservative invalidation: a change may revoke an inherited or group
    # right; clear all potentially affected non-owner sessions and queued data.
    if op=='restrict':affected=[r['id'] for r in c.execute("SELECT id FROM users WHERE active=1 AND role<>'owner' ORDER BY id")]
    elif sk=='user':affected=[int(sub)]
    elif sk=='group':affected=[r['uid'] for r in c.execute("SELECT m.uid FROM simba_access_group_member m JOIN users u ON u.id=m.uid WHERE m.group_id=%s AND u.role<>'owner' ORDER BY m.uid",(sub,))]
    elif sub in ROLES:affected=[r['id'] for r in c.execute("SELECT id FROM users WHERE active=1 AND role=%s AND role<>'owner' ORDER BY id",(sub,))]
    else:affected=[r['uid'] for r in c.execute("SELECT uid FROM simba_access_role_user WHERE role_id=%s ORDER BY uid",(sub,))]
    for uid in affected:revoke_all(c,uid)
    c.execute('UPDATE workspace SET rev=rev+1 WHERE id=1')
    audit(c,a['id'],'policy.'+op,kind,entity,changes={'permission':action})
    return {'ok':True}
def overview(c,u):
    owner(c,u)
    roles=[dict(r) for r in c.execute("""SELECT r.id,r.name,r.description,r.base_role,r.actions,r.active,r.revision,
      (SELECT count(*) FROM simba_access_role_user x WHERE x.role_id=r.id) AS members FROM simba_access_role r ORDER BY name""")]
    groups_=[dict(r) for r in c.execute("""SELECT g.id,g.name,g.description,g.manager,g.active,g.revision,
      ARRAY(SELECT uid FROM simba_access_group_member x WHERE x.group_id=g.id ORDER BY uid) AS members FROM simba_access_group g ORDER BY name""")]
    return {'roles':roles,'groups':groups_,'role_users':[dict(r) for r in c.execute("SELECT uid,role_id FROM simba_access_role_user ORDER BY uid")],
      'native_ceilings':{k:sorted(v) for k,v in CEILING.items()},'actions':sorted(ACTIONS)}
def browser_family(ua):
    ua=(ua or '')[:1000].lower()
    browser=next((x for x,v in [('Edge','edg/'),('Opera','opr/'),('Firefox','firefox/'),('Chrome','chrome/'),('Safari','safari/')] if v in ua),'مرورگر ناشناس')
    device=next((x for x,v in [('Android','android'),('iOS','iphone'),('iPadOS','ipad'),('Windows','windows'),('macOS','macintosh'),('Linux','linux')] if v in ua),'دستگاه ناشناس')
    return browser+' / '+device
def session_seen(c,u,token_hash,ua='',login=False):
    a=actor(c,u);stamp=now()
    # Caller passes already authenticated internal hash, not client-supplied ID.
    if not c.execute('SELECT 1 FROM sessions WHERE token=%s AND uid=%s AND expires>%s',(token_hash,a['id'],stamp)).fetchone():raise PermissionError('نشست منقضی است.')
    prior=c.execute('SELECT last_seen FROM simba_access_session WHERE token=%s',(token_hash,)).fetchone()
    if prior and prior['last_seen']>=stamp-60:return
    c.execute("""INSERT INTO simba_access_session(token,id,uid,browser,login_at,last_seen) VALUES(%s,%s,%s,%s,%s,%s)
        ON CONFLICT(token) DO UPDATE SET last_seen=excluded.last_seen WHERE simba_access_session.last_seen<excluded.last_seen-60""",(token_hash,uuid.uuid4().hex,a['id'],browser_family(ua),stamp if login else None,stamp))
def sessions(c,u,current_hash):
    a=actor(c,u);stamp=now()
    for r in c.execute("""SELECT s.token FROM sessions s LEFT JOIN simba_access_session x ON x.token=s.token
      WHERE s.uid=%s AND s.expires>%s AND x.token IS NULL""",(a['id'],stamp)):
        c.execute('INSERT INTO simba_access_session(token,id,uid,browser,last_seen) VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',(r['token'],uuid.uuid4().hex,a['id'],'نامشخص',0))
    return [dict(r) for r in c.execute("""SELECT x.id,x.browser,x.login_at,NULLIF(x.last_seen,0) AS last_seen,s.expires,
      x.token=%s AS current FROM simba_access_session x JOIN sessions s ON s.token=x.token WHERE x.uid=%s AND s.expires>%s ORDER BY current DESC,last_seen DESC NULLS LAST""",(current_hash,a['id'],stamp))]
def session_action(c,u,current_hash,d):
    a=actor(c,u);op=d.get('op')
    if op=='others':n=c.execute('DELETE FROM sessions WHERE uid=%s AND token<>%s',(a['id'],current_hash)).rowcount
    elif op=='revoke':
        n=c.execute('DELETE FROM sessions s USING simba_access_session x WHERE s.token=x.token AND s.uid=%s AND x.id=%s AND s.token<>%s',(a['id'],key(d.get('id')),current_hash)).rowcount
        require(n==1,'نشست در دسترس نیست یا نشست فعلی است.')
    else:require(False)
    if c.execute("SELECT to_regclass('simba_delegate_session') AS present").fetchone()['present']:
        import impersonation
        impersonation.revoke(c,a['id'],'session_revoked')
    audit(c,a['id'],'session.revoke','session','self',changes={'revoked':n})
    return {'revoked':n}
def native_project_allowed(c,u,project):
    """Current native project visibility, standalone; guests have no project pages."""
    try:a=actor(c,u)
    except PermissionError:return False
    if a['role']=='guest':return False
    if project in (None,''):return True
    require(str(project).isdigit())
    return bool(c.execute("""SELECT 1 FROM projects p WHERE p.id=%s AND
       (NOT p.restricted OR %s IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=%s))""",(int(project),a['role'],a['id'])).fetchone())
def native_task_allowed(c,u,tid,write=False):
    """Fresh check for all channels, including assigned-task reminders.
    Does not rely on cached caller role, group membership, or task title."""
    try:a=actor(c,u)
    except PermissionError:return False
    if write and a['role'] not in ('owner','admin','manager','member'):return False
    x=c.execute('SELECT project,assignee FROM task_index WHERE id=%s',(key(tid),)).fetchone()
    if not x:return False
    if a['role']=='guest':
        return not write and x['assignee']==a['id'] and (x['project'] is None or bool(c.execute('SELECT 1 FROM projects WHERE id=%s AND NOT restricted',(x['project'],)).fetchone()))
    return native_project_allowed(c,a,x['project'])
# Trusted aliases below are internal constants, never interpolated from request.
TASK_VISIBLE_SQL="""(u.active=1 AND
 ((u.role='guest' AND t.assignee=u.id AND (t.project IS NULL OR EXISTS(SELECT 1 FROM projects p0 WHERE p0.id=t.project AND NOT p0.restricted)))
 OR (u.role<>'guest' AND (t.project IS NULL OR EXISTS(SELECT 1 FROM projects p0 WHERE p0.id=t.project AND
  (NOT p0.restricted OR u.role IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members pm WHERE pm.project=p0.id AND pm.uid=u.id)))))))"""
def assigned_tasks(c,uid,open_only=True):
    rows=[r['payload'] for r in c.execute("SELECT e.payload FROM entities e JOIN task_index t ON t.id=e.id JOIN users u ON u.id=t.assignee WHERE e.kind='tasks' AND t.assignee=%s AND "+TASK_VISIBLE_SQL+(" AND t.status<>2" if open_only else "")+" ORDER BY e.position",(uid,))]
    import user_enforce as ue
    return [ue.scrub_task(c,uid,t) for t in rows if ue.task_payload(c,uid,t)] if ue.engaged(c,uid) else rows
def project_summary(c,uid):
    import user_enforce as ue
    if ue.engaged(c,uid):
        grouped={}
        for t in assigned_tasks(c,uid,False):
            p=str(t.get('project') or '')
            title='کارهای من' if ua.actor(c,uid)['role']=='guest' else 'بدون پروژه'
            if p and ua.actor(c,uid)['role']!='guest':
                r=c.execute('SELECT title FROM projects WHERE id=%s',(int(p),)).fetchone()
                if r:title=r['title']
            g=grouped.setdefault(title,{'title':title,'total':0,'done':0});g['total']+=1;g['done']+=int(t['state']==2)
        return [grouped[k] for k in sorted(grouped)[:25]]
    return list(c.execute("""SELECT CASE WHEN u.role='guest' THEN 'کارهای من' ELSE coalesce(p.title,'بدون پروژه') END AS title,
      count(*) AS total,count(*) FILTER(WHERE t.status=2) AS done FROM task_index t JOIN users u ON u.id=t.assignee
      LEFT JOIN projects p ON p.id=t.project WHERE t.assignee=%s AND """+TASK_VISIBLE_SQL+" GROUP BY 1 ORDER BY 1 LIMIT 25",(uid,)))
def _task_ref_visible(uid_expr,task_expr):
    return "(EXISTS(SELECT 1 FROM task_index t JOIN users u ON u.id="+uid_expr+" WHERE t.id="+task_expr+" AND "+TASK_VISIBLE_SQL+"))"
EVENT_VISIBLE_SQL="""((e.task IS NULL AND (e.side IN ('web','bale') OR e.id>coalesce((SELECT event_id FROM simba_access_cutoff x WHERE x.uid=e.uid),0)))
 OR (e.task IS NOT NULL AND """+_task_ref_visible("e.uid","e.task")+"))"
# Context is stricter than display: never feed any earlier unscoped dialogue
# into AI after a privilege drop; keep rows physically unchanged for history.
EVENT_CONTEXT_SQL=EVENT_VISIBLE_SQL+" AND e.id>coalesce((SELECT event_id FROM simba_access_cutoff x WHERE x.uid=e.uid),0)"
REMINDER_VISIBLE_SQL="""((reminders.task IS NULL AND reminders.extra_task IS NULL)
 OR """+_task_ref_visible("reminders.uid","coalesce(reminders.task,reminders.extra_task)")+")"
def delivery_event(c,uid,event,chat=None,endpoint=None):
    """Lock one account while authorizing and delivering; caller holds transaction
    through network/send decision. No actual network I/O in this module."""
    a=c.execute('SELECT id,active FROM users WHERE id=%s FOR SHARE',(uid,)).fetchone()
    if not a or a['active']!=1:return None
    if chat is not None:
        row=c.execute("""SELECT e.* FROM events e JOIN links l ON l.uid=e.uid WHERE e.uid=%s AND e.id=%s AND l.chat::text=%s
          AND e.status='queued' AND NOT e.dismissed AND """+EVENT_VISIBLE_SQL,(uid,event,str(chat))).fetchone()
    elif endpoint is not None:
        row=c.execute("""SELECT e.id FROM events e JOIN phone_subs s ON s.uid=e.uid JOIN phone_jobs j ON j.endpoint=s.endpoint AND j.event=e.id
          WHERE e.uid=%s AND e.id=%s AND s.endpoint=%s AND NOT e.dismissed AND """+EVENT_VISIBLE_SQL,(uid,event,endpoint)).fetchone()
    else:require(False)
    if row:
        import user_enforce as ue,protected_assistant as pa
        guarded=pa.event_allowed(c,uid,event)
        if guarded is False:return None
        if guarded is True:return dict(row)
        if ue.engaged(c,uid):
            e=c.execute('SELECT side,task FROM events WHERE id=%s AND uid=%s',(event,uid)).fetchone()
            if not e or e['task'] is not None and not ue.task(c,uid,e['task']) or e['task'] is None and e['side'] in ('bot','note'):return None
    return dict(row) if row else None
