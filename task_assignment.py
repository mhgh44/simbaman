"""Assignment is independent of task creation; native ACL always bounds targets."""
import user_access as ua
from psycopg.types.json import Jsonb
WRITE={'owner','admin','manager','member'}
MODES={'all','self','selected','project','none'}
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_assignment_policy(
      subject_kind TEXT NOT NULL CHECK(subject_kind IN ('user','group','role')),
      subject TEXT NOT NULL, create_ok BOOLEAN NOT NULL, assign_ok BOOLEAN NOT NULL,
      mode TEXT NOT NULL CHECK(mode IN ('all','self','selected','project','none')),
      targets JSONB NOT NULL, revision BIGINT NOT NULL DEFAULT 1,
      changed_by BIGINT NOT NULL,changed_at BIGINT NOT NULL, PRIMARY KEY(subject_kind,subject))""")
def subjects(c,a):
    out={('user',str(a['id'])),('role',a['role'])}|{('group',g) for g in ua.groups(c,a['id'])}
    r=c.execute("SELECT role_id FROM simba_access_role_user WHERE uid=%s",(a['id'],)).fetchone()
    if r:out.add(('role',r['role_id']))
    return out
def rules(c,a):
    if a['role'] in ('owner','admin'):return []
    ss=subjects(c,a)
    return [dict(r) for r in c.execute('SELECT subject_kind,subject,create_ok,assign_ok,mode,targets,revision FROM simba_assignment_policy') if (r['subject_kind'],r['subject']) in ss]
def target(c,person,project):
    if type(person) is not int:return None
    r=c.execute("SELECT id,name,role,active FROM users WHERE id=%s AND active=1",(person,)).fetchone()
    if not r:return None
    if project and not c.execute("""SELECT 1 FROM projects p WHERE p.id::text=%s AND (NOT p.restricted OR (%s<>'guest' AND (%s IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=%s))))""",(str(project),r['role'],r['role'],person)).fetchone():return None
    return dict(r)
def allows(c,a,person,project,create=False,change=False,current=None,compiled=None):
    if a['role'] not in WRITE:return False
    ruleset=rules(c,a) if compiled is None else compiled
    if create and not all(r['create_ok'] for r in ruleset):return False
    if not change and not create:return True
    if person is not None and not target(c,person,project):return False
    # Creating an unassigned task is a creation, not reassignment. Removing
    # an existing assignee is an assignment operation on that prior recipient.
    if person is None and create and not change:return all(r['mode'] in ('all','none') for r in ruleset)
    if person is None and change:return all(r['mode']=='all' and r['assign_ok'] for r in ruleset)
    effective=person if person is not None else current
    if effective is None:return all(r['assign_ok'] and r['mode']!='none' for r in ruleset)
    ts=target(c,effective,project)
    if not ts and person is not None:return False
    if not ts:ts={'id':effective,'role':''}
    ss=subjects(c,ts)
    for r in ruleset:
        if not r['assign_ok'] and (not create or effective!=a['id']):return False
        mode=r['mode']
        if mode=='none':return False
        if mode=='self' and effective!=a['id']:return False
        if mode=='selected' and effective!=a['id'] and not any((x['kind'],x['id']) in ss for x in r['targets']):return False
        if mode=='project' and (not project or not c.execute('SELECT 1 FROM project_members WHERE project::text=%s AND uid=%s',(str(project),effective)).fetchone()):return False
    return True
def effective(c,u,project='',creating=False):
    a=ua.actor(c,u)
    if project and not ua.native_project_allowed(c,a,project):raise PermissionError('project')
    rr=rules(c,a)
    scope=('project',str(project)) if project else ('workspace','workspace')
    can_create=a['role'] in WRITE and all(r['create_ok'] for r in rr) and ua.allowed(c,a,*scope,action='create',base_allowed=True)
    can_assign=a['role'] in WRITE and all(r['assign_ok'] for r in rr) and ua.allowed(c,a,*scope,action='assign',base_allowed=True)
    eligible=[]
    for r in c.execute('SELECT id,name,role FROM users WHERE active=1 ORDER BY name,id'):
        if (can_create and (can_assign or r['id']==a['id']) if creating else can_assign) and allows(c,a,r['id'],project,create=creating,change=not creating,compiled=rr):
            eligible.append(dict(r))
    can_unassign=can_create and all(r['mode'] in ('all','none') for r in rr) if creating else can_assign and all(r['mode']=='all' for r in rr)
    return dict(mode='all' if not rr and can_assign else 'custom',can_create=can_create,can_assign=can_assign,can_unassign=can_unassign,targets=eligible,rules=[{k:r[k] for k in ('mode','create_ok','assign_ok')} for r in rr])
def configure(c,u,data):
    """Internal, no public policy route; owner/admin only. Workspace lock shared with writes."""
    a=ua.actor(c,u)
    if a['role'] not in ('owner','admin') or not ua.allowed(c,a,'workspace','workspace','manage_permissions',base_allowed=True):raise PermissionError('workspace')
    c.execute('SELECT id FROM workspace WHERE id=1 FOR UPDATE')
    kind=data.get('subject_kind');subject=data.get('subject')
    if kind not in ('user','group','role') or not isinstance(subject,str):raise ValueError('subject')
    if kind=='user':
        person=c.execute('SELECT role FROM users WHERE id::text=%s',(subject,)).fetchone()
        if not person or person['role'] in ('owner','admin'):raise PermissionError('protected')
    elif kind=='role':
        if subject in ('owner','admin'):raise PermissionError('protected')
        if subject not in ua.ROLES and not c.execute('SELECT 1 FROM simba_access_role WHERE id=%s AND active',(subject,)).fetchone():raise ValueError('role')
    elif not c.execute('SELECT 1 FROM simba_access_group WHERE id=%s AND active',(subject,)).fetchone():raise ValueError('group')
    mode=data.get('mode');co=data.get('create_ok');ao=data.get('assign_ok');tt=data.get('targets',[])
    if mode not in MODES or type(co) is not bool or type(ao) is not bool or not isinstance(tt,list) or len(tt)>100:raise ValueError('policy')
    for t in tt:
        if not isinstance(t,dict) or set(t)!= {'kind','id'} or t['kind'] not in ('user','role','group'):raise ValueError('target')
        ua.key(t['id'])
    if mode!='selected' and tt:raise ValueError('targets')
    for t in tt:
        k,v=t['kind'],t['id']
        exists=(c.execute('SELECT 1 FROM users WHERE id::text=%s AND active=1',(v,)).fetchone() if k=='user' else
           c.execute('SELECT 1 FROM simba_access_group WHERE id=%s AND active',(v,)).fetchone() if k=='group' else
           v in ua.ROLES or c.execute('SELECT 1 FROM simba_access_role WHERE id=%s AND active',(v,)).fetchone())
        if not exists:raise ValueError('target')
    if len({(t['kind'],t['id']) for t in tt})!=len(tt):raise ValueError('duplicate')
    old=c.execute('SELECT revision FROM simba_assignment_policy WHERE subject_kind=%s AND subject=%s',(kind,subject)).fetchone()
    rev=old['revision'] if old else 0
    if data.get('revision')!=rev:raise ValueError('stale')
    c.execute("""INSERT INTO simba_assignment_policy(subject_kind,subject,create_ok,assign_ok,mode,targets,changed_by,changed_at)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(subject_kind,subject) DO UPDATE SET
      create_ok=excluded.create_ok,assign_ok=excluded.assign_ok,mode=excluded.mode,targets=excluded.targets,changed_by=excluded.changed_by,changed_at=excluded.changed_at,revision=simba_assignment_policy.revision+1""",
      (kind,subject,co,ao,mode,Jsonb(tt),a['id'],ua.now()))
    # No confidentiality rights change. Existing sessions remain usable, every
    # actual create/reassign rechecks under the workspace lock; stale plans
    # cannot execute. Avoid taking user/session locks after workspace lock.
    ua.audit(c,a['id'],'assignment.configure','workspace','workspace',changes={'subject_kind':kind,'subject':subject,'mode':mode,'create_ok':co,'assign_ok':ao})
    c.execute('UPDATE workspace SET rev=rev+1 WHERE id=1')
    return {'revision':rev+1}

def overview(c,u):
    a=ua.actor(c,u)
    if a['role'] not in ('owner','admin') or not ua.allowed(c,a,'workspace','workspace','manage_permissions',base_allowed=True):raise PermissionError('workspace')
    users=[dict(x) for x in c.execute('SELECT id,name,role FROM users WHERE active=1 ORDER BY name,id')]
    groups=[dict(x) for x in c.execute('SELECT id,name FROM simba_access_group WHERE active ORDER BY name,id')]
    roles=[dict(x) for x in c.execute('SELECT id,name FROM simba_access_role WHERE active ORDER BY name,id')]
    labels={'owner':'مالک','admin':'مدیر','manager':'سرپرست','member':'عضو','viewer':'مشاهده‌گر','guest':'مهمان'}
    roles=[dict(id=k,name=v) for k,v in labels.items()]+roles
    policies=[dict(x) for x in c.execute('SELECT subject_kind,subject,create_ok,assign_ok,mode,targets,revision FROM simba_assignment_policy ORDER BY subject_kind,subject')]
    return dict(users=users,groups=groups,roles=roles,policies=policies,default=dict(mode='all',create_ok=True,assign_ok=True))
