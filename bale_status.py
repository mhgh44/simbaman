"""Durable, request-scoped Bale status messages."""
from contextlib import contextmanager
from contextvars import ContextVar
import time, secrets, logging

REVIEW = '⏳ در حال بررسی…'
VOICE = '⏳ در حال تبدیل صوت…'
PHOTO = '⏳ در حال استخراج متن تصویر…'
FAILED = 'ارسال پاسخ کامل نشد؛ دوباره امتحان کنید.'
UNCERTAIN = 'وضعیت ارسال پاسخ نامشخص است؛ لطفاً گفتگو را بررسی کنید.'
_current = ContextVar('bale_status_progress', default=None)

def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_bale_status(
        progress bigint PRIMARY KEY REFERENCES events(id) ON DELETE CASCADE,
        uid bigint NOT NULL, chat text NOT NULL, input_key text NOT NULL UNIQUE,
        kind text NOT NULL, desired text NOT NULL, sent_text text,
        final_event bigint REFERENCES events(id) ON DELETE SET NULL,
        deadline bigint NOT NULL, abandoned boolean NOT NULL DEFAULT false,
        edit_retry bigint NOT NULL DEFAULT 0, processed boolean NOT NULL DEFAULT false)""")
    c.execute("ALTER TABLE simba_bale_status ADD COLUMN IF NOT EXISTS processed boolean NOT NULL DEFAULT false")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_bale_status_reply(
        event bigint PRIMARY KEY REFERENCES events(id) ON DELETE CASCADE,
        progress bigint NOT NULL REFERENCES simba_bale_status(progress) ON DELETE CASCADE)""")
    c.execute("CREATE INDEX IF NOT EXISTS bale_status_reply_progress_idx ON simba_bale_status_reply(progress)")
    c.execute("CREATE INDEX IF NOT EXISTS bale_status_deadline_idx ON simba_bale_status(deadline) WHERE final_event IS NULL AND NOT abandoned")
    c.execute("ALTER TABLE simba_local_llm_queue ADD COLUMN IF NOT EXISTS bale_progress bigint")
    c.execute("CREATE INDEX IF NOT EXISTS llm_bale_progress_idx ON simba_local_llm_queue(bale_progress) WHERE bale_progress IS NOT NULL")

def key(up,msg,chat,kind='msg'):
    v=msg.get('message_id')
    if type(v) is int or isinstance(v,str) and v.isdigit():return f'{kind}:{chat}:{v}'
    v=up.get('update_id')
    if type(v) is int or isinstance(v,str) and v.isdigit():return f'update:{v}'
    return 'internal:'+secrets.token_hex(16)

def start(c,uid,chat,input_key,kind):
    import sync,user_enforce as ue
    from psycopg.types.json import Jsonb
    c.execute("SELECT pg_advisory_xact_lock(735126)")
    old=c.execute("SELECT progress,uid,chat,processed,abandoned,final_event FROM simba_bale_status WHERE input_key=%s",(input_key,)).fetchone()
    if old:
        return old['progress'] if old['uid']==uid and old['chat']==str(chat) and not old['processed'] and not old['abandoned'] and old['final_event'] is None and authorized(c,state(c,old['progress'])) else None
    if not same(c,uid,chat):return None
    guarded=ue.engaged(c,uid)
    text=REVIEW if guarded else {'voice':VOICE,'photo':PHOTO}.get(kind,REVIEW)
    p=sync.emit(c,uid,text,'bot',ephemeral=True)
    c.execute("INSERT INTO simba_bale_status(progress,uid,chat,input_key,kind,desired,deadline) VALUES(%s,%s,%s,%s,%s,%s,%s)",(p,uid,str(chat),input_key,kind,text,int(time.time())+600))
    if guarded:
        c.execute("INSERT INTO simba_guarded_reply(event,uid,refs) VALUES(%s,%s,%s)",(p,uid,Jsonb([])))
    return p

def same(c,uid,chat):
    return bool(c.execute("SELECT 1 FROM users u JOIN links l ON l.uid=u.id WHERE u.id=%s AND u.active=1 AND l.chat::text=%s",(uid,str(chat))).fetchone())

@contextmanager
def scope(uid,progress):
    token=_current.set((uid,progress))
    try:yield
    finally:_current.reset(token)

def current(uid):
    p=_current.get()
    return p[1] if p and p[0]==uid else None

def register(c,event,uid,progress,terminal=True):
    if progress is None:return
    r=c.execute("SELECT uid FROM simba_bale_status WHERE progress=%s AND NOT abandoned",(progress,)).fetchone()
    if not r or r['uid']!=uid:return
    c.execute("INSERT INTO simba_bale_status_reply(event,progress) VALUES(%s,%s) ON CONFLICT(event) DO NOTHING",(event,progress))
    if terminal:c.execute("UPDATE simba_bale_status SET final_event=%s WHERE progress=%s AND uid=%s",(event,progress,uid))

def state(c,event):
    return c.execute("""SELECT s.*,p.status AS progress_status,p.remote_id,p.remote_chat,p.dismissed,p.text AS initial_text,p.ts
        FROM simba_bale_status s JOIN events p ON p.id=s.progress
        WHERE s.progress=%s OR s.progress=(SELECT progress FROM simba_bale_status_reply WHERE event=%s)""",(event,event)).fetchone()

def authorized(c,r):
    a=c.execute("SELECT active FROM users WHERE id=%s FOR SHARE",(r['uid'],)).fetchone()
    if not a or a['active']!=1 or not same(c,r['uid'],r['chat']):return False
    cut=c.execute("SELECT event_id FROM simba_access_cutoff WHERE uid=%s",(r['uid'],)).fetchone()
    return not r['abandoned'] and not (cut and r['progress']<=cut['event_id'])

def open_request(c,progress,uid,chat):
    r=state(c,progress)
    if not r or r['uid']!=uid or r['chat']!=str(chat) or r['final_event'] is not None:return False
    if c.execute("SELECT 1 FROM simba_local_llm_queue WHERE bale_progress=%s",(progress,)).fetchone():return False
    if not authorized(c,r):
        c.execute("UPDATE simba_bale_status SET abandoned=true WHERE progress=%s",(progress,))
        return False
    return True

def phase(c,progress,text):
    c.execute("UPDATE simba_bale_status SET desired=%s,edit_retry=0 WHERE progress=%s AND NOT abandoned",(text,progress))
    c.execute("NOTIFY simba_delivery")

def edit(c,r,token,api,now):
    if not r or r['dismissed'] or r['progress_status']!='sent' or not r['remote_id'] or str(r['remote_chat'])!=r['chat'] or r['sent_text']==r['desired'] or r['edit_retry']>now:return
    if not authorized(c,r):return
    c.execute('SELECT id FROM events WHERE id=%s FOR UPDATE',(r['progress'],))
    r=state(c,r['progress'])
    if r['dismissed'] or r['sent_text']==r['desired'] or r['edit_retry']>now:return
    try:
        api(token,'editMessageText',chat_id=int(r['chat']),message_id=int(r['remote_id']),text=r['desired'])
        c.execute("UPDATE simba_bale_status SET sent_text=%s,edit_retry=0 WHERE progress=%s",(r['desired'],r['progress']))
    except Exception as e:
        logging.warning('Bale status edit: %s',type(e).__name__)
        c.execute("UPDATE simba_bale_status SET edit_retry=%s WHERE progress=%s",(now+60,r['progress']))

def sent(c,r,event,message_id=None):
    if not r:return
    if r['progress']==event:
        c.execute("UPDATE simba_bale_status SET sent_text=%s WHERE progress=%s",(r['initial_text'],event))
    elif r['final_event']==event:
        c.execute("UPDATE events SET dismissed=true,retry=0 WHERE id=%s AND uid=%s AND ephemeral",(r['progress'],r['uid']))
    c.execute("NOTIFY simba_delivery")

def failure(c,r,event,uncertain=False):
    if r and r['final_event']==event:
        phase(c,r['progress'],UNCERTAIN if uncertain else FAILED)

def recover_media(connect):
    # Recover an interrupted in-memory media job with a bounded safe answer.
    import sync,user_enforce as ue
    with connect() as c:
        rows=c.execute("""SELECT progress,uid,chat FROM simba_bale_status s
            WHERE kind IN ('voice','photo') AND final_event IS NULL AND NOT abandoned
            AND deadline<=%s AND NOT EXISTS(SELECT 1 FROM simba_local_llm_queue q WHERE q.bale_progress=s.progress)
            ORDER BY progress LIMIT 12""",(int(time.time()),)).fetchall()
        if not rows:return
        c.execute("SELECT pg_advisory_xact_lock(735126)")
        for r in rows:
            if not open_request(c,r['progress'],r['uid'],r['chat']):continue
            if ue.engaged(c,r['uid']):
                c.execute("UPDATE simba_bale_status SET abandoned=true WHERE progress=%s",(r['progress'],))
                continue
            with scope(r['uid'],r['progress']):
                sync.emit(c,r['uid'],'پردازش رسانه کامل نشد؛ دوباره بفرستید.','bot')
