"""Additive directed temporal dependencies. No planned dates or old edges rewritten."""
import uuid
from datetime import date
KINDS=frozenset(('fs','ss','ff','sf'))
LAG_LIMIT=3650
def ensure(db):
    db.execute("""CREATE TABLE IF NOT EXISTS simba_task_temporal(
      id TEXT PRIMARY KEY,project TEXT NOT NULL,source TEXT NOT NULL,target TEXT NOT NULL,
      kind TEXT NOT NULL CHECK(kind IN ('fs','ss','ff','sf')),
      lag_days INTEGER NOT NULL CHECK(lag_days BETWEEN -3650 AND 3650),
      created_by BIGINT NOT NULL,created_at BIGINT NOT NULL,updated_by BIGINT NOT NULL,updated_at BIGINT NOT NULL,
      CHECK(source<>target),UNIQUE(project,source,target,kind))""")
    db.execute("CREATE INDEX IF NOT EXISTS simba_task_temporal_target ON simba_task_temporal(project,target)")
def edges(db,projects=None):
    q="SELECT id,project,source,target,kind,lag_days FROM simba_task_temporal"
    rows=db.execute(q+" WHERE project=ANY(%s)",(list(projects),)) if projects is not None else db.execute(q)
    return [dict(r) for r in rows]
def directed(edge):return edge['kind']=='blocks' or edge['kind'] in KINDS
def _project(t):return str(t.get('project') or '')
def valid(e,tasks):
    return e['kind'] in KINDS and e['source'] in tasks and e['target'] in tasks and _project(tasks[e['source']])==_project(tasks[e['target']])==e['project']
def gate(e,tasks,semantic):
    """FS/SS constrain start (including direct done); FF/SF only constrain finish.
    Actual workflow state and planned-date diagnostics are separate. Signed lag
    is calendar-day planning offset, never fabricated elapsed actual time."""
    if not valid(e,tasks):return False
    k=e['kind']
    if k[1]=='f' and semantic!=2:return False
    if semantic not in (1,2):return False
    state=tasks[e['source']]['state']
    return state!=2 if k[0]=='f' else state==0
def blockers(edges_,tasks,tid,semantic):
    return [e['source'] for e in edges_ if e['target']==tid and gate(e,tasks,semantic)]
def plans(db,edges_,tasks):
    ids=set()
    for e in edges_:
        if valid(e,tasks):ids.update((e['source'],e['target']))
    if not ids:return {}
    # On a prior server where sidecar wasn't introduced, do not infer due dates.
    if not db.execute("SELECT to_regclass('simba_task_planning') AS present").fetchone()['present']:return {}
    return {r['task']:dict(r) for r in db.execute("""SELECT task,planned_start,planned_end,origin_project
      FROM simba_task_planning WHERE task=ANY(%s)""",(list(ids),)) if str(r['origin_project'] or '')==_project(tasks[r['task']])}
def describe(e,tasks,planned):
    a=planned.get(e['source'],{});b=planned.get(e['target'],{})
    source=a.get('planned_start' if e['kind'][0]=='s' else 'planned_end');target=b.get('planned_start' if e['kind'][1]=='s' else 'planned_end')
    required=None;state='missing'
    if source:
        required_ordinal=source.toordinal()+e['lag_days']
        if date.min.toordinal()<=required_ordinal<=date.max.toordinal():required=date.fromordinal(required_ordinal).isoformat()
        if target:state='satisfied' if target.toordinal()>=required_ordinal else 'violated'
    return dict(id=e['id'],source=e['source'],target=e['target'],kind=e['kind'],lag_days=e['lag_days'],
      source_date=source.isoformat() if source else None,target_date=target.isoformat() if target else None,
      required_date=required,state=state,blocked_on_start=gate(e,tasks,1),blocked_on_finish=gate(e,tasks,2))
def mutate(db,op,d,project,source,target,actor,stamp,relations,cycle,require,ident):
    """Caller owns workspace lock and already verifies both endpoint ACLs.
    Returns (before,after); caller handles audit + revision."""
    if op=='temporal_add':
        rid=uuid.uuid4().hex;before=None
    else:
        rid=ident(d.get('relation_id'))
        before=next((e for e in relations if e.get('id')==rid and e['project']==project and e['source']==source and e['target']==target),None)
        require(before is not None,404,'وابستگی زمانی در دسترس نیست.')
    if op=='temporal_remove':
        db.execute("DELETE FROM simba_task_temporal WHERE id=%s",(rid,));return before,None
    k=d.get('kind');lag=d.get('lag_days',0)
    require(k in KINDS if isinstance(k,str) else False,400,'نوع وابستگی زمانی نامعتبر است.')
    require(type(lag) is int and -LAG_LIMIT<=lag<=LAG_LIMIT,400,'فاصله زمانی باید عدد صحیح بین ۳۶۵۰- تا ۳۶۵۰ روز باشد.')
    require(not any(e.get('id')!=rid and e['source']==source and e['target']==target and e['kind']==k for e in relations),409,'وابستگی زمانی تکراری است.')
    require(not cycle([e for e in relations if e.get('id')!=rid],source,target,project),409,'وابستگی حلقه ایجاد می‌کند.')
    after=dict(id=rid,project=project,source=source,target=target,kind=k,lag_days=lag)
    if before==after:return before,after
    db.execute("""INSERT INTO simba_task_temporal(id,project,source,target,kind,lag_days,created_by,created_at,updated_by,updated_at)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,lag_days=excluded.lag_days,
      updated_by=excluded.updated_by,updated_at=excluded.updated_at""",(rid,project,source,target,k,lag,actor,stamp,actor,stamp))
    return before,after
