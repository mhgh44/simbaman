"""Explicit reassignment of open tasks from disabled accounts. No deletion."""
import user_access as ua
from arc import tasks as service,store
def authority(c,u,source,target=None):
    a=ua.actor(c,u)
    if a['role'] not in ('owner','admin') or not ua.allowed(c,a,'workspace','workspace','manage_permissions',base_allowed=True):raise PermissionError('مجوز مدیریت حساب ندارید.')
    require=ua.require
    require(type(source) is int and source>0)
    s=c.execute('SELECT id,name,role,active FROM users WHERE id=%s',(source,)).fetchone()
    if not s or s['active']==1 or s['role']=='owner' or (a['role']=='admin' and s['role']=='admin'):raise PermissionError('حساب غیرفعال در دسترس نیست.')
    t=None
    if target is not None:
        require(type(target) is int and target>0 and target!=source)
        t=c.execute('SELECT id,name,role,active FROM users WHERE id=%s',(target,)).fetchone()
        if not t or t['active']!=1 or t['role'] not in ('owner','admin','manager','member'):raise PermissionError('مسئول جدید باید عضو فعال دارای مجوز ویرایش باشد.')
    return a,dict(s),dict(t) if t else None
def preview(c,u,source,target=None):
    a,s,t=authority(c,u,source,target)
    rows=[]
    for r in c.execute("""SELECT e.id,e.title,t.project,t.status,t.due FROM task_index t JOIN entities e ON e.kind='tasks' AND e.id=t.id
        WHERE t.assignee=%s AND t.status<>2 ORDER BY e.position LIMIT 501""",(source,)):
        if not ua.native_task_allowed(c,a,r['id']):continue
        row=dict(r);row['due']=r['due'].isoformat() if r['due'] else ''
        row['eligible']=bool(t and ua.native_project_allowed(c,t,r['project']))
        rows.append(row)
    if len(rows)>500:raise ValueError('تعداد کارها بیش از ۵۰۰ است؛ انتقال گروهی را محدود کنید.')
    recipients=[dict(r) for r in c.execute("SELECT id,name,role FROM users WHERE active=1 AND role IN ('owner','admin','manager','member') ORDER BY name,id")]
    return {'source':{'id':s['id'],'name':s['name']},'target':{'id':t['id'],'name':t['name']} if t else None,
      'tasks':rows,'recipients':recipients,'rev':c.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev']}
def transfer(c,u,d):
    # Web gateway has acquired the existing global write advisory. Workspace
    # row prevents competing canonical writes between preview and mutation.
    source=d.get('source');target=d.get('target');ids=d.get('tasks')
    ua.require(isinstance(ids,list) and 1<=len(ids)<=200 and all(isinstance(x,str) for x in ids) and len(ids)==len(set(ids)))
    ids=[ua.key(x) for x in ids]
    row=c.execute('SELECT rev FROM workspace WHERE id=1 FOR UPDATE').fetchone()
    if type(d.get('rev')) is not int or row['rev']!=d['rev']:raise store.Conflict(row['rev'],'revision_changed')
    a,s,t=authority(c,u,source,target);ua.require(t is not None)
    if not c.execute('SELECT 1 FROM users WHERE id=%s AND active=1 FOR SHARE',(target,)).fetchone():raise PermissionError()
    before=[];after=[]
    for tid in ids:
        r=c.execute("SELECT payload FROM entities WHERE kind='tasks' AND id=%s FOR UPDATE",(tid,)).fetchone()
        if not r:raise PermissionError('کار در دسترس نیست.')
        x=r['payload']
        if x.get('uid')!=source or x['state']==2 or not ua.native_task_allowed(c,a,tid,True) or not ua.native_project_allowed(c,t,x.get('project')):
            raise PermissionError('یکی از کارها تغییر کرده یا مسئول جدید مجاز نیست.')
        before.append(x);after.append(dict(x,uid=target,owner=t['name']))
    rev,warnings=service.transition(c,a,before,after,'web')
    ua.audit(c,a['id'],'user.transfer','user',source,changes={'count':len(ids),'member':target})
    return {'ok':True,'transferred':len(ids),'rev':rev,'warnings':warnings}
