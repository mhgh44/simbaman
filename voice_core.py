import base64,io,json,re,shutil,subprocess,urllib.parse,urllib.request,urllib.error,wave
import bridge
TOOL=dict(name='get_voice',title='دریافت ویس درخواست جاری',description='Transcribe one authorized pending simba.voice_requested event using Vosk Persian offline on SimbaMan. Returns a text-only JSON envelope simba.transcript.v1, with recognition status, text, confidence and timing; displays transcript to authenticated sender before the assistant response. Never use for other events or users. Audio is not persisted.',inputSchema=bridge.obj(dict(request_id=bridge.STR)),annotations=dict(readOnlyHint=False,destructiveHint=False,idempotentHint=True,openWorldHint=False),_meta=dict(securitySchemes=[dict(type='oauth2',scopes=['tasks.read'])]))
MAX_AUDIO_BYTES=20*1024*1024
def valid_file_id(value):
    return (isinstance(value,str) and 1<=len(value)<=4096 and not any(ord(ch)<32 for ch in value)) or (type(value) is int and value>=0)
def metadata_int(value):
    if type(value) is int:return max(0,value)
    if isinstance(value,str):
        try:return max(0,int(value.strip()))
        except (ValueError,OverflowError):return 0
    return 0
def voice_job(voice,caption):
    if not isinstance(voice,dict) or not valid_file_id(voice.get('file_id')):raise ValueError()
    return dict(kind='voice',file=voice['file_id'],size=metadata_int(voice.get('file_size')),duration=metadata_int(voice.get('duration')),caption=caption[:500] if isinstance(caption,str) else '')
class VoiceError(Exception):
    pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def audio_bytes(raw):
    if not raw:raise VoiceError('empty_file')
    if len(raw)>MAX_AUDIO_BYTES:raise VoiceError('download_size_limit')
    if raw.startswith(b'OggS'):mime='audio/ogg'
    elif raw.startswith(b'RIFF') and raw[8:12]==b'WAVE':mime='audio/wav'
    elif raw.startswith(b'ID3') or (len(raw)>2 and raw[0]==255 and raw[1]&224==224):mime='audio/mpeg'
    elif raw[4:8]==b'ftyp':mime='audio/mp4'
    elif raw.startswith(b'fLaC'):mime='audio/flac'
    elif raw.startswith(b'#!AMR'):mime='audio/amr'
    elif raw.startswith(bytes.fromhex('1a45dfa3')):mime='audio/webm'
    else:raise VoiceError('unsupported_audio_format')
    return raw,mime
def safe_path(path):
    if not isinstance(path,str) or not path or len(path)>4096:raise VoiceError('invalid_file_path')
    path=urllib.parse.unquote(path)
    if '://' in path or path.startswith('//') or any(ch in path for ch in ('?', '#', chr(92), chr(0))) or any(ord(ch)<32 for ch in path) or any(x in ('.','..') for x in path.split('/')):
        raise VoiceError('invalid_file_path')
    return urllib.parse.quote(path.lstrip('/'),safe='/')
def request_bytes(opener,request,stage,limit,timeout):
    try:
        with opener.open(request,timeout=timeout) as response:
            return response.read(limit)
    except urllib.error.HTTPError as ex:
        # Only stage and status; never emit the URL, token, file ID, server body, or raw exception.
        raise VoiceError(stage+'_http_'+str(ex.code)) from None
    except Exception:
        raise VoiceError(stage+'_network_error') from None
def load_audio(token,job):
    if not isinstance(token,str) or not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+',token):raise VoiceError('invalid_bot_token_format')
    if metadata_int(job.get('size'))>MAX_AUDIO_BYTES:raise VoiceError('download_size_limit')
    opener=urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request('https://tapi.bale.ai/bot'+token+'/getFile',json.dumps({'file_id':str(job['file'])}).encode(),{'Content-Type':'application/json'})
    try:
        meta=json.loads(request_bytes(opener,req,'getFile',65536,15))
    except VoiceError:raise
    except Exception:raise VoiceError('invalid_getFile_response') from None
    if not isinstance(meta,dict) or not meta.get('ok'):
        code=meta.get('error_code') if isinstance(meta,dict) else None
        raise VoiceError('getFile_rejected'+('_'+str(code) if type(code) is int else ''))
    if isinstance(meta.get('result'),dict) and metadata_int(meta['result'].get('file_size'))>MAX_AUDIO_BYTES:raise VoiceError('download_size_limit')
    try:path=safe_path(meta['result']['file_path'])
    except VoiceError:raise
    except Exception:raise VoiceError('getFile_missing_path') from None
    req=urllib.request.Request('https://tapi.bale.ai/file/bot'+token+'/'+path)
    raw=request_bytes(opener,req,'download',MAX_AUDIO_BYTES+1,25)
    return audio_bytes(raw)
def compatible_audio(raw,mime):
    # Compact speech encoding, full duration; if expansion exceeds transport capacity retain the original.
    if mime=='audio/mpeg':return raw,mime
    ff=shutil.which('ffmpeg')
    if not ff:return raw,mime
    cap=MAX_AUDIO_BYTES-65536
    try:
        proc=subprocess.run([ff,'-nostdin','-hide_banner','-loglevel','error','-threads','1','-i','pipe:0','-vn','-sn','-dn','-ac','1','-ar','16000','-c:a','libmp3lame','-b:a','24k','-f','mp3','-fs',str(cap),'pipe:1'],input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=18,check=True)
        if proc.stdout and len(proc.stdout)<cap-8192:return proc.stdout,'audio/mpeg'
    except Exception:pass
    return raw,mime
def audio_envelope(raw,mime):
    import hashlib
    encoded=base64.b64encode(raw).decode('ascii')
    chunks=[encoded[i:i+8192] for i in range(0,len(encoded),8192)]
    header=dict(protocol='simba.audio.v1',mimeType=mime,bytes=len(raw),chunks=len(chunks),sha256=hashlib.sha256(raw).hexdigest())
    content=[dict(type='text',text=json.dumps(header,separators=(',',':')))]
    content.extend(dict(type='text',text='SIMBA_AUDIO_CHUNK '+str(i)+' '+chunk) for i,chunk in enumerate(chunks))
    return dict(content=content,isError=False)
def transcript_confident(envelope):
    import math
    v=envelope.get('mean_confidence')
    return envelope.get('status')=='ok' and type(v) in (float,int) and math.isfinite(v) and 0.65<=v<=1.0 and isinstance(envelope.get('text'),str) and bool(envelope['text'].strip())
def transcribe_voice(raw):
    import os,signal
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    proc=subprocess.Popen(['/usr/bin/nice','-n','10','/opt/simba-asr/venv/bin/python','/opt/simba-asr/recognize.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,start_new_session=True)
    try:
        out,_=proc.communicate(input=raw,timeout=75)
    except subprocess.TimeoutExpired:
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.communicate()
        raise VoiceError('recognition_timeout') from None
    if proc.returncode!=0:raise VoiceError('recognition_process_error')
    try:
        result=json.loads(out)
        assert result.get('protocol')=='simba.transcript.v1'
        assert result.get('status') in ('ok','no_speech','busy','recognition_error')
        if result['status']=='ok':assert isinstance(result.get('text'),str) and result['text'].strip()
    except Exception:raise VoiceError('invalid_recognition_result') from None
    print('SIMBA_ASR status='+result['status']+' duration='+str(result.get('duration_seconds'))+' elapsed_ms='+str(result.get('elapsed_ms'))+' peak_rss_mb='+str(result.get('peak_rss_mb')),flush=True)
    return dict(content=[dict(type='text',text=json.dumps(result,ensure_ascii=False))],isError=False)
def get_voice(c,u,p):
    def err(t):return dict(content=[dict(type='text',text=t)],isError=True)
    if not isinstance(p,dict) or set(p)!={'request_id'} or not isinstance(p['request_id'],str) or not re.fullmatch(r'evt_[a-f0-9]{32}',p['request_id']):return err('Invalid request ID')
    r=c.execute("SELECT d.body,d.input_text FROM simba_dispatch d JOIN simba_hooks h ON h.id=d.hook WHERE d.id=%s AND h.uid=%s AND h.client=%s AND left(h.id,4)='voc_' AND (d.state IN ('sent','sending') OR d.state='queued' AND d.started_at IS NOT NULL) AND COALESCE(d.started_at,d.created)>%s AND "+bridge.ROUTE_OK+' FOR UPDATE OF d',(p['request_id'],u['id'],u['oauth_client'],bridge.now()-900)).fetchone()
    if not r or not r['body']:return err('No authorized pending voice')
    try:
        job=json.loads(r['body'])
        if job.get('kind')=='web_transcript':
            envelope=job['transcript']
            if envelope.get('protocol')!='simba.transcript.v1' or envelope.get('status')!='ok' or envelope.get('text')!=r['input_text']:raise ValueError()
            me=c.execute('SELECT name FROM users WHERE id=%s AND active=1',(u['id'],)).fetchone()
            envelope=dict(envelope,context=bridge.recent_context(c,u['id'],u['oauth_client'],p['request_id']),routing=dict(request_id=p['request_id'],sender_id=str(u['id']),sender_name=' '.join((me['name'] if me else '').split())[:120]))
            return dict(content=[dict(type='text',text=json.dumps(envelope,ensure_ascii=False))],isError=False)
        if job.get('kind')!='voice' or not valid_file_id(job.get('file')):raise ValueError()
        bot=c.execute('SELECT token FROM bale WHERE id=1').fetchone()
        if not bot:raise VoiceError('bot_not_configured')
        raw,mime=load_audio(bot['token'],job)
        print('SIMBA_VOICE stage=download_ok mime='+mime+' bytes='+str(len(raw)),flush=True)
        result=transcribe_voice(raw)
        envelope=json.loads(result['content'][0]['text'])
        if envelope.get('status')=='ok':
            from sync import emit
            if not r['input_text']:
                tx=envelope['text']
                for i in range(0,len(tx),2700):
                    emit(c,u['id'],'🎙️ متن ویس شما:\n'+tx[i:i+2700],'bot')
                c.execute('UPDATE simba_dispatch SET input_text=%s WHERE id=%s',(tx,p['request_id']))
            envelope['context']=bridge.recent_context(c,u['id'],u['oauth_client'],p['request_id'])
            result['content'][0]['text']=json.dumps(envelope,ensure_ascii=False)
        return result
    except VoiceError as e:
        print('SIMBA_VOICE stage='+str(e),flush=True)
        return err('Voice could not be retrieved or decoded: '+str(e))
    except Exception as e:
        print('SIMBA_VOICE stage=internal_'+type(e).__name__,flush=True)
        return err('Voice could not be retrieved or decoded: internal error')
