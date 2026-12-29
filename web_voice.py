"""Authenticated browser voice: local Vosk; recording stored for its owner only."""
import base64,binascii,json,threading,time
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

def get(c,uid,eid):
    return c.execute("SELECT a.mime,a.body FROM web_voice_audio a JOIN events e ON e.id=a.event WHERE a.event=%s AND e.uid=%s AND e.side='web' AND NOT e.dismissed",(eid,uid)).fetchone()

def handle(c,u,d):
    def error(text,status=400):return dict(error=text),status
    uid=u['id']
    hooks=bridge.hooks(c,uid,bridge.VOICE)
    team_route=team_ai.enabled(c,uid)
    route=hooks[0]['id'] if not team_route and len(hooks)==1 else None
    if route is not None and c.execute("SELECT COUNT(*) AS n FROM simba_dispatch WHERE hook=%s AND created>%s",(route,bridge.now()-3600)).fetchone()['n']>=20:return error('سقف درخواست‌های این ساعت پر شده است.',429)
    if set(d) not in ({'audio'},{'audio','waveform'}) or not isinstance(d['audio'],str) or not 1<=len(d['audio'])<=27962028:return error('فایل صوتی معتبر تا ۲۰ مگابایت انتخاب کنید.')
    wave=d.get('waveform',[])
    if not isinstance(wave,list) or len(wave)>48 or any(type(v)!=int or not 0<=v<=100 for v in wave):return error('موج صوت نامعتبر است.')
    try:
        raw,mime=voice_core.audio_bytes(base64.b64decode(d['audio'],validate=True))
    except (ValueError,binascii.Error,voice_core.VoiceError):return error('فرمت یا حجم فایل صوتی قابل پردازش نیست.')
    if route is None and not reserve_local_voice(uid):return error('سقف تبدیل صوت در این ساعت پر شده است.',429)
    # Release the session transaction before CPU-bound processing; no global lock.
    c.commit()
    try:
        out=voice_core.transcribe_voice(raw)
        envelope=json.loads(out['content'][0]['text'])
    except voice_core.VoiceError as e:
        return error('زمان تبدیل صدا طولانی شد. لطفاً دوباره یا با ویس کوتاه‌تر امتحان کنید.' if str(e)=='recognition_timeout' else 'تبدیل صوت ناموفق بود. دوباره امتحان کنید.',503)
    status=envelope.get('status')
    if status=='busy':return error('موتور تبدیل صوت در حال پردازش ویس دیگری است؛ کمی بعد امتحان کنید.',409)
    if status!='ok' or not isinstance(envelope.get('text'),str) or not envelope['text'].strip():
        return error('گفتار واضحی تشخیص داده نشد.' if status=='no_speech' else 'تبدیل صوت انجام نشد.')
    text=envelope['text']
    # Store audio only for the originating account; forward only text to GPT.
    job=dict(kind='web_transcript',duration=max(0,round(float(envelope.get('duration_seconds',0)))),caption='',transcript=envelope)
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    if not sync.flow.person(c,uid):return error('نشست کاربر دیگر معتبر نیست.',403)
    event=sync.emit(c,uid,'🎙️ پیام صوتی','web')
    c.execute('INSERT INTO web_voice_audio(event,mime,body,duration,waveform) VALUES(%s,%s,%s,%s,%s)',(event,mime,raw,float(envelope.get('duration_seconds',0)),wave))
    for i in range(0,len(text),2700):sync.emit(c,uid,'🎙️ متن ویس شما:\n'+text[i:i+2700],'bot')
    # A missing or ambiguous personal subscription must never block local ASR
    # or cause dispatch to another account. Recheck the exact route after ASR.
    identity=sync.identity_answer(c,uid,text) if float(envelope.get('mean_confidence',0))>=0.65 else None
    if identity:
        sync.emit(c,uid,identity,'bot')
        return dict(queued=False,transcribed=True,local=True),200
    if team_route:
        confident=float(envelope.get('mean_confidence',0))>=0.65
        if confident and sync.assistant.norm(text) in _LOCAL_READ_ONLY:
            sync.message(c,uid,text,'web',local=True,record=False)
            return dict(queued=False,transcribed=True,local=True),200
        if confident and team_ai.queue(c,uid,text):
            return dict(queued=True,transcribed=True),200
        if not confident:
            sync.emit(c,uid,'🤖 پاسخ دستیار\nبخشی از ویس نامطمئن تشخیص داده شد؛ لطفاً متن را اصلاح کنید یا دوباره بفرستید.','bot')
            return dict(queued=False,transcribed=True,local=True),200
    current=bridge.hooks(c,uid,bridge.VOICE)
    if route is None or len(current)!=1 or current[0]['id']!=route:
        cmd=sync.assistant.norm(text)
        if cmd in _LOCAL_READ_ONLY:
            sync.message(c,uid,text,'web',local=True,record=False)
        else:
            sync.emit(c,uid,'🤖 پاسخ دستیار\nمتن ویس به‌صورت آفلاین آماده شد. سرویس هوشمند تیم فعلاً در دسترس نیست؛ می‌توانید از گزینه‌های سریع یا فرم کار جدید استفاده کنید.','bot')
        return dict(queued=False,transcribed=True,local=True),200
    reply=bridge.queue(c,uid,json.dumps(job,ensure_ascii=False),bridge.VOICE,recognized_text=text)
    if reply:
        sync.emit(c,uid,reply,'bot')
        return dict(error=reply,transcribed=True),409
    return dict(queued=True,transcribed=True),200

# Scoped local transcription for the task form, independent of GPT subscription.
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
