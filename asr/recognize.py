"""Offline speech-to-text worker. Audio is streamed in memory, never saved."""
import fcntl, json, os, resource, subprocess, sys, threading, time
from vosk import Model, KaldiRecognizer, SetLogLevel

MODEL='/opt/simba-asr/vosk-model-small-fa-0.42'
def main():
    start=time.monotonic()
    with open('/opt/simba-asr/worker.lock','r') as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({'protocol':'simba.transcript.v1','status':'busy'}));return
        raw=sys.stdin.buffer.read(20*1024*1024+1)
        if not raw or len(raw)>20*1024*1024: raise ValueError('invalid audio size')
        SetLogLevel(-1)
        model=Model(MODEL)
        recognizer=KaldiRecognizer(model,16000)
        recognizer.SetWords(True)
        ff=subprocess.Popen(['/usr/bin/ffmpeg','-nostdin','-hide_banner','-loglevel','error','-threads','1','-protocol_whitelist','pipe','-i','pipe:0','-vn','-sn','-dn','-ac','1','-ar','16000','-f','s16le','pipe:1'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        def feed():
            try:
                with ff.stdin: ff.stdin.write(raw)
            except BrokenPipeError: pass
        writer=threading.Thread(target=feed,daemon=True);writer.start()
        words=[];texts=[];n=0
        def add(s):
            obj=json.loads(s)
            if obj.get('text'): texts.append(obj['text'])
            words.extend(obj.get('result',[]))
        try:
            while True:
                data=ff.stdout.read(8000)
                if not data:break
                n+=len(data)
                if recognizer.AcceptWaveform(data): add(recognizer.Result())
            writer.join()
            if ff.wait()!=0 or not n:raise ValueError('invalid audio')
            add(recognizer.FinalResult())
        finally:
            if ff.poll() is None:ff.kill();ff.wait()
            ff.stdout.close()
        confidence=[float(w.get('conf',0)) for w in words]
        result=dict(protocol='simba.transcript.v1',status='ok' if texts else 'no_speech',text=' '.join(texts),mean_confidence=round(sum(confidence)/len(confidence),3) if confidence else None,low_confidence_words=[w['word'] for w in words if float(w.get('conf',0))<0.7][:50],duration_seconds=round(n/32000,2),elapsed_ms=round((time.monotonic()-start)*1000),peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),engine='vosk-small-fa-0.42')
        print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except Exception:
        print(json.dumps({'protocol':'simba.transcript.v1','status':'recognition_error'}))
