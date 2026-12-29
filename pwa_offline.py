"""Own-task offline operations, canonical ARC transition, exact receipt."""
import re,datetime
from arc import tasks,store
from arc.validation import check
import task_core
WRITE=tasks.WRITE
def apply(c,u,d):
    check(u['role'] in WRITE and d.get('uid')==u['id'],403)
    tid=d.get('id');action=d.get('action')
    check(isinstance(tid,str) and re.fullmatch('[a-zA-Z0-9_-]{12,96}',tid))
    check(action in ('create','patch'))
    patch=d.get('patch')
    check(isinstance(patch,dict) and patch and set(patch)<={'title','due','state'})
    if 'title' in patch:check(isinstance(patch['title'],str) and 0<len(patch['title'].strip())<=300)
    if 'due' in patch:
        due=patch['due'];check(isinstance(due,str))
        if due:check(datetime.date.fromisoformat(due).isoformat()==due)
    if 'state' in patch:check(type(patch['state']) is int and patch['state'] in (0,1,2))
    check(type(d.get('version')) is int)
    def inner():
        c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',('offline:'+tid,))
        if action=='create':
            check(d['version']==0 and 'title' in patch)
            check(not store.version(c,'tasks',tid),409)
            check(c.execute('SELECT count(*) n FROM task_index').fetchone()['n']<task_core.MAX_TASKS,409)
            before=[]
            task=dict(id=tid,title='',owner=u['name'],uid=u['id'],state=0,level=0,due='',project='',sheet='',doc='',body='')
        else:
            task=task_core.scope(c,u,tid,write=True)
            check(task.get('uid')==u['id'],403)
            row=c.execute("SELECT payload FROM entities WHERE kind='tasks' AND id=%s FOR UPDATE",(tid,)).fetchone()
            check(row and row['payload'].get('uid')==u['id'],403)
            v=store.version(c,'tasks',tid)
            if not v or v['version']!=d['version']:raise store.Conflict(v['version'] if v else None)
            before=[row['payload']];task=dict(row['payload'])
        task.update(patch)
        rev,warnings=tasks.transition(c,u,before,[task],'offline')
        return dict(ok=True,id=tid,version=store.version(c,'tasks',tid)['version'],rev=rev,warnings=warnings)
    return store.once(c,u,'/offline-change',d,inner)
