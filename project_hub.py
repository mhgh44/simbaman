"""Per-user project reminder hub; use only after session authentication."""
import re
import time

# Reusable for existing generic reminder queries with unaliased FROM reminders.
# Always combine with the existing authenticated uid predicate. The correlated
# user/project check is evaluated at request time, not creation time.
VISIBLE_SQL = """(reminders.project IS NULL OR EXISTS (
    SELECT 1 FROM projects p JOIN users u ON u.id=reminders.uid AND u.active=1
    WHERE p.id=reminders.project AND (
        NOT p.restricted OR u.role IN ('owner','admin')
        OR EXISTS (SELECT 1 FROM project_members pm WHERE pm.project=p.id AND pm.uid=u.id)
    )
))"""

def ensure(db):
    """Additive, nullable migration; existing personal and task reminders preserved."""
    db.execute('ALTER TABLE reminders ADD COLUMN IF NOT EXISTS project bigint')
    db.execute('CREATE INDEX IF NOT EXISTS reminders_uid_project_ts_idx ON reminders(uid,project,ts) WHERE project IS NOT NULL')

def _id(x):
    if type(x) is int:
        n=x
    elif isinstance(x,str) and re.fullmatch(r'[1-9][0-9]{0,18}',x):
        n=int(x)
    else:
        raise ValueError('invalid identifier')
    if not 1<=n<=9223372036854775807:
        raise ValueError('invalid identifier')
    return n

def can_access(db,uid,pid):
    """Same visibility rule as sync.project_list, with active account validation."""
    uid,pid=_id(uid),_id(pid)
    return bool(db.execute("""SELECT 1 FROM projects p JOIN users u ON u.id=%s AND u.active=1
        WHERE p.id=%s AND (NOT p.restricted OR u.role IN ('admin','owner')
        OR EXISTS(SELECT 1 FROM project_members WHERE project=p.id AND uid=u.id))""",(uid,pid)).fetchone())

def _scope(db,u,pid):
    uid,pid=_id(u['id']),_id(pid)
    if not can_access(db,uid,pid):
        raise PermissionError('project unavailable')
    return uid,pid

def get(db,u,pid):
    """Authenticated user's own project-scoped standalone and task-linked reminders."""
    uid,pid=_scope(db,u,pid)
    rows=db.execute("""SELECT r.id,r.text,r.ts,r.period,
        coalesce(r.task,r.extra_task) AS task,
        coalesce(t.project,r.project) AS project
        FROM reminders r LEFT JOIN task_index t ON t.id=coalesce(r.task,r.extra_task)
        WHERE r.uid=%s AND (
            (r.task IS NULL AND r.extra_task IS NULL AND r.project=%s)
            OR t.project=%s
        ) ORDER BY r.ts ASC,r.id ASC""",(uid,pid,pid))
    return {'rows':[dict(x) for x in rows]}

# Compatibility alias for caller's initial list spec.
list_reminders=get

def act(db,u,d,channel='web'):
    """Create for self or cancel an exact self-owned reminder in an authorized project."""
    if not isinstance(d,dict):
        raise ValueError('invalid reminder request')
    uid,pid=_scope(db,u,d.get('project'))
    action=d.get('action')
    if action=='create':
        title=d.get('title')
        ts=d.get('ts')
        period=d.get('period',0)
        if not isinstance(title,str) or not 1<=len(title.strip())<=500:
            raise ValueError('invalid title')
        if type(ts) is not int or not int(time.time())<ts<253402214400:
            raise ValueError('invalid timestamp')
        if type(period) is not int or period not in (0,1,7):
            raise ValueError('invalid period')
        # Caller cannot set recipient; identity comes solely from authenticated u.
        row=db.execute('INSERT INTO reminders(uid,text,ts,period,project) VALUES(%s,%s,%s,%s,%s) RETURNING id',(uid,title.strip(),ts,period,pid)).fetchone()
        import personal_notice as pn
        pn.reminder(db,uid,row['id'],actor=uid,channel=channel,project=pid)
        return {'ok':True,'id':row['id']}
    if action=='cancel':
        rid=_id(d.get('id'))
        # Task-derived reminders can be canceled here exactly once by their owner.
        # Subsequent reconfiguration of the task may create new reminders.
        row=db.execute("""DELETE FROM reminders r WHERE r.id=%s AND r.uid=%s AND (
            (r.task IS NULL AND r.extra_task IS NULL AND r.project=%s)
            OR EXISTS (SELECT 1 FROM task_index t WHERE t.id=coalesce(r.task,r.extra_task) AND t.project=%s)
        ) RETURNING id""",(rid,uid,pid,pid)).fetchone()
        if not row:
            raise PermissionError('reminder unavailable')
        return {'ok':True,'id':row['id']}
    raise ValueError('invalid reminder action')
