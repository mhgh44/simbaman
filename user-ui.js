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
async function openTransfer(source,options={}){
 const m=modal('انتقال کارهای باز','کارهای تکمیل‌شده و سابقه مسئول قبلی تغییر نمی‌کنند.');
 let data=null,target='',busy=false,selected=new Set();
 const recipient=el('select');recipient.setAttribute('aria-label','مسئول جدید');recipient.append(new Option('مسئول جدید را انتخاب کنید',''));
 const list=el('div','usr-transfer-list'),bar=el('div','usr-actions'),save=b('انتقال کارهای انتخاب‌شده',confirm,'primary');save.disabled=true;
 const targetLabel=el('label','usr-transfer-field');targetLabel.append(el('span','usr-muted','مسئول جدید'),recipient);bar.append(save);m.main.append(targetLabel,list,bar);
 function enable(){save.disabled=busy||!target||!selected.size;save.textContent=selected.size?'انتقال '+selected.size.toLocaleString('fa-IR')+' کار':'انتقال کارهای انتخاب‌شده'}
 function render(){
  list.replaceChildren();selected.clear();if(!data.tasks.length)list.append(el('p','usr-muted','کار بازی برای انتقال وجود ندارد.'));
  for(const t of data.tasks){const row=el('label','usr-transfer-row'),check=el('input');check.type='checkbox';check.disabled=!t.eligible;check.onchange=()=>{check.checked?selected.add(t.id):selected.delete(t.id);enable()};
   const name=el('span','',t.title);row.append(check,name);if(!t.eligible)row.append(el('small','usr-muted','مسئول جدید به پروژه دسترسی ندارد.'));list.append(row)}
  enable()
 }
 async function load(){
  busy=true;enable();setStatus(m,'در حال بررسی…');
  try{const q=new URLSearchParams({source:String(source)});if(target)q.set('target',target);data=await req('/user-transfer?'+q);if(!m.d.open)return;
   recipient.replaceChildren(new Option('مسئول جدید را انتخاب کنید',''));for(const x of data.recipients||[])recipient.append(new Option(x.name,String(x.id)));recipient.value=target;
   render();setStatus(m,'مسئول فعلی: '+data.source.name)
  }catch(e){setStatus(m,e.message,true)}finally{busy=false;enable()}
 }
 recipient.onchange=()=>{target=recipient.value;load()};
 function confirm(){
  if(!data||!selected.size||busy)return;
  m.main.querySelector('.usr-confirm')?.remove();const box=el('section','usr-confirm');box.append(el('p','',selected.size.toLocaleString('fa-IR')+' کار به '+data.target.name+' منتقل شود؟ شناسه و تاریخچه کارها حفظ می‌شوند.'));
  const actions=el('div','usr-actions');actions.append(b('انصراف',()=>box.remove()),b('تأیید انتقال',async()=>{if(busy)return;busy=true;box.inert=true;enable();setStatus(m,'در حال انتقال…');
    try{const out=await req('/user-transfer',{source:Number(source),target:Number(target),tasks:[...selected],rev:data.rev});if(m.d.open){setStatus(m,out.transferred.toLocaleString('fa-IR')+' کار منتقل شد.');box.remove();await load()}if(options.onSaved)await options.onSaved()}
    catch(e){setStatus(m,e.message,true);box.inert=false}finally{busy=false;enable()}
  },'primary'));box.append(actions);m.main.append(box);actions.firstChild.focus()
 }
 await load()
}
async function openAssignment(){
 const m=modal('مجوز ارجاع کار','پیش‌فرض: همه اعضای واجد شرایط. محدودیت پروژه خصوصی همچنان برقرار است.');
 let data=null,busy=false;
 const subject=el('select'),mode=el('select'),create=el('input'),assign=el('input'),targets=el('div','usr-assignment-targets'),search=el('input'),bar=el('div','usr-actions');
 const modes={all:'همه اعضای واجد شرایط',self:'فقط خود کاربر',selected:'خود و افراد، گروه‌ها یا نقش‌های انتخابی',project:'اعضای پروژه',none:'بدون ارجاع'};
 for(const [k,v] of Object.entries(modes))mode.append(new Option(v,k));
 create.type=assign.type='checkbox';search.type='search';search.placeholder='جست‌وجوی افراد، گروه‌ها یا نقش‌ها';
 subject.setAttribute('aria-label','دامنه تنظیم مجوز');mode.setAttribute('aria-label','محدوده گیرندگان');search.setAttribute('aria-label','جست‌وجوی گیرندگان');
 const label=(title,control)=>{const a=el('label','usr-transfer-field');a.append(el('span','usr-muted',title),control);return a};
 const checkbox=(title,control)=>{const a=el('label','usr-transfer-row');a.append(control,el('span','',title));return a};
 const save=b('ذخیره تنظیمات',confirm,'primary');bar.append(save);m.main.append(label('اعمال برای',subject),checkbox('اجازه ایجاد کار',create),checkbox('اجازه تعیین یا تغییر مسئول',assign),label('محدوده گیرندگان',mode),search,targets,el('small','usr-muted','محدودیت‌های همزمان کاربر، نقش و گروه با هم اعمال می‌شوند.'),bar);
 const options=()=>[...data.users.map(x=>['user',String(x.id),x.name,x.role]),...data.groups.map(x=>['group',x.id,x.name]),...data.roles.map(x=>['role',x.id,x.name])];
 const key=(kind,id)=>kind+':'+id;let chosen=new Set();
 const read=()=>{const [k,v]=subject.value.split(/:(.*)/s);return data.policies.find(x=>x.subject_kind===k&&x.subject===v)};
 function paintTargets(){targets.replaceChildren();targets.hidden=search.hidden=mode.value!=='selected';if(targets.hidden)return;
  const q=search.value.trim().toLowerCase();for(const [kind,id,name] of options()){
   if(q&&!name.toLowerCase().includes(q))continue;
   const box=el('input');box.type='checkbox';box.checked=chosen.has(key(kind,id));box.onchange=()=>{box.checked?chosen.add(key(kind,id)):chosen.delete(key(kind,id))};
   targets.append(checkbox(name+' · '+({user:'فرد',group:'گروه',role:'نقش'}[kind]),box))
  }}
 function render(){const r=read()||data.default;mode.value=r.mode;create.checked=r.create_ok;assign.checked=r.assign_ok;chosen=new Set((r.targets||[]).map(x=>key(x.kind,x.id)));paintTargets();save.disabled=busy||!subject.value}
 mode.onchange=paintTargets;search.oninput=paintTargets;subject.onchange=render;
 async function load(){busy=true;save.disabled=true;setStatus(m,'در حال دریافت تنظیمات…');try{
  const prev=subject.value;data=await req('/assignment-policy');if(!m.d.open)return;
  subject.replaceChildren();for(const [kind,id,name,role] of options()){
   if(kind==='user'&&['owner','admin'].includes(role)||kind==='role'&&['owner','admin'].includes(id))continue;
   subject.append(new Option(name+' · '+({user:'فرد',group:'گروه',role:'نقش'}[kind]),key(kind,id)))
  }
  if(Array.from(subject.options).some(o=>o.value===prev))subject.value=prev;
  setStatus(m,'');render();
 }catch(e){setStatus(m,e.message,true)}finally{busy=false;save.disabled=!data||!subject.value}}
 function confirm(){if(busy||!subject.value)return;m.main.querySelector('.usr-confirm')?.remove();const box=el('section','usr-confirm');box.append(el('p','','محدوده جدید برای '+subject.selectedOptions[0].textContent+' ذخیره شود؟'));const controls=el('div','usr-actions');
 const [k,v]=subject.value.split(/:(.*)/s),r=read(),vals=mode.value==='selected'?[...chosen].map(x=>{const [kind,id]=x.split(/:(.*)/s);return {kind,id}}):[];
 const draft={subject_kind:k,subject:v,create_ok:create.checked,assign_ok:assign.checked,mode:mode.value,targets:vals,revision:r?.revision||0};
 controls.append(b('انصراف',()=>box.remove()),b('تأیید و ذخیره',async()=>{if(busy)return;busy=true;box.inert=true;save.disabled=true;
  try{await req('/assignment-policy',draft);box.remove();await load();setStatus(m,'تنظیمات ذخیره شد.')}
  catch(e){setStatus(m,e.message,true);box.inert=false}finally{busy=false;save.disabled=false}
 },'primary'));box.append(controls);m.main.append(box);controls.firstChild.focus()}
 await load()
}
window.SimbaUsers={openSessions,openActivity,openTransfer,openAssignment};
})();
