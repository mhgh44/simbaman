"""Bounded local OCR, not a vision model. Extracted text is untrusted data."""
import base64,binascii,io,json,os,re,signal,subprocess,sys,threading,time
from pathlib import Path
import urllib.request
MAX_BYTES=2500000
MAX_PIXELS=12000000
MAX_EDGE=5000
MAX_TEXT=8000
_GATE=threading.Lock()
_RATES={}
_RATE_LOCK=threading.Lock()
class OCRError(Exception):pass
def reserve(uid):
    with _RATE_LOCK:
        now=time.monotonic()
        for k,ts in list(_RATES.items()):
            v=[x for x in ts if now-x<3600]
            if v:_RATES[k]=v
            else:_RATES.pop(k,None)
        ts=_RATES.setdefault(uid,[])
        if len(ts)>=10:return False
        ts.append(now);return True
def photo_job(photo):
    import voice_core as v
    if not isinstance(photo,list) or len(photo)>32:raise OCRError('invalid_photo')
    options=[]
    for p in photo:
        if not isinstance(p,dict) or not v.valid_file_id(p.get('file_id')):continue
        w,h,n=(v.metadata_int(p.get(k)) for k in ('width','height','file_size'))
        if n>MAX_BYTES or w>MAX_EDGE or h>MAX_EDGE or w*h>MAX_PIXELS:continue
        options.append((w*h,n,p['file_id']))
    if not options:raise OCRError('image_size_limit')
    _,n,f=max(options,key=lambda x:(x[0],x[1]))
    return dict(kind='photo',file=f,size=n)
def bale_photo(token,job):
    import voice_core as v
    if not isinstance(token,str) or not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+',token):raise OCRError('invalid_bot_token')
    op=urllib.request.build_opener(v.NoRedirect())
    req=urllib.request.Request('https://tapi.bale.ai/bot'+token+'/getFile',json.dumps({'file_id':str(job['file'])}).encode(),{'Content-Type':'application/json'})
    try:
        meta=json.loads(v.request_bytes(op,req,'getFile',65536,15))
        if not isinstance(meta,dict) or not meta.get('ok'):raise OCRError('download_failed')
        if v.metadata_int(meta['result'].get('file_size'))>MAX_BYTES:raise OCRError('image_size_limit')
        path=v.safe_path(meta['result']['file_path'])
        req=urllib.request.Request('https://tapi.bale.ai/file/bot'+token+'/'+path)
        raw=v.request_bytes(op,req,'download',MAX_BYTES+1,20)
    except OCRError:raise
    except Exception:raise OCRError('download_failed') from None
    if not raw or len(raw)>MAX_BYTES:raise OCRError('image_size_limit')
    return raw
def recognize(raw,mime=''):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_BYTES:raise OCRError('image_size_limit')
    if not _GATE.acquire(False):raise OCRError('busy')
    try:
        env=dict(os.environ,OMP_THREAD_LIMIT='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
        p=subprocess.Popen(['/usr/bin/nice','-n','10','/usr/bin/prlimit','--as=536870912','--cpu=30','--fsize=33554432','--',sys.executable,str(Path(__file__).resolve()),'worker',mime],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,start_new_session=True)
        try:out,_=p.communicate(raw,timeout=40)
        except subprocess.TimeoutExpired:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.communicate();raise OCRError('timeout') from None
        if p.returncode!=0 or len(out)>100000:raise OCRError('recognition_failed')
        try:r=json.loads(out)
        except Exception:raise OCRError('recognition_failed') from None
        if r.get('error'):raise OCRError(r['error'])
        return r
    finally:_GATE.release()
def worker(raw,mime=''):
    from PIL import Image,ImageOps
    Image.MAX_IMAGE_PIXELS=MAX_PIXELS
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('JPEG','PNG','WEBP') or getattr(im,'n_frames',1)!=1:raise OCRError('unsupported_format')
            fmt={'JPEG':'image/jpeg','PNG':'image/png','WEBP':'image/webp'}[im.format]
            if mime and mime!=fmt:raise OCRError('mime_mismatch')
            w,h=im.size
            if min(w,h)<16 or max(w,h)>MAX_EDGE or w*h>MAX_PIXELS:raise OCRError('image_dimensions')
            im.load()
            im=ImageOps.exif_transpose(im)
            im.thumbnail((2600,2600))
            im=im.convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im)
            dst=io.BytesIO();bg.convert('RGB').save(dst,'PNG')
    except OCRError:raise
    except Exception:raise OCRError('invalid_image') from None
    runtime=Path(os.environ.get('SIMBA_OCR_ROOT','/opt/simba-ocr'))
    binary=runtime/'usr/bin/tesseract';tess=runtime/'usr/share/tesseract-ocr/5/tessdata'
    if not binary.is_file() or not (tess/'fas.traineddata').is_file():raise OCRError('not_configured')
    env=dict(os.environ,LD_LIBRARY_PATH=str(runtime/'usr/lib/x86_64-linux-gnu'),OMP_THREAD_LIMIT='1',OMP_NUM_THREADS='1')
    try:r=subprocess.run([str(binary),'stdin','stdout','--tessdata-dir',str(tess),'-l','fas+eng','--oem','1','--psm','6','tsv'],input=dst.getvalue(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=28,check=True)
    except subprocess.TimeoutExpired:raise OCRError('timeout') from None
    except Exception:raise OCRError('recognition_failed') from None
    lines={};scores=[]
    for row in r.stdout.decode('utf-8','replace').splitlines()[1:]:
        a=row.split('\t',11)
        if len(a)!=12 or a[0]!='5':continue
        tx=''.join(ch for ch in a[11].strip() if ord(ch)>=32 and ch not in '\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069')
        if not tx:continue
        try:conf=float(a[10])
        except ValueError:continue
        if 0<=conf<=100:scores.append(conf)
        lines.setdefault(tuple(a[1:5]),[]).append(tx)
        if len(scores)>=1200:break
    text='\n'.join(' '.join(x) for x in lines.values())[:MAX_TEXT]
    mean=round(sum(scores)/len(scores),1) if scores else 0
    return dict(status='ok' if text.strip() else 'no_text',text=text,mean_confidence=mean,needs_review=True,format=fmt,truncated=len(text)>=MAX_TEXT or len(scores)>=1200)
ERRORS={'busy':'موتور استخراج تصویر مشغول است؛ کمی بعد تلاش کنید.','timeout':'زمان استخراج تصویر طولانی شد؛ تصویر واضح‌تر یا کوچک‌تر بفرستید.','image_size_limit':'حجم تصویر بیش از ۲٫۵ مگابایت است یا تصویر معتبر نیست.','image_dimensions':'ابعاد تصویر قابل پردازش نیست.','unsupported_format':'تنها تصویر ثابت JPEG، PNG یا WebP قابل پردازش است.','not_configured':'موتور محلی استخراج متن تصویر آماده نیست.','download_failed':'دریافت تصویر کامل نشد؛ دوباره تلاش کنید.'}
def handle(c,u,d):
    if set(d)!={'image','mime'} or not isinstance(d['image'],str) or not 1<=len(d['image'])<=3333336 or d['mime'] not in ('image/jpeg','image/png','image/webp'):return {'error':'تصویر معتبر انتخاب کنید.'},400
    try:raw=base64.b64decode(d['image'],validate=True)
    except (ValueError,binascii.Error):return {'error':'تصویر معتبر نیست.'},400
    if not reserve(u['id']):return {'error':'سقف استخراج تصویر در این ساعت پر شده است.'},429
    c.commit()
    try:res=recognize(raw,d['mime'])
    except OCRError as e:return {'error':ERRORS.get(str(e),'استخراج متن تصویر کامل نشد.')},409 if str(e)=='busy' else 400
    if not c.execute('SELECT 1 FROM users WHERE id=%s AND active=1',(u['id'],)).fetchone():return {'error':'حساب کاربر معتبر نیست.'},403
    return res,200
if __name__=='__main__' and sys.argv[1:2]==['worker']:
    try:res=worker(sys.stdin.buffer.read(MAX_BYTES+1),sys.argv[2] if len(sys.argv)>2 else '')
    except OCRError as e:res={'error':str(e)}
    except Exception:res={'error':'recognition_failed'}
    print(json.dumps(res,ensure_ascii=False))
