(()=>{'use strict';
const el=(tag,cls,t)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(t!==undefined)n.textContent=t;return n};
const b=(t,fn,cls='line-btn')=>{const x=el('button',cls,t);x.type='button';x.onclick=fn;return x};
const fmt=v=>v?new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'medium',timeStyle:'short',hourCycle:'h23',timeZone:'Asia/Tehran'}).format(new Date(v*1000)):'نامشخص';
async function req(path,data){const r=await fetch(path,data===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error(r.status===401?'نشست شما پایان یافته است.':r.status===403?'مجوز مشاهده ندارید.':'ارتباط یا ثبت انجام نشد.');return r.json()}
let active=null;
function modal(title,sub){
 if(active?.open)active.close();
 const origin=document.activeElement,d=el('dialog','usr-dialog');active=d;d.dir='rtl';d.lang='fa';d.setAttribute('aria-labelledby','usr-title');
 const h=el('header','usr-head'),head=el('div'),label=el('h2','',title);label.id='usr-title';head.append(label,el('p','usr-muted',sub));const close=b('×',()=>d.close(),'usr-close');close.setAttribute('aria-label','بستن');window.SimbaIcons?.set(close,'x',{size:16});h.append(head,close);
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
async function openAccessAdmin(){
 const m=modal('نقش‌ها و گروه‌ها','نقش‌های آزموده‌شده قابل تخصیص هستند؛ سیاست عمومی و مسیرهای بررسی‌نشده هنوز بسته‌اند.');
 let data=null,tab='group',busy=false;
 const nav=el('div','usr-actions'),content=el('div','usr-content-admin');
 for(const [k,t] of [['group','گروه‌ها'],['role','تعریف نقش‌ها'],['assign','تخصیص نقش'],['effective','دسترسی مؤثر']])nav.append(b(t,()=>{tab=k;render()}))
 m.main.append(nav,content);
 const label=(title,x)=>{const a=el('label','usr-transfer-field');a.append(el('span','usr-muted',title),x);return a};
 const roles={owner:'مالک',admin:'مدیر',manager:'سرپرست',member:'عضو',viewer:'مشاهده‌گر',guest:'مهمان'};
 const actions={view:'مشاهده',create:'ایجاد',edit:'ویرایش',delete:'حذف',restore:'بازیابی',assign:'ارجاع',status:'تغییر وضعیت',comment:'نظر',upload:'بارگذاری',download:'دریافت',export:'خروجی',share:'اشتراک',manage_permissions:'مدیریت مجوز',execute:'اجرا'};
 function confirm(d,text){if(busy)return;content.querySelector('.usr-confirm')?.remove();const box=el('section','usr-confirm');box.append(el('p','',text));const row=el('div','usr-actions');row.append(b('انصراف',()=>box.remove()),b('تأیید',async()=>{if(busy)return;busy=true;box.inert=true;try{await req('/access-admin',d);await load();setStatus(m,'ذخیره شد.')}catch(e){setStatus(m,e.message,true);box.inert=false}finally{busy=false}},'primary'));box.append(row);content.append(box);row.firstChild.focus()}
 function editor(kind,item){
  const name=el('input'),desc=el('textarea'),base=el('select'),perm=el('div','usr-access-perms');
  name.maxLength=120;name.value=item?.name||'';desc.maxLength=500;desc.value=item?.description||'';desc.rows=2;
  const allowed=new Set(data.certified_actions||[]),bases=new Set(data.certified_bases||[]);
  for(const k of ['manager','member','viewer','guest'])if(bases.has(k)||item?.base_role===k)base.append(new Option(roles[k],k));base.value=item?.base_role||'member';base.disabled=!!item;
  let chosen=new Set(item?.actions||data.native_ceilings[base.value]||[]);
  function perms(){perm.replaceChildren();if(kind!=='role')return;
   if(!item){chosen=new Set([...chosen].filter(k=>allowed.has(k)));chosen.add('view')}
   const legacy=!bases.has(base.value)||[...chosen].some(k=>!allowed.has(k))||!chosen.has('view')||(!chosen.has('edit')&&(chosen.has('assign')||chosen.has('status')))
   perm.append(el('small','',legacy?'پیش‌نویس غیرقابل تخصیص است. نقش پایه و مجوزها را بررسی کنید.':'مشاهده الزامی است. فقط مجوزهای قابل تخصیص این نقش نمایش داده می‌شوند.'))
   for(const k of data.native_ceilings[base.value]||[]){if(!allowed.has(k)&&!chosen.has(k))continue;
    const c=el('input');c.type='checkbox';c.checked=chosen.has(k);const blocked=['status','assign'].includes(k)&&!chosen.has('edit')&&!c.checked
    c.disabled=(k==='view'&&c.checked)||blocked;c.dataset.permission=k
    c.onchange=()=>{
     if(c.checked)chosen.add(k);else chosen.delete(k)
     if(k==='edit'&&!c.checked){chosen.delete('assign');chosen.delete('status')}
     if(k==='assign'||k==='status'||k==='edit'||k==='view'||!allowed.has(k)){
      perms();perm.querySelector('[data-permission="'+k+'"]')?.focus({preventScroll:true})
     }
    }
    const l=el('label','usr-transfer-row');l.append(c,el('span','',(actions[k]||k)+(blocked?' · نیازمند ویرایش':allowed.has(k)?'':' · غیرقابل تخصیص')));perm.append(l)}}
  base.onchange=()=>{chosen=new Set(data.native_ceilings[base.value]);perms()};perms();
  content.replaceChildren(label('نام',name),label('توضیح',desc));if(kind==='role')content.append(label('نقش پایه',base),perm)
  const buttons=el('div','usr-actions');buttons.append(b('بازگشت',render),b('ذخیره',()=>{if(!name.value.trim())return setStatus(m,'نام لازم است.',true);const d={kind,op:item?'edit':'create',name:name.value,description:desc.value};if(item)Object.assign(d,{id:item.id,revision:item.revision});if(kind==='role'&&(chosen.has('assign')||chosen.has('status'))&&!chosen.has('edit'))return setStatus(m,'برای ارجاع یا تغییر وضعیت باید مجوز ویرایش فعال باشد.',true);if(kind==='role')Object.assign(d,{base_role:base.value,actions:[...chosen]});confirm(d,'تعریف '+(kind==='role'?'نقش پیش‌نویس':'گروه')+' ذخیره شود؟')},'primary'));content.append(buttons)
 }
 function members(g){content.replaceChildren(el('h3','',g.name));const list=el('div','usr-access-perms');for(const uid of g.members){const u=data.users.find(x=>x.id===uid);if(!u)continue;const row=el('div','usr-row');const identity=el('span','usr-identity');const photo=window.SimbaUserAvatar?.node(u.name,u.id);if(photo)identity.append(photo);identity.append(document.createTextNode(u.name));row.append(identity,b('حذف عضویت',()=>confirm({kind:'group',op:'remove_member',id:g.id,revision:g.revision,uid},'عضویت '+u.name+' حذف شود؟')));list.append(row)}content.append(list);
  const sel=el('select');for(const u of data.users)if(u.active===1&&!g.members.includes(u.id)&&!['owner','admin'].includes(u.role))sel.append(new Option(u.name,String(u.id)));content.append(label('عضو جدید',sel));const bar=el('div','usr-actions');bar.append(b('بازگشت',render),b('افزودن عضو',()=>{if(sel.value)confirm({kind:'group',op:'add_member',id:g.id,revision:g.revision,uid:Number(sel.value)},'عضو انتخابی اضافه شود؟')},'primary'));content.append(bar)
 }
 async function effective(sel,host){host.replaceChildren();if(!sel.value)return;try{const d=await req('/access-effective?uid='+encodeURIComponent(sel.value));if(!host.isConnected)return;host.append(el('p','usr-muted','نقش پایه: '+roles[d.native_role]+' · گروه‌ها: '+(d.groups.map(x=>x.name).join('، ')||'بدون گروه')));for(const [k,v] of Object.entries(d.workspace))host.append(details(actions[k]||k,v.allowed?'مجاز':'غیرمجاز'))}catch(e){if(host.isConnected)setStatus(m,e.message,true)}}
 function assignRole(){
  const user=el('select'),role=el('select'),previewHost=el('section','usr-role-preview'),read=b('پیش‌نمایش مجوزها',preview,'primary');
  for(const u of data.users)if(u.active===1&&!['owner','admin'].includes(u.role)&&(data.certified_bases||[]).includes(u.role))user.append(new Option(u.name+' · '+roles[u.role],String(u.id)));
  content.append(label('کاربر',user),label('نقش جدید',role),read,previewHost);
  function options(){
   previewHost.replaceChildren();role.replaceChildren(new Option('نقش پایه (بدون نقش سفارشی)',''));const u=data.users.find(x=>String(x.id)===user.value);if(!u){read.disabled=true;return}
   const permitted=new Set(data.certified_actions||[]),current=data.role_users.find(x=>x.uid===u.id);
   for(const r of data.roles)if(r.active&&r.base_role===u.role&&r.actions.includes('view')&&r.actions.every(x=>permitted.has(x))&&(!r.actions.some(x=>x==='assign'||x==='status')||r.actions.includes('edit')))role.append(new Option(r.name,r.id));
   if(current&&Array.from(role.options).some(o=>o.value===current.role_id))role.value=current.role_id;
   read.disabled=false
  }
  user.onchange=options;role.onchange=()=>previewHost.replaceChildren();options()
  async function preview(){previewHost.replaceChildren();read.disabled=true;try{
   const uid=Number(user.value),rid=role.value||null,d=await req('/access-admin',{kind:'role',op:'assign_preview',uid,role_id:rid});
   if(!previewHost.isConnected||Number(user.value)!==uid||(role.value||null)!==rid)return;
   previewHost.append(el('h3','','پیش‌نمایش برای '+d.user),el('p','usr-muted','نقش پایه: '+roles[d.base_role]+' · نقش انتخابی: '+d.role_name));
   const grid=el('div','usr-access-perms');
   for(const [k,v] of Object.entries(d.effective||{}))grid.append(details(actions[k]||k,v.allowed?'مجاز':'غیرمجاز'));previewHost.append(grid);
   for(const text of d.limitations||[])previewHost.append(el('p','usr-muted',text));
   previewHost.append(el('p','usr-muted','پس از ذخیره، نشست‌های قبلی کاربر پایان می‌یابد و باید دوباره وارد شود.'));
   const save=b('تأیید و تخصیص نقش',()=>confirm({kind:'role',op:'assign',uid:d.uid,role_id:d.role_id,expected_role:d.current_role,role_revision:d.role_revision,confirmed:true},'نقش '+d.role_name+' برای '+d.user+' اعمال شود؟'),'primary');
   save.disabled=d.current_role===d.role_id;previewHost.append(save)
  }catch(e){setStatus(m,e.message,true)}finally{read.disabled=false}}
 }
 function render(){if(!data)return;content.replaceChildren();if(tab==='assign'){assignRole();return}if(tab==='effective'){const sel=el('select'),host=el('div');for(const u of data.users)if(u.active===1)sel.append(new Option(u.name,String(u.id)));content.append(label('کاربر',sel),host);sel.onchange=()=>effective(sel,host);effective(sel,host);return}
  const kind=tab;content.append(b(kind==='group'?'گروه جدید':'نقش پیش‌نویس جدید',()=>editor(kind),'primary'));for(const item of kind==='group'?data.groups:data.roles){
   const row=el('section','usr-session'),title=el('strong','',item.name);row.append(title,el('small','usr-muted',item.active?'فعال (تعریف)': 'غیرفعال'));if(kind==='role')row.append(el('p','usr-muted','نقش پایه: '+roles[item.base_role]+' · فقط مجوزهای آزموده‌شده قابل تخصیص‌اند.'));
   const controls=el('div','usr-actions');const edit=b('ویرایش',()=>editor(kind,item)),toggle=b(item.active?'غیرفعال‌کردن':'فعال‌کردن تعریف',()=>confirm({kind,op:item.active?'disable':'enable',id:item.id,revision:item.revision},'وضعیت تعریف تغییر کند؟'));if(kind==='role'&&data.role_users.some(x=>x.role_id===item.id)){edit.disabled=toggle.disabled=true;row.append(el('small','usr-muted','ابتدا کاربران این نقش را منتقل کنید.'))}controls.append(edit,toggle);if(kind==='group'&&item.active)controls.append(b('اعضا ('+item.members.length+')',()=>members(item)));row.append(controls);content.append(row)
  }}
 async function load(){try{data=await req('/access-admin');if(m.d.open)render()}catch(e){setStatus(m,e.message,true)}}
 await load()
}
window.SimbaUsers={openSessions,openActivity,openTransfer,openAssignment,openAccessAdmin};
})();
