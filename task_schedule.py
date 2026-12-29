"""Task recurrence and time tracking sidecar. No scheduler/network starts on import.

All public user mutations use the current authenticated task scope. Callers own
transactions. Recurrence creators must use the canonical task creation path and
must not commit or make external calls. Database locks are workspace -> user/rule.
"""
import calendar as cal
import datetime as dt
import hashlib
import re
import time
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
from workbook_types import jalali_to_gregorian, gregorian_to_jalali

TZ=ZoneInfo('Asia/Tehran')
MIN_DATE=dt.date(1900,1,1)
MAX_DATE=dt.date(2200,12,31)
MAX_SECONDS=366*86400
TASK_ID=re.compile(r'^[A-Za-z0-9_-]{1,128}$')
FREQUENCIES={'daily':'day','weekly':'week','monthly':'month','yearly':'year'}

def ensure(c):
    c.execute("""
    CREATE TABLE IF NOT EXISTS task_repeat_rule(
      series text PRIMARY KEY, current_task text NOT NULL, creator bigint NOT NULL,
      config jsonb NOT NULL, generated integer NOT NULL CHECK(generated>=1),
      next_due date, enabled boolean NOT NULL DEFAULT true, stop_reason text NOT NULL DEFAULT '',
      changed_at bigint NOT NULL);
    CREATE INDEX IF NOT EXISTS task_repeat_due ON task_repeat_rule(next_due) WHERE enabled;
    CREATE TABLE IF NOT EXISTS task_repeat_occurrence(
      series text NOT NULL REFERENCES task_repeat_rule(series), number integer NOT NULL CHECK(number>=1),
      task text UNIQUE NOT NULL, due date NOT NULL, created_at bigint NOT NULL, PRIMARY KEY(series,number));
    CREATE TABLE IF NOT EXISTS task_time_estimate(
      task text PRIMARY KEY, seconds bigint NOT NULL CHECK(seconds>=0),
      changed_by bigint NOT NULL, changed_at bigint NOT NULL);
    CREATE TABLE IF NOT EXISTS task_time_entry(
      id bigserial PRIMARY KEY, task text NOT NULL, uid bigint NOT NULL, kind text NOT NULL CHECK(kind IN('manual','timer')),
      started_at bigint NOT NULL, ended_at bigint, description text NOT NULL DEFAULT '',
      resumed_from bigint REFERENCES task_time_entry(id), created_at bigint NOT NULL, updated_at bigint NOT NULL,
      deleted_at bigint, CHECK(ended_at IS NULL OR ended_at>=started_at),
      CHECK(kind='timer' OR ended_at IS NOT NULL), CHECK(deleted_at IS NULL OR ended_at IS NOT NULL));
    CREATE UNIQUE INDEX IF NOT EXISTS task_time_one_active ON task_time_entry(uid) WHERE ended_at IS NULL AND deleted_at IS NULL;
    CREATE INDEX IF NOT EXISTS task_time_task ON task_time_entry(task,started_at DESC) WHERE deleted_at IS NULL;
    CREATE INDEX IF NOT EXISTS task_time_user ON task_time_entry(uid,started_at) WHERE deleted_at IS NULL;
    CREATE TABLE IF NOT EXISTS task_time_audit(
      id bigserial PRIMARY KEY,task text NOT NULL,actor bigint NOT NULL,entry bigint,
      action text NOT NULL,at bigint NOT NULL,before jsonb,after jsonb);
    CREATE TABLE IF NOT EXISTS task_schedule_scope(task text PRIMARY KEY, project bigint);
    INSERT INTO task_schedule_scope(task,project)
      SELECT DISTINCT t.id,t.project FROM task_index t JOIN (
        SELECT task FROM task_repeat_occurrence UNION SELECT task FROM task_time_estimate UNION
        SELECT task FROM task_time_entry UNION SELECT task FROM task_time_audit) x ON x.task=t.id
      ON CONFLICT(task) DO NOTHING;
    """)
def _now(t=None):
    if t is None:return int(time.time())
    if type(t) is not int or t<0:raise ValueError('زمان نامعتبر است.')
    return t

def _date(value,empty=False):
    if empty and value in ('',None):return None
    if isinstance(value,dt.date) and not isinstance(value,dt.datetime):d=value
    elif isinstance(value,str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',value):
        d=dt.date.fromisoformat(value)
    else:raise ValueError('تاریخ معتبر میلادی لازم است.')
    if not MIN_DATE<=d<=MAX_DATE:raise ValueError('تاریخ خارج از دامنهٔ پشتیبانی است.')
    return d

def _date_text(d):return d.isoformat() if d else ''
def _int(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError('عدد خارج از محدوده است.')
    return x
def _id(x):
    if not isinstance(x,str) or not TASK_ID.fullmatch(x):raise ValueError('شناسهٔ کار نامعتبر است.')
    return x

def _actor(c,u,lock=False):
    if not isinstance(u,dict) or type(u.get('id')) is not int:raise PermissionError('کاربر نامعتبر است.')
    r=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1'+(' FOR UPDATE' if lock else ''),(u['id'],)).fetchone()
    if not r:raise PermissionError('حساب فعال نیست.')
    return dict(r)
def _scope(c,u,task,write=False,authorize=None):
    task=_id(task);a=_actor(c,u)
    if write and a['role'] not in ('owner','admin','manager','member'):raise PermissionError('مجوز تغییر ندارید.')
    r=c.execute("""SELECT t.id,t.assignee,t.status,t.due,t.project FROM task_index t
      LEFT JOIN projects p ON t.project=p.id WHERE t.id=%s
      AND (t.project IS NULL OR (p.id IS NOT NULL AND (NOT p.restricted OR %s IN('owner','admin') OR EXISTS(
           SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=%s))))
      AND (%s<>'guest' OR t.assignee=%s)""",(task,a['role'],a['id'],a['role'],a['id'])).fetchone()
    if not r:raise PermissionError('به این کار دسترسی ندارید.')
    if authorize is not None:
        result=authorize(c,a,task,write=write)
        if result is False:raise PermissionError('به این کار دسترسی ندارید.')
    _origin(c,task,r['project'])
    return a,dict(r)
def _origin(c,task,project,bind=False):
    r=c.execute('SELECT project FROM task_schedule_scope WHERE task=%s',(task,)).fetchone()
    if r and r['project']!=project:
        raise PermissionError('سوابق تکرار یا زمان این کار به پروژهٔ اصلی تعلق دارد و در پروژهٔ جدید قابل دسترسی نیست.')
    if not r and bind:
        c.execute('INSERT INTO task_schedule_scope(task,project) VALUES(%s,%s) ON CONFLICT(task) DO NOTHING',(task,project))
        r=c.execute('SELECT project FROM task_schedule_scope WHERE task=%s',(task,)).fetchone()
        if r['project']!=project:raise PermissionError('پروژهٔ اولیهٔ این سوابق تغییر نمی‌کند.')

def guard_project_moves(c,old,new):
    """Call under the canonical workspace lock before any task project mutation."""
    _workspace_lock(c)
    before=old['tasks'] if isinstance(old,dict) else old
    after=new['tasks'] if isinstance(new,dict) else new
    prev={x['id']:str(x.get('project') or '') for x in before}
    moved=[x['id'] for x in after if x['id'] in prev and str(x.get('project') or '')!=prev[x['id']]]
    if not moved:return
    r=c.execute("""SELECT task FROM (
      SELECT task FROM task_schedule_scope UNION SELECT task FROM task_repeat_occurrence UNION
      SELECT task FROM task_time_estimate UNION SELECT task FROM task_time_entry UNION
      SELECT task FROM task_time_audit) q WHERE task=ANY(%s) LIMIT 1""",(moved,)).fetchone()
    if r:raise ValueError('جابه‌جایی کار دارای تکرار یا سوابق زمان به پروژهٔ دیگر مجاز نیست؛ سوابق در پروژهٔ اصلی محفوظ می‌مانند.')

def _workspace_lock(c):
    if not c.execute('SELECT id FROM workspace WHERE id=1 FOR UPDATE').fetchone():
        raise ValueError('فضای کاری موجود نیست.')

def normalize_rule(raw,anchor):
    if not isinstance(raw,dict):raise ValueError('تکرار نامعتبر است.')
    a=_date(anchor)
    if raw.get('anchor') not in ('',None,a.isoformat()):raise ValueError('تاریخ شروع باید موعد همین کار باشد.')
    mode=raw.get('mode','calendar');frequency=raw.get('frequency','daily')
    calendar=raw.get('calendar','jalali')
    if mode not in ('calendar','completion') or frequency not in (*FREQUENCIES,'custom') or calendar not in ('jalali','gregorian'):
        raise ValueError('نوع تکرار نامعتبر است.')
    unit=raw.get('unit','day') if frequency=='custom' else FREQUENCIES[frequency]
    if unit not in ('day','week','month','year'):raise ValueError('واحد تکرار نامعتبر است.')
    interval=_int(raw.get('interval',1),1,365)
    days=raw.get('weekdays',[])
    if not isinstance(days,list) or len(days)>7 or any(type(i) is not int or not 0<=i<=6 for i in days) or len(set(days))!=len(days):
        raise ValueError('روزهای هفته نامعتبرند.')
    if days and (unit!='week' or mode!='calendar'):raise ValueError('انتخاب روزهای هفته فقط برای تکرار تقویمی هفتگی است.')
    end=_date(raw.get('end_date'),True)
    if end and end<a:raise ValueError('پایان تکرار قبل از شروع است.')
    count=_int(raw.get('end_count',0),0,10000)
    if end and count:raise ValueError('فقط یکی از تعداد یا تاریخ پایان را انتخاب کنید.')
    return dict(mode=mode,frequency=frequency,unit=unit,calendar=calendar,interval=interval,weekdays=sorted(days),
                anchor=a.isoformat(),end_date=_date_text(end),end_count=count)

def _ymd(d,calendar):
    return tuple(map(int,gregorian_to_jalali(d).split('-'))) if calendar=='jalali' else (d.year,d.month,d.day)
def _month_date(y,m,day,calendar):
    if calendar=='gregorian':return dt.date(y,m,min(day,cal.monthrange(y,m)[1]))
    a=jalali_to_gregorian(y,m,1)
    b=jalali_to_gregorian(y+int(m==12),1 if m==12 else m+1,1)
    return a+dt.timedelta(days=min(day,(b-a).days)-1)
def next_date(rule,after):
    """Strictly later due, calendar recurrence retains anchor day; completion uses actual day."""
    d=_date(after);a=_date(rule['anchor']);n=rule['interval'];unit=rule['unit'];mode=rule['mode']
    try:
        if unit=='day':out=d+dt.timedelta(days=n)
        elif unit=='week' and mode=='calendar' and rule['weekdays']:
            start=a-dt.timedelta(days=a.weekday());days=set(rule['weekdays'])
            out=None
            for offset in range(1,7*n+8):
                cand=d+dt.timedelta(days=offset)
                if cand>=a and cand.weekday() in days and ((cand-start).days//7)%n==0:
                    out=cand;break
            if out is None:raise ValueError('روز تکرار پیدا نشد.')
        elif unit=='week':out=d+dt.timedelta(weeks=n)
        else:
            y,m,day=_ymd(d,rule['calendar'])
            _,_,anchor_day=_ymd(a,rule['calendar'])
            serial=y*12+(m-1)+n*(12 if unit=='year' else 1)
            y,m=divmod(serial,12);m+=1
            out=_month_date(y,m,day if mode=='completion' else anchor_day,rule['calendar'])
    except (OverflowError,ValueError):
        return None
    return out if d<out<=MAX_DATE else None

def _bounded(rule,number,due):
    if due is None:return None
    if rule['end_count'] and number>rule['end_count']:return None
    if rule['end_date'] and due>_date(rule['end_date']):return None
    return due
def _rule_row(c,task,lock=False):
    return c.execute("""SELECT r.* FROM task_repeat_rule r JOIN task_repeat_occurrence o ON o.series=r.series
      WHERE o.task=%s"""+(' FOR UPDATE OF r' if lock else ''),(task,)).fetchone()
def _rule_out(task,r):
    if not r:return dict(task=task,rule=None)
    return dict(task=task,rule={**r['config'],'series':r['series'],'current_task':r['current_task'],
      'enabled':r['enabled'],'generated':r['generated'],'next_due':_date_text(r['next_due']),'stop_reason':r['stop_reason']})
def recurrence_get(c,u,task,authorize=None):
    a,_=_scope(c,u,task,authorize=authorize);out=_rule_out(task,_rule_row(c,task));rule=out['rule']
    if rule:
        rule['can_edit']=a['role'] in ('owner','admin','manager','member') and rule['current_task']==task
        # A series may cross changed project/assignee scope. Never expose IDs of
        # other occurrences unless the caller can currently see those tasks.
        for k in ('series','current_task'):
            if rule[k]==task:continue
            if a['role']=='guest':rule[k]='';continue
            try:_scope(c,a,rule[k],authorize=authorize)
            except (PermissionError,ValueError):rule[k]=''
    return out
def recurrence_act(c,u,d,authorize=None,clock=None):
    if not isinstance(d,dict):raise ValueError('درخواست نامعتبر است.')
    task=_id(d.get('task'));_workspace_lock(c);a,t=_scope(c,u,task,True,authorize);r=_rule_row(c,task,True);ts=_now(clock)
    op=d.get('action')
    if op=='disable':
        if r:
            if r['current_task']!=task:raise ValueError('تنظیم تکرار را از آخرین کار سری تغییر دهید.')
            c.execute("UPDATE task_repeat_rule SET enabled=false,next_due=NULL,stop_reason='disabled',changed_at=%s WHERE series=%s",(ts,r['series']))
        return recurrence_get(c,a,task,authorize)
    if op!='set':raise ValueError('عملیات تکرار نامعتبر است.')
    if r and r['current_task']!=task:raise ValueError('تنظیم تکرار را از آخرین کار سری تغییر دهید.')
    if not t['due'] or t['status']==2:raise ValueError('کار باز با موعد مشخص لازم است.')
    raw=d.get('rule');anchor=t['due']
    # Editing an end condition/frequency on a clamped month must not silently
    # replace the original day 31 anchor with the latest day 29/30. Explicit
    # current due as anchor allows a deliberate reschedule instead.
    if r and isinstance(raw,dict) and raw.get('anchor') in ('',None,r['config']['anchor']):
        anchor=_date(r['config']['anchor'])
    rule=normalize_rule(raw,anchor);_origin(c,task,t['project'],True);generated=r['generated'] if r else 1
    due=_bounded(rule,generated+1,next_date(rule,t['due'])) if rule['mode']=='calendar' else None
    enabled=due is not None if rule['mode']=='calendar' else not rule['end_count'] or generated<rule['end_count']
    reason='' if enabled else 'ended'
    if r:
        c.execute("""UPDATE task_repeat_rule SET creator=%s,config=%s,next_due=%s,enabled=%s,stop_reason=%s,changed_at=%s
          WHERE series=%s""",(a['id'],Jsonb(rule),due,enabled,reason,ts,r['series']))
    else:
        c.execute("""INSERT INTO task_repeat_rule(series,current_task,creator,config,generated,next_due,enabled,stop_reason,changed_at)
          VALUES(%s,%s,%s,%s,1,%s,%s,%s,%s)""",(task,task,a['id'],Jsonb(rule),due,enabled,reason,ts))
        c.execute('INSERT INTO task_repeat_occurrence(series,number,task,due,created_at) VALUES(%s,1,%s,%s,%s)',(task,task,t['due'],ts))
    return recurrence_get(c,a,task,authorize)

def _generated_id(series,number):
    return hashlib.sha256(('simba-repeat-v1:'+series+':'+str(number)).encode()).hexdigest()[:32]
def _pause(c,r,reason,ts):
    c.execute("UPDATE task_repeat_rule SET enabled=false,next_due=NULL,stop_reason=%s,changed_at=%s WHERE series=%s",(reason,ts,r['series']))
def _materialize(c,r,due,create,authorize,ts):
    # Re-check active creator and exact source scope. Do not copy data or emit here.
    try:
        a,t=_scope(c,{'id':r['creator']},r['current_task'],True,authorize)
    except (PermissionError,ValueError):
        _pause(c,r,'access',ts);return None
    rule=r['config'];number=r['generated']+1;due=_bounded(rule,number,due)
    if due is None:_pause(c,r,'ended',ts);return None
    new_id=_generated_id(r['series'],number)
    c.execute("""INSERT INTO task_repeat_occurrence(series,number,task,due,created_at)
      VALUES(%s,%s,%s,%s,%s)""",(r['series'],number,new_id,due,ts))
    # Callback must create exactly new_id in SAME transaction or throw, without external sends/commit.
    create(c,r['current_task'],new_id,due.isoformat(),a['id'])
    check=c.execute('SELECT id,due,project FROM task_index WHERE id=%s',(new_id,)).fetchone()
    if not check or check['due']!=due or check['project']!=t['project']:raise ValueError('ساخت کار تکراری در پروژهٔ اصلی تأیید نشد.')
    _origin(c,new_id,t['project'],True)
    nxt=_bounded(rule,number+1,next_date(rule,due)) if rule['mode']=='calendar' else None
    enabled=nxt is not None if rule['mode']=='calendar' else not rule['end_count'] or number<rule['end_count']
    c.execute("""UPDATE task_repeat_rule SET current_task=%s,generated=%s,next_due=%s,enabled=%s,
      stop_reason=%s,changed_at=%s WHERE series=%s""",(new_id,number,nxt,enabled,'' if enabled else 'ended',ts,r['series']))
    return dict(series=r['series'],task=new_id,number=number,due=due.isoformat())

def run_due(c,create,authorize,clock=None,limit=20):
    """Calendar catch-up, <=limit occurrences per call. Caller commits; no background loop."""
    if not callable(create) or not callable(authorize):raise ValueError('canonical callbacks required')
    limit=_int(limit,1,100);ts=_now(clock);today=dt.datetime.fromtimestamp(ts,TZ).date();_workspace_lock(c)
    out=[]
    for _ in range(limit):
        r=c.execute("""SELECT * FROM task_repeat_rule WHERE enabled AND next_due<=%s AND config->>'mode'='calendar'
          ORDER BY next_due,series LIMIT 1 FOR UPDATE""",(today,)).fetchone()
        if not r:break
        result=_materialize(c,r,r['next_due'],create,authorize,ts)
        if result:out.append(result)
    return out

def on_completed(c,task,completed_at,create,authorize):
    """Call only after accepted canonical open->done transition has updated task_index."""
    if not callable(create) or not callable(authorize):raise ValueError('canonical callbacks required')
    ts=_now(completed_at);task=_id(task);_workspace_lock(c);r=_rule_row(c,task,True)
    if not r or not r['enabled'] or r['config']['mode']!='completion' or r['current_task']!=task:return None
    row=c.execute('SELECT status FROM task_index WHERE id=%s',(task,)).fetchone()
    if not row or row['status']!=2:return None
    due=next_date(r['config'],dt.datetime.fromtimestamp(ts,TZ).date())
    return _materialize(c,r,due,create,authorize,ts)

def _desc(d):
    if not isinstance(d,str) or len(d)>1000:raise ValueError('شرح حداکثر ۱۰۰۰ نویسه است.')
    return d.strip()
def _entry(c,eid,uid,lock=False):
    eid=_int(eid,1,2**63-1)
    r=c.execute('SELECT * FROM task_time_entry WHERE id=%s AND uid=%s AND deleted_at IS NULL'+(' FOR UPDATE' if lock else ''),(eid,uid)).fetchone()
    if not r:raise PermissionError('ثبت زمان متعلق به شما نیست.')
    return dict(r)
def _view(r,ts):
    if not r:return None
    d=dict(r);d.pop('deleted_at',None)
    d['duration_seconds']=max(0,d['ended_at']-d['started_at']) if d['ended_at'] is not None else 0
    d['active']=d['ended_at'] is None
    d['elapsed_seconds']=max(0,ts-d['started_at']) if d['active'] else d['duration_seconds']
    return d
def _audit(c,task,uid,action,ts,before=None,after=None,eid=None):
    c.execute("""INSERT INTO task_time_audit(task,actor,entry,action,at,before,after) VALUES(%s,%s,%s,%s,%s,%s,%s)""",
      (task,uid,eid,action,ts,Jsonb(before) if before is not None else None,Jsonb(after) if after is not None else None))
def _range(d,ts):
    sec=_int(d.get('seconds'),1,MAX_SECONDS);start=_int(d.get('started_at'),0,ts);end=start+sec
    if end>ts:raise ValueError('زمان ثبت‌شده نمی‌تواند در آینده باشد.')
    return start,end
def _manual_allowed(c,uid,start,end,exclude=None):
    r=c.execute("""SELECT 1 FROM task_time_entry WHERE uid=%s AND deleted_at IS NULL AND (%s::bigint IS NULL OR id<>%s)
      AND started_at<%s AND (ended_at IS NULL OR ended_at>%s) LIMIT 1""",(uid,exclude,exclude,end,start)).fetchone()
    if r:raise ValueError('این بازه با زمان ثبت‌شدهٔ دیگری برای شما هم‌پوشانی دارد.')
def _active(c,uid):
    r=c.execute('SELECT * FROM task_time_entry WHERE uid=%s AND ended_at IS NULL AND deleted_at IS NULL',(uid,)).fetchone()
    return dict(r) if r else None

def totals(c,task):
    """Internal aggregate only; caller enforces task visibility."""
    task=_id(task)
    tr=c.execute('SELECT project FROM task_index WHERE id=%s',(task,)).fetchone()
    if not tr:return dict(estimate_seconds=0,total_seconds=0)
    try:_origin(c,task,tr['project'])
    except PermissionError:return dict(estimate_seconds=0,total_seconds=0)
    r=c.execute("""SELECT COALESCE((SELECT seconds FROM task_time_estimate WHERE task=%s),0) AS estimate_seconds,
      COALESCE((SELECT sum(ended_at-started_at) FROM task_time_entry WHERE task=%s AND ended_at IS NOT NULL AND deleted_at IS NULL),0)::bigint AS total_seconds""",(task,task)).fetchone()
    return dict(r)
def time_active(c,u,authorize=None,clock=None):
    a=_actor(c,u);r=_active(c,a['id'])
    if not r:return None
    try:_scope(c,a,r['task'],authorize=authorize)
    except (PermissionError,ValueError):
        return dict(id=r['id'],task='',started_at=r['started_at'],active=True,restricted=True)
    return _view(r,_now(clock))
def time_get(c,u,task,authorize=None,clock=None,limit=100,offset=0):
    a,t=_scope(c,u,task,authorize=authorize);ts=_now(clock);limit=_int(limit,1,200);offset=_int(offset,0,100000)
    own=a['role']=='guest';where='e.task=%s AND e.deleted_at IS NULL'+(' AND e.uid=%s' if own else '')
    args=(task,a['id']) if own else (task,)
    rows=c.execute("SELECT e.*,COALESCE(u.name,'') AS name FROM task_time_entry e LEFT JOIN users u ON e.uid=u.id WHERE "+where+" ORDER BY e.started_at DESC,e.id DESC LIMIT %s OFFSET %s",(*args,limit,offset)).fetchall()
    result=c.execute('SELECT count(*) n,COALESCE(sum(ended_at-started_at),0)::bigint AS seconds FROM task_time_entry e WHERE '+where,args).fetchone()
    total=totals(c,task);total['total_seconds']=result['seconds']
    return dict(task=task,**total,entries=[_view(r,ts) for r in rows],total_count=result['n'],own_active_timer=time_active(c,a,authorize,ts))

def time_act(c,u,d,authorize=None,clock=None):
    if not isinstance(d,dict):raise ValueError('درخواست نامعتبر است.')
    op=d.get('action');ts=_now(clock);_workspace_lock(c);a=_actor(c,u,True);uid=a['id']
    # Stop own timer even if current project access was revoked; no task info returned.
    if op=='stop_active':
        r=_active(c,uid)
        if not r:return dict(active=False)
        task=r['task'];end=max(ts,r['started_at'])
        c.execute('UPDATE task_time_entry SET ended_at=%s,updated_at=%s WHERE id=%s',(end,ts,r['id']))
        updated=_entry(c,r['id'],uid);_audit(c,task,uid,'stop',ts,r,updated,r['id'])
        return dict(active=False,id=r['id'])
    task=_id(d.get('task'));_,t=_scope(c,a,task,True,authorize);_origin(c,task,t['project'],True)
    if op=='estimate':
        sec=_int(d.get('seconds'),0,MAX_SECONDS);old=totals(c,task)['estimate_seconds']
        c.execute("""INSERT INTO task_time_estimate(task,seconds,changed_by,changed_at) VALUES(%s,%s,%s,%s)
          ON CONFLICT(task) DO UPDATE SET seconds=EXCLUDED.seconds,changed_by=EXCLUDED.changed_by,changed_at=EXCLUDED.changed_at""",(task,sec,uid,ts))
        _audit(c,task,uid,op,ts,dict(seconds=old),dict(seconds=sec))
    elif op in ('manual','start','resume'):
        prior=None
        if op=='manual':
            start,end=_range(d,ts);_manual_allowed(c,uid,start,end);kind='manual';note=_desc(d.get('description',''))
        else:
            if _active(c,uid):raise ValueError('یک زمان‌سنج فعال دارید؛ ابتدا آن را متوقف کنید.')
            start,end,kind=ts,None,'timer'
            if op=='resume':
                prior=_entry(c,d.get('id'),uid,True)
                if prior['task']!=task or prior['ended_at'] is None or prior['kind']!='timer':raise ValueError('زمان‌سنج قبلی این کار معتبر نیست.')
            note=_desc(d.get('description',prior['description'] if prior else ''))
        rec=c.execute("""INSERT INTO task_time_entry(task,uid,kind,started_at,ended_at,description,resumed_from,created_at,updated_at)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",(task,uid,kind,start,end,note,prior['id'] if prior else None,ts,ts)).fetchone()
        _audit(c,task,uid,op,ts,None,dict(rec),rec['id'])
    elif op in ('stop','edit','delete'):
        r=_entry(c,d.get('id'),uid,True)
        if r['task']!=task:raise PermissionError('ثبت زمان متعلق به این کار نیست.')
        if op=='stop':
            if r['ended_at'] is not None:return time_get(c,a,task,authorize,ts)
            c.execute('UPDATE task_time_entry SET ended_at=%s,updated_at=%s WHERE id=%s',(max(ts,r['started_at']),ts,r['id']))
        elif op=='edit':
            if r['ended_at'] is None:raise ValueError('ابتدا زمان‌سنج را متوقف کنید.')
            start,end=_range(d,ts);_manual_allowed(c,uid,start,end,r['id'])
            c.execute('UPDATE task_time_entry SET started_at=%s,ended_at=%s,description=%s,updated_at=%s WHERE id=%s',
              (start,end,_desc(d.get('description',r['description'])),ts,r['id']))
        else:
            if r['ended_at'] is None:raise ValueError('ابتدا زمان‌سنج را متوقف کنید.')
            c.execute('UPDATE task_time_entry SET deleted_at=%s,updated_at=%s WHERE id=%s',(ts,ts,r['id']))
        updated=c.execute('SELECT * FROM task_time_entry WHERE id=%s',(r['id'],)).fetchone()
        _audit(c,task,uid,op,ts,r,dict(updated),r['id'])
    else:raise ValueError('عملیات زمان نامعتبر است.')
    return time_get(c,a,task,authorize,ts)
