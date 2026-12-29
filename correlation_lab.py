"""Owner-enrolled synthetic Bale lab. MOCK ONLY; never calls GPT/task tools."""
import hashlib,hmac,json,re,unicodedata,uuid,time,logging
PREFIX='SIMBA-REPLY/1 '
CMD=re.compile(r'^/lab(?:\s+|$)',re.I)
MAX_USERS=15
MAX_TEXT=500

def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_lab_members(uid bigint PRIMARY KEY,enabled boolean NOT NULL DEFAULT false,changed_by bigint NOT NULL,changed_at timestamptz NOT NULL DEFAULT now())""")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_lab_events(request_id text PRIMARY KEY,uid bigint NOT NULL,header text NOT NULL,channel text NOT NULL CHECK(channel IN ('bale','web')),ts timestamptz NOT NULL DEFAULT now(),status text NOT NULL CHECK(status IN ('queued','routed','blocked')),input_sha text NOT NULL,batch_id text,event_id bigint)""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_lab_events_recent ON simba_lab_events(ts DESC)")
    c.execute("CREATE INDEX IF NOT EXISTS simba_lab_events_queue ON simba_lab_events(ts) WHERE status='queued'")

    c.execute("""CREATE SEQUENCE IF NOT EXISTS simba_lab_fifo_seq;
      ALTER TABLE simba_lab_events ADD COLUMN IF NOT EXISTS fifo_seq bigint;
      ALTER TABLE simba_lab_events ALTER COLUMN fifo_seq SET DEFAULT nextval('simba_lab_fifo_seq');
      WITH ranked AS(SELECT request_id,row_number() OVER(ORDER BY ts,request_id) n FROM simba_lab_events WHERE fifo_seq IS NULL),
        base AS(SELECT COALESCE(max(fifo_seq),0) n FROM simba_lab_events)
      UPDATE simba_lab_events e SET fifo_seq=base.n+ranked.n FROM ranked,base WHERE e.request_id=ranked.request_id;
      SELECT setval('simba_lab_fifo_seq',greatest((SELECT last_value FROM simba_lab_fifo_seq),
        COALESCE((SELECT max(fifo_seq) FROM simba_lab_events),1)),true);
      ALTER TABLE simba_lab_events ALTER COLUMN fifo_seq SET NOT NULL;
      CREATE UNIQUE INDEX IF NOT EXISTS simba_lab_fifo_unique ON simba_lab_events(fifo_seq);
      CREATE TABLE IF NOT EXISTS simba_lab_settings(id integer PRIMARY KEY CHECK(id=1),mode text NOT NULL CHECK(mode IN ('batch','serial')));
      INSERT INTO simba_lab_settings(id,mode) SELECT 1,CASE WHEN EXISTS(SELECT 1 FROM simba_lab_events WHERE status='queued') THEN 'batch' ELSE 'serial' END ON CONFLICT(id) DO NOTHING;
    """)

def _queue_lock(c):
    c.execute("SELECT pg_advisory_xact_lock(hashtextextended('simba-mock-lab-fifo',0))")
def _mode(c):
    return c.execute('SELECT mode FROM simba_lab_settings WHERE id=1').fetchone()['mode']
def set_mode(c,u,mode):
    _owner(c,u)
    if mode not in ('batch','serial'):raise ValueError('حالت آزمایش نامعتبر است.')
    _queue_lock(c)
    if c.execute("SELECT 1 FROM simba_lab_events WHERE status='queued' LIMIT 1").fetchone():raise ValueError('ابتدا منتظر پایان صف آزمایش بمانید.')
    c.execute('UPDATE simba_lab_settings SET mode=%s WHERE id=1',(mode,))
    return dict(test_only=True,provider='mock',mode=mode)

def _owner(c,u):
    if not isinstance(u,dict) or type(u.get('id')) is not int or not c.execute("SELECT id FROM users WHERE id=%s AND active=1 AND role='owner'",(u['id'],)).fetchone():raise PermissionError('فقط مالک سامانه.')
    return u['id']

def owner_state(c,u):
    _owner(c,u)
    members=[dict(r) for r in c.execute("""SELECT u.id,u.name,u.role,COALESCE(m.enabled,false) AND u.role<>'guest' AS enabled
        FROM users u LEFT JOIN simba_lab_members m ON m.uid=u.id WHERE u.active=1 ORDER BY u.id""")]
    events=[dict(r) for r in c.execute("""SELECT l.request_id,l.uid,l.header,l.channel,extract(epoch from l.ts)::bigint AS ts,l.status,l.batch_id,e.status AS delivery_status
        FROM simba_lab_events l LEFT JOIN events e ON e.id=l.event_id ORDER BY l.ts DESC,l.request_id DESC LIMIT 50""")]
    return {'test_only':True,'provider':'mock','mode':_mode(c),'max_users':MAX_USERS,'members':members,'events':events}

def set_member(c,u,uid,enabled):
    actor=_owner(c,u)
    if type(uid) is not int or uid<=0 or type(enabled) is not bool:raise ValueError('شناسه یا وضعیت نامعتبر است.')
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    _queue_lock(c)
    target=c.execute("SELECT id FROM users WHERE id=%s AND active=1 AND role<>'guest' FOR SHARE",(uid,)).fetchone()
    current=c.execute('SELECT enabled FROM simba_lab_members WHERE uid=%s',(uid,)).fetchone()
    if enabled and not target:raise ValueError('فقط حساب فعال غیرمهمان.')
    if not target and not enabled and not current:raise ValueError('حساب آزمایشی یافت نشد.')
    if enabled and not (current and current['enabled']):
        n=c.execute("SELECT count(*) AS n FROM simba_lab_members m JOIN users u ON u.id=m.uid WHERE m.enabled AND u.active=1 AND u.role<>'guest'").fetchone()['n']
        if n>=MAX_USERS:raise ValueError('سقف ۱۵ حساب آزمایشی پر شده است.')
    c.execute("""INSERT INTO simba_lab_members(uid,enabled,changed_by) VALUES(%s,%s,%s)
        ON CONFLICT(uid) DO UPDATE SET enabled=excluded.enabled,changed_by=excluded.changed_by,changed_at=now()""",(uid,enabled,actor))
    return {'id':uid,'enabled':enabled,'test_only':True}

def _name(value):
    s=unicodedata.normalize('NFC',str(value or ''))
    s=''.join(' ' if c.isspace() else c for c in s if c.isspace() or unicodedata.category(c)[0]!='C' or c in ('\u200c','\u200d'))
    return ' '.join(s.split())[:120]

def make_header(rid,uid,name,channel):
    if not re.fullmatch(r'lab_[0-9a-f]{32}',rid) or type(uid) is not int or uid<=0 or channel not in ('bale','web'):raise ValueError('invalid verified metadata')
    return PREFIX+json.dumps({'request_id':rid,'sender_id':str(uid),'sender_name':_name(name),'channel':channel},ensure_ascii=False,separators=(',',':'))

def mock_response(header,digest):
    return header+'\n'+'پاسخ شبیه‌سازی‌شده • نشان پیام: '+digest[:12]+'\nهیچ مدل خارجی یا عملیات واقعی فراخوانی نشد.'

def strip_reply(expected,response):
    if not isinstance(response,str) or '\r' in response:raise ValueError('invalid mock response')
    first,sep,body=response.partition('\n')
    if not sep or not body or PREFIX in body or not hmac.compare_digest(first.encode(),expected.encode()):raise ValueError('mock header mismatch')
    return body

def handle(c,uid,text,channel,automatic=False):
    if not isinstance(text,str):return None
    explicit=bool(CMD.match(text))
    if not explicit and not automatic:return None
    if type(uid) is not int or uid<=0 or channel not in ('bale','web'):raise PermissionError()
    _queue_lock(c)
    user=c.execute("""SELECT u.id,u.name FROM users u JOIN simba_lab_members m ON m.uid=u.id
        WHERE u.id=%s AND u.active=1 AND u.role<>'guest' AND m.enabled FOR SHARE OF u,m""",(uid,)).fetchone()
    if not user:return 'آزمایش شبیه‌سازی برای این حساب فعال نیست. مالک سیمبا می‌تواند آن را فعال کند.' if explicit else None
    msg=(CMD.sub('',text,count=1) if explicit else text).strip()
    if not msg or len(msg)>MAX_TEXT:return 'برای آزمون شبیه‌سازی، متن یا ویس کوتاه ۱ تا ۵۰۰ نویسه‌ای بفرستید.'
    serial=_mode(c)=='serial'
    waiting=serial and bool(c.execute("SELECT 1 FROM simba_lab_events WHERE status='queued' LIMIT 1").fetchone())
    n=c.execute("SELECT count(*) AS n FROM simba_lab_events WHERE uid=%s AND ts>now()-interval '1 minute'",(uid,)).fetchone()['n']
    if n>=15:return 'سقف ایمنی آزمایش برای یک دقیقه پر شد؛ کمی بعد دوباره تلاش کنید.'
    rid='lab_'+uuid.uuid4().hex;header=make_header(rid,user['id'],user['name'],channel);digest=hashlib.sha256(msg.encode()).hexdigest()
    c.execute("INSERT INTO simba_lab_events(request_id,uid,header,channel,status,input_sha) VALUES(%s,%s,%s,%s,'queued',%s)",(rid,uid,header,channel,digest))
    c.execute('NOTIFY simba_lab_queue')
    return ('🧪 در صف بررسی آزمایشی؛ درخواست قبلی آزمایش در حال پردازش است. شناسه: ' if waiting else '🧪 درخواست آزمایشی در صف قرار گرفت. شناسه: ')+rid[-8:]+' · مدل شبیه‌سازی‌شده'

def flush(c,emit):
    _queue_lock(c);serial=_mode(c)=='serial'
    rows=[dict(r) for r in c.execute("""SELECT request_id,uid,header,channel,input_sha FROM simba_lab_events
        WHERE status='queued' ORDER BY fifo_seq LIMIT %s FOR UPDATE""",(1 if serial else 15,))]
    if not rows:return 0
    batch=('serial_' if serial else 'batch_')+uuid.uuid4().hex
    # Mock-only: serial processes one; batch retains out-of-order correlation test.
    replies=[(r['request_id'],mock_response(r['header'],r['input_sha'])) for r in reversed(rows)]
    byid={r['request_id']:r for r in rows}
    for rid,response in replies:
        r=byid[rid];event_id=None
        current=c.execute("""SELECT u.name FROM users u JOIN simba_lab_members m ON m.uid=u.id
            WHERE u.id=%s AND u.active=1 AND u.role<>'guest' AND m.enabled FOR SHARE OF u,m""",(r['uid'],)).fetchone()
        try:
            if not current:raise ValueError('revoked')
            body=strip_reply(r['header'],response)
            event_id=emit(c,r['uid'],'🧪 '+body+'\nکاربر آزمایشی: '+_name(current['name'])+'\nشناسه: '+rid[-8:]+(' · نوبت: ' if serial else ' · بسته: ')+batch[-8:],'bot')
            status='routed'
        except ValueError:status='blocked'
        c.execute('UPDATE simba_lab_events SET status=%s,batch_id=%s,event_id=%s WHERE request_id=%s AND status=%s',(status,batch,event_id,rid,'queued'))
    return len(rows)

def worker(connect,emit):
    while True:
        try:
            with connect() as listener:
                listener.autocommit=True;listener.execute('LISTEN simba_lab_queue')
                def drain():
                    while True:
                        with connect() as c:n=flush(c,emit)
                        if not n:return
                drain()
                for _ in listener.notifies():
                    time.sleep(1.5)
                    drain()
        except Exception as e:
            logging.warning('Correlation lab: %s',type(e).__name__)
            time.sleep(5)
