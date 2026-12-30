const rows=document.getElementById('rows'),form=document.getElementById('draft'),status=document.getElementById('status')
let saved
function elem(tag,text){const e=document.createElement(tag);if(text)e.textContent=text;return e}
async function paint(){
 if(localStorage.getItem('simba-delegated')==='1'){rows.replaceChildren();form.hidden=true;saved=null;status.textContent='حالت آفلاین در ورود نیابتی مجاز نیست.';return}
 saved=await SimbaOffline.load();rows.replaceChildren()
 if(!saved||saved.until<Date.now()||JSON.parse(localStorage.getItem('simba-allow')||'null')!==saved.uid){form.hidden=true;if(saved?.until<Date.now()){status.textContent='زمان مشاهده تمام شده؛ تغییرات صف برای اتصال بعدی محفوظ است.'}return}
 status.textContent='آخرین دریافت '+new Date(saved.ts).toLocaleString('fa-IR')+' · '+saved.queue.length.toLocaleString('fa-IR')+' تغییر ارسال‌نشده'
 form.hidden=!saved.write
 for(const x of saved.rows){
  const q=saved.queue.find(q=>q.id===x.id);const r=elem('form');r.className='panel';let title=elem('input'),due=elem('input'),state=elem('select');title.value=q?.patch.title??x.title;title.required=true;title.maxLength=300;title.setAttribute('aria-label','عنوان کار');due.type='date';due.value=q?.patch.due??x.due;due.setAttribute('aria-label','مهلت');['برای انجام','در حال انجام','انجام شده'].forEach((s,i)=>{let o=elem('option',s);o.value=i;state.append(o)});state.value=q?.patch.state??x.state;state.setAttribute('aria-label','وضعیت');r.append(title,due,state)
  for(const a of [title,due,state])a.disabled=!saved.write||!!q
  if(saved.write&&!q){const b=elem('button','ذخیره آفلاین');b.className='primary';r.append(b);r.onsubmit=async e=>{e.preventDefault();try{await SimbaOffline.enqueue(saved.uid,x.id,x.version,'patch',{title:title.value.trim(),due:due.value,state:+state.value});await paint()}catch(e){status.textContent='ذخیره نشد؛ تغییر قبلی یا ظرفیت صف را بررسی کنید.'}}}
  if(q){r.append(elem('p',q.status==='conflict'?'تعارض؛ نسخه سرور تغییر کرده است.':'در انتظار همگام‌سازی'));let b=elem('button','حذف تغییر از صف');b.type='button';b.onclick=async()=>{if(confirm('تغییر ارسال‌نشده حذف شود؟')){await SimbaOffline.remove(saved.uid,q.key);await paint()}};r.append(b)}
  rows.append(r)
 }
 for(const q of saved.queue.filter(q=>q.action==='create')){const r=elem('div');r.className='panel';r.append(elem('p',q.patch.title+' · '+(q.status==='conflict'?'تعارض':'در انتظار ارسال')));let b=elem('button','حذف از صف');b.onclick=async()=>{if(confirm('پیش‌نویس حذف شود؟')){await SimbaOffline.remove(saved.uid,q.key);await paint()}};r.append(b);rows.append(r)}
}
form.onsubmit=async e=>{e.preventDefault();if(!saved||localStorage.getItem('simba-delegated')==='1')return;try{await SimbaOffline.enqueue(saved.uid,crypto.randomUUID(),0,'create',{title:form.elements.title.value.trim(),due:form.elements.due.value,state:0});form.reset();await paint()}catch(e){status.textContent='ثبت نشد؛ ظرفیت صف یا مجوز آفلاین را بررسی کنید.'}}
paint().catch(()=>{status.textContent='ذخیره آفلاین در این مرورگر در دسترس نیست.'})
addEventListener('online',()=>{status.textContent+=' · اتصال برقرار شد؛ برای ارسال تغییرات دکمه بازگشت را بزنید.'})
