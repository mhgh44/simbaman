"""Authenticated browser voice: Vosk locally, then existing voice event; no audio retained."""
import base64,binascii,json
import bridge,voice_core,sync

def handle(c,u,d):
    def error(text,status=400):return dict(error=text),status
    uid=u['id']
    hooks=bridge.hooks(c,uid,bridge.VOICE)
    if len(hooks)!=1:return error('ابتدا یک اشتراک فعال پردازش صوت ChatGPT را در سیمبا برقرار کنید.',409)
    if c.execute("SELECT COUNT(*) AS n FROM simba_dispatch WHERE hook=%s AND created>%s",(hooks[0]['id'],bridge.now()-3600)).fetchone()['n']>=20:return error('سقف درخواست‌های این ساعت پر شده است.',429)
    if set(d)!={'audio'} or not isinstance(d['audio'],str) or not 1<=len(d['audio'])<=27962028:return error('فایل صوتی معتبر تا ۲۰ مگابایت انتخاب کنید.')
    try:
        raw,mime=voice_core.audio_bytes(base64.b64decode(d['audio'],validate=True))
    except (ValueError,binascii.Error,voice_core.VoiceError):return error('فرمت یا حجم فایل صوتی قابل پردازش نیست.')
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
    # Preserve the transcript, not the voice bytes. Queue pending proposal/reply exactly as Bale.
    job=dict(kind='web_transcript',duration=max(0,round(float(envelope.get('duration_seconds',0)))),caption='',transcript=envelope)
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    if not sync.flow.person(c,uid):return error('نشست کاربر دیگر معتبر نیست.',403)
    sync.emit(c,uid,'🎙️ پیام صوتی','web')
    for i in range(0,len(text),2700):sync.emit(c,uid,'🎙️ متن ویس شما:\n'+text[i:i+2700],'bot')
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
