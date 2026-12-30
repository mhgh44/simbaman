"""Authenticated browser voice: local Vosk; recording stored for its owner only."""
import base64,binascii,json,threading,time,hashlib,re,secrets
import bridge,voice_core,sync,team_ai
_local_voice_gate=threading.Lock()
_local_voice_recent={}
_LOCAL_READ_ONLY={'کارهای من','امروز','فردا','عقب افتاده','فوری ها','خلاصه','گزارش پروژه ها','یادآوری ها','راهنما'}

def reserve_local_voice(uid):
    with _local_voice_gate:
        now=time.monotonic()
        for key,times in list(_local_voice_recent.items()):
            fresh=[t for t in times if now-t<3600]
            if fresh:_local_voice_recent[key]=fresh
            else:_local_voice_recent.pop(key,None)
        times=_local_voice_recent.setdefault(uid,[])
        if len(times)>=20:return False
        times.append(now)
        return True

def ensure(c):
    c.execute('CREATE TABLE IF NOT EXISTS web_voice_audio(event BIGINT PRIMARY KEY REFERENCES events(id) ON DELETE CASCADE,mime TEXT NOT NULL,body BYTEA NOT NULL)')
    c.execute('ALTER TABLE web_voice_audio ADD COLUMN IF NOT EXISTS duration DOUBLE PRECISION')
    c.execute('ALTER TABLE web_voice_audio ADD COLUMN IF NOT EXISTS waveform SMALLINT[]')
    c.execute("""CREATE TABLE IF NOT EXISTS web_voice_request (
      uid BIGINT NOT NULL, request_id TEXT NOT NULL, digest TEXT NOT NULL,
      event BIGINT REFERENCES events(id) ON DELETE SET NULL, state TEXT NOT NULL CHECK(state IN ('pending','failed','done')), lease TEXT, updated BIGINT NOT NULL, PRIMARY KEY(uid,request_id))""")
    c.execute('CREATE UNIQUE INDEX IF NOT EXISTS web_voice_request_event_idx ON web_voice_request(event) WHERE event IS NOT NULL')

def get(c,uid,eid):
    return c.execute("SELECT a.mime,a.body FROM web_voice_audio a JOIN events e ON e.id=a.event WHERE a.event=%s AND e.uid=%s AND e.side='web' AND NOT e.dismissed",(eid,uid)).fetchone()

def handle(c,u,d):
    def error(text,status=400):return dict(error=text),status
    uid=u['id']
    keys=set(d); request=d.get('request_id')
    if keys not in ({'audio'},{'audio','waveform'},{'audio','request_id','owner_uid'},{'audio','waveform','request_id','owner_uid'}) or not isinstance(d['audio'],str) or not 1<=len(d['audio'])<=27962028:return error('فایل صوتی معتبر تا ۲۰ مگابایت انتخاب کنید.')
    if 'request_id' in keys and (not isinstance(request,str) or not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',request) or type(d.get('owner_uid')) is not int or d['owner_uid']!=uid):return error('حساب یا شناسه ارسال معتبر نیست.',403)
    wave=d.get('waveform',[])
    if not isinstance(wave,list) or len(wave)>48 or any(type(v)!=int or not 0<=v<=100 for v in wave):return error('موج صوت نامعتبر است.')
    try:
        raw,mime=voice_core.audio_bytes(base64.b64decode(d['audio'],validate=True))
    except (ValueError,binascii.Error,voice_core.VoiceError):return error('فرمت یا حجم فایل صوتی قابل پردازش نیست.')
    digest=hashlib.sha256(raw+b'\0'+json.dumps(wave,separators=(',',':')).encode()).hexdigest()
    lease=secrets.token_hex(16) if request else None
    if request:
        now=int(time.time())
        inserted=c.execute("INSERT INTO web_voice_request(uid,request_id,digest,state,lease,updated) VALUES(%s,%s,%s,'pending',%s,%s) ON CONFLICT DO NOTHING RETURNING request_id",(uid,request,digest,lease,now)).fetchone() is not None
        row=c.execute('SELECT digest,event,state,lease,updated FROM web_voice_request WHERE uid=%s AND request_id=%s FOR UPDATE',(uid,request)).fetchone()
        if row['digest']!=digest:return error('شناسه ارسال با فایل دیگری استفاده شده است.',409)
        if row['state']=='done':
            if not row['event']:return error('پیام قبلاً ثبت و حذف شده است.',410)
            return dict(queued=False,transcribed=True,local=True,event_id=row['event'],replayed=True),200
        if row['lease']!=lease:
            if row['state']=='pending' and now-row['updated']<600:return dict(error='همین ویس هنوز در حال بررسی است؛ کمی بعد وضعیت را دوباره بررسی کنید.',pending=True),409
            c.execute("UPDATE web_voice_request SET state='pending',lease=%s,updated=%s WHERE uid=%s AND request_id=%s",(lease,now,uid,request))
    def failure(text,status=400):
        if request:c.execute("UPDATE web_voice_request SET state='failed',lease=NULL,updated=%s WHERE uid=%s AND request_id=%s AND lease=%s AND state='pending'",(int(time.time()),uid,request,lease))
        return error(text,status)
    if not reserve_local_voice(uid):
        if request and inserted:c.execute('DELETE FROM web_voice_request WHERE uid=%s AND request_id=%s AND lease=%s AND event IS NULL',(uid,request,lease))
        return failure('سقف تبدیل صوت در این ساعت پر شده است.',429)
    if request:
        # Bounded pruning of abandoned attempts only; completed keys remain immutable.
        c.execute("DELETE FROM web_voice_request WHERE uid=%s AND request_id IN (SELECT request_id FROM web_voice_request WHERE uid=%s AND state IN ('failed','pending') AND event IS NULL AND updated<%s ORDER BY updated LIMIT 32)",(uid,uid,int(time.time())-604800))
    # Release the session transaction before CPU-bound processing; no global lock.
    c.commit()
    try:
        out=voice_core.transcribe_voice(raw)
        envelope=json.loads(out['content'][0]['text'])
    except voice_core.VoiceError as e:
        return failure('زمان تبدیل صدا طولانی شد. لطفاً دوباره یا با ویس کوتاه‌تر امتحان کنید.' if str(e)=='recognition_timeout' else 'تبدیل صوت ناموفق بود. دوباره امتحان کنید.',503)
    status=envelope.get('status')
    if status=='busy':return failure('موتور تبدیل صوت در حال پردازش ویس دیگری است؛ کمی بعد امتحان کنید.',409)
    if status!='ok' or not isinstance(envelope.get('text'),str) or not envelope['text'].strip():
        return failure('گفتار واضحی تشخیص داده نشد.' if status=='no_speech' else 'تبدیل صوت انجام نشد.')
    text=envelope['text']
    # Store audio only for the originating account; keep transcript local.
    job=dict(kind='web_transcript',duration=max(0,round(float(envelope.get('duration_seconds',0)))),caption='',transcript=envelope)
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    import user_enforce as ue
    if not sync.flow.person(c,uid) or ue.engaged(c,uid):return failure('نشست کاربر دیگر معتبر نیست.',403)
    if request:
        row=c.execute('SELECT state,lease,event FROM web_voice_request WHERE uid=%s AND request_id=%s FOR UPDATE',(uid,request)).fetchone()
        if not row or row['state']!='pending' or row['lease']!=lease:return dict(error='ارسال دیگری در حال بررسی است.',pending=True),409
    event=sync.emit(c,uid,'🎙️ پیام صوتی','web')
    if request:c.execute("UPDATE web_voice_request SET state='done',event=%s,lease=NULL,updated=%s WHERE uid=%s AND request_id=%s AND lease=%s",(event,int(time.time()),uid,request,lease))
    c.execute('INSERT INTO web_voice_audio(event,mime,body,duration,waveform) VALUES(%s,%s,%s,%s,%s)',(event,mime,raw,float(envelope.get('duration_seconds',0)),wave))
    for i in range(0,len(text),2700):sync.emit(c,uid,'🎙️ متن ویس شما:\n'+text[i:i+2700],'bot')
    confident=voice_core.transcript_confident(envelope)
    if not confident:
        sync.emit(c,uid,'🤖 پاسخ دستیار\nبخشی از ویس نامطمئن تشخیص داده شد؛ لطفاً متن را اصلاح کنید یا دوباره بفرستید.','bot')
        return dict(queued=False,transcribed=True,local=True,event_id=event),200
    if sync.identity_answer(c,uid,text) or sync.assistant.local_intent(text) or sync.assistant.norm(text) in _LOCAL_READ_ONLY:
        sync.message(c,uid,text,'web',local=True,record=False)
        return dict(queued=False,transcribed=True,local=True,event_id=event),200
    sync.message(c,uid,text,'web',local=False,record=False)
    return dict(queued=False,transcribed=True,local=True,event_id=event),200

# Scoped local transcription for the task form, fully local.
import threading,time
_quick_gate=threading.Lock()
_quick_recent={}
def transcribe_only(c,u,d):
    def error(text,status=400):return dict(error=text),status
    if u['role'] not in ('owner','admin','manager','member'):return error('مجوز ساخت کار ندارید.',403)
    if set(d)!={'audio'} or not isinstance(d['audio'],str) or not 1<=len(d['audio'])<=27962028:return error('فایل صوتی معتبر تا ۲۰ مگابایت انتخاب کنید.')
    try:raw,_=voice_core.audio_bytes(base64.b64decode(d['audio'],validate=True))
    except (ValueError,binascii.Error,voice_core.VoiceError):return error('فرمت یا حجم فایل صوتی قابل پردازش نیست.')
    with _quick_gate:
        now=time.monotonic()
        for uid,times in list(_quick_recent.items()):
            fresh=[t for t in times if now-t<3600]
            if fresh:_quick_recent[uid]=fresh
            else:_quick_recent.pop(uid,None)
        times=_quick_recent.setdefault(u['id'],[])
        if len(times)>=20:return error('سقف تبدیل صوت در این ساعت پر شده است.',429)
        times.append(now)
    c.commit()
    try:
        res=voice_core.transcribe_voice(raw)
        j=json.loads(res['content'][0]['text'])
    except voice_core.VoiceError:return error('تبدیل صوت کامل نشد. ویس را دوباره امتحان کنید.',503)
    if j.get('status')=='busy':return error('موتور صوت مشغول است؛ کمی بعد امتحان کنید.',409)
    if j.get('status')!='ok' or not isinstance(j.get('text'),str) or not j['text'].strip():return error('گفتار واضحی تشخیص داده نشد.')
    return dict(text=j['text'],confidence=j.get('mean_confidence'),low_confidence_words=j.get('low_confidence_words',[])),200
