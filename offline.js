/* The offline shell is self-contained; theme preferences contain no account data. */
(()=>{
 const h=document.documentElement;
 const modes=['light','dark','system'],accents=['amber','iris','teal','sea','blue','rose'];
 const safely=f=>{try{return f()}catch{return null}};
 function cookie(key,valid){return safely(()=>{for(const entry of document.cookie.split(';')){const [k,v]=entry.trim().split('=');if(k===key&&valid.includes(v))return v}return null})}
 function pref(name,key,valid,fallback){const local=safely(()=>localStorage.getItem(key));return cookie(name,valid)||(valid.includes(local)?local:fallback)}
 const system=matchMedia('(prefers-color-scheme: dark)');
 function theme(){const mode=pref('__Host-simba-theme','simba.boot.theme',modes,'light');const dark=mode==='dark'||(mode==='system'&&system.matches);h.dataset.theme=dark?'dark':'light';h.dataset.accent=pref('__Host-simba-accent','simba.boot.accent',accents,'amber');document.querySelector('meta[name=theme-color]').content=dark?'#15191f':'#fff'}
 theme();if(system.addEventListener)system.addEventListener('change',theme);
 addEventListener('storage',e=>{if(e.key===null||e.key==='simba.boot.theme'||e.key==='simba.boot.accent')theme()});
})();
document.addEventListener('DOMContentLoaded',()=>{
 const rows=document.getElementById('rows'),form=document.getElementById('draft'),status=document.getElementById('status'),statusTitle=document.getElementById('status-title'),work=document.getElementById('work'),reconnect=document.getElementById('reconnect');
 let saved=null,timer,epoch=0;
 function elem(tag,text){const e=document.createElement(tag);if(text)e.textContent=text;return e}
 function info(title,text){statusTitle.textContent=title;status.textContent=text}
 function delegated(){try{return localStorage.getItem('simba-delegated')==='1'}catch{return true}}
 function allowed(s){try{return !!s&&s.until>Date.now()&&JSON.parse(localStorage.getItem('simba-allow')||'null')===s.uid&&!delegated()}catch{return false}}
 function clearPrivateView(){clearTimeout(timer);rows.replaceChildren();form.reset();form.hidden=true;work.hidden=true;document.body.classList.remove('has-data');saved=null}
 function valid(s,write=false){return saved===s&&allowed(s)&&(!write||s.write)}
 async function paint(){
  const rev=++epoch;clearPrivateView();
  if(delegated()){info('دسترسی آفلاین','حالت آفلاین در ورود نیابتی مجاز نیست.');return}
  let s;try{s=await SimbaOffline.load()}catch{if(rev===epoch)info('دسترسی آفلاین','ذخیرهٔ آفلاین در این مرورگر در دسترس نیست.');return}
  if(rev!==epoch)return;
  if(delegated()){info('دسترسی آفلاین','حالت آفلاین در ورود نیابتی مجاز نیست.');return}
  if(!allowed(s)){info('دسترسی آفلاین',s?.until<=Date.now()?'زمان مشاهده تمام شده؛ تغییرات صف برای اتصال بعدی محفوظ است.':'دسترسی آفلاین در تنظیمات دستگاه فعال نشده است.');return}
  saved=s;work.hidden=false;document.body.classList.add('has-data');form.hidden=!s.write;
  info('دسترسی به کارهای آفلاین','آخرین دریافت '+new Date(s.ts).toLocaleString('fa-IR')+' · '+s.queue.length.toLocaleString('fa-IR')+' تغییر ارسال‌نشده');
  timer=setTimeout(()=>paint(),Math.min(2147483647,Math.max(0,s.until-Date.now()+10)));
  function field(label,control){const wrap=elem('label',label);wrap.append(control);return wrap}
  function removeButton(q,text,question){const b=elem('button',text);b.type='button';b.onclick=async()=>{if(!valid(s))return paint();if(confirm(question)&&valid(s)){try{await SimbaOffline.remove(s.uid,q.key);await paint()}catch{info('همگام‌سازی','حذف تغییر از صف انجام نشد.')}}};return b}
  for(const x of s.rows){
   const q=s.queue.find(q=>q.id===x.id);const r=elem('form');r.className='panel';let title=elem('input'),due=elem('input'),state=elem('select');title.value=q?.patch.title??x.title;title.required=true;title.maxLength=300;due.type='date';due.value=q?.patch.due??x.due;['برای انجام','در حال انجام','انجام شده'].forEach((label,i)=>{let o=elem('option',label);o.value=i;state.append(o)});state.value=q?.patch.state??x.state;r.append(field('عنوان کار',title),field('مهلت',due),field('وضعیت',state));
   for(const a of [title,due,state])a.disabled=!s.write||!!q;
   if(s.write&&!q){const b=elem('button','ذخیره آفلاین');b.className='primary';r.append(b);r.onsubmit=async e=>{e.preventDefault();if(!valid(s,true))return paint();try{await SimbaOffline.enqueue(s.uid,x.id,x.version,'patch',{title:title.value.trim(),due:due.value,state:+state.value});await paint()}catch{info('ذخیرهٔ آفلاین','ذخیره نشد؛ تغییر قبلی یا ظرفیت صف را بررسی کنید.')}}}
   if(q){const msg=elem('p',q.status==='conflict'?'تعارض؛ نسخه سرور تغییر کرده است.':'در انتظار همگام‌سازی');msg.className='queue-tag';r.append(msg,removeButton(q,'حذف تغییر از صف','تغییر ارسال‌نشده حذف شود؟'))}
   rows.append(r);
  }
  for(const q of s.queue.filter(q=>q.action==='create')){const r=elem('div');r.className='panel';r.append(elem('p',q.patch.title));const msg=elem('p',q.status==='conflict'?'تعارض':'در انتظار ارسال');msg.className='queue-tag';r.append(msg,removeButton(q,'حذف از صف','پیش‌نویس حذف شود؟'));rows.append(r)}
 }
 form.onsubmit=async e=>{e.preventDefault();const s=saved;if(!valid(s,true))return paint();try{await SimbaOffline.enqueue(s.uid,crypto.randomUUID(),0,'create',{title:form.elements.title.value.trim(),due:form.elements.due.value,state:0});form.reset();await paint()}catch{info('ذخیرهٔ آفلاین','ثبت نشد؛ ظرفیت صف یا مجوز آفلاین را بررسی کنید.')}};
 addEventListener('storage',e=>{if(e.key===null||e.key==='simba-allow'||e.key==='simba-delegated')paint()});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&saved&&!allowed(saved))paint()});
 addEventListener('online',()=>{const t=status.textContent;if(!t.includes('اتصال برقرار شد'))status.textContent=t+' · اتصال برقرار شد؛ برای ارسال تغییرات دکمهٔ بازگشت را بزنید.'});
 paint();
});
