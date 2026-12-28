let installPrompt,settingsTab='look'
const queueKey=id=>'simba-queue-'+id
const readLocal=k=>{try{return JSON.parse(localStorage.getItem(k)||'null')}catch{return null}}
const enabled=()=>!!me&&readLocal('simba-allow')===me.id
function remember(){
 if(!enabled())return
 try{localStorage.setItem('simba-last',JSON.stringify({uid:me.id,ts:Date.now(),until:Date.now()+28800000,write,tasks:db.tasks.filter(x=>x.uid===me.id).map(({title,state,due})=>({title,state,due}))}))}catch{toast('فضای مرورگر برای ذخیره آفلاین کافی نیست.')}
}
function clearDevice(){try{localStorage.removeItem('simba-last');localStorage.removeItem('simba-allow')}catch{}}
async function drafts(data){
 if(readLocal('simba-allow')!==data.me.id)clearDevice()
 const k=queueKey(data.me.id),q=readLocal(k)||[]
 if(!q.length)return data
 try{while(q.length){await api('/offline-create',q[0]);q.shift();localStorage.setItem(k,JSON.stringify(q))}
 toast('وظایف آفلاین ثبت شد')}catch(e){toast('پیش‌نویس آفلاین ارسال نشد. دوباره تلاش کنید.')}
 return api('/state')
}
if('serviceWorker' in navigator){
 navigator.serviceWorker.register('/sw.js').catch(()=>{})
 navigator.serviceWorker.addEventListener('message',e=>{if(e.data==='alerts'&&me&&!modal.open)run(()=>act('go:alerts'))})
}
addEventListener('beforeinstallprompt',e=>{e.preventDefault();installPrompt=e})
addEventListener('offline',()=>{document.body.classList.add('lost')})
addEventListener('online',()=>{document.body.classList.remove('lost');if(me&&!modal.open)run(()=>load())})
async function changePush(turnOn){
 if(!('serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window)){throw Error('این مرورگر اعلان را پشتیبانی نمی‌کند. در آیفون ابتدا سیمبا را به صفحهٔ اصلی اضافه کنید.')}
 if(turnOn&&await Notification.requestPermission()!=='granted')throw Error('مجوز اعلان را از تنظیمات مرورگر فعال کنید.')
 const reg=await navigator.serviceWorker.getRegistration()
 if(!reg?.active)throw Error('برنامه هنوز آماده نیست. صفحه را تازه کنید.')
 let sub=await reg.pushManager.getSubscription()
 if(!turnOn){
 if(sub){await api('/push-disable',{endpoint:sub.endpoint});await sub.unsubscribe()}
 localStorage.removeItem('simba-push');return}
 if(!sub){let {key}=await api('/push-key')
 sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:Uint8Array.from(atob(key.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))})}
 await api('/push-enable',sub.toJSON());localStorage.setItem('simba-push',JSON.stringify(me.id))
}
function devicePanel(){
 const on=readLocal('simba-push')===me.id&&window.Notification?.permission==='granted'
 return `<div class="settingrow"><div><h3>نصب سیمبا</h3><small>از صفحهٔ اصلی با یک لمس وارد شوید.</small></div>${btn('install','راهنمای نصب','download')}</div><div class="settingrow"><div><h3>اعلان این دستگاه</h3><small>برای حفظ حریم خصوصی، متن کار روی صفحهٔ قفل نشان داده نمی‌شود.</small></div>${btn('push:'+(on?'off':'on'),on?'خاموش کردن':'فعال کردن','bell')}</div><div class="settingrow"><div><h3>وظایف من در حالت آفلاین</h3><small>فقط روی دستگاه شخصی فعال کنید. عنوان، مهلت و وضعیت تا ۸ ساعت و پیش‌نویس‌ها تا زمان ارسال در مرورگر می‌مانند.</small></div>${btn('offline',enabled()?'پاک کردن داده‌ها':'فعال کردن','monitor')}</div>`
}
const digits=s=>s.replace(/[0-9]/g,n=>'۰۱۲۳۴۵۶۷۸۹'[n])
function dateLabel(k,v){
 if(!v)return k==='remind'?'انتخاب ساعت':k==='when'?'انتخاب تاریخ و ساعت':'انتخاب تاریخ'
 if(k==='remind')return digits(v)
 return fa(v.slice(0,10),{dateStyle:'long'})+(k==='when'?'  ·  '+digits(v.slice(11)):'')
}
function shamsi(label,key,value=''){
 return `<div class="datefield"><span>${label}</span><input type="hidden" name="${key}" value="${esc(value)}"><button type="button" aria-haspopup="dialog" data-picker="${key}">${icon('calendar-days')}<span>${dateLabel(key,value)}</span></button></div>`
}
function picker(trigger){
 let k=trigger.dataset.picker,field=trigger.previousElementSibling,v=field.value
 let day=k==='remind'?today():v.slice(0,10)||today(),month=day
 const box=document.createElement('dialog');box.className='jalali'
 const options=(n,v)=>Array.from({length:n},(_,i)=>`<option value="${i}" ${+v===i?'selected':''}>${digits(String(i).padStart(2,'0'))}</option>`).join('')
 let [hh,mm]=(v.includes(':')?v.slice(-5):'09:00').split(':')
 box.innerHTML=`<div class="row"><h2>${k==='remind'?'ساعت یادآوری':k==='when'?'تاریخ و ساعت':'سررسید'}</h2><button data-p="cancel" class="flat" aria-label="بستن">${icon('x')}</button></div><div class="jgrid"></div>${k==='due'?'':`<div class="clockrow"><b>به وقت تهران</b><div dir="ltr"><select aria-label="ساعت">${options(24,hh)}</select> : <select aria-label="دقیقه">${options(60,mm)}</select></div></div>`}<div class="jfoot"><button data-p="ok" class="primary">تأیید</button>${k==='when'?'':'<button data-p="clear" class="flat">پاک کردن</button>'}</div>`
 document.body.append(box)
 const grid=box.querySelector('.jgrid')
 function draw(){
 if(k==='remind')return
 let start=shift(month,1-jd(month)),d=start,pad=(date(start).getUTCDay()+1)%7
 let days='<i></i>'.repeat(pad)
 do{
 days+=`<button data-p="day" data-value="${d}" aria-label="${fa(d,{dateStyle:'full'})}" aria-pressed="${d===day}" class="${d===day?'primary':d===today()?'active':'flat'}">${num(jd(d))}</button>`
 d=shift(d,1)
 }while(jd(d)!==1)
 grid.innerHTML=`<div class="row"><button aria-label="ماه قبل" data-p="month" data-value="${shift(start,-1)}">${icon('chevron-right')}</button><strong aria-live="polite">${fa(start,{month:'long'})+' '+fa(start,{year:'numeric'})}</strong><button aria-label="ماه بعد" data-p="month" data-value="${d}">${icon('chevron-left')}</button></div><div class="jdays">${['ش','ی','د','س','چ','پ','ج'].map(x=>'<small>'+x+'</small>').join('')}${days}</div><div class="jshort">${['امروز','فردا','هفتهٔ بعد'].map((x,i)=>`<button data-p="day" data-value="${shift(today(),[0,1,7][i])}">${x}</button>`).join('')}</div>`
 }
 draw()
 box.onclick=e=>{
 let b=e.target.closest('[data-p]');if(!b)return
 let {p,value}=b.dataset
 if(p==='cancel')return box.close()
 if(p==='day'||p==='month'){month=value;if(p==='day')day=value;draw();box.querySelector(p==='day'?'[aria-pressed=true]':'[data-p=month]').focus({preventScroll:true});return}
 const clock=Array.from(box.querySelectorAll('select'),s=>s.value.padStart(2,'0')).join(':')
 field.value=p==='clear'?'':k==='due'?day:k==='when'?day+'T'+clock:clock
 trigger.querySelector('span').textContent=dateLabel(k,field.value)
 box.close()
 }
 box.onclose=()=>{box.remove();trigger.focus()}
 box.showModal()
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-picker]');if(b)picker(b)})
function persianDate(iso){
 const part=k=>fa(iso,{[k]:k==='month'||k==='weekday'?'long':'numeric'})
 return part('weekday')+'، '+part('day')+' '+part('month')+' '+part('year')
}
function notificationRows(){
 let pending=feed.pending,notes=feed.notes,unread=notes.filter(x=>!x.seen).length
 const time=t=>`<time>${persianDate(tehranDay(t))} · <bdi dir="ltr">${new Date(t*1000).toLocaleTimeString('fa-IR',{hour:'2-digit',minute:'2-digit',hourCycle:'h23',timeZone:'Asia/Tehran'})}</bdi></time>`
 const row=(n,meta,actions,pending)=>`<article class="notice ${pending?'planned':n.seen?'seen':'fresh'}"><span>${icon(pending?'calendar-days':'bell')}</span><div><p dir="auto">${esc(n.text)}</p><small>${time(n.ts)} · ${meta}</small></div><div class="noticeacts">${actions}</div></article>`
 return (pending.length?`<h3>یادآوری‌های پیش رو <small>${num(pending.length)}</small></h3>`+pending.map(n=>row(n,({1:'روزانه',7:'هفتگی'})[n.period]||'یک‌بار',n.personal?btn('cancel:'+n.id,'لغو','','flat'):'',true)).join(''):'')+
 `<div class="row"><h3>اعلان‌ها <small>${unread?num(unread)+' خوانده‌نشده':''}</small></h3>${unread?btn('read','خواندن همه','check','flat'):''}</div>`+
 (notes.map(n=>row(n,({local:'داخل سیمبا',queued:'صف بله',sent:'ارسال به بله',failed:'خطای ارسال',sending:'در حال ارسال'})[n.status]||'داخل سیمبا',
 (!n.seen?btn('seen:'+n.id,'خواندم','check','flat'):'')+(n.status==='failed'&&!n.task&&feed.linked?btn('retry:'+n.id,'ارسال دوباره','','flat'):'')+(n.task&&db.tasks.some(t=>t.id===n.task)?btn('edit:tasks:'+n.task,'مشاهده','arrow-up-right','flat'):''),false)).join('')||`<div class="quiet">${icon('bell')}<b>فعلاً اعلان تازه‌ای ندارید</b><small>یادآوری‌ها و تغییرات وظایف اینجا نمایش داده می‌شوند.</small></div>`)
}
