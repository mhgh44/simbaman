(()=>{'use strict';
const el=(tag,cls,t)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(t!==undefined)n.textContent=t;return n};
const b=(t,fn,cls='line-btn')=>{const x=el('button',cls,t);x.type='button';x.onclick=fn;return x};
const fmt=v=>v?new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'medium',timeStyle:'short',hourCycle:'h23',timeZone:'Asia/Tehran'}).format(new Date(v*1000)):'نامشخص';
async function req(path,data){const r=await fetch(path,data===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error(r.status===401?'نشست شما پایان یافته است.':r.status===403?'مجوز مشاهده ندارید.':'ارتباط یا ثبت انجام نشد.');return r.json()}
let active=null;
function modal(title,sub){
 if(active?.open)active.close();
 const origin=document.activeElement,d=el('dialog','usr-dialog');active=d;d.dir='rtl';d.lang='fa';d.setAttribute('aria-labelledby','usr-title');
 const h=el('header','usr-head'),head=el('div'),label=el('h2','',title);label.id='usr-title';head.append(label,el('p','usr-muted',sub));const close=b('×',()=>d.close(),'usr-close');close.setAttribute('aria-label','بستن');h.append(head,close);
 const main=el('div','usr-content'),status=el('p','usr-status');status.setAttribute('role','status');status.setAttribute('aria-live','polite');d.append(h,status,main);document.body.append(d);
 d.addEventListener('close',()=>{d.remove();if(active===d)active=null;if(origin?.isConnected)origin.focus()});d.showModal();close.focus();
 return {d,main,status}
}
function setStatus(m,text,error=false){m.status.textContent=text;m.status.classList.toggle('usr-error',error)}
function details(label,value){const d=el('div','usr-detail');d.append(el('span','usr-muted',label),el('span','',value));return d}
async function openSessions(){
 const m=modal('نشست‌ها و دستگاه‌ها','دستگاه‌هایی که با حساب شما وارد سیمبا شده‌اند.');let busy=false,rows=[];
 function confirm(text,op){
  if(busy)return;const box=el('section','usr-confirm');box.append(el('p','',text));const actions=el('div','usr-actions');
  actions.append(b('انصراف',()=>box.remove()),b('پایان نشست',()=>revoke(op,box),'usr-danger'));box.append(actions);m.main.querySelector('.usr-confirm')?.remove();m.main.prepend(box);actions.firstChild.focus()
 }
 async function revoke(op,box){
  if(busy)return;busy=true;box.inert=true;setStatus(m,'در حال پایان دادن…');
  try{await req('/user-sessions',op);if(m.d.open)await load('نشست انتخابی پایان یافت.')}
  catch(e){setStatus(m,e.message,true);box.inert=false}finally{busy=false}
 }
 function render(){
  m.main.replaceChildren();
  const bar=el('div','usr-bar');bar.append(el('strong','',rows.length.toLocaleString('fa-IR')+' نشست فعال'));
  const all=b('خروج از سایر دستگاه‌ها',()=>confirm('همه نشست‌ها به جز همین دستگاه پایان یابند؟',{op:'others'}),'usr-danger');all.disabled=!rows.some(x=>!x.current);bar.append(all);m.main.append(bar);
  if(!rows.length)m.main.append(el('p','usr-muted','نشست فعالی یافت نشد.'));
  for(const s of rows){
   const item=el('article','usr-session'),top=el('div','usr-row'),title=el('strong','',s.browser||'دستگاه ناشناس');top.append(title);
   if(s.current)top.append(el('span','usr-current','نشست فعلی'));else top.append(b('پایان نشست',()=>confirm('دسترسی این دستگاه به حساب شما پایان یابد؟',{op:'revoke',id:s.id}),'usr-danger'));
   item.append(top);const grid=el('div','usr-grid');grid.append(details('زمان ورود',fmt(s.login_at)),details('آخرین فعالیت',fmt(s.last_seen)),details('انقضا',fmt(s.expires)));item.append(grid);m.main.append(item)
  }
 }
 async function load(success=''){setStatus(m,'در حال بارگیری…');try{const data=await req('/user-sessions');if(!m.d.open)return;rows=data.sessions||[];render();setStatus(m,success)}catch(e){if(m.d.open){setStatus(m,e.message,true);m.main.replaceChildren(b('تلاش مجدد',()=>load()))}}}
 await load()
}
const KIND={user:'حساب کاربری',session:'نشست',invite:'دعوت',role:'نقش',group:'گروه',project:'پروژه',task:'کار',subtask:'زیرکار',doc:'سند',folder:'پوشه',sheet:'کاربرگ',record:'رکورد',column:'ستون',attachment:'پیوست',report:'گزارش',dashboard:'داشبورد',automation:'اتوماسیون',settings:'تنظیمات',workspace:'فضای کاری'};
const OP={'session.login':'ورود','session.revoke':'پایان نشست','user.create':'ایجاد حساب','user.edit':'ویرایش حساب','user.disable':'غیرفعال‌سازی','user.enable':'فعال‌سازی','user.signout':'خروج از دستگاه‌ها','user.revoke':'لغو دعوت','user.invite':'دعوت مجدد','project.member_remove':'حذف عضو پروژه'};
const CHANNEL={web:'وب',bale:'بله',mcp:'MCP',automation:'اتوماسیون',api:'API',system:'سیستم'};
async function openActivity(options={}){
 const m=modal('گزارش فعالیت','رویدادهای مدیریتی و نشست‌های ثبت‌شده. اطلاعات محرمانه نمایش داده نمی‌شود.');
 let before=null,busy=false;
 const filters=el('div','usr-filters'),kind=el('select');kind.setAttribute('aria-label','نوع موجودیت');
 kind.append(new Option('همه موجودیت‌ها',''));for(const [k,v] of Object.entries(KIND))kind.append(new Option(v,k));
 const person=el('select');person.setAttribute('aria-label','کاربر');person.append(new Option('همه کاربران',''));for(const x of (options.people||[]))person.append(new Option(x.name||x.username,String(x.id)));
 const data=el('div','usr-events'),more=b('نمایش بیشتر',()=>load(false));more.hidden=true;
 filters.append(kind,person,b('اعمال فیلتر',()=>load(true)));m.main.append(filters,data,more);
 async function load(reset){
  if(busy)return;busy=true;more.disabled=true;if(reset){before=null;data.replaceChildren()}setStatus(m,'در حال بارگیری…');
  const q=new URLSearchParams({limit:'30'});if(before)q.set('before',String(before));if(kind.value)q.set('kind',kind.value);if(person.value)q.set('actor',person.value);
  try{
   const r=await req('/user-activity?'+q);if(!m.d.open)return;
   for(const event of r.events||[]){
    const article=el('article','usr-event'),top=el('div','usr-row'),status=el('span',event.result==='ok'?'usr-current':'usr-error',event.result==='ok'?'موفق':event.result==='denied'?'رد شده':'خطا');
    top.append(el('strong','',OP[event.operation]||event.operation),status);article.append(top);
    const person=(options.people||[]).find(x=>x.id===event.actor);const grid=el('div','usr-grid');
    grid.append(details('انجام‌دهنده',person?.name||'شناسه '+event.actor),details('موجودیت',KIND[event.kind]||event.kind),details('کانال',CHANNEL[event.channel]||event.channel),details('زمان',fmt(event.ts)));article.append(grid);
    const changes=Object.entries(event.changes||{}).filter(([,v])=>v!==null);
    if(changes.length){const line=el('p','usr-muted');line.textContent=changes.map(([k,v])=>k+': '+(typeof v==='object'?String(v.before??'—')+' ← '+String(v.after??'—'):String(v))).join(' · ');article.append(line)}
    data.append(article)
   }
   if(!data.childElementCount)data.append(el('p','usr-muted','رویدادی یافت نشد.'));
   const items=r.events||[];before=items.at(-1)?.id??before;more.hidden=items.length<30;setStatus(m,'')
  }catch(e){if(m.d.open)setStatus(m,e.message,true)}finally{busy=false;more.disabled=false}
 }
 await load(true)
}
window.SimbaUsers={openSessions,openActivity};
})();
