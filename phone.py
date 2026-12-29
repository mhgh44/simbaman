import os,json,time,re,threading,subprocess,logging,base64,secrets
from urllib.parse import urlsplit
from pathlib import Path
KEY='/var/lib/simba/webpush.json'
def public():
    return json.loads(Path(KEY).read_text())['publicKey']
def valid(sub):
    try:
        ep=sub['endpoint'];u=urlsplit(ep)
        if not (ep.isascii() and len(ep)<2048 and u.scheme=='https' and u.path.startswith('/') and re.fullmatch(r'(?:fcm\.googleapis\.com|(?:[a-z0-9-]+\.)*push\.services\.mozilla\.com|(?:[a-z0-9-]+\.)*push\.apple\.com|(?:[a-z0-9-]+\.)*notify\.windows\.com)',u.netloc)):return False
        for k,n in [('auth',16),('p256dh',65)]:
            v=sub['keys'][k]
            if not re.fullmatch('[a-zA-Z0-9_-]+={0,2}',v) or len(base64.urlsafe_b64decode(v+'==='))!=n:return False
        return True
    except (ValueError,TypeError,KeyError,AttributeError):return False
def handle(c,u,path,d,check):
    uid=u['id']
    if path=='/push-key':return dict(key=public())
    if path=='/offline-create':
        import sync
        check(u['role'] in ('owner','admin','member','manager') and uid==d['uid'],403)
        check(re.fullmatch('[a-z0-9-]{16,64}',d['id']) and 0<len(d['title'].strip())<=300)
        if c.execute('INSERT INTO offline_receipts VALUES(%s,%s) ON CONFLICT DO NOTHING',(uid,d['id'])).rowcount:
            row=c.execute('SELECT body FROM workspace WHERE id=1 FOR UPDATE').fetchone()
            old=json.loads(row['body']);obj=json.loads(row['body'])
            obj['tasks'].append(dict(id=secrets.token_hex(12),title=d['title'].strip(),uid=uid,owner=u['name'],state=0,level=0,due='',sheet='',doc='',body=''))
            sync.changed(c,old,obj,uid,channel='offline')
            c.execute('UPDATE workspace SET body=%s,rev=rev+1 WHERE id=1',(json.dumps(obj,ensure_ascii=False),))
        return {}
    if path=='/push-enable':
        check(valid(d))
        c.execute('DELETE FROM phone_subs WHERE endpoint=%s',(d['endpoint'],))
        c.execute('INSERT INTO phone_subs VALUES(%s,%s,%s,%s)',(d['endpoint'],uid,json.dumps(dict(endpoint=d['endpoint'],keys=d['keys'])),int(time.time())))
    elif path=='/push-disable':
        c.execute('DELETE FROM phone_subs WHERE uid=%s AND endpoint=%s',(uid,d['endpoint']))
    return {}
def deliver(connect):
    with connect() as c:
        jobs=c.execute("SELECT j.*,s.payload FROM phone_jobs j JOIN phone_subs s USING(endpoint) JOIN users u ON u.id=s.uid JOIN events e ON e.id=j.event WHERE u.active=1 AND e.uid=s.uid AND due<=%s ORDER BY due LIMIT 10",(int(time.time()),)).fetchall()
    for j in jobs:
        ep,idx=j['endpoint'],j['event']
        try:
            r=subprocess.run(['/opt/simba-tools/bin/node','push.cjs'],input=json.dumps(dict(sub=json.loads(j['payload']),id=idx)),text=True,capture_output=True,timeout=12)
            status=int(r.stdout.strip())
        except Exception:status=0
        with connect() as c:
            if status in (404,410):c.execute('DELETE FROM phone_subs WHERE endpoint=%s AND payload=%s',(ep,j['payload']))
            elif 200<=status<300 or j['attempts']>=4:c.execute('DELETE FROM phone_jobs WHERE endpoint=%s AND event=%s',(ep,idx))
            else:c.execute('UPDATE phone_jobs SET attempts=attempts+1,due=%s WHERE endpoint=%s AND event=%s',(int(time.time())+30*2**j['attempts'],ep,idx))
ready=threading.Event()
def worker(connect):
    while True:
        ready.clear()
        try:deliver(connect)
        except Exception as e:logging.warning('WebPush %s',type(e).__name__)
        ready.wait(5)
