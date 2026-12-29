"""Opt-in, server-admin allowlisted signed webhooks. Never invoked by unrelated workers."""
import os,stat,re,json,time,hmac,hashlib,ipaddress,socket,ssl,http.client,datetime,logging
from urllib.parse import urlsplit
from psycopg.types.json import Jsonb
MAX_BODY=32768
MAX_RESPONSE=65536
MAX_ATTEMPTS=4
SKEW=300
SLUG=re.compile(r'[a-zA-Z0-9_-]{1,64}\Z')
EVENT_ID=re.compile(r'[a-zA-Z0-9_-]{12,96}\Z')
SECRET_ENV=re.compile(r'SIMBA_AUT_HOOK_[A-Z0-9_]{1,64}\Z')
HOST=re.compile(r'(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z')
KEY=re.compile(r'[A-Za-z0-9_]{1,64}\Z')
class AuthError(PermissionError):pass
class ConflictError(ValueError):pass
class Retryable(Exception):pass
class Uncertain(Exception):pass
class Permanent(Exception):pass
def req(ok):
    if not ok:raise ValueError('invalid webhook configuration or payload')
def slug(s):
    req(isinstance(s,str) and SLUG.fullmatch(s));return s
def path_url(v):
    req(isinstance(v,str) and v.isascii() and len(v)<=2048 and v==v.strip() and not re.search(r'[\x00-\x20\x7f\\]',v))
    x=urlsplit(v);req(x.scheme=='https' and x.netloc and x.username is None and x.password is None and not x.fragment and x.port in (None,443))
    host=x.hostname;req(host and HOST.fullmatch(host) and host.lower() not in ('localhost','localhost.localdomain'))
    # No IP literals, credentials, percent-encoded host or alternate numeric forms.
    req(x.netloc.lower() in (host.lower(),host.lower()+':443'))
    path=(x.path or '/')+('?' + x.query if x.query else '')
    req(path.startswith('/') and not path.startswith('//'))
    return host.lower(),path
def schema(s):
    req(isinstance(s,dict) and len(s)<=32)
    for k,t in s.items():req(isinstance(k,str) and KEY.fullmatch(k) and t in ('text','integer','boolean','decimal','date'))
    return s
def check_payload(obj,s):
    req(isinstance(obj,dict) and set(obj)==set(s))
    for k,v in obj.items():
        t=s[k]
        if t=='text':req(isinstance(v,str) and len(v)<=2000)
        elif t=='integer':req(type(v) is int and -2**53<v<2**53)
        elif t=='boolean':req(type(v) is bool)
        elif t=='date':req(isinstance(v,str) and datetime.date.fromisoformat(v).isoformat()==v)
        elif t=='decimal':req(isinstance(v,str) and re.fullmatch(r'-?[0-9]{1,24}(?:\.[0-9]{1,12})?',v))
    raw=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    req(len(raw)<=MAX_BODY)
    return raw
def unique_json(raw):
    def pairs(xs):
        out={}
        for k,v in xs:
            if k in out:raise ValueError('duplicate key')
            out[k]=v
        return out
    req(isinstance(raw,bytes) and 0<len(raw)<=MAX_BODY)
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError()))
def secret(name):
    if not isinstance(name,str) or not SECRET_ENV.fullmatch(name):raise AuthError()
    v=os.getenv(name)
    if not v or not 32<=len(v)<=256:raise AuthError()
    return v.encode()
def signed(key,stamp,event,body):
    return hmac.new(key,str(stamp).encode()+b'.'+event.encode()+b'.'+body,hashlib.sha256).hexdigest()
def validate_config(cfg):
    req(isinstance(cfg,dict) and set(cfg)<={'incoming','outgoing'})
    for direction in ('incoming','outgoing'):
        table=cfg.get(direction,{})
        req(isinstance(table,dict) and len(table)<=100)
        for name,item in table.items():
            slug(name);req(isinstance(item,dict))
            base={'owner','project','secret_env','schema'}
            allowed=base|({'rule'} if direction=='incoming' else {'url','idempotent'})
            req(set(item)==allowed and type(item['owner']) is int and item['owner']>0 and type(item['project']) is int and item['project']>0)
            req(isinstance(item['secret_env'],str) and SECRET_ENV.fullmatch(item['secret_env']))
            schema(item['schema'])
            if direction=='incoming':slug(item['rule'])
            else:path_url(item['url']);req(type(item['idempotent']) is bool)
    return cfg
def config():
    p=os.getenv('SIMBA_AUT_WEBHOOK_CONFIG')
    if not p:return {'incoming':{},'outgoing':{}}
    req(os.path.isabs(p))
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        req(stat.S_ISREG(st.st_mode) and st.st_uid==0 and not(st.st_mode&0o027) and st.st_size<=131072)
        raw=os.read(fd,131073);req(len(raw)<=131072)
    finally:os.close(fd)
    return validate_config(json.loads(raw))
def target_item(name,kind,cfg=None):
    slug(name)
    item=(config() if cfg is None else cfg).get(kind,{}).get(name)
    if not item:raise AuthError()
    return item
def bound(item,owner,project):
    if (item['owner'],item['project'])!=(owner,project):raise AuthError()
def fingerprint(item):
    # Config is server-admin controlled. No secret value enters this hash.
    return hashlib.sha256(json.dumps(item,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def ensure(c):
    c.execute("""
    CREATE TABLE IF NOT EXISTS aut_hook_received(endpoint text,event_key text,digest text,
      rule text NOT NULL,version int NOT NULL,received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(endpoint,event_key));
    CREATE INDEX IF NOT EXISTS aut_hook_received_rate ON aut_hook_received(endpoint,received_at DESC);
    CREATE TABLE IF NOT EXISTS aut_hook_outbox(id text PRIMARY KEY,run text REFERENCES aut_runs(id),
      step int NOT NULL,target text NOT NULL,config_digest text NOT NULL,payload jsonb NOT NULL,
      status text NOT NULL DEFAULT 'pending',attempt int NOT NULL DEFAULT 0,
      due timestamptz NOT NULL DEFAULT clock_timestamp(),last_attempt timestamptz,
      created_at timestamptz NOT NULL DEFAULT clock_timestamp(),error text,
      UNIQUE(run,step));
    CREATE INDEX IF NOT EXISTS aut_hook_ready ON aut_hook_outbox(due) WHERE status IN ('pending','retry');
    """)
def authenticate(endpoint,headers,raw,cfg=None,now=None):
    try:
        item=target_item(endpoint,'incoming',cfg)
        stamp=headers.get('X-Simba-Timestamp','');event=headers.get('X-Simba-Event-ID','');sig=headers.get('X-Simba-Signature','')
        if not (re.fullmatch(r'[0-9]{10}',stamp) and EVENT_ID.fullmatch(event) and re.fullmatch(r'sha256=[0-9a-f]{64}',sig)):raise AuthError()
        now=int(time.time()) if now is None else now
        if abs(now-int(stamp))>SKEW:raise AuthError()
        expected='sha256='+signed(secret(item['secret_env']),stamp,event,raw)
        if not hmac.compare_digest(sig,expected):raise AuthError()
    except (ValueError,TypeError,OSError):raise AuthError()
    payload=unique_json(raw);check_payload(payload,item['schema'])
    return item,event,hmac.new(secret(item["secret_env"]),b"simba:payload-digest:"+raw,hashlib.sha256).hexdigest()
def incoming(c,endpoint,headers,raw,cfg=None,now=None):
    import automation_engine as engine
    item,event,digest=authenticate(endpoint,headers,raw,cfg,now)
    # Serialize same endpoint replay/rate limit; do not retain raw body.
    c.execute('SELECT pg_advisory_xact_lock(hashtext(%s)::bigint)',('aut_hook:'+endpoint,))
    old=c.execute('SELECT digest FROM aut_hook_received WHERE endpoint=%s AND event_key=%s',(endpoint,event)).fetchone()
    if old:
        if not hmac.compare_digest(old['digest'],digest):raise ConflictError()
        return {'accepted':True,'replayed':True}
    n=c.execute("SELECT count(*) n FROM aut_hook_received WHERE endpoint=%s AND received_at>clock_timestamp()-interval '1 minute'",(endpoint,)).fetchone()['n']
    if n>=60:raise Permanent('rate_limit')
    r=c.execute('SELECT * FROM aut_rules WHERE id=%s FOR SHARE',(item['rule'],)).fetchone()
    if not r or not r['active'] or r['archived']:raise AuthError()
    bound(item,r['owner'],r['project'])
    d=engine.define(c,r)
    if d.get('trigger')!='webhook' or d.get('endpoint')!=endpoint or not engine.project_ok(c,r['owner'],r['project']):raise AuthError()
    # Full rule ACL, not merely project membership.
    import user_access as ua
    if not ua.allowed(c,r['owner'],'automation',r['id'],action='execute',project=r['project'],base_allowed=True):raise AuthError()
    if not engine.enqueue(c,r,'hook:'+endpoint+':'+event):raise ConflictError()
    c.execute('INSERT INTO aut_hook_received(endpoint,event_key,digest,rule,version) VALUES(%s,%s,%s,%s,%s)',(endpoint,event,digest,r['id'],r['version']))
    return {'accepted':True,'replayed':False}
def validate_action(a):
    req(set(a)=={'type','target','payload'});slug(a['target'])
    req(isinstance(a['payload'],dict) and len(a['payload'])<=32)
    raw=json.dumps(a['payload'],ensure_ascii=False,allow_nan=False).encode()
    req(len(raw)<=MAX_BODY)
    for k,v in a['payload'].items():req(isinstance(k,str) and KEY.fullmatch(k) and type(v) in (str,int,bool) and (not isinstance(v,str) or len(v)<=2000))
def preflight(c,u,p,act,cfg=None):
    item=target_item(act['target'],'outgoing',cfg);bound(item,u['id'],p)
    check_payload(act['payload'],item['schema'])
    secret(item['secret_env'])
    return {'action':'webhook.send','target':act['target'],'recipient':'configured_endpoint','requires_approval':True}
def queue(c,u,r,act,cfg=None):
    preflight(c,u,r['project'],act,cfg)
    # A branch that bypassed approval cannot send.
    prev=c.execute("SELECT action,status FROM aut_steps WHERE run=%s AND idx=%s",(r['id'],r['cursor']-1)).fetchone()
    if not prev or prev['action']!='approval' or prev['status']!='done':raise PermissionError()
    item=target_item(act['target'],'outgoing',cfg)
    oid=hashlib.sha256((r['id']+':'+str(r['cursor'])).encode()).hexdigest()
    c.execute("""INSERT INTO aut_hook_outbox(id,run,step,target,config_digest,payload)
       VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(run,step) DO NOTHING""",
       (oid,r['id'],r['cursor'],act['target'],fingerprint(item),Jsonb(act['payload'])))
    return oid
import threading
_dns_lock=threading.Lock()
def bounded_getaddrinfo(host,port):
    if not _dns_lock.acquire(False):raise Retryable()
    answer=[]
    def lookup():
        try:answer.append(socket.getaddrinfo(host,port,type=socket.SOCK_STREAM))
        except OSError:answer.append(None)
        finally:_dns_lock.release()
    t=threading.Thread(target=lookup,daemon=True);t.start();t.join(3)
    if not answer or not answer[0]:raise Retryable()
    return answer[0]
def resolve_public(host,resolver=bounded_getaddrinfo):
    try:answers=resolver(host,443)
    except OSError:raise Retryable()
    out=[]
    for a in answers:
        iptext=a[4][0]
        if '%' in iptext:raise Permanent('unsafe_destination')
        ip=ipaddress.ip_address(iptext)
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:raise Permanent('unsafe_destination')
        if isinstance(ip,ipaddress.IPv6Address) and (ip.ipv4_mapped or ip.sixtofour or ip.teredo):raise Permanent('unsafe_destination')
        if isinstance(ip,ipaddress.IPv6Address):
            if ip in ipaddress.ip_network("64:ff9b::/96") or ip in ipaddress.ip_network("64:ff9b:1::/48"):raise Permanent("unsafe_destination")
            continue
        out.append(str(ip))
    if not out:raise Permanent("public_ipv4_required")
    return sorted(set(out))
class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,ip):
        super().__init__(host,443,timeout=5,context=ssl.create_default_context())
        self.ip=ip
    def connect(self):
        raw=socket.create_connection((self.ip,443),timeout=self.timeout)
        try:self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except Exception:raw.close();raise
def transport(item,oid,raw,*,resolver=bounded_getaddrinfo,connection_cls=PinnedHTTPS,recheck=lambda:None):
    host,path=path_url(item['url']);ips=resolve_public(host,resolver)
    # Exact validated IP pinned for TLS connection; never re-resolve host.
    conn=connection_cls(host,ips[0])
    stamp=int(time.time());signature=signed(secret(item['secret_env']),stamp,oid,raw)
    headers={'Content-Type':'application/json','Idempotency-Key':oid,
             'X-Simba-Event-ID':oid,'X-Simba-Timestamp':str(stamp),'X-Simba-Signature':'sha256='+signature,
             'User-Agent':'SIMBA-Automation/1','Accept':'application/json'}
    timer=None
    try:
        try:conn.connect()
        except (OSError,ssl.SSLError,http.client.HTTPException):raise Retryable()
        recheck()
        def abort():
            try:
                if conn.sock:conn.sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass
            conn.close()
        timer=threading.Timer(8,abort);timer.daemon=True;timer.start()
        try:
            conn.request('POST',path,body=raw,headers=headers)
            response=conn.getresponse();code=int(response.status)
        except (OSError,ssl.SSLError,http.client.HTTPException):raise (Retryable() if item['idempotent'] else Uncertain())
        # Response body is never requested or persisted; status headers only.
        if 200<=code<300:return
        if code==429 or 500<=code<600:raise (Retryable() if item['idempotent'] else Uncertain())
        # No redirect following; 3xx/4xx are permanent failures.
        raise Permanent('rejected')
    finally:
        if timer:timer.cancel()
        conn.close()
def claim(c):
    # A worker crash after marking sending may already have transmitted. Never
    # automatically replay an ambiguous attempt (even if target is idempotent).
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    for lost in c.execute("UPDATE aut_hook_outbox SET status='uncertain',error='interrupted' WHERE status='sending' AND last_attempt<clock_timestamp()-interval '2 minutes' RETURNING run,step").fetchall():update_run(c,lost,'uncertain')
    row=c.execute("""SELECT * FROM aut_hook_outbox WHERE status IN ('pending','retry') AND due<=clock_timestamp()
      ORDER BY due,id LIMIT 1 FOR UPDATE SKIP LOCKED""").fetchone()
    if not row:return None
    return c.execute("UPDATE aut_hook_outbox SET status='sending',attempt=attempt+1,last_attempt=clock_timestamp(),error=NULL WHERE id=%s RETURNING *",(row['id'],)).fetchone()
def authorized_send(c,row,cfg=None):
    import automation_engine as engine,user_access as ua
    r=c.execute("""SELECT x.rule,x.version,x.task,x.subject_kind,x.subject_id,x.subject_scope,x.field,x.status run_status,x.cursor,a.owner,a.project,a.active,a.archived,a.version current_version
       FROM aut_runs x JOIN aut_rules a ON a.id=x.rule WHERE x.id=%s""",(row['run'],)).fetchone()
    if not r or not r['active'] or r['archived'] or r['version']!=r['current_version'] or r['run_status']!='delivery_wait' or r['cursor']!=row['step']:raise PermissionError()
    u=ua.actor(c,r['owner'])
    if not engine.project_ok(c,u,r['project']) or not ua.allowed(c,u,'automation',r['rule'],action='execute',project=r['project'],base_allowed=True):raise PermissionError()
    if r['task'] and not engine.task_ok(c,u,r['task'],r['project'],'view'):raise PermissionError()
    import automation_adapters
    automation_adapters.subject_allowed(c,u,r['project'],r['subject_kind'],r['subject_id'],r['subject_scope'],r['field'])
    if not c.execute("SELECT 1 FROM aut_steps WHERE run=%s AND idx=%s AND action='approval' AND status='done'",(row['run'],row['step']-1)).fetchone():raise PermissionError()
    try:item=target_item(row['target'],'outgoing',cfg);bound(item,u['id'],r['project'])
    except (ValueError,OSError):raise PermissionError()
    if not hmac.compare_digest(row['config_digest'],fingerprint(item)):raise PermissionError()
    raw=check_payload(row['payload'],item['schema'])
    secret(item['secret_env'])
    return item,raw
def finish(c,row,status,error=None):
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    if status=='retry' and row['attempt']>=MAX_ATTEMPTS:status='failed'
    delay=15*2**max(0,row['attempt']-1)
    changed=c.execute("""UPDATE aut_hook_outbox SET status=%s,error=%s,due=clock_timestamp()+(%s*interval '1 second')
      WHERE id=%s AND status='sending' AND attempt=%s""",(status,error,delay if status=='retry' else 0,row['id'],row['attempt'])).rowcount
    if changed:update_run(c,row,status)
def dispatch_once(connect,*,cfg=None,send=transport,enabled=False):
    if not enabled:return False
    with connect() as c:row=claim(c)
    if not row:return False
    status='failed';error='delivery_failed'
    try:
        with connect() as c:item,raw=authorized_send(c,row,cfg)
        def recheck():
            with connect() as c:
                f=c.execute('SELECT status,attempt FROM aut_hook_outbox WHERE id=%s',(row['id'],)).fetchone()
                if not f or f['status']!='sending' or f['attempt']!=row['attempt']:raise PermissionError()
                authorized_send(c,row,cfg)
        send(item,row['id'],raw,recheck=recheck)
        status='accepted';error=None
    except PermissionError:status='cancelled';error='permission_or_configuration_changed'
    except Retryable:status='retry';error='retryable'
    except Uncertain:status='uncertain';error='delivery_uncertain'
    except Permanent:status='failed';error='destination_rejected'
    except Exception:status='uncertain';error='delivery_uncertain'
    with connect() as c:finish(c,row,status,error)
    return True
def worker(connect):
    while True:
        try:
            if not dispatch_once(connect,enabled=os.getenv('SIMBA_AUT_WEBHOOK_IO')=='1'):time.sleep(5)
        except Exception:
            # No endpoint URL, body, signing key or response is logged.
            logging.warning('automation webhook worker deferred');time.sleep(10)
def activation(r,d,cfg=None):
    if d.get('trigger')=='webhook':
        item=target_item(d['endpoint'],'incoming',cfg);bound(item,r['owner'],r['project'])
        if item['rule']!=r['id']:raise PermissionError()
        secret(item['secret_env'])
    for a in d['actions']:
        if a['type']=='webhook.send':
            if os.getenv('SIMBA_AUT_WEBHOOK_IO')!='1':raise PermissionError()
            preflight(None,{'id':r['owner']},r['project'],a,cfg)
def cancel_pending(c,rid):
    c.execute("""UPDATE aut_hook_outbox SET status='cancelled',error='rule_disabled'
      WHERE status IN ('pending','retry') AND run IN (SELECT id FROM aut_runs WHERE rule=%s AND status='cancelled')""",(rid,))
def retry_delivery(c,u,r,run,cfg=None):
    if os.getenv('SIMBA_AUT_WEBHOOK_IO')!='1' or run['status']!='failed':raise PermissionError()
    row=c.execute('SELECT * FROM aut_hook_outbox WHERE run=%s AND step=%s FOR UPDATE',(run['id'],run['cursor'])).fetchone()
    if not row or row['status'] not in ('failed','uncertain'):raise PermissionError()
    try:item=target_item(row['target'],'outgoing',cfg);bound(item,u['id'],r['project'])
    except (ValueError,OSError):raise PermissionError()
    if row['config_digest']!=fingerprint(item) or (not item['idempotent'] and row['error']!='retryable'):raise PermissionError()
    # Explicit UI confirmation, same outbox ID/idempotency key and payload.
    c.execute("UPDATE aut_hook_outbox SET status='pending',attempt=0,due=clock_timestamp(),error=NULL WHERE id=%s",(row['id'],))
    c.execute("UPDATE aut_steps SET status='queued',at=clock_timestamp() WHERE run=%s AND idx=%s",(run['id'],run['cursor']))
    c.execute("UPDATE aut_runs SET status='delivery_wait',error=NULL,finished_at=NULL WHERE id=%s",(run['id'],))
def update_run(c,row,status):
    if status=='accepted':
        c.execute("UPDATE aut_steps SET status='done',at=clock_timestamp() WHERE run=%s AND idx=%s",(row['run'],row['step']))
        c.execute("""UPDATE aut_runs SET cursor=cursor+1,status='queued',due=clock_timestamp(),attempt=0,error=NULL
         WHERE id=%s AND cursor=%s AND status='delivery_wait'""",(row['run'],row['step']))
    elif status in ('failed','uncertain','cancelled'):
        c.execute("UPDATE aut_steps SET status=%s,at=clock_timestamp() WHERE run=%s AND idx=%s",(status,row['run'],row['step']))
        c.execute("""UPDATE aut_runs SET status='failed',finished_at=clock_timestamp(),error=%s
         WHERE id=%s AND cursor=%s AND status='delivery_wait'""",('webhook_'+status,row['run'],row['step']))
def route_http(h,connect,path):
    """Dedicated POST-only signed endpoint. No session, no trust in Origin."""
    m=re.fullmatch(r'/automation-webhook/([A-Za-z0-9_-]{1,64})',path)
    if not m or h.command!='POST':return h.send(None,404)
    try:
        # Framing ambiguity and chunked requests rejected before reading body.
        hs=h.headers
        if hs.get('Transfer-Encoding') or len(hs.get_all('Content-Length',[]))!=1:raise AuthError()
        for header in ('Content-Type','X-Simba-Timestamp','X-Simba-Event-ID','X-Simba-Signature'):
            if len(hs.get_all(header,[]))!=1:raise AuthError()
        if hs.get('Content-Type','').split(';',1)[0].strip().lower()!='application/json':raise AuthError()
        size=hs.get('Content-Length','')
        if not re.fullmatch(r'[0-9]{1,6}',size) or not 1<=int(size)<=MAX_BODY:return h.send(None,413)
        # Prevent slow body read from indefinitely tying up a request thread.
        h.connection.settimeout(8)
        def stop_read():
            try:h.connection.shutdown(socket.SHUT_RD)
            except OSError:pass
        timer=threading.Timer(8,stop_read);timer.daemon=True;timer.start()
        try:raw=h.rfile.read(int(size))
        finally:timer.cancel()
        if len(raw)!=int(size):raise AuthError()
        with connect() as c:result=incoming(c,m.group(1),hs,raw)
        return h.send(result,200 if result['replayed'] else 202)
    except AuthError:return h.send(None,401)
    except ConflictError:return h.send(None,409)
    except Permanent:return h.send(None,429)
    except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError):return h.send(None,400)
    except (OSError,socket.timeout):return h.send(None,408)
def metadata(c,u):
    import automation_engine as engine
    result={'incoming':[],'outgoing':[],'io_enabled':os.getenv('SIMBA_AUT_WEBHOOK_IO')=='1'}
    try:cfg=config()
    except (ValueError,OSError):return result
    for direction in ('incoming','outgoing'):
        for name,item in cfg.get(direction,{}).items():
            if item['owner']!=u['id'] or not engine.project_ok(c,u,item['project']):continue
            data={'id':name,'project':item['project'],'schema':item['schema']}
            if direction=='incoming':data['rule']=item['rule']
            else:data['idempotent']=item['idempotent']
            result[direction].append(data)
    return result
