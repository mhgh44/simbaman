/* Browser recording/File API; audio only sent after explicit Send. */
(()=>{
 const MAX=20*1024*1024;
 async function micTrouble(error){
  const n=error?.name||'';
  if(n==='InsecureContext')return 'ضبط صوت فقط با HTTPS امکان‌پذیر است.';
  if(n==='UnsupportedRecorder')return 'مرورگر از ضبط صوت پشتیبانی نمی‌کند؛ با Chrome یا مرورگر دیگری امتحان کنید.';
  if(n==='NotAllowedError'||n==='PermissionDeniedError'||n==='SecurityError'){
   let state='unknown';
   try{if(navigator.permissions?.query)state=await Promise.race([navigator.permissions.query({name:'microphone'}).then(p=>p.state),new Promise(resolve=>setTimeout(()=>resolve('unknown'),800))])}catch{}
   if(state==='denied')return 'میکروفون مسدود است. کنار آدرس سایت، مجوزها ← میکروفون ← اجازه دادن را انتخاب کنید. اگر لازم بود در تنظیمات گوشی مجوز میکروفون مرورگر را فعال کنید.';
   return 'اجازه میکروفون داده نشد. دوباره تلاش کنید و درخواست مرورگر را تأیید کنید؛ اگر نمایش داده نشد از مجوزهای سایت اجازه میکروفون را فعال کنید.';
  }
  if(n==='NotFoundError'||n==='DevicesNotFoundError'||n==='OverconstrainedError')return 'میکروفون قابل‌استفاده پیدا نشد؛ اتصال یا تنظیمات صوت دستگاه را بررسی کنید.';
  if(n==='NotReadableError'||n==='TrackStartError'||n==='AbortError')return 'میکروفون در دسترس نیست یا برنامه دیگری از آن استفاده می‌کند. آن برنامه را ببندید و دوباره تلاش کنید.';
  return 'شروع ضبط ناموفق بود. مجوز و تنظیمات میکروفون را بررسی کنید و دوباره تلاش کنید.';
 }
 function checkMicSupport(){if(!window.isSecureContext)throw Object.assign(new Error('secure context required'),{name:'InsecureContext'});if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder)throw Object.assign(new Error('recorder unsupported'),{name:'UnsupportedRecorder'});}
 async function acquireMic(closed,onRetry){
  checkMicSupport();
  try{return await navigator.mediaDevices.getUserMedia({audio:true})}
  catch(e){if(closed()||!['NotReadableError','TrackStartError','AbortError'].includes(e?.name))throw e;onRetry();await new Promise(r=>setTimeout(r,450));if(closed())throw e;return await navigator.mediaDevices.getUserMedia({audio:true})}
 }
 function open(onDone,options={}){
  const dialog=document.createElement('dialog');dialog.className='web-voice-dialog';dialog.dir='rtl';dialog.setAttribute('aria-labelledby','webvoice-title');
  dialog.innerHTML='<header><h2 id="webvoice-title">پیام صوتی</h2><button class="voice-close" type="button" aria-label="بستن">'+(window.SimbaIcons?.render('x',{"size":16})||'×')+'</button></header><p class="voice-help">ویس ضبط یا فایل صوتی انتخاب کنید. متن صوت در خود سیمبا پردازش می‌شود.</p><div class="voice-buttons"><button type="button" class="voice-record line-btn">🎙️ شروع ضبط</button><button type="button" class="voice-pick line-btn">📎 انتخاب فایل</button><input type="file" accept="audio/*,.ogg,.webm,.m4a,.mp3,.wav,.flac,.amr" hidden></div><div class="voice-state" role="status">هنوز صوتی انتخاب نشده است.</div><audio controls hidden></audio><p class="voice-error" role="alert"></p><footer><button type="button" class="voice-send primary" disabled>ارسال ویس</button><button type="button" class="voice-cancel">انصراف</button></footer>';
  if(options.quick){
      dialog.querySelector('h2').textContent='تبدیل ویس به کار';
      dialog.querySelector('.voice-help').textContent='ویس را ضبط یا انتخاب کنید؛ صوت آفلاین به متن تبدیل می‌شود و کار قبل از تأیید شما ثبت نمی‌شود.';
      dialog.querySelector('.voice-send').textContent='تبدیل به متن';
  }
  document.body.append(dialog);dialog.showModal();
  const q=s=>dialog.querySelector(s),record=q('.voice-record'),pick=q('.voice-pick'),input=q('input'),state=q('.voice-state'),error=q('.voice-error'),audio=q('audio'),send=q('.voice-send');
  let stream=null,rec=null,chunks=[],size=0,blob=null,url=null,busy=false,closed=false,timer=null,start=0,oversize=false;
  function stopTracks(){stream?.getTracks().forEach(t=>t.stop());stream=null}
  function clearAudio(){if(url)URL.revokeObjectURL(url);url=null;audio.removeAttribute('src');audio.hidden=true;blob=null;send.disabled=true}
  function select(b){clearAudio();if(!b||!b.size){state.textContent='صوتی ثبت نشد.';return}if(b.size>MAX){error.textContent='حجم صوت از ظرفیت انتقال ۲۰ مگابایت بیشتر است.';return}blob=b;url=URL.createObjectURL(b);audio.src=url;audio.hidden=false;send.disabled=false;state.textContent='آماده ارسال • '+Math.ceil(b.size/1024).toLocaleString('fa-IR')+' کیلوبایت'}
  function stop(){if(rec?.state==='recording')rec.stop();clearInterval(timer);stopTracks()}
  const close=()=>{if(!busy)dialog.close()};
  q('.voice-close').onclick=q('.voice-cancel').onclick=close;
  dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault()});
  dialog.addEventListener('close',()=>{closed=true;stop();clearAudio();dialog.remove()},{once:true});
  pick.onclick=()=>input.click();
  input.onchange=()=>{error.textContent='';if(rec?.state==='recording')stop();const f=input.files[0];if(f)select(f);input.value=''};
  record.onclick=async()=>{
   if(rec?.state==='recording'){stop();return}

   error.textContent='';clearAudio();record.disabled=true;pick.disabled=true;state.textContent='در انتظار اجازه میکروفون…';
   try{
    stream=await acquireMic(()=>closed,()=>state.textContent='تلاش دوباره برای اتصال میکروفون…');
    if(closed){stopTracks();return}
    const mime=['audio/webm;codecs=opus','audio/ogg;codecs=opus','audio/mp4'].find(m=>MediaRecorder.isTypeSupported?.(m));
    rec=new MediaRecorder(stream,mime?{mimeType:mime,audioBitsPerSecond:64000}:{audioBitsPerSecond:64000});
    chunks=[];size=0;oversize=false;start=Date.now();
    rec.ondataavailable=e=>{if(!e.data.size)return;size+=e.data.size;if(size>MAX){oversize=true;stop();return}chunks.push(e.data)};
    rec.onstop=()=>{stopTracks();clearInterval(timer);record.textContent='🎙️ ضبط مجدد';pick.disabled=false;if(closed)return;if(oversize){error.textContent='حجم صوت بیش از ظرفیت انتقال است؛ ضبط ذخیره نشد.';state.textContent='ضبط متوقف شد';return}select(new Blob(chunks,{type:rec.mimeType||'audio/webm'}));chunks=[]};
    rec.onerror=()=>{stop();error.textContent='ضبط صدا ناموفق بود.'};
    rec.start(500);record.textContent='⏹️ پایان ضبط';record.disabled=false;state.textContent='در حال ضبط…';
    timer=setInterval(()=>state.textContent='در حال ضبط • '+Math.floor((Date.now()-start)/1000).toLocaleString('fa-IR')+' ثانیه',500);
   }catch(e){stopTracks();error.textContent=await micTrouble(e);state.textContent='ضبط شروع نشد';record.textContent='تلاش مجدد';record.disabled=false;pick.disabled=false}
  };
  send.onclick=async()=>{
   if(!blob||busy)return;busy=true;send.disabled=true;pick.disabled=true;record.disabled=true;error.textContent='';state.textContent='در حال تبدیل آفلاین صوت به متن…';
   try{
    const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.onerror=reject;reader.readAsDataURL(blob)});
    const r=await fetch(options.quick?'/quick-transcribe':'/web-voice',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({audio:data})});
    const result=await r.json().catch(()=>({}));
    if(!r.ok||(options.quick?!result.text:!result.queued))throw Error(result.error||(r.status===413?'حجم فایل بیش از ظرفیت انتقال است.':'ارسال یا تبدیل ویس انجام نشد.'));
    busy=false;dialog.close();await onDone(result);
   }catch(e){busy=false;error.textContent=e.message||'ارتباط با سرور برقرار نشد.';state.textContent='ویس آماده ارسال است.';send.disabled=false;pick.disabled=false;record.disabled=false}
  };
 }
 let current=null;
 // Pending upload lives with this account, not the recording toolbar or a draft.
 const voicePending=new Map(),num111=n=>new Intl.NumberFormat('fa-IR').format(n);
 const pendingFor=uid=>[...voicePending.values()].filter(x=>x.uid===uid);
 const pendingMode=uid=>pendingFor(uid).some(x=>x.phase==='upload')?'sending':pendingFor(uid).some(x=>x.phase==='processing'||x.phase==='accepted')?'working':'';
 function pendingChange(x,render=false){const box=document.querySelector('[data-voice-pending="'+CSS.escape(x.id)+'"]');if(box){const h=box.closest('#history'),stick=h&&h.scrollHeight-h.scrollTop-h.clientHeight<80;paintPending(box,x);if(stick)h.scrollTop=h.scrollHeight}if(render)x.onChange?.()}
 function paintPending(box,x){
  const ring=box.querySelector('.voice111-ring'),status=box.querySelector('.voice111-status'),detail=box.querySelector('.voice111-detail'),actions=box.querySelector('.voice111-actions');
  const uploading=x.phase==='upload',processing=['processing','accepted'].includes(x.phase),isKnown=uploading&&Number.isFinite(x.percent);
  ring.style.setProperty('--voice-pct',isKnown?x.percent+'%':'0%');ring.classList.toggle('is-indeterminate',uploading&&!isKnown||processing);ring.hidden=!uploading&&!processing;ring.setAttribute('aria-label',uploading?'پیشرفت ارسال صوت':'پردازش صوت');
  if(isKnown){ring.setAttribute('aria-valuenow',String(x.percent));ring.querySelector('span').textContent=num111(x.percent)+'٪'}else{ring.removeAttribute('aria-valuenow');ring.querySelector('span').textContent=''}
  status.textContent=uploading?'در حال ارسال':processing?(x.phase==='accepted'?'در حال همگام‌سازی':'در حال تبدیل صوت'):'ارسال ناموفق';
  detail.textContent=uploading&&isKnown?num111(Math.round(x.loaded/1024))+' از '+num111(Math.round(x.total/1024))+' کیلوبایت':x.phase==='failed'||x.phase==='waiting'?x.error||'وضعیت ارسال مشخص نیست؛ برای بررسی دوباره بزنید.':'';
  if(x.phase==='waiting')status.textContent='در انتظار نتیجه';
  actions.hidden=!['failed','waiting'].includes(x.phase);const retry=box.querySelector('.voice111-retry');retry.hidden=!!x.blocked;retry.textContent=x.phase==='waiting'?'بررسی دوباره':'تلاش دوباره';
 }
 function renderPending(h,uid,rows){
  if(!h)return;for(const x of pendingFor(uid)){if(rows.some(e=>e.voice_request_id===x.id||(x.eventId&&Number(e.id)===x.eventId))){voicePending.delete(x.id);x.blob=null;h.querySelector('[data-voice-pending="'+CSS.escape(x.id)+'"]')?.remove();continue}
   let box=h.querySelector('[data-voice-pending="'+CSS.escape(x.id)+'"]');
   if(!box){box=document.createElement('div');box.className='msg mine voice111-pending';box.dataset.voicePending=x.id;box.innerHTML='<div class="voice111-line"><div class="voice111-ring" role="progressbar" aria-valuemin="0" aria-valuemax="100"><span></span></div><div class="voice111-text"><b>پیام صوتی</b><span class="voice111-status" role="status"></span><span class="voice111-detail"></span></div></div><div class="voice111-actions" hidden><button type="button" class="voice111-retry">تلاش دوباره</button><button type="button" class="voice111-remove">پنهان کردن</button></div>';box.querySelector('.voice111-retry').onclick=()=>uploadPending(x);box.querySelector('.voice111-remove').onclick=()=>{voicePending.delete(x.id);x.blob=null;box.remove();x.onChange?.()};h.querySelector('.chat101-welcome')?.remove();h.append(box)}
   paintPending(box,x)
  }
 }
 async function uploadPending(x){
  if(!x.blob||x.busy)return;x.busy=true;x.phase='upload';x.percent=null;x.loaded=0;x.total=0;pendingChange(x,true);
  try{
   if(!x.valid?.())throw Error('حساب کاربری تغییر کرده است. صفحه را دوباره بارگذاری کنید.');
   const cfg=await window.SimbaDelegation?.ready();if(!cfg||cfg.active||!x.valid?.())throw Error('ارسال در این نشست مجاز نیست.');
   const audio=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(String(reader.result).split(',')[1]);reader.onerror=no;reader.readAsDataURL(x.blob)});
   if(!x.valid?.())throw Error('حساب کاربری تغییر کرده است.');
   const result=await new Promise((resolve,reject)=>{
    const req=new XMLHttpRequest();req.open('POST','/web-voice');req.withCredentials=true;req.setRequestHeader('Content-Type','application/json');req.setRequestHeader('X-Simba-Context',cfg.context);
    req.upload.onprogress=e=>{if(!voicePending.has(x.id))return;x.loaded=e.loaded;x.total=e.lengthComputable?e.total:0;x.percent=e.lengthComputable&&e.total>0?Math.min(100,Math.floor(e.loaded/e.total*100)):null;pendingChange(x)};
    req.upload.onload=()=>{x.phase='processing';x.percent=null;pendingChange(x,true)};
    req.onload=()=>{if(req.getResponseHeader('X-Simba-Context-Mismatch')==='1'){const err=Error('نشست تغییر کرده است. صفحه را دوباره بارگذاری کنید.');err.blocked=true;reject(err);return}let data={};try{data=JSON.parse(req.responseText)}catch{}if(req.status>=200&&req.status<300&&(data.transcribed||data.queued)){resolve(data);return}const err=Error(data.error||(req.status===401||req.status===403?'نشست یا مجوز ارسال معتبر نیست.':'ارسال ناموفق بود.'));err.pending=!!data.pending;reject(err)};
    req.onerror=()=>reject(Error('ارتباط قطع شد؛ نتیجه قطعی نیست. با همین شناسه دوباره بررسی کنید.'));
    req.onabort=()=>reject(Error('ارتباط متوقف شد؛ نتیجه قطعی نیست.'));req.ontimeout=()=>reject(Error('پاسخ سرور طول کشید؛ نتیجه قطعی نیست.'));req.timeout=240000;
    req.send(JSON.stringify({audio,waveform:x.wave,request_id:x.id,owner_uid:x.uid}))
   });
   x.eventId=Number(result.event_id)||0;x.phase='accepted';pendingChange(x,true);await x.onDone?.(result)
  }catch(e){if(!voicePending.has(x.id))return;x.phase=e.pending?'waiting':'failed';x.blocked=!!e.blocked;x.error=e.message||'ارسال ناموفق بود.';pendingChange(x,true)}
  finally{x.busy=false;pendingChange(x,true)}
 }
 function recordInline(form,onDone,options={}){
  if(!form||current)return;

  const box=document.createElement('div');box.className='voice-inline';
  box.innerHTML='<button type="button" class="voice-discard" aria-label="لغو ضبط">'+(window.SimbaIcons?.render('x',{"size":20})||'<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>')+'</button><span class="voice-clock">00:00</span><canvas aria-hidden="true"></canvas><span class="voice-state" role="status" hidden></span><button type="button" class="voice-mic-retry" aria-label="تلاش مجدد برای میکروفون">تلاش مجدد</button><button type="button" class="voice-send-now" aria-label="ارسال ویس" disabled>'+(window.SimbaIcons?.render('check',{"size":20})||'<svg viewBox="0 0 24 24"><path d="m5 12 4 4 10-10"/></svg>')+'</button>';
  form.classList.add('voice-recording');form.append(box);
  const q=x=>box.querySelector(x),send=q('.voice-send-now'),cancel=q('.voice-discard'),canvas=q('canvas'),clock=q('.voice-clock'),status=q('.voice-state'),retry=q('.voice-mic-retry');
  let stream=null,rec=null,ctx=null,raf=0,timer=0,chunks=[],size=0,start=0,finalBlob=null,cancelled=false,sending=false,closed=false,observer=null,analyser=null,values=null,history=[],samples=[],lastSample=0,lastPaint=0,smoothAmp=0,requesting=false;
  function release(){if(raf)cancelAnimationFrame(raf);clearInterval(timer);stream?.getTracks().forEach(t=>t.stop());stream=null;ctx?.close().catch(()=>{});ctx=null;}
  function artState(state){if(form.id==='message'&&form.isConnected)window.dispatchEvent(new CustomEvent('simba:assistant-voice-state',{detail:state}))}
  function clear(){if(closed)return;artState('idle');closed=true;observer?.disconnect();release();form.classList.remove('voice-recording');box.remove();if(current?.box===box)current=null;}
  function discard(){if(sending)return;cancelled=true;if(rec?.state==='recording')rec.stop();clear();}
  function show(t){status.hidden=false;status.textContent=t;canvas.hidden=true;}
  function tick(){let sec=Math.floor((Date.now()-start)/1000);clock.textContent=String(Math.floor(sec/60)).padStart(2,'0')+':'+String(sec%60).padStart(2,'0');}
  function draw(){
   if(closed||sending)return;
   const now=performance.now(),w=Math.max(1,canvas.clientWidth),h=Math.max(28,canvas.clientHeight),d=Math.min(devicePixelRatio||1,2),interval=64;
   const width=Math.round(w*d),height=Math.round(h*d);
   if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
   const c=canvas.getContext('2d');if(!c)return;
   c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,w,h);
   let amp=0;if(analyser&&values){analyser.getByteTimeDomainData(values);let sum=0;for(const value of values)sum+=((value-128)/128)**2;amp=Math.min(1,Math.sqrt(sum/values.length)*5)}
   const elapsed=lastPaint?Math.min(250,now-lastPaint):16;lastPaint=now;
   const tau=amp>smoothAmp?32:100;smoothAmp+=(amp-smoothAmp)*(1-Math.exp(-elapsed/tau));
   if(!lastSample||now-lastSample>=interval){
    if(samples.length<18000)samples.push(amp);
    history.push(smoothAmp);if(history.length>90)history.shift();lastSample=now;
   }
   const count=Math.max(1,Math.min(70,Math.floor(w/5.7))),step=w/count,shift=Math.min(1,(now-lastSample)/interval)*step;
   const color=getComputedStyle(canvas).color;c.strokeStyle=color;c.fillStyle=color;c.lineCap='round';c.lineWidth=Math.min(3,step*.55);
   for(let i=0;i<=count;i++){
    const a=history[history.length-count+i]??0,x=(i+.5)*step-shift,half=Math.max(0,Math.min(h*.42,a*h*.42)-1);
    c.globalAlpha=.45+.45*Math.min(1,a*1.6);c.beginPath();
    if(half<1){c.arc(x,h/2,c.lineWidth/2,0,2*Math.PI);c.fill()}
    else {c.moveTo(x,h/2-half);c.lineTo(x,h/2+half);c.stroke()}
   }
   c.globalAlpha=1;raf=requestAnimationFrame(draw);
  }
  function waveform(){const n=Math.min(40,samples.length);return Array.from({length:n},(_,i)=>{const a=samples.slice(Math.floor(i*samples.length/n),Math.max(Math.floor(i*samples.length/n)+1,Math.floor((i+1)*samples.length/n)));return Math.round(Math.min(1,Math.max(...a))*100)})}
  async function deliver(){if(!finalBlob||sending||closed)return;sending=true;
   if(!Number.isSafeInteger(options.uid)||!options.valid?.()){sending=false;show('نشست ارسال معتبر نیست.');return}
   const x={id:crypto.randomUUID(),uid:options.uid,blob:finalBlob,wave:waveform(),phase:'upload',percent:null,onDone,onChange:options.onChange,valid:options.valid,busy:false};
   voicePending.set(x.id,x);clear();x.onChange?.();await uploadPending(x)
  }
  current={box,discard};observer=new MutationObserver(()=>{if(!box.isConnected&&!sending)discard()});observer.observe(document.body,{childList:true,subtree:true});cancel.onclick=discard;send.onclick=()=>{if(rec?.state==='recording'){send.disabled=true;rec.stop()}else deliver()};
  async function startCapture(){if(requesting||closed||sending)return;requesting=true;box.classList.remove('mic-failed');retry.disabled=true;send.disabled=true;
   try{show('در انتظار میکروفون…');stream=await acquireMic(()=>closed,()=>show('تلاش دوباره برای اتصال میکروفون…'));if(closed){release();return}const mime=['audio/webm;codecs=opus','audio/ogg;codecs=opus','audio/mp4'].find(m=>MediaRecorder.isTypeSupported?.(m));rec=new MediaRecorder(stream,mime?{mimeType:mime,audioBitsPerSecond:64000}:{audioBitsPerSecond:64000});try{const C=window.AudioContext||window.webkitAudioContext;if(C){ctx=new C();await ctx.resume();analyser=ctx.createAnalyser();analyser.fftSize=256;ctx.createMediaStreamSource(stream).connect(analyser);values=new Uint8Array(analyser.fftSize)}}catch{}
   rec.ondataavailable=e=>{if(!e.data.size)return;size+=e.data.size;if(size>MAX){cancelled=true;rec.stop();artState('error');show('حجم صوت بیش از ظرفیت انتقال است.');return}chunks.push(e.data)};
   rec.onstop=()=>{release();if(cancelled||closed)return;finalBlob=new Blob(chunks,{type:rec.mimeType||'audio/webm'});chunks=[];if(!finalBlob.size){artState('error');show('صوتی ثبت نشد.');return}deliver()};rec.onerror=()=>{release();artState('error');show('ضبط ناموفق بود؛ لغو کنید و دوباره امتحان کنید.');send.disabled=true};
   if(closed){release();return}rec.start(250);artState('recording');start=Date.now();status.hidden=true;canvas.hidden=false;send.disabled=false;tick();timer=setInterval(tick,250);draw();
  }catch(e){release();if(!closed){const advice=await micTrouble(e);if(!closed){box.classList.add('mic-failed');show(advice);retry.disabled=false;}}}finally{requesting=false}}
  retry.onclick=()=>{startCapture()};startCapture();
 }
 // Task-only capture: one microphone, current draft, no additional dialog.
 const quickSessions=new WeakMap();
 function syncQuick(form){
  if(!form)return;const x=quickSessions.get(form),mode=x?.mode||'idle',b=form.querySelector('[data-act=quickvoice]'),st=form.querySelector('.quick-voice-status'),file=form.querySelector('.quick-voice-file input');
  if(b){if(!b._quickMic)b._quickMic=b.innerHTML;const shape=mode==='recording'?(window.SimbaIcons?.render('square')||'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2"/></svg>'):b._quickMic;if(b.innerHTML!==shape)b.innerHTML=shape;b.disabled=mode==='permission'||mode==='working';b.setAttribute('aria-pressed',String(mode==='recording'));b.setAttribute('aria-label',mode==='recording'?'پایان ضبط و تبدیل به متن':mode==='working'?'در حال تبدیل صوت به متن':mode==='permission'?'در انتظار اجازه میکروفون':'شروع ضبط ویس');b.title=b.getAttribute('aria-label')}
  if(st){st.hidden=!x?.message;st.textContent=x?.message||'';st.classList.toggle('is-error',!!x?.error)}
  if(file)file.disabled=mode!=='idle';
 }
 function quickCapture(form,onDone,file){
  let x=quickSessions.get(form);if(x&&x.mode!=='idle'){if(x.mode==='recording'&&!file)x.stop();return}
  const owner=form.closest('dialog');if(!owner?.open)return;
  let closed=false,stream=null,rec=null,chunks=[],size=0,timer=0,controller=new AbortController(),observer=null,failed=false,start=0;
  x={mode:'permission',message:'در انتظار اجازه میکروفون…',error:false,stop};quickSessions.set(form,x);
  const live=()=>!closed&&form.isConnected&&owner.open&&quickSessions.get(form)===x;
  function show(mode,message,error=false){if(!live())return;Object.assign(x,{mode,message,error});syncQuick(form)}
  function release(){clearInterval(timer);stream?.getTracks().forEach(t=>t.stop());stream=null}
  function cleanup(){if(closed)return;closed=true;controller.abort();observer?.disconnect();owner.removeEventListener('close',cleanup);if(rec?.state==='recording')try{rec.stop()}catch{}release();if(quickSessions.get(form)===x)quickSessions.delete(form)}
  function finish(msg='',err=false){release();observer?.disconnect();owner.removeEventListener('close',cleanup);if(!live())return;show('idle',msg,err)}
  function stop(){if(rec?.state==='recording'){show('working','در حال تبدیل صوت به متن…');try{rec.stop()}catch{failed=true;finish('توقف ضبط ناموفق بود. دوباره تلاش کنید.',true)}release()}}
  async function deliver(blob){
   if(!live()||failed)return;
   if(!blob?.size)return finish('صوتی ثبت نشد. دوباره تلاش کنید.',true);
   if(blob.size>MAX)return finish('حجم صوت بیش از ظرفیت ۲۰ مگابایت است.',true);
   show('working','در حال تبدیل صوت به متن…');
   try{
    const audio=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(String(reader.result).split(',')[1]);reader.onerror=no;reader.readAsDataURL(blob)});
    if(!live())return;
    const r=await fetch('/quick-transcribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({audio}),signal:controller.signal});
    const result=await r.json().catch(()=>({}));if(!live())return;
    if(!r.ok||!String(result.text||'').trim())throw Error(result.error||(r.status===413?'حجم فایل بیش از ظرفیت انتقال است.':'تبدیل صوت به متن انجام نشد.'));
    const note=await onDone(result);finish(note||'',!!note);
   }catch(e){if(live())finish(e.message||'تبدیل ناموفق بود؛ دوباره تلاش کنید.',true)}
  }
  observer=new MutationObserver(()=>{if(!live())cleanup()});observer.observe(owner,{childList:true,subtree:true,attributes:true,attributeFilter:['open']});owner.addEventListener('close',cleanup,{once:true});syncQuick(form);
  if(file){deliver(file);return}
  (async()=>{try{
   stream=await acquireMic(()=>!live(),()=>show('permission','تلاش دوباره برای اتصال میکروفون…'));if(!live()){release();return}
   const mime=['audio/webm;codecs=opus','audio/ogg;codecs=opus','audio/mp4'].find(m=>MediaRecorder.isTypeSupported?.(m));
   rec=new MediaRecorder(stream,mime?{mimeType:mime,audioBitsPerSecond:64000}:{audioBitsPerSecond:64000});
   rec.ondataavailable=e=>{if(!live()||failed||!e.data.size)return;size+=e.data.size;if(size>MAX){failed=true;stop();finish('حجم صوت بیش از ظرفیت ۲۰ مگابایت است.',true);return}chunks.push(e.data)};
   rec.onstop=()=>{release();if(live()&&!failed)deliver(new Blob(chunks,{type:rec.mimeType||'audio/webm'}));chunks=[]};
   rec.onerror=()=>{failed=true;stop();finish('ضبط ناموفق بود. دوباره تلاش کنید.',true)};
   rec.start(250);start=Date.now();show('recording','در حال ضبط • برای پایان دوباره بزنید');timer=setInterval(()=>show('recording','در حال ضبط • '+Math.floor((Date.now()-start)/1000).toLocaleString('fa-IR')+' ثانیه'),1000);
  }catch(e){release();if(live()){const advice=await micTrouble(e);if(live())finish(advice,true)}}})();
 }
 const fmt=t=>{const n=Math.max(0,Math.floor(Number(t)||0));return Math.floor(n/60)+':'+String(n%60).padStart(2,'0')};
 function player(x){const id=Number(x.voice_id);if(!Number.isSafeInteger(id)||id<1)return '';const duration=Math.max(0,Number(x.voice_duration)||0);const wave=Array.isArray(x.voice_waveform)?x.voice_waveform.slice(0,48).filter(Number.isFinite):[];
  const bars=wave.length?'<div class="voice-bars" aria-hidden="true">'+wave.map(v=>'<i style="--bar:'+Math.round(4+Math.max(0,Math.min(100,v))*.23)+'px"></i>').join('')+'</div>':'<div class="voice-trackline" aria-hidden="true"></div>';
  return `<div class="voice-player" data-duration="${duration}" dir="ltr"><button type="button" class="voice-play" aria-label="پخش پیام صوتی"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="play-shape" d="M8 5l12 7-12 7z"/><path class="pause-shape" d="M8 5h3v14H8zM14 5h3v14h-3z"/></svg></button><div class="voice-track"><div class="voice-wave">${bars}<input type="range" class="voice-seek" aria-label="موقعیت پخش" min="0" max="1000" value="0"></div><span class="voice-time">0:00 <span> / </span>${duration?fmt(duration):'--:--'}</span></div><audio preload="none" data-voice-id="${id}" src="/voice-media?id=${id}"></audio></div>`;
 }
 function wire(container){for(const p of container.querySelectorAll('.voice-player')){if(p._voiceWired)continue;p._voiceWired=true;const a=p.querySelector('audio'),b=p.querySelector('button'),seek=p.querySelector('input'),time=p.querySelector('.voice-time'),bars=[...p.querySelectorAll('.voice-bars i')];const duration=()=>Number(p.dataset.duration)|| (Number.isFinite(a.duration)?a.duration:0);const update=()=>{const d=duration(),f=d?Math.min(1,a.currentTime/d):0;seek.value=Math.round(f*1000);p.style.setProperty('--played',(f*100)+'%');bars.forEach((v,i)=>v.classList.toggle('played',i<Math.ceil(f*bars.length)));time.textContent=fmt(a.currentTime)+' / '+(d?fmt(d):'--:--');p.classList.toggle('playing',!a.paused&&!a.ended);b.setAttribute('aria-label',a.paused?'پخش پیام صوتی':'توقف پخش')};
  b.onclick=()=>{if(a.paused){container.querySelectorAll('audio').forEach(other=>{if(other!==a)other.pause()});a.play().catch(()=>{time.textContent='پخش ناموفق بود'})}else a.pause()};seek.oninput=()=>{const d=duration();if(d){try{a.currentTime=Number(seek.value)/1000*d}catch{}}update()};for(const event of ['timeupdate','playing','pause','ended','loadedmetadata','durationchange'])a.addEventListener(event,update);a.addEventListener('error',()=>{time.textContent='پخش ناموفق بود'});update();}}
 window.SimbaWebVoice={open,recordInline,quickCapture,syncQuick,player,wire,pendingFor,pendingMode,renderPending,active:()=>!!current,cancel:()=>current?.discard()};
})();
