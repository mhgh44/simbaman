"""Owner-only opt-in storage notifications; default no channels.
Uses normal NTF outbox but never legacy feed or group. No external send here."""
import time
from psycopg.types.json import Jsonb
CHANNELS=('app','bale','push','desktop')
DEFAULT=dict(notice=70,warning=80,critical=90,emergency=95,min_free=1024**3,inode_free=10,spike_bytes=1024**3,forecast_days=7)
LABELS={'disk':'مصرف دیسک','inode':'فضای inode','inventory':'نمونه‌برداری','free':'فضای آزاد','spike':'رشد ناگهانی','forecast':'پیش‌بینی اتمام فضا','backup':'پشتیبان‌گیری','backup_integrity':'اعتبارسنجی پشتیبان'}
LEVELS={'notice':'اطلاع','warning':'هشدار','critical':'بحرانی','emergency':'اضطراری','normal':'عادی'}
class Conflict(Exception):pass
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_disk_notify_pref(
       uid bigint PRIMARY KEY,channels jsonb NOT NULL DEFAULT '[]',revision bigint NOT NULL DEFAULT 1);
      CREATE TABLE IF NOT EXISTS simba_disk_threshold(
       singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),limits jsonb NOT NULL,revision bigint NOT NULL DEFAULT 1);""")
def owner(c,uid):
    return bool(c.execute("SELECT 1 FROM users WHERE id=%s AND role='owner' AND active=1",(uid,)).fetchone())
def thresholds(c):
    r=c.execute('SELECT limits,revision FROM simba_disk_threshold WHERE singleton').fetchone()
    return (dict(r['limits']),r['revision']) if r else (dict(DEFAULT),0)
def channels(c,uid,lock=False):
    if not owner(c,uid):return []
    row=c.execute('SELECT channels FROM simba_disk_notify_pref WHERE uid=%s'+(' FOR SHARE' if lock else ''),(uid,)).fetchone()
    return [x for x in row['channels'] if x in CHANNELS] if row else []
def delivery_allowed(c,job):
    return job['event_type']=='storage' and job['entity_kind']=='storage' and job['entity_id']=='' and job['channel'] in channels(c,job['uid'],lock=True)
def read(c,u):
    if not owner(c,u['id']):raise PermissionError()
    v,rev=thresholds(c);p=c.execute('SELECT revision FROM simba_disk_notify_pref WHERE uid=%s',(u['id'],)).fetchone()
    return dict(channels=channels(c,u['id']),thresholds=v,threshold_revision=rev,pref_revision=p['revision'] if p else 0)
def configure(c,u,data):
    if not owner(c,u['id']):raise PermissionError()
    if set(data)!={'channels','thresholds','expected_pref_rev','expected_threshold_rev','confirmed'} or data['confirmed'] is not True:raise ValueError()
    ch=data['channels'];v=data['thresholds']
    if not isinstance(ch,list) or len(ch)>4 or any(type(x) is not str or x not in CHANNELS for x in ch) or len(set(ch))!=len(ch):raise ValueError()
    if not isinstance(v,dict) or set(v)!=set(DEFAULT) or any(type(x) is not int for x in v.values()):raise ValueError()
    if not 1<=v['notice']<v['warning']<v['critical']<v['emergency']<=100:raise ValueError()
    if not 0<=v['min_free']<=10**15 or not 0<=v['inode_free']<=100 or not 0<=v['spike_bytes']<=10**15 or not 0<=v['forecast_days']<=365:raise ValueError()
    if any(type(data[k]) is not int or data[k]<0 for k in ('expected_pref_rev','expected_threshold_rev')):raise ValueError()
    c.execute('SELECT pg_advisory_xact_lock(735186)')
    old=c.execute('SELECT revision FROM simba_disk_notify_pref WHERE uid=%s FOR UPDATE',(u['id'],)).fetchone()
    row=c.execute('SELECT revision FROM simba_disk_threshold WHERE singleton FOR UPDATE').fetchone()
    if (old['revision'] if old else 0)!=data['expected_pref_rev'] or (row['revision'] if row else 0)!=data['expected_threshold_rev']:raise Conflict()
    c.execute("""INSERT INTO simba_disk_notify_pref(uid,channels) VALUES(%s,%s)
      ON CONFLICT(uid) DO UPDATE SET channels=excluded.channels,revision=simba_disk_notify_pref.revision+1""",(u['id'],Jsonb(ch)))
    c.execute("""INSERT INTO simba_disk_threshold(singleton,limits) VALUES(true,%s)
      ON CONFLICT(singleton) DO UPDATE SET limits=excluded.limits,revision=simba_disk_threshold.revision+1""",(Jsonb(v),))
    c.execute("INSERT INTO simba_disk_operation(actor,ts,action,target,result) VALUES(%s,%s,'notification.configure','storage','ok')",(u['id'],int(time.time())))
    return read(c,u)
def emit(c,code,old,level,ts):
    if code not in LABELS or level not in LEVELS or old==level or old is None and level=='normal':return 0
    import ntf_engine
    count=0
    for row in c.execute("""SELECT p.uid FROM simba_disk_notify_pref p JOIN users u ON u.id=p.uid
       WHERE u.role='owner' AND u.active=1 AND jsonb_array_length(p.channels)>0 ORDER BY p.uid""").fetchall():
        uid=row['uid']
        text='فضای ذخیره‌سازی: '+LABELS[code]+' به وضعیت '+LEVELS[level]+' رسید. جزئیات را در بخش فضای ذخیره‌سازی بررسی کنید.'
        eid=ntf_engine.publish(c,uid,'storage','storage','',text,f'storage:{code}:{level}:{ts}',urgent=False,defer=True)
        if eid:count+=1
    return count
