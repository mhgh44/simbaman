"""Integration of professional task sidecars with the canonical workspace."""
import copy,json,re,time,datetime as dt,logging
import task_core as core,task_schedule as schedule,task_planning as planning,task_discussion as discussion

def ensure(c):
    core.ensure(c);schedule.ensure(c);planning.ensure(c);discussion.ensure(c)

def authorize(c,u,task,write=False):
    t=core.scope(c,u,task,write)
    if write and planning.is_archived(c,t.get('project')):
        raise PermissionError('پروژه آرشیو شده است.')
    return t

def guard(c,old,new,actor,statuses=None,channel='unknown'):
    planning.guard_workspace(c,old,new)
    check=getattr(schedule,'guard_project_moves',None)
    previous={t['id']:t.get('project','') for t in old['tasks']}
    if check and any(t['id'] in previous and previous[t['id']]!=t.get('project','') for t in new['tasks']):
        try:check(c,old,new)
        except ValueError as e:raise core.TaskError(409,str(e)) from e
    return core.guard_workspace_change(c,old,new,actor,statuses,audit=discussion.audit_event,channel=channel)

def audit(c,old,new,actor,channel):
    discussion.audit_changes(c,old,new,actor,channel=channel)

def snapshot(c):
    return json.loads(c.execute('SELECT body FROM arc_workspace WHERE id=1 FOR UPDATE').fetchone()['body'])

def rev(c):
    return c.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev']

def persist(c,old,new,actor,channel='web'):
    import sync
    out=sync.changed(c,old,new,actor,channel=channel)
    from arc import store
    store.actor(c,actor)
    store.apply(c,old,new)
    return out

def repeat_create(c,source_task_id,new_task_id,due_iso,creator_uid):
    old=snapshot(c);new=copy.deepcopy(old)
    src=authorize(c,{'id':creator_uid},source_task_id,True)
    if any(t['id']==new_task_id for t in old['tasks']):raise ValueError('شناسه تکراری')
    t=copy.deepcopy(src);t.update(id=new_task_id,state=0,due=due_iso)
    t['steps']=re.sub(r'^\[x\] ?', '',t.get('steps',''),flags=re.M)
    # Copy the current task's safe canonical fields only; no time logs, comments,
    # private sidecars, links to children or other users' metadata are cloned.
    new['tasks'].append(t)
    persist(c,old,new,creator_uid,'automation')

def after_write(c,old,new):
    previous={t['id']:t for t in old['tasks']}
    completed=[t['id'] for t in new['tasks'] if t['id'] in previous and previous[t['id']]['state']!=2 and t['state']==2]
    for tid in completed:
        schedule.on_completed(c,tid,int(time.time()),repeat_create,authorize)
    if completed:
        import sync
        for row in c.execute("""SELECT DISTINCT e.target FROM simba_task_relations e
          JOIN task_index t ON t.id=e.target WHERE e.kind='blocks' AND e.source=ANY(%s) AND t.status<>2
          AND NOT EXISTS(SELECT 1 FROM simba_task_relations x JOIN task_index b ON b.id=x.source
          WHERE x.target=e.target AND x.kind='blocks' AND b.status<>2)""",(completed,)).fetchall():
            target=c.execute('SELECT assignee FROM task_index WHERE id=%s',(row['target'],)).fetchone()
            if target and target['assignee']:
                try:t=authorize(c,{'id':target['assignee']},row['target'])
                except (ValueError,PermissionError):continue
                sync.emit(c,target['assignee'],'مانع کار برطرف شد • '+t['title'],task=row['target'])
    return rev(c)

def metrics(c,u,task_ids):
    result={}
    for tid in task_ids:
        authorize(c,u,tid)
        t=schedule.totals(c,tid)
        result[tid]={'estimate_minutes':round(t['estimate_seconds']/60) if c.execute('SELECT 1 FROM task_time_estimate WHERE task=%s',(tid,)).fetchone() else None,'actual_minutes':round(t['total_seconds']/60)}
    return result

def core_action(c,u,d):
    old=snapshot(c)
    if d.get('op')=='workflow_set':
        if planning.is_archived(c,d.get('project')):raise PermissionError('پروژه آرشیو شده است.')
    else:
        t=authorize(c,u,d.get('id'),d.get('op')!='follow')
        if planning.is_archived(c,d.get('project')):raise PermissionError('پروژه آرشیو شده است.')
    import sync
    out=core.action(c,u,d,changed=sync.changed,audit=discussion.audit_event,time_totals=schedule.totals,channel='web')
    out['rev']=after_write(c,old,snapshot(c))
    return out

def instantiate(c,u,plan):
    import native_docs,doc_tree
    old=snapshot(c);new=copy.deepcopy(old)
    for x in plan['tasks']:
        t=x['task']
        if t.get('doc') and not doc_tree.is_active(c,t['doc']):raise PermissionError('سند فعال نیست.')
        if any(z['id']==t['id'] for z in new['tasks']):raise ValueError('شناسه تکراری')
        new['tasks'].append(t)
    persist(c,old,new,u['id'],'web')
    for edge in plan['parent_links']:
        core_action(c,u,{'op':'parent_set','id':edge['child'],'parent':edge['parent']})
    for edge in plan['relations']:
        core_action(c,u,{'op':'dependency_add','id':edge['from'],'target':edge['to'],'kind':'blocked_by' if edge['kind']=='depends_on' else edge['kind']})
    for x in plan['tasks']:
        if x.get('estimate_minutes') is not None:
            schedule.time_act(c,u,{'task':x['task']['id'],'action':'estimate','seconds':int(x['estimate_minutes']*60)},authorize=authorize)

def worker(connect):
    import sync
    while True:
        try:
            with connect() as c:
                c.execute('SELECT pg_advisory_xact_lock(735126)')
                schedule.run_due(c,repeat_create,authorize,limit=10)
                for n in discussion.notice_intents(c,limit=20):
                    # Only a neutral notification; no quoted comment or private data.
                    sync.emit(c,n['recipient'],'در یکی از وظایف به شما اشاره شد.',task=n['task'])
                    discussion.mark_notice(c,n['id'],'sent')
        except Exception as e:logging.warning('Task engine: %s',type(e).__name__)
        time.sleep(30)
