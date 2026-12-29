"""Additive task custom fields, templates and project planning sidecars.

Stable original task/project IDs are never rewritten. Mutations use the
existing workspace advisory transaction lock and optimistic revisions.
Caller authenticates the session; all ACLs are revalidated from PostgreSQL.
No function writes workspace, entities, task_index or project membership.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import uuid
from collections import defaultdict
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import workbook_types as types

WRITE_ROLES={"owner","admin","manager","member"}
ADMIN_ROLES={"owner","admin"}
# Scalar editable fields use exactly the workbook validator. Computed,
# cross-workbook references and file storage require their own authorized
# resolver; do not pretend arbitrary references are safe task data.
FIELD_TYPES=types.TYPES-types.READONLY-{"relation","attachment","image"}
ID_RE=re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
MAX_FIELDS=100
MAX_TEMPLATE_NODES=100
MAX_TEMPLATE_DEPTH=8
MAX_OFFSET_DAYS=3650
MAX_MINUTES=2_000_000


class ConflictError(ValueError):
    """Stale revision or incompatible state: HTTP 409."""


def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_task_field_def(
      id text PRIMARY KEY, project bigint, label text NOT NULL, kind text NOT NULL,
      settings jsonb NOT NULL DEFAULT '{}'::jsonb, active boolean NOT NULL DEFAULT true,
      created_by bigint NOT NULL, rev bigint NOT NULL DEFAULT 1,
      created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now())""")
    c.execute("""CREATE INDEX IF NOT EXISTS simba_task_field_scope_idx
      ON simba_task_field_def(project,active,created_at,id)""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_task_field_value(
      task text NOT NULL, field text NOT NULL REFERENCES simba_task_field_def(id),
      value jsonb NOT NULL, origin_project bigint, updated_by bigint NOT NULL, updated_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY(task,field))""")
    c.execute("ALTER TABLE simba_task_field_value ADD COLUMN IF NOT EXISTS origin_project bigint")
    c.execute("CREATE INDEX IF NOT EXISTS simba_task_field_value_idx ON simba_task_field_value(field)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_task_field_revision(
      task text PRIMARY KEY,rev bigint NOT NULL DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_task_template(
      id text PRIMARY KEY, project bigint, owner bigint NOT NULL,
      visibility text NOT NULL CHECK(visibility IN ('private','shared')),
      title text NOT NULL, payload jsonb NOT NULL,
      active boolean NOT NULL DEFAULT true, rev bigint NOT NULL DEFAULT 1,
      created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now())""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_task_template_scope_idx ON simba_task_template(project,visibility,owner,active)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_project_planning(
      project bigint PRIMARY KEY, archived boolean NOT NULL DEFAULT false,
      archived_by bigint, archived_at timestamptz,
      color text, icon text, planned_start date, planned_end date,
      rev bigint NOT NULL DEFAULT 0,updated_by bigint,updated_at timestamptz NOT NULL DEFAULT now(),
      CHECK(planned_start IS NULL OR planned_end IS NULL OR planned_start<=planned_end))""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_project_milestone(
      id text PRIMARY KEY,project bigint NOT NULL,title text NOT NULL,description text NOT NULL DEFAULT '',
      due date,status text NOT NULL CHECK(status IN ('planned','active','done')),
      archived boolean NOT NULL DEFAULT false,rev bigint NOT NULL DEFAULT 1,
      created_by bigint NOT NULL,updated_at timestamptz NOT NULL DEFAULT now())""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_project_milestone_idx ON simba_project_milestone(project,archived,due,id)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_project_sprint(
      id text PRIMARY KEY,project bigint NOT NULL,title text NOT NULL,description text NOT NULL DEFAULT '',
      starts date NOT NULL,ends date NOT NULL,status text NOT NULL CHECK(status IN ('planned','active','done')),
      archived boolean NOT NULL DEFAULT false,rev bigint NOT NULL DEFAULT 1,
      created_by bigint NOT NULL,updated_at timestamptz NOT NULL DEFAULT now(),CHECK(starts<=ends))""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_project_sprint_idx ON simba_project_sprint(project,archived,starts,id)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_project_capacity(
      sprint text NOT NULL REFERENCES simba_project_sprint(id),uid bigint NOT NULL,
      minutes integer NOT NULL CHECK(minutes BETWEEN 0 AND 2000000),
      rev bigint NOT NULL DEFAULT 1,updated_by bigint NOT NULL,updated_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY(sprint,uid))""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_project_risk(
      id text PRIMARY KEY,project bigint NOT NULL,kind text NOT NULL CHECK(kind IN ('risk','blocker')),
      title text NOT NULL,description text NOT NULL DEFAULT '',severity integer NOT NULL CHECK(severity BETWEEN 0 AND 2),
      status text NOT NULL CHECK(status IN ('open','mitigated','resolved')),
      owner bigint,task text,due date,archived boolean NOT NULL DEFAULT false,
      rev bigint NOT NULL DEFAULT 1,created_by bigint NOT NULL,updated_at timestamptz NOT NULL DEFAULT now())""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_project_risk_idx ON simba_project_risk(project,archived,status,severity)")
    # Task index is rebuilt by workspace trigger: don't put a destructive FK
    # or ON DELETE CASCADE on stable task IDs.
    c.execute("""CREATE TABLE IF NOT EXISTS simba_task_planning(
      task text PRIMARY KEY,planned_start date,planned_end date,
      milestone text REFERENCES simba_project_milestone(id),sprint text REFERENCES simba_project_sprint(id),
      origin_project bigint,rev bigint NOT NULL DEFAULT 0,updated_by bigint,updated_at timestamptz NOT NULL DEFAULT now(),
      CHECK(planned_start IS NULL OR planned_end IS NULL OR planned_start<=planned_end))""")
    c.execute("ALTER TABLE simba_task_planning ADD COLUMN IF NOT EXISTS origin_project bigint")
    c.execute("CREATE INDEX IF NOT EXISTS simba_task_planning_sprint_idx ON simba_task_planning(sprint)")
    c.execute("CREATE INDEX IF NOT EXISTS simba_task_planning_milestone_idx ON simba_task_planning(milestone)")


def _lock(c):
    # Same lock as existing mutation routes. Reentrant in one transaction.
    c.execute("SELECT pg_advisory_xact_lock(735126)")


def _id(v):
    if not isinstance(v,str) or not ID_RE.fullmatch(v):
        raise ValueError("invalid identifier")
    return v


def _pid(v,nullable=True):
    if v in ("",None) and nullable:return None
    if isinstance(v,str) and re.fullmatch(r"[1-9][0-9]{0,18}",v):v=int(v)
    if type(v) is not int or not 1<=v<=9223372036854775807:
        raise ValueError("invalid project/user identifier")
    return v


def _uid(v,nullable=True):
    return _pid(v,nullable)


def _text(v,maxlen,required=False):
    if not isinstance(v,str) or len(v)>maxlen or "\x00" in v or any(0xD800<=ord(x)<=0xDFFF for x in v):
        raise ValueError("invalid text")
    if required:
        v=v.strip()
        if not v:raise ValueError("required text")
    return v


def _obj(d):
    if not isinstance(d,dict):raise ValueError("invalid request")
    return d


def _bool(x):
    if type(x) is not bool:raise ValueError("invalid boolean")
    return x


def _num(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError("invalid number")
    return v


def _date(v,required=False):
    if v in (None,"") and not required:return None
    if not isinstance(v,str):raise ValueError("ISO Gregorian date required")
    # Reuse field calendar/date validation; store DATE, never localized text.
    s=types.normalize("date",v,{"calendar":"gregorian","required":required})
    if not s:raise ValueError("invalid date")
    out=dt.date.fromisoformat(s)
    if out.isoformat()!=s:raise ValueError("invalid date")
    return out


def _dates(start,end,required=False):
    s,e=_date(start,required),_date(end,required)
    if s and e and s>e:raise ValueError("start after end")
    return s,e


def _iso(x):
    return x.isoformat() if isinstance(x,(dt.date,dt.datetime)) else x


def _row(r):
    return {k:_iso(v) for k,v in dict(r).items()}


def _rev(want,actual):
    if type(want) is not int or want!=actual:
        raise ConflictError("stale revision")


def _new_id():
    return uuid.uuid4().hex


def _actor(c,u,write=False):
    uid=_uid(u.get("id"),False)
    a=c.execute("SELECT id,role FROM users WHERE id=%s AND active=1",(uid,)).fetchone()
    if not a or a["role"]=="guest" or (write and a["role"] not in WRITE_ROLES):
        raise PermissionError("task planning unavailable")
    return a


def _project(c,a,pid,manage=False,active=False):
    pid=_pid(pid,False)
    p=c.execute("""SELECT p.id,p.title,p.restricted,p.created_by
        FROM projects p WHERE p.id=%s AND
        (NOT p.restricted OR %s IN ('owner','admin') OR EXISTS(
          SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=%s))""",(pid,a["role"],a["id"])).fetchone()
    if not p or (manage and not (a["role"] in ADMIN_ROLES or (a["role"]=="manager" and p["created_by"]==a["id"]))):
        raise PermissionError("project unavailable")
    if active and is_archived(c,pid):
        raise ConflictError("project is archived")
    return p


def _origin_allowed(c,a,pid):
    if pid is None:return True
    try:_project(c,a,pid)
    except PermissionError:return False
    return True


def _global_admin(a):
    if a["role"] not in ADMIN_ROLES:raise PermissionError("workspace settings unavailable")


def _scope_manage(c,a,pid):
    if pid is None:_global_admin(a)
    else:_project(c,a,pid,manage=True,active=True)


def _eligible_user(c,pid,uid):
    if uid is None:return
    if not c.execute("""SELECT 1 FROM users z WHERE z.id=%s AND z.active=1 AND z.role<>'guest'
      AND (%s::bigint IS NULL OR z.role IN ('owner','admin') OR
        EXISTS(SELECT 1 FROM projects p WHERE p.id=%s AND (NOT p.restricted OR
          EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=z.id))))""",
      (uid,pid,pid)).fetchone():
        raise PermissionError("member unavailable")


def _task(c,a,task_id,write=False):
    tid=_id(task_id)
    row=c.execute("SELECT id,project,assignee,status,due FROM task_index WHERE id=%s",(tid,)).fetchone()
    if not row:raise PermissionError("task unavailable")
    if row["project"] is not None:_project(c,a,row["project"],active=write)
    if write and a["role"] not in WRITE_ROLES:raise PermissionError("task edit unavailable")
    return row


def is_archived(c,pid):
    if pid in (None,""):return False
    r=c.execute("SELECT archived FROM simba_project_planning WHERE project=%s",(_pid(pid,False),)).fetchone()
    return bool(r and r["archived"])


def guard_workspace(c,old,new):
    """Optional integration for existing /state task writes; no side effects.

    Archived projects retain all tasks and original IDs. Any task creation,
    deletion or modification touching an archived project is rejected.
    """
    before={r["id"]:r for r in old["tasks"]};after={r["id"]:r for r in new["tasks"]}
    archived={str(r["project"]) for r in c.execute("SELECT project FROM simba_project_planning WHERE archived")}
    for tid in set(before)|set(after):
        x,y=before.get(tid),after.get(tid)
        if x!=y and any(r and str(r.get("project","")) in archived for r in (x,y)):
            raise ConflictError("project is archived")


def _field_settings(kind,settings):
    kind=types.kind(kind)
    if kind not in FIELD_TYPES:
        raise ValueError("field type requires dedicated computed/reference engine")
    cfg=types.validate_settings(kind,settings)
    # A single implicit default cannot be unique across multiple tasks.
    if cfg.get("unique") and not types.empty(cfg.get("default")):
        raise ValueError("unique field cannot have a shared default")
    return kind,cfg


def _field_value(c,field,value,pid,default=False):
    z=(types.normalize_or_default(field["kind"],value,field["settings"]) if default else
       types.normalize(field["kind"],value,field["settings"]))
    if field["kind"]=="user" and z is not None:
        _eligible_user(c,pid,_uid(z,False))
    return z


def _fields(c,pid,active=True):
    stmt="""SELECT id,project,label,kind,settings,active,rev,created_by
      FROM simba_task_field_def WHERE (project IS NULL OR project=%s)"""
    if active:stmt+=" AND active"
    return list(c.execute(stmt+" ORDER BY project NULLS FIRST,created_at,id",(pid,)))


def list_fields(c,u,project=None,include_archived=False):
    a=_actor(c,u);pid=_pid(project)
    if pid is not None:_project(c,a,pid)
    if include_archived:
        # Viewing archived definitions is allowed only for the corresponding
        # settings manager; otherwise active fields suffice.
        _scope_manage(c,a,pid)
    fields=[]
    for f in _fields(c,pid,not include_archived):
        row=_row(f)
        row["settings"]={**row["settings"]}
        if f["kind"]=="user" and "default" in row["settings"]:
            row["settings"]["default"]=_safe_value(c,f,row["settings"]["default"],pid)
        fields.append(row)
    return {"fields":fields,"types":sorted(FIELD_TYPES)}


def field_action(c,u,d):
    _obj(d);_lock(c);a=_actor(c,u,True);action=d.get("action")
    if action=="create":
        pid=_pid(d.get("project"));_scope_manage(c,a,pid)
        label=_text(d.get("label"),120,True)
        kind,cfg=_field_settings(d.get("kind"),d.get("settings",{}))
        # Workspace defaults must be globally safe, project default assignee
        # still rechecked against each task's current project on read/apply.
        if kind=="user" and cfg.get("default") is not None:_eligible_user(c,pid,_uid(cfg["default"],False))
        if c.execute("SELECT count(*) AS n FROM simba_task_field_def WHERE project IS NOT DISTINCT FROM %s AND active",(pid,)).fetchone()["n"]>=MAX_FIELDS:
            raise ValueError("too many task fields")
        if c.execute("""SELECT 1 FROM simba_task_field_def WHERE project IS NOT DISTINCT FROM %s
          AND active AND lower(label)=lower(%s)""",(pid,label)).fetchone():
            raise ConflictError("field label already exists in scope")
        fid=_new_id()
        r=c.execute("""INSERT INTO simba_task_field_def(id,project,label,kind,settings,created_by)
          VALUES(%s,%s,%s,%s,%s,%s) RETURNING id,project,label,kind,settings,active,rev,created_by""",
          (fid,pid,label,kind,Jsonb(cfg),a["id"])).fetchone()
        return _row(r)
    fid=_id(d.get("id"))
    f=c.execute("SELECT * FROM simba_task_field_def WHERE id=%s FOR UPDATE",(fid,)).fetchone()
    if not f:raise PermissionError("field unavailable")
    pid=f["project"];_scope_manage(c,a,pid);_rev(d.get("rev"),f["rev"])
    if action in ("archive","restore"):
        active=action=="restore"
        if active and c.execute("""SELECT 1 FROM simba_task_field_def WHERE id<>%s AND project IS NOT DISTINCT FROM %s
          AND active AND lower(label)=lower(%s)""",(fid,pid,f["label"])).fetchone():
            raise ConflictError("field label already exists in scope")
        if active and c.execute("SELECT count(*) AS n FROM simba_task_field_def WHERE project IS NOT DISTINCT FROM %s AND active",(pid,)).fetchone()["n"]>=MAX_FIELDS:
            raise ValueError("too many task fields")
        return _row(c.execute("""UPDATE simba_task_field_def SET active=%s,rev=rev+1,updated_at=now()
          WHERE id=%s RETURNING id,project,label,kind,settings,active,rev,created_by""",(active,fid)).fetchone())
    if action!="update" or not f["active"]:raise ValueError("invalid field action")
    label=_text(d.get("label",f["label"]),120,True)
    if d.get("kind",f["kind"])!=f["kind"]:raise ValueError("field type immutable; archive and create a new field")
    _,cfg=_field_settings(f["kind"],d.get("settings",f["settings"]))
    if f["kind"]=="user" and cfg.get("default") is not None:_eligible_user(c,pid,_uid(cfg["default"],False))
    if c.execute("""SELECT 1 FROM simba_task_field_def WHERE id<>%s AND project IS NOT DISTINCT FROM %s
      AND active AND lower(label)=lower(%s)""",(fid,pid,label)).fetchone():
        raise ConflictError("field label already exists in scope")
    # Existing values must remain valid; no destructive implicit type or
    # option conversion. Normalization that changes stored value is rejected.
    seen=set()
    for r in c.execute("""SELECT v.value,t.project FROM simba_task_field_value v
      JOIN task_index t ON t.id=v.task WHERE v.field=%s AND (%s::bigint IS NULL OR t.project=%s)""",(fid,pid,pid)):
        z=_field_value(c,{**f,"settings":cfg},r["value"],r["project"])
        if z!=r["value"]:raise ConflictError("field settings would rewrite existing values")
        if cfg.get("unique") and not types.empty(z):
            key=json.dumps(z,sort_keys=True,ensure_ascii=False)
            if key in seen:raise ConflictError("existing values are not unique")
            seen.add(key)
    return _row(c.execute("""UPDATE simba_task_field_def SET label=%s,settings=%s,rev=rev+1,updated_at=now()
      WHERE id=%s RETURNING id,project,label,kind,settings,active,rev,created_by""",(label,Jsonb(cfg),fid)).fetchone())


def _field_rev(c,tid):
    r=c.execute("SELECT rev FROM simba_task_field_revision WHERE task=%s",(tid,)).fetchone()
    return r["rev"] if r else 0


def _safe_value(c,f,z,pid):
    if f["kind"]=="user" and z is not None:
        try:_eligible_user(c,pid,_uid(z,False))
        except (ValueError,PermissionError):return None
    return z


def get_task_fields(c,u,tid):
    a=_actor(c,u);t=_task(c,a,tid);pid=t["project"];tid=t["id"]
    fields=_fields(c,pid)
    # Only current scoped, active definitions; removed/moved values remain
    # stored but are not exposed in another project.
    vals={r["field"]:r for r in c.execute("SELECT field,value,origin_project FROM simba_task_field_value WHERE task=%s",(tid,))}
    result=[]
    for f in fields:
        saved=vals.get(f["id"])
        locked=bool(saved and not _origin_allowed(c,a,saved["origin_project"]))
        present=bool(saved and not locked)
        z=None if locked else saved["value"] if present else f["settings"].get("default")
        z=_safe_value(c,f,z,pid)
        row=_row(f)
        row["settings"]={**row["settings"]}
        if f["kind"]=="user" and "default" in row["settings"]:
            row["settings"]["default"]=_safe_value(c,f,row["settings"]["default"],pid)
        row.update(value=z,explicit=present,locked=locked,missing=bool(f["settings"].get("required") and types.empty(z)))
        result.append(row)
    return {"task":tid,"rev":_field_rev(c,tid),"fields":result}


def _normalize_values(c,a,pid,values,task_id=None,require_all=False):
    _obj(values)
    fs={f["id"]:f for f in _fields(c,pid)}
    if len(values)>MAX_FIELDS*2 or any(fid not in fs for fid in values):
        raise PermissionError("field unavailable")
    out={}
    for fid,value in values.items():
        f=fs[fid]
        z=_field_value(c,f,value,pid)
        if f["settings"].get("unique") and not types.empty(z):
            if c.execute("""SELECT 1 FROM simba_task_field_value v JOIN task_index t ON t.id=v.task
              WHERE v.field=%s AND v.task IS DISTINCT FROM %s AND v.value=%s
                AND (%s::bigint IS NULL OR t.project=%s) LIMIT 1""",
                (fid,task_id,Jsonb(z),f["project"],f["project"])).fetchone():
                raise ConflictError("field value must be unique")
        out[fid]=z
    if require_all:
        for fid,f in fs.items():
            if fid in out:continue
            if f["settings"].get("required") or "default" in f["settings"]:
                out[fid]=_field_value(c,f,None,pid,default=True)
    return out


def set_task_fields(c,u,tid,values,rev,require_all=False):
    _lock(c);a=_actor(c,u,True);t=_task(c,a,tid,True);tid=t["id"];pid=t["project"]
    _rev(rev,_field_rev(c,tid))
    _obj(values)
    # Reject inaccessible prior values before normalization/uniqueness checks
    # so a caller cannot use different validation errors as an oracle.
    for fid in values:
        r=c.execute("SELECT origin_project FROM simba_task_field_value WHERE task=%s AND field=%s",(tid,_id(fid))).fetchone()
        if r and not _origin_allowed(c,a,r["origin_project"]):
            raise PermissionError("prior field value belongs to an unavailable project")
    out=_normalize_values(c,a,pid,values,tid,require_all)
    # Check all prior original project ACLs before any value write.
    for fid in out:
        r=c.execute("SELECT origin_project FROM simba_task_field_value WHERE task=%s AND field=%s",(tid,fid)).fetchone()
        if r and not _origin_allowed(c,a,r["origin_project"]):
            raise PermissionError("prior field value belongs to an unavailable project")
    for fid,z in out.items():
        # Explicit JSON null preserves deliberate clearing rather than
        # resurrecting the field default on the next read. A deliberate
        # authorized edit records the current project as the new origin.
        c.execute("""INSERT INTO simba_task_field_value(task,field,value,origin_project,updated_by)
          VALUES(%s,%s,%s,%s,%s) ON CONFLICT(task,field) DO UPDATE SET
          value=excluded.value,origin_project=excluded.origin_project,updated_by=excluded.updated_by,updated_at=now()""",(tid,fid,Jsonb(z),pid,a["id"]))
    c.execute("""INSERT INTO simba_task_field_revision(task,rev) VALUES(%s,1)
      ON CONFLICT(task) DO UPDATE SET rev=simba_task_field_revision.rev+1""",(tid,))
    return get_task_fields(c,u,tid)



def _project_plan(c,pid):
    r=c.execute("""SELECT project,archived,archived_by,archived_at,color,icon,planned_start,planned_end,rev
      FROM simba_project_planning WHERE project=%s""",(pid,)).fetchone()
    return _row(r) if r else {"project":pid,"archived":False,"archived_by":None,"archived_at":None,
       "color":None,"icon":None,"planned_start":None,"planned_end":None,"rev":0}


def decorate_projects(c,u,projects):
    """Add planning metadata to an already authorized list, retaining archive."""
    a=_actor(c,u)
    result=[]
    for p in projects:
        pid=_pid(p["id"],False);_project(c,a,pid)
        planning=_project_plan(c,pid)
        result.append({**dict(p),"archived":planning["archived"],"planning":planning})
    return result


def _task_plan_row(c,t,a):
    pid=t["project"];tid=t["id"]
    r=c.execute("""SELECT task,planned_start,planned_end,milestone,sprint,rev,origin_project
        FROM simba_task_planning WHERE task=%s""",(tid,)).fetchone()
    out=_row(r) if r else {"task":tid,"planned_start":None,"planned_end":None,"milestone":None,"sprint":None,"rev":0}
    out["locked"]=bool(r and not _origin_allowed(c,a,r["origin_project"]))
    out.pop("origin_project",None)
    if out["locked"]:
        out.update(planned_start=None,planned_end=None,milestone=None,sprint=None)
        return out
    # A task may have moved using old workspace controls. Never disclose a
    # foreign project's milestone/sprint identifier; preserve original DB row.
    for key,table in (("milestone","simba_project_milestone"),("sprint","simba_project_sprint")):
        if out[key] and not c.execute("SELECT 1 FROM "+table+" WHERE id=%s AND project=%s",(out[key],pid)).fetchone():
            out[key]=None
    return out


def get_task_plan(c,u,tid):
    a=_actor(c,u);return _task_plan_row(c,_task(c,a,tid),a)


def set_task_plan(c,u,d):
    _obj(d);_lock(c);a=_actor(c,u,True);t=_task(c,a,d.get("task"),True)
    prior=_task_plan_row(c,t,a);_rev(d.get("rev"),prior["rev"])
    if prior["locked"]:raise PermissionError("prior task plan belongs to an unavailable project")
    s,e=_dates(d.get("planned_start",prior["planned_start"]),d.get("planned_end",prior["planned_end"]))
    refs={}
    for key,table in (("milestone","simba_project_milestone"),("sprint","simba_project_sprint")):
        val=d.get(key,prior[key])
        if val in (None,""):refs[key]=None;continue
        val=_id(val)
        r=c.execute("SELECT project,archived FROM "+table+" WHERE id=%s",(val,)).fetchone()
        if not r or t["project"] is None or r["project"]!=t["project"]:
            raise PermissionError("planning reference unavailable")
        if r["archived"] and val!=prior[key]:raise ConflictError("planning reference archived")
        refs[key]=val
    c.execute("""INSERT INTO simba_task_planning(task,planned_start,planned_end,milestone,sprint,origin_project,rev,updated_by)
      VALUES(%s,%s,%s,%s,%s,%s,1,%s) ON CONFLICT(task) DO UPDATE SET
      planned_start=excluded.planned_start,planned_end=excluded.planned_end,milestone=excluded.milestone,sprint=excluded.sprint,
      origin_project=excluded.origin_project,rev=simba_task_planning.rev+1,updated_by=excluded.updated_by,updated_at=now()""",
      (t["id"],s,e,refs["milestone"],refs["sprint"],t["project"],a["id"]))
    return get_task_plan(c,u,t["id"])


def _color(v):
    if v in (None,""):return None
    if not isinstance(v,str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",v):raise ValueError("invalid project color")
    return v.lower()


def _icon(v):
    if v in (None,""):return None
    v=_text(v,32,True)
    # UI must render as text or map a known icon token, never raw HTML.
    if any(ord(x)<32 or x in "<>&\"'" for x in v):raise ValueError("invalid project icon")
    return v


def _project_change(c,a,pid,d):
    action=d["action"]
    _project(c,a,pid,manage=True,active=action=="project_update")
    prior=_project_plan(c,pid);_rev(d.get("rev"),prior["rev"])
    archived=prior["archived"]
    if action=="project_archive":
        import relation_lifecycle as rel_life
        rel_life.before_delete(c,"project",str(pid),a,archive=True)
        archived=True
    elif action=="project_restore":archived=False
    elif action!="project_update":raise ValueError("invalid project planning action")
    if action=="project_update":
        s,e=_dates(d.get("planned_start",prior["planned_start"]),d.get("planned_end",prior["planned_end"]))
        color=_color(d.get("color",prior["color"]));icon=_icon(d.get("icon",prior["icon"]))
    else:
        s,e=_dates(prior["planned_start"],prior["planned_end"])
        color,icon=prior["color"],prior["icon"]
    c.execute("""INSERT INTO simba_project_planning(project,archived,archived_by,archived_at,
      color,icon,planned_start,planned_end,rev,updated_by)
      VALUES(%s,%s,CASE WHEN %s THEN %s::bigint END,CASE WHEN %s THEN now() END,%s,%s,%s,%s,1,%s)
      ON CONFLICT(project) DO UPDATE SET archived=excluded.archived,
      archived_by=CASE WHEN excluded.archived AND NOT simba_project_planning.archived THEN excluded.archived_by
        WHEN excluded.archived THEN simba_project_planning.archived_by ELSE NULL END,
      archived_at=CASE WHEN excluded.archived AND NOT simba_project_planning.archived THEN excluded.archived_at
        WHEN excluded.archived THEN simba_project_planning.archived_at ELSE NULL END,
      color=excluded.color,icon=excluded.icon,planned_start=excluded.planned_start,planned_end=excluded.planned_end,
      rev=simba_project_planning.rev+1,updated_by=excluded.updated_by,updated_at=now()""",
      (pid,archived,archived,a["id"],archived,color,icon,s,e,a["id"]))
    return _project_plan(c,pid)


def _risk_public(c,a,pid,r):
    out=_row(r)
    if out.get("task") and not c.execute("SELECT 1 FROM task_index WHERE id=%s AND project=%s",(out["task"],pid)).fetchone():
        out["task"]=None
    if out.get("owner") is not None:
        try:_eligible_user(c,pid,out["owner"])
        except PermissionError:out["owner"]=None
    return out


def _planning_item(c,a,pid,d,kind):
    table={"milestone":"simba_project_milestone","sprint":"simba_project_sprint","risk":"simba_project_risk"}[kind]
    action=d["action"]
    _project(c,a,pid,manage=kind!="risk",active=True)
    ident=d.get("id")
    old=None
    if ident not in (None,""):
        ident=_id(ident)
        old=c.execute("SELECT * FROM "+table+" WHERE id=%s AND project=%s FOR UPDATE",(ident,pid)).fetchone()
        if not old:raise PermissionError("planning record unavailable")
        _rev(d.get("rev"),old["rev"])
    else:
        ident=_new_id()
        _rev(d.get("rev",0),0)
    # Anyone who can edit a visible task may report a risk/blocker. Only
    # the creator or project manager/owner/admin can edit/archive that risk.
    if kind=="risk":
        p=_project(c,a,pid,active=True)
        manager=a["role"] in ADMIN_ROLES or (a["role"]=="manager" and p["created_by"]==a["id"])
        if old and not manager and old["created_by"]!=a["id"]:raise PermissionError("risk edit unavailable")
    else:
        _project(c,a,pid,manage=True,active=True)
    if action==kind+"_archive" or action==kind+"_restore":
        if not old:raise PermissionError("planning record unavailable")
        r=c.execute("UPDATE "+table+" SET archived=%s,rev=rev+1,updated_at=now() WHERE id=%s RETURNING *",
          (action==kind+"_archive",ident)).fetchone()
        return _risk_public(c,a,pid,r) if kind=="risk" else _row(r)
    if action!=kind+"_save" or (old and old["archived"]):
        raise ConflictError("planning record unavailable for edit")
    def prior(key,default=None):
        return d.get(key,_iso(old[key]) if old else default)
    title=_text(prior("title"),180,True)
    description=_text(prior("description",""),10000)
    if kind=="milestone":
        due=_date(prior("due"))
        status=prior("status","planned")
        if status not in ("planned","active","done"):raise ValueError("invalid milestone status")
        r=c.execute("""INSERT INTO simba_project_milestone(id,project,title,description,due,status,created_by)
          VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET
          title=excluded.title,description=excluded.description,due=excluded.due,status=excluded.status,
          rev=simba_project_milestone.rev+1,updated_at=now() RETURNING *""",
          (ident,pid,title,description,due,status,a["id"])).fetchone()
    elif kind=="sprint":
        s,e=_dates(prior("starts"),prior("ends"),True)
        if (e-s).days>366:raise ValueError("sprint date interval too large")
        status=prior("status","planned")
        if status not in ("planned","active","done"):raise ValueError("invalid sprint status")
        r=c.execute("""INSERT INTO simba_project_sprint(id,project,title,description,starts,ends,status,created_by)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET
          title=excluded.title,description=excluded.description,starts=excluded.starts,ends=excluded.ends,status=excluded.status,
          rev=simba_project_sprint.rev+1,updated_at=now() RETURNING *""",
          (ident,pid,title,description,s,e,status,a["id"])).fetchone()
    else:
        risk_kind=prior("kind","risk");status=prior("status","open")
        if risk_kind not in ("risk","blocker") or status not in ("open","mitigated","resolved"):
            raise ValueError("invalid risk state")
        severity=_num(prior("severity",1),0,2)
        # A previous reference can become inaccessible after a task move or
        # member deactivation. Unrelated edits retain that exact stored ID;
        # only an explicitly supplied new/clear reference is validated/applied.
        if old and "owner" not in d:
            owner=old["owner"]
        else:
            owner=_uid(prior("owner"));_eligible_user(c,pid,owner)
        if old and "task" not in d:
            task=old["task"]
        else:
            task=prior("task")
            if task not in ("",None):
                t=_task(c,a,task)
                if t["project"]!=pid:raise PermissionError("risk task unavailable")
                task=t["id"]
            else:task=None
        due=_date(prior("due"))
        r=c.execute("""INSERT INTO simba_project_risk(id,project,kind,title,description,severity,status,owner,task,due,created_by)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET
          kind=excluded.kind,title=excluded.title,description=excluded.description,severity=excluded.severity,
          status=excluded.status,owner=excluded.owner,task=excluded.task,due=excluded.due,
          rev=simba_project_risk.rev+1,updated_at=now() RETURNING *""",
          (ident,pid,risk_kind,title,description,severity,status,owner,task,due,a["id"])).fetchone()
    return _risk_public(c,a,pid,r) if kind=="risk" else _row(r)


def project_action(c,u,d):
    _obj(d);_lock(c);a=_actor(c,u,True);pid=_pid(d.get("project"),False)
    action=d.get("action")
    if action in ("project_update","project_archive","project_restore"):
        return _project_change(c,a,pid,d)
    if action=="capacity_set":
        _project(c,a,pid,manage=True,active=True)
        sprint=_id(d.get("sprint"));uid=_uid(d.get("uid"),False);_eligible_user(c,pid,uid)
        if not c.execute("SELECT 1 FROM simba_project_sprint WHERE id=%s AND project=%s AND NOT archived",(sprint,pid)).fetchone():
            raise PermissionError("sprint unavailable")
        minutes=_num(d.get("minutes"),0,MAX_MINUTES)
        r=c.execute("SELECT rev FROM simba_project_capacity WHERE sprint=%s AND uid=%s FOR UPDATE",(sprint,uid)).fetchone()
        _rev(d.get("rev"),r["rev"] if r else 0)
        return _row(c.execute("""INSERT INTO simba_project_capacity(sprint,uid,minutes,updated_by)
          VALUES(%s,%s,%s,%s) ON CONFLICT(sprint,uid) DO UPDATE SET minutes=excluded.minutes,
          rev=simba_project_capacity.rev+1,updated_by=excluded.updated_by,updated_at=now() RETURNING *""",
          (sprint,uid,minutes,a["id"])).fetchone())
    if isinstance(action,str):
        for kind in ("milestone","sprint","risk"):
            if action in (kind+"_save",kind+"_archive",kind+"_restore"):
                return _planning_item(c,a,pid,d,kind)
    raise ValueError("invalid project planning action")


def _today(value=None):
    if value is None:return dt.datetime.now(ZoneInfo("Asia/Tehran")).date()
    if type(value) is dt.date:return value
    return _date(value,True)


def _metric(v):
    # Trusted adapter supplied by server, still validate bounded values.
    if v is None:return None
    if type(v) is not int or v<0 or v>MAX_MINUTES:
        raise ValueError("invalid task estimate/time adapter")
    return v


def _metrics(c,u,rows,today,task_metrics):
    """task_metrics(c,u,tuple(task_ids)) -> {id:{estimate_minutes,actual_minutes,completed?}}.
    No duplicate time storage. Missing estimate remains unknown, not zero.
    """
    adapter=task_metrics(c,u,tuple(x["id"] for x in rows)) if task_metrics else {}
    if not isinstance(adapter,dict):raise ValueError("invalid task metrics adapter")
    result=[]
    for r in rows:
        meta=adapter.get(r["id"],{})
        if not isinstance(meta,dict):raise ValueError("invalid task metrics adapter")
        done=meta.get("completed",r["status"]==2)
        if type(done) is not bool:raise ValueError("invalid completion metric")
        result.append({**dict(r),"completed":done,
          "estimate_minutes":_metric(meta.get("estimate_minutes")),"actual_minutes":_metric(meta.get("actual_minutes")),
          "overdue":bool(not done and r["due"] and r["due"]<today),
          "planned_late":bool(not done and r["planned_end"] and r["planned_end"]<today)})
    return result


def _summarize(rows):
    known=[r for r in rows if r["estimate_minutes"] is not None]
    actual=[r for r in rows if r["actual_minutes"] is not None]
    done=sum(r["completed"] for r in rows);total=len(rows)
    return {"total":total,"completed":done,"remaining":total-done,
       "progress_percent":round(done*100/total,1) if total else None,
       "estimated_minutes":sum(r["estimate_minutes"] for r in known),"unestimated_tasks":total-len(known),
       "actual_minutes":sum(r["actual_minutes"] for r in actual),"untracked_tasks":total-len(actual),
       "overdue":sum(r["overdue"] for r in rows),"planned_late":sum(r["planned_late"] for r in rows)}


def read_project(c,u,pid,task_metrics=None,today=None):
    a=_actor(c,u);p=_project(c,a,pid);pid=p["id"];today=_today(today)
    plan=_project_plan(c,pid)
    milestones=[_row(r) for r in c.execute("SELECT * FROM simba_project_milestone WHERE project=%s ORDER BY archived,due NULLS LAST,id",(pid,))]
    sprints=[_row(r) for r in c.execute("SELECT * FROM simba_project_sprint WHERE project=%s ORDER BY archived,starts,id",(pid,))]
    mids={r["id"] for r in milestones};sids={r["id"] for r in sprints}
    rows=list(c.execute("""SELECT t.id,t.assignee,t.status,t.due,x.planned_start,x.planned_end,x.milestone,x.sprint,x.origin_project
        FROM task_index t LEFT JOIN simba_task_planning x ON x.task=t.id WHERE t.project=%s""",(pid,)))
    for r in rows:
        if not _origin_allowed(c,a,r.pop("origin_project",None)):
            r.update(planned_start=None,planned_end=None,milestone=None,sprint=None)
    items=_metrics(c,u,rows,today,task_metrics)
    # Membership of sprint/milestone is derived from current task scope;
    # previously moved tasks never contribute to a foreign project.
    for r in items:
        if r["milestone"] not in mids:r["milestone"]=None
        if r["sprint"] not in sids:r["sprint"]=None
    overall=_summarize(items)
    pe=_date(plan["planned_end"])
    overall["project_late"]=bool(pe and pe<today and overall["remaining"]>0)
    overall["as_of"]=today.isoformat()
    for m in milestones:
        m["metrics"]=_summarize([r for r in items if r["milestone"]==m["id"]])
        m["late"]=bool(m["status"]!="done" and not m["archived"] and m["due"] and _date(m["due"])<today)
    for s in sprints:
        ss=[r for r in items if r["sprint"]==s["id"]];s["metrics"]=_summarize(ss)
        s["late"]=bool(s["status"]!="done" and not s["archived"] and _date(s["ends"])<today and s["metrics"]["remaining"]>0)
        cap=[]
        # Historical entries for deactivated/nonmembers are still retained
        # but user identifiers are not returned after scope loss.
        for r in c.execute("SELECT sprint,uid,minutes,rev FROM simba_project_capacity WHERE sprint=%s ORDER BY uid",(s["id"],)):
            try:_eligible_user(c,pid,r["uid"])
            except PermissionError:continue
            assigned=[t for t in ss if t["assignee"]==r["uid"]]
            known=sum(t["estimate_minutes"] for t in assigned if t["estimate_minutes"] is not None)
            remaining=sum(t["estimate_minutes"] for t in assigned if not t["completed"] and t["estimate_minutes"] is not None)
            cap.append({**_row(r),"allocated_minutes":known,"remaining_work_minutes":remaining,
              "unestimated_tasks":sum(t["estimate_minutes"] is None for t in assigned),
              "capacity_remaining_minutes":r["minutes"]-known,"overloaded":known>r["minutes"]})
        s["capacity"]=cap
        s["capacity_total_minutes"]=sum(x["minutes"] for x in cap)
        s["allocation_known_minutes"]=s["metrics"]["estimated_minutes"]
        configured={x["uid"] for x in cap}
        s["tasks_without_capacity"]=sum(x["assignee"] not in configured for x in ss)
    risks=[]
    tids={r["id"] for r in items}
    for r in c.execute("SELECT * FROM simba_project_risk WHERE project=%s ORDER BY archived,severity DESC,id",(pid,)):
        out=_row(r)
        if out["task"] not in tids:out["task"]=None
        if out["owner"] is not None:
            try:_eligible_user(c,pid,out["owner"])
            except PermissionError:out["owner"]=None
        risks.append(out)
    overall["open_risks"]=sum(not r["archived"] and r["kind"]=="risk" and r["status"]=="open" for r in risks)
    overall["open_blockers"]=sum(not r["archived"] and r["kind"]=="blocker" and r["status"]=="open" for r in risks)
    return {"project":_row(p),"planning":plan,"metrics":overall,"milestones":milestones,"sprints":sprints,"risks":risks}



def _template_scope(c,a,row,edit=False):
    pid=row["project"]
    if pid is not None:_project(c,a,pid,active=edit)
    if row["visibility"]=="private":
        if row["owner"]!=a["id"]:raise PermissionError("template unavailable")
    elif edit:_scope_manage(c,a,pid)
    if edit and a["role"] not in WRITE_ROLES:raise PermissionError("template edit unavailable")
    return row


def _template_read(c,a,ident,edit=False,include_archived=False):
    ident=_id(ident)
    row=c.execute("SELECT * FROM simba_task_template WHERE id=%s",(ident,)).fetchone()
    if not row:raise PermissionError("template unavailable")
    _template_scope(c,a,row,edit)
    if not include_archived and not row["active"]:raise PermissionError("template unavailable")
    return row


def _entity_ref(c,a,pid,kind,ident):
    ident=_id(ident)
    if kind not in ("docs","sheets"):raise ValueError("invalid entity reference")
    row=c.execute("""SELECT COALESCE(payload->>'project','') AS project
      FROM entities WHERE kind=%s AND id=%s""",(kind,ident)).fetchone()
    if not row or _pid(row["project"])!=pid:
        raise PermissionError("related entity unavailable")
    if pid is not None:_project(c,a,pid)
    return ident


def _template_custom(c,pid,values):
    _obj(values)
    fs={f["id"]:f for f in _fields(c,pid)}
    if len(values)>MAX_FIELDS*2 or any(fid not in fs for fid in values):
        raise PermissionError("template field unavailable")
    return {fid:_field_value(c,fs[fid],v,pid) for fid,v in values.items()}


def _offset(v):
    if v is None or v=="":return None
    return _num(v,-MAX_OFFSET_DAYS,MAX_OFFSET_DAYS)


def _template_payload(c,a,pid,payload,revalidate=True):
    _obj(payload)
    if set(payload)-{"task","relations"} or not isinstance(payload.get("task"),dict):
        raise ValueError("invalid task template payload")
    keys=set()
    def node(d,path,depth):
        _obj(d)
        if depth>MAX_TEMPLATE_DEPTH or len(keys)>=MAX_TEMPLATE_NODES:
            raise ValueError("template hierarchy too large")
        allowed={"key","title","body","priority","default_assignee","tags","checklist","start_offset","due_offset","planned_end_offset",
          "estimate_minutes","doc","sheet","custom","children"}
        if set(d)-allowed:raise ValueError("unknown template task field")
        key=_id(d.get("key",path))
        if key in keys:raise ValueError("duplicate template task key")
        keys.add(key)
        uid=_uid(d.get("default_assignee"))
        if revalidate:_eligible_user(c,pid,uid)
        due,start,end=(_offset(d.get(x)) for x in ("due_offset","start_offset","planned_end_offset"))
        if start is not None and any(x is not None and start>x for x in (due,end)):
            raise ValueError("relative start after due/end")
        checklist=d.get("checklist",[])
        if not isinstance(checklist,list) or len(checklist)>100:raise ValueError("invalid template checklist")
        check=[]
        for x in checklist:
            if isinstance(x,str):txt=x;checked=False
            elif isinstance(x,dict) and set(x)<={"title","checked"}:
                txt=x.get("title");checked=_bool(x.get("checked",False))
            else:raise ValueError("invalid template checklist item")
            txt=_text(txt,240,True)
            if "\r" in txt or "\n" in txt:raise ValueError("each checklist item must be one line")
            check.append({"title":txt,"checked":checked})
        if sum(len(x["title"])+5 for x in check)>5000:raise ValueError("template checklist too long")
        estimate=d.get("estimate_minutes")
        if estimate is not None:estimate=_num(estimate,0,MAX_MINUTES)
        refs={}
        for key2,kind in (("doc","docs"),("sheet","sheets")):
            v=d.get(key2)
            refs[key2]=(_entity_ref(c,a,pid,kind,v) if revalidate else _id(v)) if v not in (None,"") else None
        children=d.get("children",[])
        if not isinstance(children,list) or len(children)>MAX_TEMPLATE_NODES:raise ValueError("invalid template children")
        return {"key":key,"title":_text(d.get("title"),300,True),"body":_text(d.get("body",""),20000),
          "priority":_num(d.get("priority",0),0,2),"default_assignee":uid,"tags":_text(d.get("tags",""),200),
          "checklist":check,"start_offset":start,"due_offset":due,"planned_end_offset":end,
          "estimate_minutes":estimate,"doc":refs["doc"],"sheet":refs["sheet"],
          "custom":_template_custom(c,pid,d.get("custom",{})) if revalidate else _obj(d.get("custom",{})),
          "children":[node(ch,path+"-"+str(i+1),depth+1) for i,ch in enumerate(children)]}
    root=node(payload["task"],"root",0)
    rel=payload.get("relations",[])
    if not isinstance(rel,list) or len(rel)>500:raise ValueError("invalid template relations")
    relations=[];seen=set();graph=defaultdict(set)
    for r in rel:
        _obj(r)
        if set(r)-{"from","to","task","kind"}:raise ValueError("invalid template relation")
        frm=_id(r.get("from"));kind=r.get("kind")
        if frm not in keys or kind not in ("related","blocks","depends_on"):raise ValueError("invalid relation")
        if ("to" in r)==("task" in r):raise ValueError("relation requires one target")
        if "to" in r:
            dest=_id(r["to"])
            if dest not in keys or dest==frm:raise ValueError("invalid relation target")
            edge=(frm,dest,kind)
            if kind=="blocks":graph[frm].add(dest)
            elif kind=="depends_on":graph[dest].add(frm)
            out={"from":frm,"to":dest,"kind":kind}
        else:
            tid=_id(r["task"])
            if revalidate:
                t=_task(c,a,tid)
                if t["project"]!=pid:raise PermissionError("related task unavailable")
            edge=(frm,tid,kind,"external")
            out={"from":frm,"task":tid,"kind":kind}
        if edge in seen:raise ValueError("duplicate template relation")
        seen.add(edge);relations.append(out)
    visiting=set();done=set()
    def visit(k):
        if k in visiting:raise ValueError("cyclic template dependency")
        if k in done:return
        visiting.add(k)
        for t in graph[k]:visit(t)
        visiting.remove(k);done.add(k)
    for k in keys:visit(k)
    out={"task":root,"relations":relations}
    if len(json.dumps(out,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode())>1024*1024:
        raise ValueError("template payload too large")
    return out


def _template_public(row,full=False):
    out={k:_iso(row[k]) for k in ("id","project","owner","visibility","title","active","rev","created_at","updated_at")}
    if full:out["payload"]=row["payload"]
    return out


def list_templates(c,u,project=None,include_archived=False):
    a=_actor(c,u);pid=_pid(project)
    if pid is not None:_project(c,a,pid)
    rows=c.execute("""SELECT * FROM simba_task_template
      WHERE (project IS NULL OR project=%s) AND (visibility='shared' OR owner=%s)
      ORDER BY project NULLS FIRST,updated_at DESC,id""",(pid,a["id"]))
    out=[]
    for r in rows:
        try:_template_scope(c,a,r)
        except PermissionError:continue
        if not r["active"] and not include_archived:continue
        out.append(_template_public(r))
    return {"templates":out}


def get_template(c,u,ident,include_archived=False):
    a=_actor(c,u);r=_template_read(c,a,ident,include_archived=include_archived)
    # A template may retain references whose project membership or target
    # access changed. Revalidate before returning full payload. Never leak
    # now-hidden linked IDs or assignees to other readers.
    _template_payload(c,a,r["project"],r["payload"])
    return _template_public(r,True)


def template_action(c,u,d):
    _obj(d);_lock(c);a=_actor(c,u,True);action=d.get("action")
    if action=="create":
        pid=_pid(d.get("project"))
        if pid is not None:_project(c,a,pid,active=True)
        visibility=d.get("visibility","private")
        if visibility not in ("private","shared"):raise ValueError("invalid template visibility")
        if visibility=="shared":_scope_manage(c,a,pid)
        title=_text(d.get("title"),180,True)
        payload=_template_payload(c,a,pid,d.get("payload"))
        r=c.execute("""INSERT INTO simba_task_template(id,project,owner,visibility,title,payload)
          VALUES(%s,%s,%s,%s,%s,%s) RETURNING *""",(_new_id(),pid,a["id"],visibility,title,Jsonb(payload))).fetchone()
        return _template_public(r,True)
    r=_template_read(c,a,d.get("id"),edit=True,include_archived=True)
    _rev(d.get("rev"),r["rev"])
    if action in ("archive","restore"):
        out=c.execute("UPDATE simba_task_template SET active=%s,rev=rev+1,updated_at=now() WHERE id=%s RETURNING *",
          (action=="restore",r["id"])).fetchone()
        return _template_public(out)
    if action!="update" or not r["active"]:raise ConflictError("template unavailable for edit")
    # Keep original immutable scope and owner; deliberate new template for
    # a transfer, never implicit copy from private project into workspace.
    if "project" in d and _pid(d["project"])!=r["project"]:raise ValueError("template project immutable")
    visibility=d.get("visibility",r["visibility"])
    if visibility not in ("private","shared"):raise ValueError("invalid template visibility")
    if visibility=="shared":_scope_manage(c,a,r["project"])
    if r["visibility"]=="shared" and visibility=="private" and r["owner"]!=a["id"]:
        raise PermissionError("only template owner can make template private")
    title=_text(d.get("title",r["title"]),180,True)
    payload=_template_payload(c,a,r["project"],d.get("payload",r["payload"]))
    out=c.execute("""UPDATE simba_task_template SET title=%s,visibility=%s,payload=%s,rev=rev+1,updated_at=now()
      WHERE id=%s RETURNING *""",(title,visibility,Jsonb(payload),r["id"])).fetchone()
    return _template_public(out,True)


def _relative(base,offset):
    if offset is None:return None
    try:return (base+dt.timedelta(days=offset)).isoformat()
    except OverflowError as e:raise ValueError("relative date exceeds supported calendar") from e


def _preview(c,a,u,d):
    _obj(d)
    row=_template_read(c,a,d.get("template"))
    _rev(d.get("rev"),row["rev"])
    pid=_pid(d.get("project"))
    if pid is not None:_project(c,a,pid,active=True)
    if row["project"] is not None and row["project"]!=pid:
        raise PermissionError("project template can only be used in its project")
    base=_date(d.get("base_date"),True)
    include_refs=_bool(d.get("include_references",False))
    include_rel=_bool(d.get("include_relations",True))
    # Revalidate stored payload against current source scope. Optional
    # references are not copied silently into another project.
    payload=_template_payload(c,a,row["project"],row["payload"],revalidate=False)
    overrides=d.get("overrides",{});_obj(overrides)
    tasks=[];ids={};links=[];unique=defaultdict(set)
    fs={f["id"]:f for f in _fields(c,pid)}
    def walk(n,parent=None):
        key=n["key"]
        ov=overrides.get(key,{})
        _obj(ov)
        if set(ov)-{"title","default_assignee","custom"}:raise ValueError("invalid template override")
        uid=_uid(ov.get("default_assignee",n["default_assignee"]))
        _eligible_user(c,pid,uid)
        import task_assignment as assignment
        if not assignment.allows(c,a,uid,str(pid) if pid is not None else '',create=True):raise PermissionError('مجوز ایجاد یا تعیین مسئول را ندارید.')
        owner=""
        if uid is not None:owner=c.execute("SELECT name FROM users WHERE id=%s",(uid,)).fetchone()["name"]
        title=_text(ov.get("title",n["title"]),300,True)
        custom={**n["custom"],**_obj(ov.get("custom",{}))}
        values=_normalize_values(c,a,pid,custom,require_all=True)
        for fid,v in values.items():
            f=fs[fid]
            if f["settings"].get("unique") and not types.empty(v):
                x=json.dumps(v,ensure_ascii=False,sort_keys=True)
                if x in unique[fid]:raise ConflictError("template has duplicate unique field values")
                unique[fid].add(x)
        refs={}
        for attr,kind in (("doc","docs"),("sheet","sheets")):
            v=n[attr] if include_refs else None
            refs[attr]=_entity_ref(c,a,pid,kind,v) if v else ""
        tid=_new_id();ids[key]=tid
        steps="\n".join(("[x] " if x["checked"] else "[ ] ")+x["title"] for x in n["checklist"])
        pstart,pend,due=(_relative(base,n[x]) for x in ("start_offset","planned_end_offset","due_offset"))
        item={"id":tid,"title":title,"body":n["body"],"state":0,"level":n["priority"],"due":due or "",
          "doc":refs["doc"],"sheet":refs["sheet"],"project":str(pid) if pid is not None else "",
          "tags":n["tags"],"steps":steps,"uid":uid,"owner":owner,"remind":""}
        tasks.append({"key":key,"task":item,"parent":parent,"planned_start":pstart,"planned_end":pend,
          "estimate_minutes":n["estimate_minutes"],"custom":values})
        if parent:links.append({"parent":parent,"child":tid})
        for ch in n["children"]:walk(ch,tid)
    walk(payload["task"])
    if set(overrides)-set(ids):raise ValueError("unknown template override key")
    rel=[]
    if include_rel:
        for edge in payload["relations"]:
            if "task" in edge:
                if not include_refs:continue
                t=_task(c,a,edge["task"])
                if t["project"]!=pid:raise PermissionError("related task unavailable")
                target=t["id"]
            else:target=ids[edge["to"]]
            rel.append({"from":ids[edge["from"]],"to":target,"kind":edge["kind"]})
    return {"template":row["id"],"template_rev":row["rev"],"project":pid,"base_date":base.isoformat(),
       "root":tasks[0]["task"]["id"],"tasks":tasks,"parent_links":links,"relations":rel,
       "include_references":include_refs,"include_relations":include_rel}


def preview_template(c,u,d):
    """Pure preview; IDs are fresh draft UUIDs, not committed records."""
    return _preview(c,_actor(c,u,True),u,d)


def instantiate_template(c,u,d,create_callback):
    """Explicit application; callback inserts exact tasks/parent links/
    relations/estimates through normal engines, within SAME transaction.

    create_callback(c,u,plan) MUST NOT commit; on any failure rollback entire
    request. This module verifies the resulting current task IDs/project and
    stores only its own custom values/planned date sidecars.
    """
    _obj(d);_lock(c);a=_actor(c,u,True)
    if d.get("confirmed") is not True:raise PermissionError("template confirmation required")
    if not callable(create_callback):raise ValueError("task creation callback required")
    plan=_preview(c,a,u,d)
    expected={x["task"]["id"] for x in plan["tasks"]}
    if c.execute("SELECT 1 FROM task_index WHERE id=ANY(%s) LIMIT 1",(list(expected),)).fetchone():
        raise ConflictError("draft identifier collision")
    create_callback(c,u,plan)
    for x in plan["tasks"]:
        v=x["task"];t=_task(c,a,v["id"],True)
        if t["project"]!=plan["project"] or t["assignee"]!=v["uid"]:
            raise ConflictError("template callback created mismatched task")
        if x["custom"]:
            set_task_fields(c,u,v["id"],x["custom"],0)
        if x["planned_start"] or x["planned_end"]:
            set_task_plan(c,u,{"task":v["id"],"rev":0,"planned_start":x["planned_start"],"planned_end":x["planned_end"]})
    return {"template":plan["template"],"root":plan["root"],"created":[x["task"]["id"] for x in plan["tasks"]]}



def list_task_plans(c,u,project="all",after=None,limit=500):
    """Stable keyset-paged planning metadata over currently visible tasks."""
    a=_actor(c,u)
    limit=_num(limit,1,1000)
    if after is not None:after=_id(after)
    if project=="all":
        restrict=False;pid=None
    else:
        restrict=True;pid=_pid(project)
        if pid is not None:_project(c,a,pid)
    rows=list(c.execute("""SELECT t.id AS task,x.planned_start,x.planned_end,
        m.id AS milestone,s.id AS sprint,coalesce(x.rev,0) AS rev,
        NOT (x.origin_project IS NULL OR EXISTS(SELECT 1 FROM projects op WHERE op.id=x.origin_project
         AND (NOT op.restricted OR %s IN ('owner','admin') OR EXISTS(
           SELECT 1 FROM project_members om WHERE om.project=op.id AND om.uid=%s)))) AS locked
      FROM task_index t LEFT JOIN simba_task_planning x ON x.task=t.id
      LEFT JOIN simba_project_milestone m ON m.id=x.milestone AND m.project=t.project
      LEFT JOIN simba_project_sprint s ON s.id=x.sprint AND s.project=t.project
      WHERE (t.project IS NULL OR EXISTS(SELECT 1 FROM projects p WHERE p.id=t.project
         AND (NOT p.restricted OR %s IN ('owner','admin') OR EXISTS(
           SELECT 1 FROM project_members pm WHERE pm.project=p.id AND pm.uid=%s))))
        AND (NOT %s OR t.project IS NOT DISTINCT FROM %s::bigint)
        AND (%s::text IS NULL OR t.id>%s) ORDER BY t.id LIMIT %s""",
      (a["role"],a["id"],a["role"],a["id"],restrict,pid,after,after,limit+1)))
    data=[_row(r) for r in rows[:limit]]
    for r in data:
        if r["locked"]:r.update(planned_start=None,planned_end=None,milestone=None,sprint=None)
    return {"rows":data,"next":data[-1]["task"] if len(rows)>limit else None}

