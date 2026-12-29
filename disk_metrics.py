"""Owner-only fixed metadata metrics. No arbitrary paths, command execution or content reads."""
import os,time,json,math,threading
import disk_notify
from pathlib import Path
from psycopg.types.json import Jsonb
INTERVAL=900
DETAIL_TTL=900
_detail_cache={}
_detail_lock=threading.Lock()
def ensure(db):
    db.execute("""CREATE TABLE IF NOT EXISTS simba_disk_samples(
      bucket bigint PRIMARY KEY, ts bigint NOT NULL, data jsonb NOT NULL);
      CREATE TABLE IF NOT EXISTS simba_disk_alert(
      code text PRIMARY KEY, severity text NOT NULL, active boolean NOT NULL,
      changed bigint NOT NULL, acknowledged bigint, snooze bigint);
      CREATE TABLE IF NOT EXISTS simba_disk_operation(
      id bigserial PRIMARY KEY,actor bigint NOT NULL,ts bigint NOT NULL,action text NOT NULL,target text NOT NULL,result text NOT NULL);
    """)
    disk_notify.ensure(db)
def filesystem(path='/opt/simba'):
    f=os.statvfs(path)
    unit=f.f_frsize
    total=f.f_blocks*unit
    used=(f.f_blocks-f.f_bfree)*unit
    available=max(0,f.f_bavail)*unit
    return dict(total=total,used=used,available=available,reserved=max(0,f.f_bfree-f.f_bavail)*unit,inodes=f.f_files,ifree=f.f_favail)
def database(db):
    return int(db.execute('SELECT pg_database_size(current_database()) AS bytes').fetchone()['bytes'])
def table_metrics(db):
    return db.execute("""SELECT s.relname,pg_total_relation_size(relid) bytes,
      pg_indexes_size(relid) idx,pg_relation_size(relid) heap,
      CASE WHEN c.reltoastrelid=0 THEN 0 ELSE pg_total_relation_size(c.reltoastrelid) END toast,
      n_live_tup rows, extract(epoch from greatest(last_vacuum,last_autovacuum,last_analyze,last_autoanalyze))::bigint maintained
      FROM pg_stat_user_tables s JOIN pg_class c ON c.oid=s.relid
      WHERE s.schemaname='public' ORDER BY bytes DESC""").fetchall()
def sampler_metadata(now,fs):
    """Legacy collector report is trusted only if same filesystem capacity and fresh.
    A migrated stale snapshot must never override current metrics."""
    try:
        p=Path('/var/lib/simba-measure/status.json')
        d=json.loads(p.read_text())
        if d['total']!=fs['total'] or not 0<=now-int(d['ts'])<=2*INTERVAL+200:
            return dict(inventory_available=False,inventory_reason='stale_or_different_filesystem')
        return dict(inventory_available=True,inventory_ts=d.get('inventory_ts',d['ts']),app=d.get('app'),tools=d.get('tools'),backup=d.get('backup'),copies=[{k:x.get(k) for k in ('time','bytes','kind','validated','validation','checked_at','restore_status','restored_at','payload_bytes')} for x in d.get('copies',[])[:30]],count=d.get('count',0),diagnostics=d.get('diagnostics',[]),stage_bytes=d.get('stage_bytes'),backup_service={k:d.get('backup_service',{}).get(k) for k in ('status','checked_at','completed_at')})
    except (OSError,ValueError,TypeError,KeyError):
        return dict(inventory_available=False,inventory_reason='collector_unavailable')
def forecast(samples,now,days,critical=90):
    """Net average rate; requires at least 75% of requested window and 3 distinct days."""
    eligible=[s for s in samples if s['ts']>=now-days*86400-INTERVAL]
    if len(eligible)<3 or len({s['ts']//86400 for s in eligible})<3:
        return dict(days=days,daily=None,remaining=None,reason='insufficient')
    a,b=eligible[0],eligible[-1]
    span=b['ts']-a['ts']
    if span<days*86400*.75 or a['total']!=b['total'] or any(x['total']!=b['total'] for x in eligible):
        return dict(days=days,daily=None,remaining=None,reason='insufficient')
    daily=(a['available']-b['available'])*86400/span
    usable=b['used']+b['available']
    gap=b['available']-(1-critical/100)*usable
    return dict(days=days,daily=round(daily),remaining=max(0,math.ceil(gap/daily)) if daily>0 else None,reason='estimate' if daily>0 else 'no_growth')
def severity(fs,limits=None):
    limits=limits or disk_notify.DEFAULT
    pct=100*fs['used']/max(1,fs['used']+fs['available'])
    return next((k for k in ('emergency','critical','warning','notice') if pct>=limits[k]),'normal')
def alert(db,code,level,now):
    row=db.execute('SELECT * FROM simba_disk_alert WHERE code=%s FOR UPDATE',(code,)).fetchone()
    active=level!='normal'
    if row and row['severity']==level and row['active']==active: return False
    db.execute("""INSERT INTO simba_disk_alert(code,severity,active,changed) VALUES(%s,%s,%s,%s)
      ON CONFLICT(code) DO UPDATE SET severity=excluded.severity,active=excluded.active,
      changed=excluded.changed,acknowledged=NULL,snooze=NULL""",(code,level,active,now))
    disk_notify.emit(db,code,row['severity'] if row else None,level,now)
    return True
def sample(db,now=None):
    now=int(time.time() if now is None else now)
    # Serialize samples without locking operational tables.
    db.execute('SELECT pg_advisory_xact_lock(735186)')
    if db.execute('SELECT 1 FROM simba_disk_samples WHERE bucket=%s',(now//INTERVAL,)).fetchone(): return False
    fs=filesystem()
    d=dict(ts=now,**fs,database=database(db),**sampler_metadata(now,fs))
    db.execute('INSERT INTO simba_disk_samples VALUES(%s,%s,%s)',(now//INTERVAL,now,Jsonb(d)))
    limits,_=disk_notify.thresholds(db)
    alert(db,'disk',severity(fs,limits),now)
    alert(db,'inode','critical' if limits['inode_free'] and fs['inodes'] and 100*fs['ifree']/fs['inodes']<=limits['inode_free'] else 'normal',now)
    alert(db,'inventory','normal' if d['inventory_available'] else 'warning',now)
    alert(db,'free','critical' if limits['min_free'] and fs['available']<limits['min_free'] else 'normal',now)
    prev=db.execute('SELECT data FROM simba_disk_samples WHERE ts<%s AND ts>=%s ORDER BY ts DESC LIMIT 1',(now,now-INTERVAL*2)).fetchone()
    if prev and prev['data']['total']==fs['total']:
        alert(db,'spike','warning' if limits['spike_bytes'] and fs['used']-prev['data']['used']>=limits['spike_bytes'] else 'normal',now)
    history=[r['data'] for r in db.execute('SELECT data FROM simba_disk_samples WHERE ts>=%s ORDER BY ts',(now-8*86400,)).fetchall()]
    estimate=forecast(history,now,7,limits['critical'])
    if estimate['remaining'] is not None:
        alert(db,'forecast','warning' if limits['forecast_days'] and estimate['remaining']<=limits['forecast_days'] else 'normal',now)
    elif estimate['reason']=='no_growth' or not limits['forecast_days']:alert(db,'forecast','normal',now)
    if d.get('backup_service',{}).get('status') in ('success','failed'):
        alert(db,'backup','critical' if d['backup_service']['status']=='failed' else 'normal',now)
    verdicts=[x.get('validation') for x in d.get('copies',[])]
    if 'mismatch' in verdicts:alert(db,'backup_integrity','critical',now)
    elif 'verified' in verdicts:alert(db,'backup_integrity','normal',now)
    return True
def worker(connect):
    while True:
        try:
            with connect() as db:
                sample(db)
                db.commit()
        except Exception:
            # No partial sample. Retain prior history and show staleness.
            pass
        time.sleep(INTERVAL)
# The file inventory exposes only metadata; no raw payload, preview bytes, or arbitrary path.
FILES="""SELECT 'task' kind,a.id,a.name,a.mime,a.owner,a.project,a.task entity,
 a.byte_count::bigint bytes,pg_column_size(a.body)::bigint stored,
 extract(epoch from a.created)::bigint created,
 CASE WHEN a.deleted THEN 'retained' ELSE 'active' END state
 FROM tsk_disc_attachment a
 UNION ALL
 SELECT 'sheet',a.id,a.name,a.mime,a.owner,coalesce(e.payload->>'project',''),a.sheet,
 octet_length(a.body)::bigint,pg_column_size(a.body)::bigint,extract(epoch from a.created)::bigint,'retained_or_active'
 FROM wb_attachment a LEFT JOIN entities e ON e.id=a.sheet AND e.kind='sheets'
 UNION ALL
 SELECT 'doc_asset',a.doc||':'||a.digest,'', 'application/octet-stream',NULL,a.project,a.doc,
 a.raw_size::bigint,pg_column_size(a.data)::bigint,a.created,'retained'
 FROM simba_doc_asset_blobs a"""
def files(db,filters=None):
    f=filters or {}
    clauses=[]; args=[]
    for field in ('kind','project','owner'):
        value=f.get(field)
        if value not in (None,''):
            clauses.append(field+'=%s'); args.append(int(value) if field=='owner' else str(value))
    for field,sign,key in [('bytes','>=','min'),('bytes','<=','max'),('created','>=','from'),('created','<=','to')]:
        v=f.get(key)
        if v not in (None,''):
            clauses.append(field+sign+'%s');args.append(max(0,int(v)))
    sql=' WHERE '+' AND '.join(clauses) if clauses else ''
    page=max(1,min(1000,int(f.get('page',1))))
    count=db.execute('SELECT count(*) n FROM ('+FILES+') f'+sql,args).fetchone()['n']
    rows=db.execute('SELECT * FROM ('+FILES+') f'+sql+' ORDER BY bytes DESC,kind,id LIMIT 50 OFFSET %s',args+[50*(page-1)]).fetchall()
    return dict(rows=rows,page=page,total=count,page_size=50)
def logical(db):
    users=db.execute("""WITH docs AS (
      SELECT t.created_by owner,count(*) docs,sum(coalesce(pg_column_size(n.blocks),0)+coalesce(pg_column_size(l.blocks),0))::bigint doc_bytes
      FROM simba_doc_tree t JOIN entities e ON e.id=t.id AND e.kind='docs'
      LEFT JOIN native_doc_blocks n ON n.doc=t.id LEFT JOIN editor_documents l ON l.doc=t.id
      WHERE t.kind='document' GROUP BY t.created_by
      ), f AS (SELECT owner,count(*) files,sum(bytes)::bigint file_bytes,max(created) latest FROM ("""+FILES+""") f GROUP BY owner)
      SELECT u.id,u.name,u.role,u.active,coalesce(d.docs,0) docs,coalesce(d.doc_bytes,0) doc_bytes,
      coalesce(f.files,0) files,coalesce(f.file_bytes,0) file_bytes,f.latest
      FROM users u LEFT JOIN docs d ON d.owner=u.id LEFT JOIN f ON f.owner=u.id
      ORDER BY coalesce(f.file_bytes,0)+coalesce(d.doc_bytes,0) DESC,u.id""").fetchall()
    projects=db.execute("""WITH contents AS (
       SELECT coalesce(e.payload->>'project','') pid,count(*) items,
       sum(octet_length(e.payload::text))::bigint entity_bytes,
       sum(coalesce(pg_column_size(n.blocks),0)+coalesce(pg_column_size(l.blocks),0))::bigint doc_bytes,
       sum(CASE WHEN e.kind='sheets' THEN octet_length(e.payload::text) ELSE 0 END)::bigint sheet_bytes
       FROM entities e LEFT JOIN native_doc_blocks n ON n.doc=e.id AND e.kind='docs'
       LEFT JOIN editor_documents l ON l.doc=e.id AND e.kind='docs'
       GROUP BY 1
      ), f AS (SELECT project pid,sum(bytes)::bigint file_bytes,max(bytes) max_file,count(*) files FROM ("""+FILES+""") f GROUP BY project)
      SELECT coalesce(c.pid,f.pid) id,coalesce(p.title,'بدون پروژه یا نامشخص') name,
      coalesce(c.items,0) items,coalesce(c.entity_bytes,0) entity_bytes,
      coalesce(c.doc_bytes,0) doc_bytes,coalesce(c.sheet_bytes,0) sheet_bytes,
      coalesce(f.file_bytes,0) file_bytes,coalesce(f.files,0) files,f.max_file
      FROM contents c FULL JOIN f ON f.pid=c.pid LEFT JOIN projects p ON p.id::text=coalesce(c.pid,f.pid)
      ORDER BY coalesce(c.entity_bytes,0)+coalesce(c.doc_bytes,0)+coalesce(f.file_bytes,0) DESC""").fetchall()
    totals=db.execute('SELECT kind,count(*) files,sum(bytes)::bigint bytes,sum(stored)::bigint stored FROM ('+FILES+') f GROUP BY kind ORDER BY kind').fetchall()
    return dict(users=users,projects=projects,files_by_kind=totals,attribution='Uploader for task/workbook attachments; creator for documents when recorded; doc asset owner unknown. Shared references not counted per viewer.')
def read(db):
    now=int(time.time())
    fs=filesystem()
    rows=db.execute('SELECT data FROM simba_disk_samples WHERE ts >= %s ORDER BY ts',(now-91*86400,)).fetchall()
    samples=[r['data'] for r in rows if r['data']['total']==fs['total']]
    d=dict(ts=now,**fs,database=database(db),**sampler_metadata(now,fs))
    d['sample_ts']=samples[-1]['ts'] if samples else None
    recent=[x['payload_bytes'] for x in d.get('copies',[]) if x.get('validation')=='verified' and isinstance(x.get('payload_bytes'),int)][:3]
    d['backup_estimate']=max(recent) if recent else None
    d['stale']=not samples or now-samples[-1]['ts']>INTERVAL*2
    d['trend']=list({x['ts']//86400:x for x in samples}.values())
    limits,_=disk_notify.thresholds(db)
    d['forecasts']=[forecast(samples,now,n,limits['critical']) for n in (7,30,90)]
    d['thresholds']=limits
    d['growth']=[]
    for n in (1,7,30):
        eligible=[x for x in samples if abs(x['ts']-(now-n*86400))<=INTERVAL*2]
        prev=min(eligible,key=lambda x:abs(x['ts']-(now-n*86400))) if eligible else None
        d['growth'].append(dict(days=n,used=fs['used']-prev['used'] if prev else None,database=d['database']-prev['database'] if prev else None))
    
    with _detail_lock:
        key=db.info.dbname
        old=_detail_cache.get(key)
        if old is None or now-old['ts']>=DETAIL_TTL:
            old=dict(ts=now,tables=table_metrics(db),logical=logical(db))
            _detail_cache[key]=old
    d['detail_ts']=old['ts']
    d['tables']=old['tables']
    d['logical']=old['logical']
    d['alerts']=db.execute('SELECT * FROM simba_disk_alert ORDER BY active DESC,code').fetchall()
    d['operations']=db.execute('SELECT actor,ts,action,target,result FROM simba_disk_operation ORDER BY id DESC LIMIT 100').fetchall()
    d['health']=severity(fs,limits)
    return d
def alert_action(db,u,data):
    if u['role']!='owner': raise PermissionError()
    code=str(data.get('code',''))
    op=data.get('op')
    now=int(time.time())
    if code not in tuple(disk_notify.LABELS) or op not in ('ack','snooze'): raise ValueError()
    row=db.execute('SELECT * FROM simba_disk_alert WHERE code=%s AND active FOR UPDATE',(code,)).fetchone()
    if not row:raise ValueError()
    if op=='ack': db.execute('UPDATE simba_disk_alert SET acknowledged=%s WHERE code=%s',(now,code))
    else:db.execute('UPDATE simba_disk_alert SET snooze=%s WHERE code=%s',(now+86400,code))
    db.execute('INSERT INTO simba_disk_operation(actor,ts,action,target,result) VALUES(%s,%s,%s,%s,%s)',(u['id'],now,'alert.'+op,code,'ok'))
    return dict(ok=True)
def review(db):
    """Fixed metadata dry-run. No target may become executable from this list."""
    # Task files retained after logical delete remain protected; duplicate digest is a review signal only.
    task=db.execute("""WITH candidates AS MATERIALIZED (
      SELECT id,name,byte_count bytes,project,owner,deleted,sha256
      FROM tsk_disc_attachment a WHERE deleted OR EXISTS(
        SELECT 1 FROM tsk_disc_attachment b WHERE b.id!=a.id AND b.sha256=a.sha256
        AND b.byte_count=a.byte_count AND a.sha256 ~ '^[0-9a-f]{64}$')
      ORDER BY byte_count DESC LIMIT 100)
      SELECT a.id,a.name,a.bytes,a.project,a.owner,
      CASE WHEN a.deleted THEN 'retained' WHEN a.bytes<=10485760 AND EXISTS(
          SELECT 1 FROM tsk_disc_attachment b WHERE b.id!=a.id AND b.sha256=a.sha256
          AND b.byte_count=a.bytes AND b.body=(SELECT body FROM tsk_disc_attachment WHERE id=a.id)) THEN 'verified_duplicate_review'
      ELSE 'duplicate_digest_review' END reason
      FROM candidates a ORDER BY a.bytes DESC""").fetchall()
    # Historical reference counts are deliberately separate; never claim an orphan when legacy content may refer.
    docs=db.execute("""SELECT b.doc,b.project,b.digest,b.raw_size bytes,
      (SELECT count(*) FROM simba_doc_version_asset_refs r WHERE r.doc=b.doc AND r.project=b.project AND r.digest=b.digest)
       +(SELECT count(*) FROM simba_doc_history_asset_refs r WHERE r.doc=b.doc AND r.project=b.project AND r.digest=b.digest) refs
      FROM simba_doc_asset_blobs b ORDER BY b.raw_size DESC LIMIT 100""").fetchall()
    return dict(task=[dict(r,eligible=False,release_bytes=None) for r in task],docs=[dict(r,eligible=False,release_bytes=None) for r in docs],execute_enabled=False)
