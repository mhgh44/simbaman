"""Durable scoped notification events, channel preferences and outbox.
No provider is called in publish/claim or tests. Legacy chat is independent."""
import datetime as dt,time,re,json,hashlib,secrets,logging,importlib
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import rpt_delivery as rptd
TZ=ZoneInfo('Asia/Tehran')
CHANNELS=('app','bale','push','desktop')
EVENTS=('assignment','status','mention','comment','due','late','meeting','completed','document','sheet','report','reminder','generic','test','storage','task_update','account','release')
KINDS=('personal','task','project','doc','sheet','meeting','storage','account','release')
MAX_ATTEMPTS=5
REPORTS=('morning','unassigned','overdue','end_day','weekly','management')
STATES=('pending','sending','accepted','delivered','read','retry','failed','uncertain','cancelled','disabled')
def now():return int(time.time())
def actor(c,uid):
    if type(uid) is not int:return None
    r=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1',(uid,)).fetchone()
    return dict(r) if r else None
def check(x,msg='درخواست نامعتبر است.'):
    if not x:raise ValueError(msg)
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_ntf_pref(
        uid bigint NOT NULL,event_type text NOT NULL,channels jsonb NOT NULL,
        PRIMARY KEY(uid,event_type));
      CREATE TABLE IF NOT EXISTS simba_ntf_quiet(
        uid bigint PRIMARY KEY,enabled boolean NOT NULL DEFAULT false,
        start_min int NOT NULL DEFAULT 1320,end_min int NOT NULL DEFAULT 420,
        days int[] NOT NULL DEFAULT ARRAY[0,1,2,3,4,5,6],zone text NOT NULL DEFAULT 'Asia/Tehran',
        urgent boolean NOT NULL DEFAULT true,CHECK(start_min BETWEEN 0 AND 1439),CHECK(end_min BETWEEN 0 AND 1439));
      CREATE TABLE IF NOT EXISTS simba_ntf_event(
        id bigserial PRIMARY KEY,uid bigint NOT NULL,event_type text NOT NULL,entity_kind text NOT NULL,
        entity_id text NOT NULL DEFAULT '',text text NOT NULL,created bigint NOT NULL,urgent boolean NOT NULL DEFAULT false,
        dedupe text NOT NULL,prepared boolean NOT NULL DEFAULT false,legacy_id bigint,
        target_only text,source_project text NOT NULL DEFAULT '',
        UNIQUE(uid,dedupe));
      CREATE INDEX IF NOT EXISTS simba_ntf_event_user ON simba_ntf_event(uid,id DESC);
      CREATE INDEX IF NOT EXISTS simba_ntf_event_pending ON simba_ntf_event(id) WHERE NOT prepared;
      CREATE TABLE IF NOT EXISTS simba_ntf_outbox(
        id bigserial PRIMARY KEY,event bigint NOT NULL REFERENCES simba_ntf_event(id),channel text NOT NULL,
        target text NOT NULL DEFAULT '',op_id text NOT NULL UNIQUE,state text NOT NULL,
        attempts int NOT NULL DEFAULT 0,due bigint NOT NULL,started bigint,accepted bigint,delivered bigint,read_at bigint,
        error text,provider_id text,lease text,UNIQUE(event,channel,target));
      CREATE INDEX IF NOT EXISTS simba_ntf_queue ON simba_ntf_outbox(channel,due,id) WHERE state IN ('pending','retry');
      CREATE TABLE IF NOT EXISTS simba_ntf_reminder(
        id bigserial PRIMARY KEY,uid bigint NOT NULL,task text NOT NULL,mode text NOT NULL,
        absolute_ts bigint,offset_min int,recur_min int NOT NULL DEFAULT 0,next_ts bigint,last_ts bigint,
        active boolean NOT NULL DEFAULT true,created bigint NOT NULL,snooze_until bigint,UNIQUE(uid,task,id));
      CREATE INDEX IF NOT EXISTS simba_ntf_reminder_due ON simba_ntf_reminder(next_ts) WHERE active;
      CREATE TABLE IF NOT EXISTS simba_ntf_report(
        uid bigint NOT NULL,kind text NOT NULL,minute int NOT NULL,days int[] NOT NULL,
        zone text NOT NULL,channels jsonb NOT NULL,enabled boolean NOT NULL DEFAULT true,
        last_key text,PRIMARY KEY(uid,kind));
      CREATE TABLE IF NOT EXISTS simba_ntf_action(
        token_hash text PRIMARY KEY,uid bigint NOT NULL,chat text NOT NULL,event bigint NOT NULL REFERENCES simba_ntf_event(id),
        action text NOT NULL,expires bigint NOT NULL,used bigint,message_id text);
      CREATE TABLE IF NOT EXISTS simba_ntf_group(
        chat text PRIMARY KEY,project text NOT NULL,owner bigint NOT NULL,enabled boolean NOT NULL DEFAULT false,
        verified bigint,created bigint NOT NULL);
    """)
    c.execute("ALTER TABLE simba_ntf_event ADD COLUMN IF NOT EXISTS ack_channel text NOT NULL DEFAULT ''")
    c.execute('ALTER TABLE events ADD COLUMN IF NOT EXISTS viewed_at bigint')
    c.execute('ALTER TABLE simba_ntf_event ADD COLUMN IF NOT EXISTS read_at bigint')
def channels(c,uid,event):
    if event=='storage':
        import disk_notify
        return disk_notify.channels(c,uid)
    r=c.execute('SELECT channels FROM simba_ntf_pref WHERE uid=%s AND event_type=%s',(uid,event)).fetchone()
    # Existing behavior: in-app, linked Bale, subscribed phones. Desktop defaults
    # to push too once classified. New explicit preference overrides per event.
    return list(r['channels']) if r else list(CHANNELS)
def validate_channels(v):
    check(isinstance(v,list) and all(isinstance(x,str) and x in CHANNELS for x in v) and len(set(v))==len(v))
    return v
def prefs(c,uid):
    check(actor(c,uid))
    q=c.execute('SELECT enabled,start_min,end_min,days,zone,urgent FROM simba_ntf_quiet WHERE uid=%s',(uid,)).fetchone()
    return dict(events={e:channels(c,uid,e) for e in EVENTS if e not in ('test','storage')},quiet=dict(q) if q else dict(enabled=False,start_min=1320,end_min=420,days=list(range(7)),zone='Asia/Tehran',urgent=True),
        reports=[dict(r) for r in c.execute('SELECT kind,minute,days,zone,channels,enabled FROM simba_ntf_report WHERE uid=%s ORDER BY kind',(uid,))])
def zone(v):
    check(isinstance(v,str) and 1<=len(v)<=64)
    try:return ZoneInfo(v)
    except Exception:raise ValueError('منطقه زمانی نامعتبر است.')
def days(v):
    check(isinstance(v,list) and len(v)<=7 and all(type(x) is int and 0<=x<=6 for x in v) and len(v)==len(set(v)))
    return v
def minute(v):
    check(type(v) is int and 0<=v<1440);return v
def set_prefs(c,uid,d):
    check(actor(c,uid))
    check(isinstance(d,dict) and set(d)<= {'events','quiet','reports'})
    if 'events' in d:
        check(isinstance(d['events'],dict) and 'storage' not in d['events'])
        check(isinstance(d['events'],dict) and set(d['events'])<=set(EVENTS)-{'test'})
        for e,v in d['events'].items():
            c.execute('INSERT INTO simba_ntf_pref(uid,event_type,channels) VALUES(%s,%s,%s) ON CONFLICT(uid,event_type) DO UPDATE SET channels=excluded.channels',(uid,e,Jsonb(validate_channels(v))))
    if 'quiet' in d:
        q=d['quiet'];check(isinstance(q,dict) and set(q)=={'enabled','start_min','end_min','days','zone','urgent'} and type(q['enabled']) is bool and type(q['urgent']) is bool)
        zone(q['zone']);minute(q['start_min']);minute(q['end_min']);days(q['days'])
        c.execute('''INSERT INTO simba_ntf_quiet(uid,enabled,start_min,end_min,days,zone,urgent) VALUES(%s,%s,%s,%s,%s,%s,%s)
          ON CONFLICT(uid) DO UPDATE SET enabled=excluded.enabled,start_min=excluded.start_min,end_min=excluded.end_min,days=excluded.days,zone=excluded.zone,urgent=excluded.urgent''',(uid,q['enabled'],q['start_min'],q['end_min'],q['days'],q['zone'],q['urgent']))
    if 'reports' in d:
        check(isinstance(d['reports'],list) and len(d['reports'])<=len(REPORTS))
        for r in d['reports']:
            check(isinstance(r,dict) and set(r)=={'kind','minute','days','zone','channels','enabled'} and r['kind'] in REPORTS and type(r['enabled']) is bool)
            minute(r['minute']);days(r['days']);zone(r['zone']);validate_channels(r['channels'])
            c.execute('''INSERT INTO simba_ntf_report(uid,kind,minute,days,zone,channels,enabled) VALUES(%s,%s,%s,%s,%s,%s,%s)
              ON CONFLICT(uid,kind) DO UPDATE SET minute=excluded.minute,days=excluded.days,zone=excluded.zone,channels=excluded.channels,enabled=excluded.enabled''',(uid,r['kind'],r['minute'],r['days'],r['zone'],Jsonb(r['channels']),r['enabled']))
    return prefs(c,uid)
def quiet_until(c,uid,ts,urgent=False):
    q=c.execute('SELECT * FROM simba_ntf_quiet WHERE uid=%s AND enabled',(uid,)).fetchone()
    if not q or urgent and q['urgent']:return ts
    z=zone(q['zone']);local=dt.datetime.fromtimestamp(ts,z);m=local.hour*60+local.minute
    start,end=q['start_min'],q['end_min'];today=local.weekday();yesterday=(today-1)%7
    if start==end:
        if today not in q['days']:return ts
        # A full quiet day. Advance bounded to the following nonquiet day.
        day=local.date()+dt.timedelta(days=1)
        for _ in range(7):
            if day.weekday() not in q['days']:return int(dt.datetime.combine(day,dt.time(),z).timestamp())
            day+=dt.timedelta(days=1)
        return ts+86400
    if start<end:
        if today not in q['days'] or not start<=m<end:return ts
        day=local.date()
    else:
        if m>=start and today in q['days']:day=local.date()+dt.timedelta(days=1)
        elif m<end and yesterday in q['days']:day=local.date()
        else:return ts
    return int(dt.datetime.combine(day,dt.time(end//60,end%60),z).timestamp())
def policy(c,u,kind,eid,project=None):
    if not c.execute("SELECT to_regclass('simba_access_rule') AS t").fetchone()['t']:return True
    try:mod=importlib.import_module('user_access')
    except ModuleNotFoundError as e:
        if e.name!='user_access':return False
        return not bool(c.execute("SELECT to_regclass('simba_access_rule') AS t").fetchone()['t'])
    try:return bool(mod.allowed(c,u,kind,str(eid),project=project,base_allowed=True))
    except Exception:return False
def authorized(c,uid,kind,eid,source_project=None):
    u=actor(c,uid)
    if not u:return False
    if kind=='storage':return u['role']=='owner' and eid==''
    if kind in ('account','release'):return eid==''  # own, constant safe summary only
    import user_enforce as ue
    protected=ue.engaged(c,u)
    if kind=='personal':return eid=='' and not protected
    if kind=='meeting':
        if protected:return False
        try:
            import calendar_module
            return bool(calendar_module.meeting_access(c,uid,eid))
        except (ImportError,ValueError,PermissionError):return False
    if kind=='project':
        import project_hub
        return u['role']!='guest' and project_hub.can_access(c,uid,eid) and policy(c,u,'project',eid,project=str(eid))
    try:
        if kind=='task':
            import task_core
            t=task_core.scope(c,u,eid)
            # Guest must only receive their assigned unprojected task.
            if u['role']=='guest' and t.get('project'):return False
            project=str(t.get('project') or '')
        elif kind=='doc':
            import doc_knowledge
            t=doc_knowledge.scope(c,u,eid,active=True);project=str(t.get('project') or '')
        elif kind=='sheet':
            import workbook
            t=workbook.scope(c,u,eid);project=str(t.get('project') or '')
        else:return False
    except (ValueError,PermissionError):return False
    if source_project is not None and source_project!=project:return False
    if project and not policy(c,u,'project',project,project=project):return False
    return policy(c,u,kind,eid,project)
def action_authorized(c,e):
    if e['entity_kind']=='release':
        import release_notice
        return release_notice.event_authorized(c,e)
    if e['entity_kind']=='account':
        return actor(c,e['uid']) is not None and e['entity_id']=='' and e['source_project']=='' and e['dedupe'].startswith('action:account:') and e['text']=='اطلاعات حساب کاربری شما به‌روز شد.'
    # These are constant personal acknowledgments, not snapshots of private data.
    if e['entity_kind']=='personal' and e['entity_id']=='' and e['source_project']=='' and (e['dedupe'].startswith('action:reminder:legacy:') and e['text'] in ('یادآوری جدید برای شما ثبت شد.','یادآوری شما به‌روز شد.') or e['dedupe'].startswith('action:meeting-removal:') and e['text']=='یکی از جلسه‌های برنامه شما حذف یا لغو شد.'):
        return actor(c,e['uid']) is not None
    if not authorized(c,e['uid'],e['entity_kind'],e['entity_id'],e['source_project']):return False
    if e['dedupe'].startswith('action:meeting:') and e['entity_kind']=='meeting':
        import personal_notice
        return personal_notice.meeting_recipient(c,e['uid'],e['entity_id'])
    return True

def entity_project(c,kind,eid):
    if kind=='project':return str(eid)
    if kind in ('task','doc','sheet'):
        r=c.execute("SELECT coalesce(payload->>'project','') AS p FROM entities WHERE kind=%s AND id=%s",(kind+'s',eid)).fetchone()
        return r['p'] if r else None
    return ''
def url(kind,eid,event=None):
    base='https://simba.example.invalid/#'
    if kind=='storage':return base+'disk'
    if kind in ('task','project','doc','sheet','meeting'):
        k={'doc':'document','task':'task','project':'project','sheet':'workbook','meeting':'meeting'}[kind]
        if re.fullmatch(r'[A-Za-z0-9_:-]{1,128}',str(eid)):return base+k+'='+str(eid)
    return base+('notification='+str(event) if event else 'alerts')
def publish(c,uid,event_type,entity_kind,entity_id,text,dedupe_key,urgent=False,targets=None,defer=False,source_project=None,ack_channel=''):
    # This API is server-internal. No arbitrary text/entity request from UI.
    import demo_guard
    if demo_guard.seed_mode(c):return None
    if not actor(c,uid):return None
    check(event_type in EVENTS and entity_kind in KINDS and isinstance(entity_id,str) and len(entity_id)<=128 and isinstance(text,str) and 0<len(text)<=1500 and isinstance(dedupe_key,str) and 0<len(dedupe_key)<=250 and type(urgent) is bool)
    check((event_type=='storage')==(entity_kind=='storage'))
    check((event_type=='release')==(entity_kind=='release'))
    if event_type=='release':
        import release_notice
        check(release_notice.event_authorized(c,dict(uid=uid,entity_id=entity_id,source_project=source_project or '',text=text,dedupe=dedupe_key)))
    check((event_type=='account')==(entity_kind=='account') and ack_channel in ('','bale'))
    if event_type=='account':check(text=='اطلاعات حساب کاربری شما به‌روز شد.' and dedupe_key.startswith('action:account:'))
    check(entity_kind in ('personal','storage','account','release') and entity_id=='' or entity_kind not in ('personal','storage','account','release') and re.fullmatch(r'[A-Za-z0-9_:-]{1,128}',entity_id))
    if entity_kind=='storage' and (not authorized(c,uid,'storage','') or not channels(c,uid,'storage')):return None
    if source_project is None:source_project=entity_project(c,entity_kind,entity_id)
    if not defer and not authorized(c,uid,entity_kind,entity_id,source_project):return None
    # Explicit test request only: exact verified endpoint owned by caller.
    target=None
    if targets is not None:
        check(event_type=='test' and isinstance(targets,list) and len(targets)==1 and isinstance(targets[0],str))
        target=targets[0];check(c.execute('SELECT 1 FROM phone_subs WHERE uid=%s AND endpoint=%s',(uid,target)).fetchone())
    row=c.execute("""INSERT INTO simba_ntf_event(uid,event_type,entity_kind,entity_id,text,created,urgent,dedupe,target_only,source_project,ack_channel)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(uid,dedupe) DO NOTHING RETURNING id""",(uid,event_type,entity_kind,entity_id,text,now(),urgent,dedupe_key,target,source_project or '',ack_channel)).fetchone()
    if not row:
        row=c.execute("SELECT id FROM simba_ntf_event WHERE uid=%s AND dedupe=%s",(uid,dedupe_key)).fetchone()
    if not defer:prepare(c,row['id'])
    return row['id']
def stage_note(c,uid,text,task=None,event_type=None,dedupe=None,project=None):
    if not uid or not text:return None
    # Old task mutations occur before normalized projection updates. Queue the
    # candidate and resolve current access once the transaction has committed.
    if event_type is None:
        event_type=('assignment' if 'وظیفه جدید' in text or 'تغییر مسئول' in text else
            'mention' if 'اشاره شد' in text else 'comment' if ('نظر جدید' in text or 'پاسخ جدید' in text) else 'completed' if text.endswith('انجام شده') else
            'status' if text.endswith(('در حال انجام','برای انجام')) else 'due' if text.startswith('یادآوری') and task else
            'reminder' if text.startswith('یادآوری') else 'generic')
    kind,eid=('task',str(task)) if task else ('project',str(project)) if project else ('personal','')
    # Never carry a former assignee's potentially private old title.
    if text.startswith('تغییر مسئول') and not task:text='مسئولیت یکی از وظایف شما تغییر کرد.'
    if not dedupe:
        tx=c.execute('SELECT txid_current() AS n').fetchone()['n']
        dedupe='legacy:'+hashlib.sha256(f'{tx}|{uid}|{kind}|{eid}|{event_type}|{text}'.encode()).hexdigest()
    return publish(c,uid,event_type,kind,eid,text,dedupe,defer=True)
def targets(c,uid):
    try:
        import pwa_device
        return list(pwa_device.targets(c,uid))
    except ModuleNotFoundError as e:
        if e.name!='pwa_device':raise
        return [dict(endpoint=x['endpoint'],channel='push') for x in c.execute('SELECT endpoint FROM phone_subs WHERE uid=%s',(uid,))]
def insert_delivery(c,e,channel,target='',state='pending',due=None):
    op=hashlib.sha256(f"{e['id']}|{channel}|{target}".encode()).hexdigest()
    c.execute("""INSERT INTO simba_ntf_outbox(event,channel,target,op_id,state,due) VALUES(%s,%s,%s,%s,%s,%s)
      ON CONFLICT(event,channel,target) DO NOTHING""",(e['id'],channel,target,op,state,e['created'] if due is None else due))
def prepare(c,event_id,ts=None):
    ts=now() if ts is None else ts
    e=c.execute('SELECT * FROM simba_ntf_event WHERE id=%s AND NOT prepared FOR UPDATE',(event_id,)).fetchone()
    if not e:return
    # New task created during earlier transaction: determine origin project at
    # first prepare; events existing at publication retain their original scope.
    origin=e['source_project'];actual=entity_project(c,e['entity_kind'],e['entity_id'])
    if origin=='' and actual and e['dedupe'].startswith('legacy:'):
        origin=actual;c.execute('UPDATE simba_ntf_event SET source_project=%s WHERE id=%s',(origin,event_id))
    scheduled=rptd.is_event(e)
    if not (rptd.notification_authorized(c,e) if scheduled else action_authorized(c,dict(e,source_project=origin))):
        c.execute('UPDATE simba_ntf_event SET prepared=true,text=%s WHERE id=%s',('اعلان دیگر در دسترس نیست.',event_id));return
    enabled=rptd.delivery_channels(c,e) if scheduled else channels(c,e['uid'],e['event_type'])
    if e['event_type']=='report' and not scheduled:
        # Channel schedule overrides general report channel preferences.
        kind=e['dedupe'].split(':')[1]
        r=c.execute('SELECT channels,enabled FROM simba_ntf_report WHERE uid=%s AND kind=%s',(e['uid'],kind)).fetchone()
        enabled=list(r['channels']) if r and r['enabled'] else []
    if e['target_only']:enabled=['push','desktop']
    if e.get('ack_channel'):enabled=[ch for ch in enabled if ch!=e['ack_channel']]
    due=quiet_until(c,e['uid'],ts,e['urgent']) if not e['target_only'] else ts
    if 'app' in enabled and e['entity_kind']=='storage':
        insert_delivery(c,e,'app',state='delivered',due=ts)
        c.execute("UPDATE simba_ntf_outbox SET delivered=%s WHERE event=%s AND channel='app'",(ts,event_id))
        c.execute('NOTIFY simba_delivery')
    elif 'app' in enabled:
        # Legacy feed remains available; status local prevents old channel worker
        # and no phone_jobs inserted, so new outbox is the sole channel path.
        row=c.execute("""INSERT INTO events(uid,text,ts,side,status,task,ephemeral) VALUES(%s,%s,%s,'note','local',%s,false) RETURNING id""",(e['uid'],e['text'],e['created'],e['entity_id'] if e['entity_kind']=='task' else None)).fetchone()
        c.execute('UPDATE simba_ntf_event SET legacy_id=%s WHERE id=%s',(row['id'],event_id))
        insert_delivery(c,e,'app',state='delivered',due=ts)
        c.execute("UPDATE simba_ntf_outbox SET delivered=%s WHERE event=%s AND channel='app'",(ts,event_id))
        c.execute('NOTIFY simba_delivery')
    else:insert_delivery(c,e,'app',state='disabled',due=ts)
    if 'bale' in enabled and not e['target_only']:
        link=c.execute('SELECT chat FROM links WHERE uid=%s AND chat IS NOT NULL',(e['uid'],)).fetchone()
        insert_delivery(c,e,'bale',str(link['chat']) if link else '',state='pending' if link else 'disabled',due=due)
    else:insert_delivery(c,e,'bale',state='disabled',due=ts)
    for channel in ('push','desktop'):
        devices=[d['endpoint'] for d in targets(c,e['uid']) if d['channel']==channel and (not e['target_only'] or d['endpoint']==e['target_only'])]
        if channel in enabled and devices:
            for ep in devices:insert_delivery(c,e,channel,ep,due=due)
        else:insert_delivery(c,e,channel,state='disabled',due=ts)
    c.execute('UPDATE simba_ntf_event SET prepared=true WHERE id=%s',(event_id,))
def prepare_pending(c,limit=50):
    ids=c.execute('SELECT id FROM simba_ntf_event WHERE NOT prepared ORDER BY id FOR UPDATE SKIP LOCKED LIMIT %s',(limit,)).fetchall()
    for r in ids:prepare(c,r['id'])
    return len(ids)
def event_payload(c,uid,event_id):
    e=c.execute('SELECT * FROM simba_ntf_event WHERE id=%s AND uid=%s AND prepared',(event_id,uid)).fetchone()
    if not e:return None
    scheduled=rptd.is_event(e)
    if scheduled:
        text=rptd.render_notification(c,e,'app')
        if not text:return None
    else:
        if not action_authorized(c,e):return None
        text=report_text(c,uid,e['dedupe'].split(':')[1]) if e['event_type']=='report' and e['dedupe'].startswith('report:') else e['text']
    out=dict(id=e['id'],text=text,kind=e['entity_kind'],entity_id=e['entity_id'],event_type=e['event_type'],created=e['created'],url=url(e['entity_kind'],e['entity_id'],e['id']))
    out['snoozable']=e['entity_kind'] in ('task','personal','project','doc','sheet','meeting') and e['dedupe']!='operator:update-announcements-paused:20261230:v1'
    if out['snoozable'] and e['entity_kind']=='task':
        t=c.execute('SELECT assignee,status FROM task_index WHERE id=%s',(e['entity_id'],)).fetchone()
        out['snoozable']=bool(t and t['assignee']==uid and t['status']!=2)
    elif out['snoozable'] and e['entity_kind']=='personal':out['snoozable']=authorized(c,uid,'personal','')
    out['read']=bool(e.get('read_at') or (e['legacy_id'] is not None and c.execute('SELECT 1 FROM events WHERE uid=%s AND id=%s AND seen=1',(uid,e['legacy_id'])).fetchone()) or c.execute('SELECT 1 FROM simba_ntf_outbox WHERE event=%s AND read_at IS NOT NULL',(event_id,)).fetchone())
    if scheduled:out['scheduled_report']=True
    return out
def history(c,uid,before=None,limit=30,ids_only=False):
    check(actor(c,uid) and type(limit) is int and 1<=limit<=100 and type(ids_only) is bool)
    check(before is None or type(before) is int and before>0)
    # Scan bounded candidate window, skip unauthorized records without exposing
    # their text, IDs, titles, count or channel information.
    rows=c.execute("SELECT id FROM simba_ntf_event WHERE uid=%s AND prepared AND (%s::bigint IS NULL OR id<%s) ORDER BY id DESC LIMIT %s",(uid,before,before,limit*4+1)).fetchall()
    result=[];cursor=None
    for r in rows:
        cursor=r['id'];p=event_payload(c,uid,cursor)
        if p and ids_only:
            result.append({'id':p['id'],'read':p['read']})
        elif p:
            p['deliveries']=[dict(x) for x in c.execute("""SELECT id,channel,op_id,state,attempts,due,started,accepted,delivered,read_at,error FROM simba_ntf_outbox WHERE event=%s ORDER BY id""",(cursor,))]
            result.append(p)
        if len(result)>=limit:break
    return dict(events=result,next=cursor if cursor and (len(result)>=limit or len(rows)>=limit*4+1) else None)
def mark_read(c,uid,event):
    check(event_payload(c,uid,event))
    c.execute('UPDATE simba_ntf_event SET read_at=coalesce(read_at,%s) WHERE uid=%s AND id=%s',(now(),uid,event))
    c.execute("UPDATE simba_ntf_outbox SET state='read',read_at=coalesce(read_at,%s) WHERE event=%s AND channel='app' AND state IN ('delivered','read')",(now(),event))
    c.execute("UPDATE events SET seen=1 WHERE uid=%s AND id=(SELECT legacy_id FROM simba_ntf_event WHERE id=%s AND uid=%s)",(uid,event,uid))
def retry(c,uid,delivery):
    r=c.execute("""SELECT o.*,e.uid,e.entity_kind,e.entity_id,e.source_project,e.dedupe,e.text,e.ack_channel FROM simba_ntf_outbox o JOIN simba_ntf_event e ON e.id=o.event
    WHERE o.id=%s AND e.uid=%s FOR UPDATE OF o""",(delivery,uid)).fetchone()
    check(r and r['state']=='failed' and action_authorized(c,r) and r['ack_channel']!=r['channel'],'تلاش مجدد برای این اعلان مجاز نیست.')
    c.execute("UPDATE simba_ntf_outbox SET state='retry',attempts=0,due=%s,error=NULL WHERE id=%s",(now(),delivery))
def claim(c,channel,ts=None):
    ts=now() if ts is None else ts
    check(channel in ('bale','push','desktop','bale_group'))
    # Crash after external transmission is ambiguous: don't resend automatically.
    c.execute("UPDATE simba_ntf_outbox SET state='uncertain',error='نتیجه ارسال نامشخص است',lease=NULL WHERE channel=%s AND state='sending' AND started<%s",(channel,ts-120))
    r=c.execute("""SELECT o.*,e.uid,e.entity_kind,e.entity_id,e.source_project,e.text,e.event_type,e.urgent,e.target_only,e.dedupe,e.ack_channel
      FROM simba_ntf_outbox o JOIN simba_ntf_event e ON e.id=o.event
      WHERE o.channel=%s AND o.state IN ('pending','retry') AND o.due<=%s ORDER BY o.due,o.id FOR UPDATE OF o SKIP LOCKED LIMIT 1""",(channel,ts)).fetchone()
    if not r:return None
    scheduled=rptd.is_event(r)
    enabled=rptd.delivery_channels(c,r) if scheduled else channels(c,r['uid'],r['event_type']) if channel!='bale_group' else ['bale_group']
    if r['event_type']=='report' and not scheduled:
        rr=c.execute("SELECT r.channels,r.enabled FROM simba_ntf_report r JOIN simba_ntf_event e ON e.uid=r.uid AND split_part(e.dedupe,':',2)=r.kind WHERE e.id=%s",(r['event'],)).fetchone()
        enabled=list(rr['channels']) if rr and rr['enabled'] else []
    if not (rptd.notification_authorized(c,r,channel) if scheduled else action_authorized(c,r)) or (not r['target_only'] and channel not in enabled) or r['ack_channel']==channel:
        c.execute("UPDATE simba_ntf_outbox SET state='cancelled',error='دسترسی یا تنظیمات تغییر کرده است' WHERE id=%s",(r['id'],));return None
    due=quiet_until(c,r['uid'],ts,r['urgent']) if not r['target_only'] else ts
    if due>ts:
        c.execute('UPDATE simba_ntf_outbox SET due=%s WHERE id=%s',(due,r['id']));return None
    if channel=='bale_group':
        g=c.execute('SELECT project,owner FROM simba_ntf_group WHERE chat=%s AND owner=%s AND enabled',(r['target'],r['uid'])).fetchone()
        valid=g and authorized(c,r['uid'],'project',g['project'])
    elif channel=='bale':
        valid=c.execute('SELECT 1 FROM links WHERE uid=%s AND chat=%s',(r['uid'],r['target'])).fetchone()
    else:valid=c.execute('SELECT 1 FROM phone_subs WHERE uid=%s AND endpoint=%s',(r['uid'],r['target'])).fetchone()
    if not valid:
        c.execute("UPDATE simba_ntf_outbox SET state='cancelled',error='اتصال دیگر فعال نیست' WHERE id=%s",(r['id'],));return None
    lease=secrets.token_hex(16)
    c.execute("UPDATE simba_ntf_outbox SET state='sending',started=%s,attempts=attempts+1,lease=%s WHERE id=%s",(ts,lease,r['id']))
    if r['event_type']=='report' and not scheduled:r=dict(r,text=report_text(c,r['uid'],r['dedupe'].split(':')[1]))
    return dict(r,lease=lease,attempts=r['attempts']+1,event_id=r['event'],endpoint=r['target'],url=url(r['entity_kind'],r['entity_id'],r['event']))
def finish(c,job,status,provider_id=None,ts=None):
    ts=now() if ts is None else ts
    if status=='accepted' or type(status) is int and 200<=status<300:state,error='accepted',None
    elif status in (429,'retry') and job['attempts']<MAX_ATTEMPTS:state,error='retry','ارائه‌دهنده موقتاً درخواست را نپذیرفت'
    elif status=='uncertain' or status==0 or type(status) is int and status>=500:state,error='uncertain','نتیجه ارسال نامشخص است'
    elif status=='cancelled':state,error='cancelled','دسترسی یا اتصال تغییر کرده است'
    else:state,error='failed','ارائه‌دهنده درخواست را نپذیرفت'
    due=ts+min(3600,15*2**job['attempts']) if state=='retry' else ts
    n=c.execute("""UPDATE simba_ntf_outbox SET state=%s,error=%s,provider_id=%s,accepted=%s,due=%s,lease=NULL WHERE id=%s AND state='sending' AND lease=%s""",
      (state,error,str(provider_id)[:120] if provider_id else None,ts if state=='accepted' else None,due,job['id'],job['lease'])).rowcount
    if n and state=='accepted' and provider_id and job['channel']=='bale':
        c.execute("UPDATE simba_ntf_action SET message_id=%s WHERE event=%s AND uid=%s AND chat=%s AND message_id IS NULL",(str(provider_id),job['event'],job['uid'],job['target']))
    return bool(n)
def deliver_once(connect,channel,provider):
    if channel in ('bale','bale_group'):
        import demo_guard
        with connect() as gate:
            if not demo_guard.allow_bale(gate):return False
            return _deliver_once(connect,channel,provider)
    return _deliver_once(connect,channel,provider)

def _deliver_once(connect,channel,provider):
    with connect() as c:job=claim(c,channel)
    if not job:return False
    try:
        # Keep active user row locked through short external call to serialize
        # removal / role changes with authorized delivery.
        with connect() as c:
            scheduled=rptd.is_event(job)
            # RPT data is regenerated under the canonical workspace lock BEFORE
            # locking the user; revoke/membership/policy writers use this lock.
            if scheduled:c.execute('SELECT pg_advisory_xact_lock(735126)')
            u=c.execute('SELECT id FROM users WHERE id=%s AND active=1 FOR SHARE',(job['uid'],)).fetchone()
            fresh=c.execute("SELECT 1 FROM simba_ntf_outbox WHERE id=%s AND state='sending' AND lease=%s",(job['id'],job['lease'])).fetchone()
            send_job=(rptd.refresh_job(c,job) if scheduled else job if action_authorized(c,job) else None) if u and fresh else None
            if send_job and job['dedupe'].startswith('action:'):
                # Revalidate preferences and quiet hours immediately before transport.
                if channel not in channels(c,job['uid'],job['event_type']) or channel==job['ack_channel']:send_job=None
                elif channel=='bale' and not c.execute('SELECT 1 FROM links WHERE uid=%s AND chat=%s',(job['uid'],job['target'])).fetchone():send_job=None
                elif channel in ('push','desktop') and not c.execute('SELECT 1 FROM phone_subs WHERE uid=%s AND endpoint=%s',(job['uid'],job['target'])).fetchone():send_job=None
                elif quiet_until(c,job['uid'],now(),job['urgent'])>now():
                    due=quiet_until(c,job['uid'],now(),job['urgent'])
                    c.execute("UPDATE simba_ntf_outbox SET state='pending',due=%s,lease=NULL,attempts=greatest(0,attempts-1) WHERE id=%s AND lease=%s",(due,job['id'],job['lease']))
                    return True
            if send_job and job['entity_kind']=='storage':
                import disk_notify
                if not disk_notify.delivery_allowed(c,job):send_job=None
            if not send_job:status,mid='cancelled',None
            else:
                status=provider(c,send_job)
                status,mid=status if isinstance(status,tuple) else (status,None)
    except Exception:status,mid='uncertain',None
    with connect() as c:finish(c,job,status,mid)
    return True
def bale_buttons(c,job):
    btn=[[{'text':'مشاهده در سیمبا','url':job['url']}]]
    # Read is an explicit user acknowledgement of this accepted private message,
    # never a provider receipt or an app viewport observation.
    if job.get('event_type')!='release' and job.get('dedupe')!='operator:update-announcements-paused:20261230:v1':
        token=secrets.token_urlsafe(20);h=hashlib.sha256(token.encode()).hexdigest()
        c.execute('INSERT INTO simba_ntf_action(token_hash,uid,chat,event,action,expires) VALUES(%s,%s,%s,%s,%s,%s)',(h,job['uid'],job['target'],job['event'],'read',now()+7*86400))
        btn.append([{'text':'خواندم','callback_data':'ntf:'+token}])
    if job['entity_kind']!='task':return {'inline_keyboard':btn}
    import task_core
    user=actor(c,job['uid'])
    import user_enforce as ue
    if ue.engaged(c,user):return {'inline_keyboard':btn}
    try:t=task_core.scope(c,user,job['entity_id'],write=True)
    except (ValueError,PermissionError):return {'inline_keyboard':btn}
    if t.get('uid')!=job['uid'] or t.get('state')==2:return {'inline_keyboard':btn}
    # One-use opaque capability, bound to verified recipient and accepted message.
    for action,label in [('start','شروع'),('done','انجام شد'),('snooze','یادآوری مجدد'),('comment','ثبت توضیح'),('detail','مشاهده جزئیات')]:
        if action=='start' and t.get('state')!=0:continue
        token=secrets.token_urlsafe(20);h=hashlib.sha256(token.encode()).hexdigest()
        c.execute('INSERT INTO simba_ntf_action(token_hash,uid,chat,event,action,expires) VALUES(%s,%s,%s,%s,%s,%s)',(h,job['uid'],job['target'],job['event'],action,now()+86400))
        btn.append([{'text':label,'callback_data':'ntf:'+token}])
    return {'inline_keyboard':btn}
def bale_provider(c,job):
    import urllib.request,urllib.error
    row=c.execute('SELECT token FROM bale WHERE id=1').fetchone()
    if not row:return 'failed'
    if not c.execute('SELECT 1 FROM links WHERE uid=%s AND chat=%s',(job['uid'],job['target'])).fetchone():return 'cancelled'
    payload=dict(chat_id=int(job['target']),text='🔔 '+job['text']+'\n'+job['url'],reply_markup=bale_buttons(c,job))
    req=urllib.request.Request('https://tapi.bale.ai/bot'+row['token']+'/sendMessage',json.dumps(payload,ensure_ascii=False).encode(),{'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=10) as r:obj=json.loads(r.read(65536))
    except urllib.error.HTTPError as ex:return ex.code,None
    if obj.get('ok') and isinstance(obj.get('result'),dict) and obj['result'].get('message_id') is not None:return 'accepted',obj['result']['message_id']
    code=obj.get('error_code')
    return code if type(code) is int else 'uncertain',None
def callback(c,cb,apply=None):
    data=cb.get('data')
    if not isinstance(data,str) or not re.fullmatch(r'ntf:[A-Za-z0-9_-]{20,40}',data):return None
    message=cb.get('message') or {};chat=message.get('chat') or {};sender=cb.get('from') or {}
    if chat.get('type')!='private' or str(chat.get('id'))!=str(sender.get('id')):return False
    h=hashlib.sha256(data[4:].encode()).hexdigest()
    a=c.execute("""SELECT a.*,e.entity_id,e.entity_kind,e.source_project,e.event_type,e.dedupe FROM simba_ntf_action a JOIN simba_ntf_event e ON e.id=a.event
        JOIN links l ON l.uid=a.uid AND l.chat=a.chat WHERE a.token_hash=%s AND a.chat=%s AND a.message_id=%s AND (a.used IS NULL OR a.action='read') AND a.expires>%s FOR UPDATE OF a""",
        (h,str(chat['id']),str(message.get('message_id')),now())).fetchone()
    if not a:return False
    if a['action']=='read':
        if a['event_type']=='release' or a['dedupe']=='operator:update-announcements-paused:20261230:v1' or not event_payload(c,a['uid'],a['event']):return False
        # The token is bound to the exact accepted provider message and verified
        # private linked chat; replay sets the same receipt, not another message.
        row=c.execute("UPDATE simba_ntf_outbox SET state='read',read_at=coalesce(read_at,%s) WHERE event=%s AND channel='bale' AND target=%s AND provider_id=%s AND state IN ('accepted','delivered','read') RETURNING id",(now(),a['event'],a['chat'],a['message_id'])).fetchone()
        if not row:return False
        mark_read(c,a['uid'],a['event'])
        c.execute('UPDATE simba_ntf_action SET used=coalesce(used,%s) WHERE token_hash=%s',(now(),h))
        return dict(uid=a['uid'],action='read',event=a['event'])
    if not authorized(c,a['uid'],a['entity_kind'],a['entity_id'],a['source_project']):return False
    import task_core
    u=actor(c,a['uid'])
    import user_enforce as ue
    if ue.engaged(c,u):return False
    try:t=task_core.scope(c,u,a['entity_id'],write=a['action']!='detail')
    except (ValueError,PermissionError):return False
    if t.get('uid')!=a['uid']:return False
    if a['action'] in ('start','done','snooze','comment') and t.get('state')==2:return False
    if a['action']=='start' and t.get('state')!=0:return False
    c.execute('UPDATE simba_ntf_action SET used=%s WHERE token_hash=%s',(now(),h))
    if apply:apply(c,a,t)
    return dict(uid=a['uid'],action=a['action'],task=a['entity_id'],event=a['event'],title=t['title'],url=url('task',a['entity_id']))
def task_for_reminder(c,uid,tid):
    import task_core
    u=actor(c,uid);check(u,'دسترسی ندارید.')
    t=task_core.scope(c,u,tid)
    check(t.get('uid')==uid and t.get('state')!=2 and authorized(c,uid,'task',tid),'وظیفه فعال متعلق به شما نیست.')
    return t
def anchor(t):
    if not t.get('due'):return None
    try:return int(dt.datetime.fromisoformat(t['due']+'T'+(t.get('remind') or '09:00')).replace(tzinfo=TZ).timestamp())
    except (ValueError,TypeError):return None
def reminder_set(c,uid,d):
    check(isinstance(d,dict) and set(d)<={'id','task','mode','absolute_ts','offset_min','recur_min','active'})
    tid=d.get('task');check(isinstance(tid,str));t=task_for_reminder(c,uid,tid)
    mode=d.get('mode');check(mode in ('absolute','relative','late'))
    recur=d.get('recur_min',0);check(type(recur) is int and (recur==0 or 10<=recur<=10080))
    active=d.get('active',True);check(type(active) is bool)
    ts=now();a=anchor(t);absolute=None;offset=None
    if mode=='absolute':
        absolute=d.get('absolute_ts');check(type(absolute) is int and ts<absolute<=ts+366*86400);n=absolute
        check(not recur)
    elif mode=='relative':
        offset=d.get('offset_min');check(type(offset) is int and -525600<=offset<=525600 and a is not None)
        n=a-offset*60;check(n>ts,'زمان یادآوری باید آینده باشد.');check(not recur)
    else:
        check(a is not None and recur>=10)
        offset=0;n=max(a,ts+1)
    if d.get('id') is not None:
        check(type(d['id']) is int)
        prior=c.execute('SELECT mode,absolute_ts,offset_min,recur_min,active FROM simba_ntf_reminder WHERE id=%s AND uid=%s AND task=%s FOR UPDATE',(d['id'],uid,tid)).fetchone();check(prior)
        r=c.execute("""UPDATE simba_ntf_reminder SET mode=%s,absolute_ts=%s,offset_min=%s,recur_min=%s,next_ts=%s,active=%s,last_ts=NULL,snooze_until=NULL
            WHERE id=%s AND uid=%s AND task=%s RETURNING id""",(mode,absolute,offset,recur,n,active,d['id'],uid,tid)).fetchone();check(r)
    else:
        check(c.execute('SELECT count(*) AS n FROM simba_ntf_reminder WHERE uid=%s AND task=%s AND active',(uid,tid)).fetchone()['n']<20)
        r=c.execute('INSERT INTO simba_ntf_reminder(uid,task,mode,absolute_ts,offset_min,recur_min,next_ts,active,created) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id',(uid,tid,mode,absolute,offset,recur,n,active,ts)).fetchone()
    if d.get('id') is None or dict(prior)!=dict(mode=mode,absolute_ts=absolute,offset_min=offset,recur_min=recur,active=active):
        import personal_notice as pn
        pn.reminder(c,uid,r['id'],actor=uid,task_id=tid,edited=d.get('id') is not None,modern=True)
    return r['id']
def reminders(c,uid,tid=None,alarm_window=None):
    check(actor(c,uid))
    sql="SELECT id,task,mode,absolute_ts,offset_min,recur_min,next_ts,last_ts,active,snooze_until FROM simba_ntf_reminder WHERE uid=%s AND (%s::text IS NULL OR task=%s)"
    params=(uid,tid,tid)
    if alarm_window is not None:
        start,end=alarm_window
        check(type(start) is int and type(end) is int and 0<end-start<=86400)
        sql+=" AND active AND next_ts>%s AND next_ts<=%s"
        params+=(start,end)
    rows=c.execute(sql+(" ORDER BY next_ts NULLS LAST,id LIMIT 200" if alarm_window is not None else " ORDER BY next_ts NULLS LAST LIMIT 200"),params).fetchall()
    return [dict(r) for r in rows if authorized(c,uid,'task',r['task'])]
def reminder_cancel(c,uid,rid):
    check(type(rid) is int and c.execute('UPDATE simba_ntf_reminder SET active=false WHERE uid=%s AND id=%s',(uid,rid)).rowcount)
def snooze_source(c,uid,event):
    e=event_payload(c,uid,event);check(e and e['snoozable'],'یادآوری دوباره برای این اعلان مجاز نیست.')
    if e['kind']=='task':
        t=task_for_reminder(c,uid,e['entity_id'])
        text=t['title']
    else:
        check(authorized(c,uid,e['kind'],e['entity_id']),'یادآوری دوباره برای این اعلان مجاز نیست.')
        text=re.sub(r'^(?:یادآوری(?: مجدد)?\s*•\s*)+','',e['text'])
    source=c.execute('SELECT source_project FROM simba_ntf_event WHERE id=%s AND uid=%s',(event,uid)).fetchone()['source_project']
    return e,text,source

def visible_note(c,uid,legacy,lock=False):
    import user_access as ua, user_enforce as ue
    u=actor(c,uid)
    if not u:return None
    r=c.execute("SELECT e.* FROM events e WHERE e.uid=%s AND e.id=%s AND e.side='note' AND NOT e.dismissed AND "+ua.EVENT_VISIBLE_SQL+(" FOR UPDATE OF e" if lock else ""),(uid,legacy)).fetchone()
    if not r:return None
    mapped=c.execute('SELECT id FROM simba_ntf_event WHERE uid=%s AND legacy_id=%s ORDER BY id LIMIT 1',(uid,legacy)).fetchone()
    if mapped:
        if not event_payload(c,uid,mapped['id']):return None
    elif ue.engaged(c,u) and (not r['task'] or not ue.task(c,u,r['task'])):return None
    return r,mapped

def mark_viewed(c,uid,ids):
    check(isinstance(ids,list) and 1<=len(ids)<=100 and all(type(x) is int and x>0 for x in ids) and len(ids)==len(set(ids)))
    out=[]
    for legacy in sorted(ids):
        if not visible_note(c,uid,legacy,True):continue
        row=c.execute('UPDATE events SET viewed_at=%s WHERE uid=%s AND id=%s AND viewed_at IS NULL RETURNING viewed_at',(now(),uid,legacy)).fetchone() or c.execute('SELECT viewed_at FROM events WHERE uid=%s AND id=%s',(uid,legacy)).fetchone()
        if row:out.append(dict(id=legacy,viewed_at=row['viewed_at']))
    return out

def snooze_legacy(c,uid,legacy,choice,custom=None,ts=None):
    check(type(legacy) is int and legacy>0)
    found=visible_note(c,uid,legacy,True);check(found,'اعلان در دسترس نیست.')
    r,mapped=found
    if mapped:return snooze(c,uid,mapped['id'],choice,custom,ts)
    # Normalize only the existing visible legacy note. No new app row, no
    # provider outbox, no change to the original read or delivery state.
    kind='task' if r['task'] else 'personal';eid=r['task'] or ''
    if kind=='task':task_for_reminder(c,uid,eid)
    else:check(authorized(c,uid,kind,eid))
    source=entity_project(c,kind,eid) or ''
    event=c.execute("""INSERT INTO simba_ntf_event(uid,event_type,entity_kind,entity_id,text,created,dedupe,prepared,legacy_id,source_project)
      VALUES(%s,'generic',%s,%s,%s,%s,%s,true,%s,%s) RETURNING id""",(uid,kind,eid,r['text'][:1500],r['ts'],'snooze-source:'+str(legacy),legacy,source)).fetchone()['id']
    return snooze(c,uid,event,choice,custom,ts)

def snooze(c,uid,event,choice,custom=None,ts=None):
    ts=now() if ts is None else ts
    check(type(event) is int and event>0)
    snooze_source(c,uid,event)
    if isinstance(choice,str) and re.fullmatch(r'[1-9][0-9]{0,4}',choice):
        minutes=int(choice);check(1<=minutes<=10080,'فاصله یادآوری باید ۱ دقیقه تا ۷ روز باشد.')
        when=ts+minutes*60
    elif choice=='tomorrow':when=int(dt.datetime.combine(dt.datetime.fromtimestamp(ts,TZ).date()+dt.timedelta(days=1),dt.time(9),TZ).timestamp())
    elif choice=='custom':check(type(custom) is int and ts<custom<=ts+366*86400);when=custom
    else:raise ValueError('زمان نامعتبر است.')
    # An event has one active snooze; choosing another time reschedules it.
    c.execute('CREATE TABLE IF NOT EXISTS simba_ntf_snooze(uid bigint,event bigint REFERENCES simba_ntf_event(id),due bigint NOT NULL,active boolean NOT NULL DEFAULT true,PRIMARY KEY(uid,event))')
    c.execute('INSERT INTO simba_ntf_snooze(uid,event,due) VALUES(%s,%s,%s) ON CONFLICT(uid,event) DO UPDATE SET due=excluded.due,active=true',(uid,event,when))
    return when

def refresh_task(c,task,old=None,ts=None):
    """Call within canonical task transition; never creates provider requests."""
    if not isinstance(task,dict) or not task.get('id'):return
    ts=now() if ts is None else ts;tid=task['id'];uid=task.get('uid');a=anchor(task)
    c.execute('UPDATE simba_ntf_reminder SET active=false WHERE task=%s AND active AND (%s::bigint IS NULL OR uid<>%s OR %s)',(tid,uid,uid,task.get('state')==2))
    if a is None:
        c.execute("UPDATE simba_ntf_reminder SET active=false WHERE task=%s AND mode IN ('relative','late')",(tid,));return
    if old and anchor(old)==a:return
    c.execute("""UPDATE simba_ntf_reminder SET next_ts=%s-offset_min*60,last_ts=NULL
      WHERE task=%s AND active AND mode='relative' AND %s-offset_min*60>%s""",(a,tid,a,ts))
    c.execute("UPDATE simba_ntf_reminder SET active=false WHERE task=%s AND active AND mode='relative' AND %s-offset_min*60<=%s",(tid,a,ts))
    c.execute("UPDATE simba_ntf_reminder SET next_ts=greatest(%s,%s),last_ts=NULL WHERE task=%s AND active AND mode='late'",(a,ts+1,tid))
def run_due(c,ts=None):
    ts=now() if ts is None else ts
    for r in c.execute('SELECT * FROM simba_ntf_reminder WHERE active AND next_ts<=%s ORDER BY next_ts,id FOR UPDATE SKIP LOCKED LIMIT 50',(ts,)).fetchall():
        try:t=task_for_reminder(c,r['uid'],r['task'])
        except (ValueError,PermissionError):
            c.execute('UPDATE simba_ntf_reminder SET active=false WHERE id=%s',(r['id'],));continue
        a=anchor(t)
        if r['mode']=='late' and (not a or a>ts):
            c.execute('UPDATE simba_ntf_reminder SET active=%s,next_ts=%s WHERE id=%s',(a is not None,a,r['id']));continue
        if r['mode']=='relative' and (not a or a-r['offset_min']*60!=r['next_ts']):
            n=a-r['offset_min']*60 if a else None
            c.execute('UPDATE simba_ntf_reminder SET active=%s,next_ts=%s WHERE id=%s',(n is not None and n>ts,n,r['id']));continue
        event='late' if r['mode']=='late' else 'due'
        publish(c,r['uid'],event,'task',r['task'],('وظیفه عقب‌افتاده • ' if event=='late' else 'یادآوری • ')+t['title'],'reminder:'+str(r['id'])+':'+str(r['next_ts']))
        n=r['next_ts']+((ts-r['next_ts'])//(r['recur_min']*60)+1)*(r['recur_min']*60) if r['recur_min'] else None
        c.execute('UPDATE simba_ntf_reminder SET active=%s,last_ts=%s,next_ts=%s WHERE id=%s',(n is not None,r['next_ts'],n,r['id']))
    if c.execute("SELECT to_regclass('simba_ntf_snooze') AS t").fetchone()['t']:
        for r in c.execute('SELECT s.*,e.entity_id FROM simba_ntf_snooze s JOIN simba_ntf_event e ON e.id=s.event WHERE s.active AND s.due<=%s FOR UPDATE OF s SKIP LOCKED LIMIT 50',(ts,)).fetchall():
            try:e,text,source=snooze_source(c,r['uid'],r['event'])
            except (ValueError,PermissionError):e=None
            if e:publish(c,r['uid'],'reminder',e['kind'],e['entity_id'],('یادآوری مجدد • '+text)[:1500],'snooze:'+str(r['event'])+':'+str(r['due']),source_project=source)
            c.execute('UPDATE simba_ntf_snooze SET active=false WHERE uid=%s AND event=%s',(r['uid'],r['event']))
    run_reports(c,ts)
def report_text(c,uid,kind):
    u=actor(c,uid)
    if not u:return ''
    manager=u['role'] in ('owner','admin','manager')
    if kind in ('management','unassigned') and not manager:return 'گزارش مدیریتی برای نقش فعلی در دسترس نیست.'
    today=dt.datetime.now(TZ).date().isoformat()
    rows=c.execute("""SELECT id,assignee,status,due FROM task_index WHERE (%s OR assignee=%s) ORDER BY id LIMIT 2000""",(manager and kind in ('management','unassigned'),uid)).fetchall()
    rows=[r for r in rows if authorized(c,uid,'task',r['id'])]
    open_=[r for r in rows if r['status']!=2];late=[r for r in open_ if r['due'] and str(r['due'])<today]
    today_=[r for r in open_ if r['due'] and str(r['due'])==today]
    counts={'morning':('کارهای امروز',len(today_)),'unassigned':('کارهای بدون مسئول',sum(r['assignee'] is None for r in open_)),
        'overdue':('کارهای عقب‌افتاده',len(late)),'end_day':('کارهای باز پایان روز',len(open_)),
        'weekly':('خلاصه فعلی کارهای باز',len(open_)),'management':('کارهای باز مجاز مدیریتی',len(open_))}
    title,n=counts[kind]
    return f'{title}: {n} مورد'+(' (نمونه محدود)' if len(rows)>=2000 else '')
def run_reports(c,ts):
    for r in c.execute('SELECT * FROM simba_ntf_report WHERE enabled ORDER BY uid,kind FOR UPDATE SKIP LOCKED LIMIT 100').fetchall():
        local=dt.datetime.fromtimestamp(ts,zone(r['zone']));key=local.date().isoformat()
        if local.weekday() not in r['days'] or local.hour*60+local.minute<r['minute'] or r['last_key']==key:continue
        u=actor(c,r['uid'])
        if u and (r['kind'] not in ('management','unassigned') or u['role'] in ('owner','admin','manager')):
            # No stale aggregate in persisted body: report contents computed fresh on read.
            publish(c,r['uid'],'report','personal','', 'گزارش دوره‌ای سیمبا آماده است.',f"report:{r['kind']}:{key}")
        c.execute('UPDATE simba_ntf_report SET last_key=%s WHERE uid=%s AND kind=%s',(key,r['uid'],r['kind']))
def worker(connect):
    import threading
    def track(channel):
        while True:
            try:
                if channel=='bale':p=bale_provider
                elif channel=='bale_group':p=group_provider
                else:
                    import pwa_device
                    p=lambda c,j:pwa_device.send(connect,j)
                if not deliver_once(connect,channel,p):time.sleep(2)
            except Exception:
                logging.warning('notification channel unavailable');time.sleep(3)
    for channel in ('bale','push','desktop','bale_group'):threading.Thread(target=track,args=(channel,),daemon=True).start()
    while True:
        try:
            with connect() as c:
                prepare_pending(c);run_due(c)
                try:
                    import calendar_module
                except ImportError:calendar_module=None
                if calendar_module:
                    with c.transaction():calendar_module.run_due(c,publish)
        except Exception:logging.warning('notification scheduler unavailable')
        time.sleep(2)
def group_config(c,uid,chat,project,enabled,verify=None):
    """Explicit group registration. Provider verification must prove group/admin.
    Without verified API response the binding remains disabled."""
    u=actor(c,uid)
    check(u and u['role'] in ('owner','admin') and type(enabled) is bool and isinstance(chat,str) and re.fullmatch(r'-?[0-9]{1,20}',chat) and isinstance(project,str) and authorized(c,uid,'project',project))
    if not enabled:
        c.execute('UPDATE simba_ntf_group SET enabled=false WHERE chat=%s AND owner=%s',(chat,uid));return
    link=c.execute('SELECT chat FROM links WHERE uid=%s AND chat IS NOT NULL',(uid,)).fetchone();check(link and callable(verify),'ابتدا اتصال بله و تأیید گروه لازم است.')
    # Only an exact authenticated linked user who administers the group may bind.
    check(verify(chat,str(link['chat'])) is True,'عضویت مدیریتی گروه تأیید نشد.')
    c.execute("""INSERT INTO simba_ntf_group(chat,project,owner,enabled,verified,created) VALUES(%s,%s,%s,true,%s,%s)
      ON CONFLICT(chat) DO UPDATE SET project=excluded.project,enabled=true,verified=excluded.verified WHERE simba_ntf_group.owner=excluded.owner""",(chat,project,uid,now(),now()))
def group_verify(c,chat,sender):
    import sync
    bot=c.execute('SELECT token FROM bale WHERE id=1').fetchone()
    if not bot:return False
    try:
        g=sync.api(bot['token'],'getChat',chat_id=int(chat))
        m=sync.api(bot['token'],'getChatMember',chat_id=int(chat),user_id=int(sender))
        return isinstance(g,dict) and str(g.get('id'))==chat and g.get('type') in ('group','supergroup') and isinstance(m,dict) and m.get('status') in ('creator','administrator') and str((m.get('user') or {}).get('id'))==sender
    except Exception:return False
def group_list(c,uid):
    u=actor(c,uid);check(u and u['role'] in ('owner','admin'))
    return [dict(r) for r in c.execute('SELECT chat,project,enabled,verified FROM simba_ntf_group WHERE owner=%s ORDER BY created',(uid,)) if authorized(c,uid,'project',r['project'])]
def handle(c,u,path,method,d):
    uid=u['id'];check(actor(c,uid))
    if path=='/notification-settings':
        return prefs(c,uid) if method=='GET' else set_prefs(c,uid,d)
    if path=='/notification-history' and method=='GET':
        return history(c,uid,int(d['before']) if d.get('before') else None,int(d.get('limit',30)))
    if path=='/notification-event' and method=='GET':
        p=event_payload(c,uid,int(d['id']));check(p,'اعلان در دسترس نیست.');return p
    if path=='/notification-read' and method=='POST':
        mark_read(c,uid,d['id']);return dict(ok=True)
    if path=='/notification-retry' and method=='POST':
        retry(c,uid,d['id']);return dict(ok=True)
    if path=='/notification-reminders':
        if method=='GET':return dict(reminders=reminders(c,uid,d.get('task')))
        if d.get('action')=='cancel':reminder_cancel(c,uid,d['id']);return dict(ok=True)
        return dict(id=reminder_set(c,uid,d))
    if path=='/notification-viewed' and method=='POST':return dict(viewed=mark_viewed(c,uid,d['ids']))
    if path=='/notification-snooze' and method=='POST':
        check(set(d)<={'id','legacy','choice','custom'} and ('id' in d)!=('legacy' in d))
        return dict(due=snooze_legacy(c,uid,d['legacy'],d['choice'],d.get('custom')) if 'legacy' in d else snooze(c,uid,d['id'],d['choice'],d.get('custom')))
    if path=='/notification-group-send' and method=='POST':
        check(set(d)=={'chat','nonce','confirmed'} and d['confirmed'] is True)
        return dict(id=group_notify(c,uid,d['chat'],d['nonce']))
    if path=='/notification-groups':
        if method=='GET':return dict(groups=group_list(c,uid))
        check(set(d)=={'chat','project','enabled'})
        group_config(c,uid,d['chat'],d['project'],d['enabled'],lambda chat,sender:group_verify(c,chat,sender));return dict(ok=True)
    raise ValueError('مسیر نامعتبر است.')

def group_notify(c,uid,chat,nonce):
    """Only explicit authorized manual generic group announcements; no private data."""
    check(isinstance(chat,str) and isinstance(nonce,str) and re.fullmatch(r'[A-Za-z0-9_-]{16,80}',nonce))
    u=actor(c,uid);check(u and u['role'] in ('owner','admin'))
    g=c.execute('SELECT * FROM simba_ntf_group WHERE chat=%s AND owner=%s AND enabled',(chat,uid)).fetchone()
    check(g and authorized(c,uid,'project',g['project']))
    e=c.execute("""INSERT INTO simba_ntf_event(uid,event_type,entity_kind,entity_id,text,created,urgent,dedupe,prepared,source_project)
        VALUES(%s,'generic','project',%s,'اعلان عمومی سیمبا؛ اطلاعات مجاز را در سامانه بررسی کنید.',%s,false,%s,true,%s)
        ON CONFLICT(uid,dedupe) DO NOTHING RETURNING *""",(uid,g['project'],now(),'group:'+nonce,g['project'])).fetchone()
    if not e:
        e=c.execute('SELECT * FROM simba_ntf_event WHERE uid=%s AND dedupe=%s',(uid,'group:'+nonce)).fetchone()
        check(e and e['entity_id']==g['project'])
        old=c.execute("SELECT target FROM simba_ntf_outbox WHERE event=%s AND channel='bale_group'",(e['id'],)).fetchone()
        check(old and old['target']==chat);return e['id']
    insert_delivery(c,e,'bale_group',chat,due=quiet_until(c,uid,now()))
    return e['id']
def group_provider(c,job):
    import sync
    g=c.execute('SELECT * FROM simba_ntf_group WHERE chat=%s AND owner=%s AND enabled',(job['target'],job['uid'])).fetchone()
    u=actor(c,job['uid'])
    link=c.execute('SELECT chat FROM links WHERE uid=%s AND chat IS NOT NULL',(job['uid'],)).fetchone()
    if not g or not u or u['role'] not in ('owner','admin') or not link or not authorized(c,job['uid'],'project',g['project']) or not group_verify(c,job['target'],str(link['chat'])):return 'cancelled'
    bot=c.execute('SELECT token FROM bale WHERE id=1').fetchone()
    if not bot:return 'failed'
    # Deliberately never sends project identity, user text, task data or links.
    r=sync.api(bot['token'],'sendMessage',chat_id=int(job['target']),text='اعلان عمومی سیمبا؛ برای مشاهده اطلاعات مجاز وارد https://simba.example.invalid شوید.')
    return ('accepted',r.get('message_id')) if isinstance(r,dict) and r.get('message_id') else ('uncertain',None)

def visible_legacy_notes(c,uid,rows):
    if not rows or not c.execute("SELECT to_regclass('simba_ntf_event') AS t").fetchone()['t']:return rows
    mapped={r['legacy_id']:r['id'] for r in c.execute('SELECT id,legacy_id FROM simba_ntf_event WHERE uid=%s AND legacy_id=ANY(%s)',(uid,[r['id'] for r in rows]))}
    out=[]
    for r in rows:
        if r['id'] not in mapped:out.append(r);continue
        p=event_payload(c,uid,mapped[r['id']])
        if p:out.append(dict(r,notification_id=p['id'],event_type=p['event_type'],snoozable=p['snoozable'],text=p['text'] if p.get('scheduled_report') else r['text']))
    return out
def read_legacy_note(c,uid,legacy):
    row=c.execute('SELECT id FROM simba_ntf_event WHERE uid=%s AND legacy_id=%s',(uid,legacy)).fetchone()
    if row and event_payload(c,uid,row['id']):mark_read(c,uid,row['id'])
def read_all_legacy(c,uid):
    for row in c.execute('SELECT id FROM simba_ntf_event WHERE uid=%s AND legacy_id IS NOT NULL AND prepared ORDER BY id DESC LIMIT 1000',(uid,)).fetchall():
        if event_payload(c,uid,row['id']):mark_read(c,uid,row['id'])

def entity_changed(c,kind,eid,revision):
    # Opt-in only: no automatic broadcast of document/sheet edits to users on migration.
    if kind not in ('doc','sheet') or not c.execute("SELECT to_regclass('simba_ntf_pref') AS t").fetchone()['t']:return
    project=entity_project(c,kind,eid)
    if not project or not str(project).isdigit():return
    actor_row=c.execute("SELECT current_setting('simba.actor',true) AS a").fetchone()
    actor_id=int(actor_row['a']) if actor_row and str(actor_row['a']).isdigit() else None
    if not actor_id:return
    evt='document' if kind=='doc' else 'sheet'
    rows=c.execute("SELECT DISTINCT p.uid FROM simba_ntf_pref p JOIN project_members m ON m.uid=p.uid JOIN users u ON u.id=p.uid WHERE m.project=%s AND p.event_type=%s AND u.active=1 AND p.uid<>%s AND jsonb_array_length(p.channels)>0",(int(project),evt,actor_id)).fetchall()
    for r in rows:
        if authorized(c,r['uid'],kind,eid,project):
            publish(c,r['uid'],evt,kind,eid,'سند به‌روزرسانی شد.' if kind=='doc' else 'کاربرگ به‌روزرسانی شد.',f'entity:{kind}:{eid}:{revision}',defer=True,source_project=project)
