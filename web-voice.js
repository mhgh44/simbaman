/* Browser recording/File API; audio only sent after explicit Send. */
(()=>{
 const MAX=20*1024*1024;
 function open(onDone,options={}){
  const dialog=document.createElement('dialog');dialog.className='web-voice-dialog';dialog.dir='rtl';dialog.setAttribute('aria-labelledby','webvoice-title');
  dialog.innerHTML='<header><h2 id="webvoice-title">پیام صوتی</h2><button class="voice-close" type="button" aria-label="بستن">×</button></header><p class="voice-help">ویس ضبط یا فایل صوتی انتخاب کنید. فقط متن حاصل از تبدیل آفلاین به دستیار ChatGPT داده می‌شود.</p><div class="voice-buttons"><button type="button" class="voice-record line-btn">🎙️ شروع ضبط</button><button type="button" class="voice-pick line-btn">📎 انتخاب فایل</button><input type="file" accept="audio/*,.ogg,.webm,.m4a,.mp3,.wav,.flac,.amr" hidden></div><div class="voice-state" role="status">هنوز صوتی انتخاب نشده است.</div><audio controls hidden></audio><p class="voice-error" role="alert"></p><footer><button type="button" class="voice-send primary" disabled>ارسال ویس</button><button type="button" class="voice-cancel">انصراف</button></footer>';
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
   if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){error.textContent='مرورگر اجازه ضبط نمی‌دهد؛ از گزینه انتخاب فایل استفاده کنید.';return}
   error.textContent='';clearAudio();record.disabled=true;pick.disabled=true;state.textContent='در انتظار اجازه میکروفون…';
   try{
    stream=await navigator.mediaDevices.getUserMedia({audio:true});
    if(closed){stopTracks();return}
    const mime=['audio/webm;codecs=opus','audio/ogg;codecs=opus','audio/mp4'].find(m=>MediaRecorder.isTypeSupported?.(m));
    rec=new MediaRecorder(stream,mime?{mimeType:mime,audioBitsPerSecond:64000}:{audioBitsPerSecond:64000});
    chunks=[];size=0;oversize=false;start=Date.now();
    rec.ondataavailable=e=>{if(!e.data.size)return;size+=e.data.size;if(size>MAX){oversize=true;stop();return}chunks.push(e.data)};
    rec.onstop=()=>{stopTracks();clearInterval(timer);record.textContent='🎙️ ضبط مجدد';pick.disabled=false;if(closed)return;if(oversize){error.textContent='حجم صوت بیش از ظرفیت انتقال است؛ ضبط ذخیره نشد.';state.textContent='ضبط متوقف شد';return}select(new Blob(chunks,{type:rec.mimeType||'audio/webm'}));chunks=[]};
    rec.onerror=()=>{stop();error.textContent='ضبط صدا ناموفق بود.'};
    rec.start(500);record.textContent='⏹️ پایان ضبط';record.disabled=false;state.textContent='در حال ضبط…';
    timer=setInterval(()=>state.textContent='در حال ضبط • '+Math.floor((Date.now()-start)/1000).toLocaleString('fa-IR')+' ثانیه',500);
   }catch(e){stopTracks();error.textContent='دسترسی به میکروفون برقرار نشد؛ اجازه مرورگر را بررسی کنید یا فایل صوتی انتخاب کنید.';state.textContent='ضبط شروع نشد';record.disabled=false;pick.disabled=false}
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
 window.SimbaWebVoice={open};
})();
