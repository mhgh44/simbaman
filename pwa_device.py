"""Private device state; no raw endpoints in API responses."""
import hashlib,json,time,subprocess,re
from psycopg.types.json import Jsonb
import phone
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS pwa_device(endpoint text NOT NULL,uid bigint NOT NULL,label text NOT NULL DEFAULT '',channel text NOT NULL DEFAULT 'push',details boolean NOT NULL DEFAULT false,status text NOT NULL DEFAULT 'active',updated bigint NOT NULL,PRIMARY KEY(endpoint,uid))""")
    c.execute("""INSERT INTO pwa_device(endpoint,uid,updated) SELECT endpoint,uid,started FROM phone_subs ON CONFLICT DO NOTHING""")
def key(ep):return hashlib.sha256(ep.encode()).hexdigest()
def targets(c,uid):
    return [dict(endpoint=r['endpoint'],channel=r['channel']) for r in c.execute("""SELECT s.endpoint,coalesce(d.channel,'push') channel FROM phone_subs s JOIN users u ON u.id=s.uid LEFT JOIN pwa_device d ON d.endpoint=s.endpoint AND d.uid=s.uid WHERE s.uid=%s AND u.active=1 AND coalesce(d.status,'active')='active'""",(uid,))]
def rows(c,uid):
    return [dict(id=key(r['endpoint']),label=r['label'],channel=r['channel'],details=r['details'],status=r['status'],updated=r['updated']) for r in c.execute("SELECT * FROM pwa_device WHERE uid=%s ORDER BY updated DESC LIMIT 100",(uid,))]
def handle(c,u,path,d,check,publish=None):
    uid=u['id'];now=int(time.time())
    if path=='/push-devices':return {'rows':rows(c,uid)}
    if path=='/push-enable':
        check(phone.valid(d))
        ep=d['endpoint'];label=str(d.get('label',''))[:80];channel=d.get('channel','push')
        check(channel in ('push','desktop') and type(d.get('details',False)) is bool)
        c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(ep,))
        prior=c.execute('SELECT uid FROM phone_subs WHERE endpoint=%s',(ep,)).fetchone()
        check(not prior or prior['uid']==uid,409)
        check(prior or len(targets(c,uid))<20,409)
        c.execute('INSERT INTO phone_subs VALUES(%s,%s,%s,%s) ON CONFLICT(endpoint) DO UPDATE SET payload=excluded.payload,started=excluded.started',(ep,uid,json.dumps(dict(endpoint=ep,keys=d['keys'])),now))
        c.execute("""INSERT INTO pwa_device VALUES(%s,%s,%s,%s,%s,'active',%s) ON CONFLICT(endpoint,uid) DO UPDATE SET label=excluded.label,channel=excluded.channel,details=excluded.details,status='active',updated=excluded.updated""",(ep,uid,label,channel,d.get('details',False),now))
        return {'id':key(ep)}
    if path=='/push-options':
        check(type(d.get('details')) is bool)
        ep=next((r['endpoint'] for r in c.execute('SELECT endpoint FROM pwa_device WHERE uid=%s AND status=%s',(uid,'active')) if key(r['endpoint'])==d.get('id')),None)
        check(ep and ep in {r['endpoint'] for r in targets(c,uid)},403)
        c.execute('UPDATE pwa_device SET details=%s,updated=%s WHERE uid=%s AND endpoint=%s',(d['details'],now,uid,ep))
        return {}
    if path=='/push-disable':
        ep=d.get('endpoint')
        if not ep:
            ep=next((r['endpoint'] for r in c.execute('SELECT endpoint FROM pwa_device WHERE uid=%s',(uid,)) if key(r['endpoint'])==d.get('id')),None)
        if ep:
            c.execute('DELETE FROM phone_subs WHERE uid=%s AND endpoint=%s',(uid,ep))
            c.execute("UPDATE pwa_device SET status='revoked',updated=%s WHERE uid=%s AND endpoint=%s",(now,uid,ep))
        return {}
    if path=='/push-test':
        ep=d.get('endpoint','')
        check(ep in {r['endpoint'] for r in targets(c,uid)},403)
        check(publish is not None,409)
        return {'id':publish(c,uid,'test','personal','', 'آزمایش اعلان این دستگاه','pwa-test:'+key(ep)+':'+str(now//60),targets=[ep])}
    raise ValueError()
def send(connect,job,transport=None):
    with connect() as c:
        r=c.execute("""SELECT s.payload,coalesce(d.details,false) details FROM phone_subs s JOIN users u ON u.id=s.uid LEFT JOIN pwa_device d ON d.endpoint=s.endpoint AND d.uid=s.uid WHERE s.endpoint=%s AND s.uid=%s AND u.active=1 AND coalesce(d.status,'active')='active'""",(job['endpoint'],job['uid'])).fetchone()
    if not r:return 410
    item=dict(sub=json.loads(r['payload']) if isinstance(r['payload'],str) else r['payload'],notification_id=job['event_id'],uid=job['uid'])
    if r['details']:item['text']=str(job.get('text',''))[:160]
    if transport:status=transport(item)
    else:
        p=subprocess.run(['/opt/simba-tools/bin/node','push.cjs'],input=json.dumps(item),text=True,capture_output=True,timeout=12)
        status=int(p.stdout.strip())
    if status in (404,410):
        with connect() as c:
            n=c.execute('DELETE FROM phone_subs WHERE uid=%s AND endpoint=%s AND payload=%s',(job['uid'],job['endpoint'],r['payload'])).rowcount
            if n:c.execute("UPDATE pwa_device SET status='expired',updated=%s WHERE uid=%s AND endpoint=%s",(int(time.time()),job['uid'],job['endpoint']))
    return status
