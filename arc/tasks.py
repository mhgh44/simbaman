"""One transition path for web, approved Bale proposals, offline and MCP."""
import copy
from . import store
from .validation import checkstate,check
import sync
import user_enforce as ue
WRITE={'owner','admin','member','manager'}
FIELDS={'title','owner','uid','level','state','due','body','sheet','doc','project','tags','steps','remind','notifyBefore'}
def visible(c,u,x):
    if u['role']=='guest' and x.get('uid')!=u['id']:return False
    native=str(x.get('project','')) in ({str(p['id']) for p in sync.project_list(c,u)}|{''})
    if not native:return False
    if not ue.engaged(c,u):return True
    if 'rows' in x or 'cols' in x:return ue.sheet(c,u,x['id'])
    return ue.task_payload(c,u,x)
def subset(c,items):
    obj=dict(tasks=items,docs=[],sheets=[])
    for k in ('doc','sheet'):
        ids={x[k] for x in items if x.get(k)}
        for x in ids:
            r=c.execute("SELECT id,title,payload->>'project' AS project FROM entities WHERE kind=%s AND id=%s",(k+'s',x)).fetchone()
            check(r,409)
            dummy={'id':x,'title':r['title'],'project':r['project'] or ''}
            if k=='doc':dummy['body']=''
            else:dummy.update(cols=['_'],rows=[])
            obj[k+'s'].append(dummy)
    return obj
def effects(c,uid,before,after,role,channel="web"):
    store.actor(c,uid)
    check(role in WRITE,403)
    checkstate(after,before,role,c)
    return sync.changed(c,before,after,uid,channel=channel)
def transition(c,u,before,after,channel='web'):
    check(u['role'] in WRITE,403)
    for x in before+after:check(visible(c,u,x),403)
    old=subset(c,before);new=subset(c,after)
    # Links are validation context and are never modified through a task.
    old.update(docs=new['docs'],sheets=new['sheets'])
    # Include the parent, direct children and blocking predecessors for the existing workflow guard.
    ids=[t['id'] for t in before]
    if ids:
        neighbors=[r['payload'] for r in c.execute("""SELECT payload FROM entities WHERE kind='tasks' AND NOT(id=ANY(%s)) AND id IN (
          SELECT parent FROM simba_task_meta WHERE task=ANY(%s) AND NOT deleted UNION
          SELECT task FROM simba_task_meta WHERE parent=ANY(%s) AND NOT deleted UNION
          SELECT source FROM simba_task_relations WHERE target=ANY(%s) AND kind='blocks')""",(ids,ids,ids,ids))]
        old['tasks']=before+neighbors
        new['tasks']=after+neighbors
    import relation_lifecycle as rel_life
    guard=effects(c,u['id'],old,new,u['role'],channel)
    before_ids={x['id']:x for x in before};after_ids={x['id']:x for x in after}
    rel_dirty=any(rel_life.changed_native(before_ids.get(i),after_ids.get(i),'tasks') for i in set(before_ids)|set(after_ids))
    for item in before:
        if not any(t['id']==item['id'] for t in after):
            rel_life.before_delete(c,'tasks',item['id'],u)
            c.execute("DELETE FROM entities WHERE kind='tasks' AND id=%s",(item['id'],))
    for item in after:
        if any(t['id']==item['id'] for t in before):
            c.execute("UPDATE entities SET title=%s,payload=%s WHERE kind='tasks' AND id=%s AND payload IS DISTINCT FROM %s",(item['title'],store.Jsonb(item),item['id'],store.Jsonb(item)))
        else:
            pos=c.execute("SELECT coalesce(min(position),1)-1 n FROM entities WHERE kind='tasks'").fetchone()['n']
            store.write(c,'tasks',item,pos,False)
    store.bump(c)
    import task_runtime
    outcome=task_runtime.after_write(c,old,new)
    if rel_dirty:rel_life.refresh(c)
    return outcome,guard['warnings']
def read(c,u,x):
    r=c.execute("""SELECT e.payload,v.version FROM entities e JOIN arc.objects v ON v.kind=e.kind AND v.scope='' AND v.id=e.id WHERE e.kind='tasks' AND e.id=%s""",(x,)).fetchone()
    check(r and visible(c,u,r['payload']),404)
    if u['role']=='guest':r['payload'].update(doc='',sheet='',project='')
    elif ue.engaged(c,u):r['payload']=ue.scrub_task(c,u,r['payload'])
    return dict(id=x,version=r['version'],value=r['payload'])
def mutate(c,u,x,d):
    check(u['role'] in WRITE,403)
    action=d['action']
    check(action in ('create','patch','delete','restore'))
    patch=d.get('patch',{})
    check(isinstance(patch,dict) and set(patch)<=FIELDS and (action in ('create','patch') or not patch))
    check(type(d.get('version')) is int)
    if action in ('delete','restore'):check(u['role']!='member',403)
    if 'state' in patch:
        c.execute("""SELECT id FROM entities WHERE kind='tasks' AND (id=%s OR id IN
        (SELECT source FROM simba_task_relations WHERE target=%s AND kind='blocks')) ORDER BY id FOR UPDATE""",(x,x))
    lock=c.execute("SELECT payload FROM entities WHERE kind='tasks' AND id=%s FOR UPDATE",(x,)).fetchone()
    v=store.version(c,'tasks',x)
    if action in ('create','restore'):
        import task_core
        check(c.execute('SELECT count(*) n FROM task_index').fetchone()['n']<task_core.MAX_TASKS,409)
    if action=='create':
        if v or lock:raise store.Conflict(None,'reserved_id')
        check(d['version']==0)
        old=[]
        task=dict(id=x,title='',owner='',uid=None,state=0,level=0,due='',project='',sheet='',doc='',body='')
    else:
        if action=='restore':
            check(v and v['deleted_at'] and not lock,404)
            task=v['archived'];old=[]
        else:
            check(lock and v,404)
            task=copy.deepcopy(lock['payload']);old=[lock['payload']]
        check(visible(c,u,task),404)
        if d['version']!=v['version']:raise store.Conflict(v['version'])
    task.update(patch)
    check(type(task['state']) is int and type(task['level']) is int)
    check(all(isinstance(task.get(k,''),str) for k in ('project','due','sheet','doc','remind')))
    if action=='patch' and not patch:raise ValueError()
    if action=='restore':
        c.execute('UPDATE simba_task_meta SET deleted=false WHERE task=%s',(x,))
    rev,warnings=transition(c,u,old,[] if action=='delete' else [task])
    return dict(id=x,warnings=warnings,version=store.version(c,'tasks',x)['version'],rev=rev,ok=True,action=action)
