/* Simba task detail sidecar: permission-led, lazy, safe DOM. */
(()=>{'use strict';
let live=null;
const el=(tag,cls,txt)=>{const a=document.createElement(tag);if(cls)a.className=cls;if(txt!==undefined)a.textContent=String(txt);return a};
const append=(a,...items)=>{for(const x of items.flat(Infinity))if(x!==null&&x!==undefined)a.append(x.nodeType?x:document.createTextNode(String(x)));return a};
const btn=(label,fn,cls='')=>{const b=el('button','td-btn '+cls,label);b.type='button';b.addEventListener('click',fn);return b};
const row=(...items)=>append(el('div','td-row'),...items);
const sub=t=>el('small','td-sub',t);
const blank=t=>el('p','td-empty',t);
const num=v=>new Intl.NumberFormat('fa-IR').format(Number(v)||0);
const dt=v=>{if(!v)return '—';try{return new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Tehran'}).format(new Date(String(v).replace(' ','T').replace(/([+-]\d{2})$/,'$1:00')))}catch{return String(v)}};
const bytes=n=>n>=1048576?num(Math.round(n/104857.6)/10)+' مگابایت':n>=1024?num(Math.round(n/1024))+' کیلوبایت':num(n)+' بایت';
const qurl=(path,args)=>path+'?'+new URLSearchParams(Object.entries(args).filter(([,v])=>v!==undefined&&v!==null&&v!==''));
const input=(type,label,value='')=>{let i=el('input');i.type=type;i.value=value;i.setAttribute('aria-label',label);return i};
const label=(t,inp)=>append(el('label','td-field'),el('span','',t),inp);
const choice=(opts,value)=>{let s=el('select');for(const [v,t] of opts){let o=el('option','',t);o.value=String(v);s.append(o)}s.value=String(value??'');return s};
const own=(s)=>live===s;
const alive=(s)=>own(s)&&s.root.isConnected;
const msg=(s,t,bad=false)=>{if(!own(s))return;s.status.textContent=t||'';s.status.classList.toggle('td-error',bad)};
const api=(s,path,data)=>s.cfg.api(path,data);
const req=(s,path,args)=>api(s,qurl(path,{task:s.id,...args}));
const write=async(s,path,body)=>{const out=await api(s,path,{task:s.id,...body});if(own(s)){for(const k of Object.keys(s.loaded))if(k!==s.tab)delete s.loaded[k]}return out};
const busy=async(s,b,fn)=>{if(s.busy)return;s.busy=true;if(b)b.disabled=true;msg(s,'در حال انجام…');try{await fn();if(own(s))msg(s,'انجام شد.')}catch(e){if(own(s))msg(s,e?.message||'عملیات انجام نشد.',true)}finally{s.busy=false;if(b?.isConnected)b.disabled=false}};
const reload=async(s,tab=s.tab)=>{delete s.loaded[tab];await show(s,tab,true)};
const notify=async s=>{if(own(s))await s.cfg.onChange?.()};
const confirmAction=(s,prompt,yes,fn)=>{let box=el('div','td-confirm');box.setAttribute('role','alertdialog');let cancel=btn('انصراف',()=>box.remove()),ok=btn(yes,()=>{box.remove();fn()},'danger');append(box,el('p','',prompt),row(cancel,ok));s.status.after(box);cancel.focus()};
function section(title,...children){return append(el('section','td-section'),el('h4','',title),children)}
const personAvatar=(n,id)=>window.SimbaUserAvatar?.node(n,id)||null;
function personButton(x,caption,fn){const b=btn(caption,fn);const a=personAvatar(x.name||x.label||x.username||String(x.id),x.id);if(a)b.prepend(a);b.classList.add('td-person');return b}
function mentionPicker(s,chosen){
 const wrap=el('div','td-mentions'),toggle=btn('نام بردن از همکاران',()=>{picker.hidden=!picker.hidden;if(!picker.hidden){search.focus();load()}});
 const picker=el('div','td-picker'),search=input('search','جست‌وجوی همکار');search.placeholder='جست‌وجوی نام';picker.hidden=true;
 const results=el('div','td-candidates'),chips=el('div','td-chipset');let count=0,timer;
 const selected=()=>{chips.replaceChildren(...[...chosen.values()].map(x=>personButton(x,'@'+(x.name||x.label||x.username||x.id)+' ×',()=>{chosen.delete(Number(x.id));selected()})))};
 async function load(){let serial=++count;results.replaceChildren(sub('در حال جست‌وجو…'));try{const d=await req(s,'/task-mentions',{q:search.value});if(!own(s)||serial!==count)return;results.replaceChildren(...(d.items||[]).map(x=>personButton(x,x.name||x.label||x.username||String(x.id),()=>{if(chosen.size>=20)return msg(s,'حداکثر ۲۰ نفر.',true);chosen.set(Number(x.id),x);selected();picker.hidden=true})));if(!d.items?.length)results.append(blank('همکار قابل دسترس یافت نشد.'))}catch(e){if(serial===count)results.replaceChildren(sub(e.message))}}
 search.addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(load,220)});append(picker,search,results);append(wrap,row(toggle,chips),picker);selected();return wrap
}
function composer(s,{op='create',thread=null,comment=null,initial='',mentions=[],rev=null,onCancel=null,onDone=null}={}){
 const area=el('textarea','td-text');area.rows=3;area.maxLength=5000;area.placeholder=op==='edit'?'ویرایش گفتگو':'پیامی بنویسید…';area.setAttribute('aria-label',area.placeholder);area.dir='auto';area.value=initial;
 let chosen=new Map(mentions.map(x=>[Number(x.id),x]));const box=el('div','td-compose');
 const save=btn(op==='edit'?'ثبت ویرایش':op==='reply'?'ارسال پاسخ':'ثبت گفتگو',()=>{if(!area.value.trim()){area.focus();msg(s,'متن پیام را وارد کنید.',true);return}busy(s,save,async()=>{let body={op,text:area.value,mentions:[...chosen.keys()]};if(thread!==null)body.thread=thread;if(comment!==null)body.comment=comment;if(rev!==null)body.rev=rev;await write(s,'/task-discussion',body);area.value='';chosen.clear();await(onDone?onDone():reload(s,'discussion'))})},'primary');
 append(box,area,mentionPicker(s,chosen),row(el('span','td-grow'),onCancel?btn('انصراف',onCancel):null,save));return box
}
function commentNode(s,thread,c){
 let card=el('article','td-comment'),head=row(personAvatar(c.name||'کاربر',c.actor),el('strong','',c.name||'کاربر'),el('span','td-grow'),sub(dt(c.created)));
 let body=el('div','td-body',c.deleted?'این پیام حذف شده است.':c.body||'');body.dir='auto';if(c.deleted)body.classList.add('td-sub');
 append(card,head,body);if(c.mentions?.length)append(card,el('div','td-mentionline',c.mentions.map(x=>'@'+(x.name||x.label||x.username||x.id)).join('  ')));
 const actions=row();if(c.updated)actions.append(sub('ویرایش شده'));
 if(c.can_edit)actions.append(btn('ویرایش',()=>{card.replaceChildren(composer(s,{op:'edit',thread:thread.id,comment:c.id,initial:c.body,mentions:c.mentions||[],rev:c.rev,onCancel:()=>card.replaceWith(commentNode(s,thread,c))}));card.querySelector('textarea').focus()}));
 if(c.can_delete)actions.append(btn('حذف',()=>confirmAction(s,'این پیام حذف می‌شود، اما نسخه قبلی در تاریخچه محفوظ است.','حذف پیام',()=>busy(s,null,async()=>{await write(s,'/task-discussion',{op:'delete_comment',thread:thread.id,comment:c.id,rev:c.rev});await reload(s,'discussion')})),'danger'));
 if((c.actor===s.cfg.user?.id||['admin','owner'].includes(s.cfg.user?.role))&&(c.rev>1||c.updated)){let hist=el('div','td-history-inline');actions.append(btn('نسخه‌ها',()=>busy(s,null,async()=>{const d=await req(s,'/task-comment-history',{thread:thread.id,comment:c.id});hist.replaceChildren(...(d.versions||[]).map(v=>append(el('div','td-version'),sub('نسخه '+num(v.rev)+' · '+dt(v.replaced_at)),el('div','td-body',v.body||'—'))));if(!d.versions?.length)hist.append(blank('نسخه‌ای وجود ندارد.'))})));append(card,actions,hist)}else if(actions.childNodes.length)card.append(actions);return card
}
function threadNode(s,t,canWrite){
 const card=el('article','td-thread'),items=el('div','td-thread-items');
 append(card,row(el('strong','',t.creator_name||'گفتگو'),el('span','td-grow'),el('span','td-badge '+(t.resolved?'done':''),t.resolved?'بسته':'باز')),items);
 const addItems=xs=>items.append(...xs.map(c=>commentNode(s,t,c)));addItems(t.items||[]);
 let after=t.items?.at(-1)?.id;const more=btn('پاسخ‌های بیشتر',()=>busy(s,more,async()=>{let d=await req(s,'/task-discussion-thread',{thread:t.id,after});addItems(d.items||[]);after=d.items?.at(-1)?.id||after;more.hidden=!d.has_more_items}), 'wide');more.hidden=!t.has_more_items;card.append(more);
 const actions=row(),reply=el('div','td-reply');if(canWrite&&!t.resolved)actions.append(btn('پاسخ',()=>{reply.replaceChildren(composer(s,{op:'reply',thread:t.id,onCancel:()=>reply.replaceChildren()}));reply.querySelector('textarea').focus()}));
 if(t.can_resolve)actions.append(btn(t.resolved?'باز کردن گفتگو':'بستن گفتگو',()=>busy(s,null,async()=>{await write(s,'/task-discussion',{op:t.resolved?'reopen':'resolve',thread:t.id});await reload(s,'discussion')})));
 append(card,actions,reply);return card
}
async function discussion(s,p){
 const d=await req(s,'/task-discussion',{});if(!own(s))return;const list=el('div','td-threads');p.append(row(el('h4','','گفتگوها'),el('span','td-grow'),btn('تازه‌سازی',()=>reload(s,'discussion'))));append(p,list);if(!d.threads?.length)list.append(blank('هنوز گفتگویی ثبت نشده است.'));
 const add=threads=>list.append(...threads.map(t=>threadNode(s,t,d.can_write)));add(d.threads||[]);let before=d.threads?.at(-1)?.id;
 const more=btn('گفتگوهای قبلی',()=>busy(s,more,async()=>{const past=await req(s,'/task-discussion',{before_thread:before});add(past.threads||[]);before=past.threads?.at(-1)?.id||before;more.hidden=!past.has_more_threads}),'wide');more.hidden=!d.has_more_threads;p.append(more);if(d.can_write){const c=composer(s);c.classList.add('td-main-compose');p.append(c)}
}
async function attachments(s,p){
 const d=await req(s,'/task-discussion',{});if(!own(s))return;
 p.append(row(el('h4','','پیوست‌های کار'),el('span','td-grow'),btn('تازه‌سازی',()=>reload(s,'attachments'))));
 if(d.can_write){
 let f=input('file','انتخاب فایل');f.accept='.png,.jpg,.jpeg,.gif,.webp,.pdf,.txt,.md,.csv,.json,.zip,.docx,.xlsx,.pptx';let chosen=el('span','td-sub','فایلی انتخاب نشده');f.hidden=true;
 f.addEventListener('change',()=>{chosen.textContent=f.files[0]?.name||'فایلی انتخاب نشده';upload.disabled=!f.files[0]});
 const upload=btn('بارگذاری',()=>{let file=f.files[0];if(!file)return;if(file.size>(d.quota?.max_file||10485760))return msg(s,'حداکثر حجم هر فایل ۱۰ مگابایت است.',true);busy(s,upload,async()=>{const data=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(String(r.result).split(',')[1]);r.onerror=()=>no(Error('خواندن فایل انجام نشد.'));r.readAsDataURL(file)});await write(s,'/task-discussion',{op:'upload',name:file.name,mime:'application/octet-stream',data});await reload(s,'attachments')})},'primary');upload.disabled=true;
 append(p,section('افزودن فایل',row(btn('انتخاب فایل',()=>f.click()),chosen,f),row(sub('مصرف '+bytes(d.quota?.used||0)+' از '+bytes(d.quota?.limit||0)),el('span','td-grow'),upload),sub('فایل‌های حذف‌شده نیز در سهمیه و تاریخچه نگهداری می‌شوند.')))
 }
 if(!d.attachments?.length)p.append(blank('هنوز پیوستی ثبت نشده است.'));
 for(const f of d.attachments||[]){
  const href=qurl('/task-attachment',{task:s.id,file:f.id}),a=el('a','td-btn','دریافت');a.href=href;a.download=f.name;a.rel='noopener';
  const name=el('strong','td-filename',f.name);name.dir='auto';let item=el('article','td-file');append(item,name,sub(bytes(f.size)+' · '+(f.owner_name||'کاربر')+' · '+dt(f.created)),row(a,f.inline?btn('نمایش تصویر',()=>{let img=item.querySelector('img');if(img){img.remove();return}img=el('img','td-preview');img.alt=f.name;img.loading='lazy';img.src=qurl('/task-attachment',{task:s.id,file:f.id,inline:1});item.append(img)}):null,f.can_delete?btn('حذف',()=>confirmAction(s,'پیوست از فهرست حذف خواهد شد.','حذف پیوست',()=>busy(s,null,async()=>{await write(s,'/task-discussion',{op:'delete_attachment',file:f.id});await reload(s,'attachments')})),'danger'):null));p.append(item)
 }
}
const kindNames={'task.create':'ایجاد کار','task.update':'ویرایش کار','task.delete':'حذف کار','comment.create':'گفتگوی جدید','comment.reply':'پاسخ گفتگو','comment.edit':'ویرایش پیام','comment.delete':'حذف پیام','thread.resolve':'بستن گفتگو','thread.reopen':'باز کردن گفتگو','attachment.add':'افزودن پیوست','attachment.delete':'حذف پیوست','task_status':'تغییر وضعیت','task_parent':'تغییر کار والد','task_dependency':'تغییر وابستگی','task_temporal_dependency':'تغییر وابستگی زمانی','task_people':'تغییر اعضا','task_progress':'تغییر پیشرفت'};
const channels={web:'وب',bale:'بله',mcp:'دستیار',automation:'خودکار',offline:'آفلاین',assistant:'دستیار',system:'سیستم',unknown:'نامشخص'};
const fieldNames={title:'عنوان',body:'توضیحات',uid:'مسئول',owner:'مسئول',due:'مهلت',state:'وضعیت',level:'اولویت',project:'پروژه',tags:'برچسب‌ها',steps:'چک‌لیست',status:'وضعیت',parent:'کار والد',progress:'پیشرفت',members:'اعضا',attachment:'پیوست',comment:'پیام',thread:'گفتگو'};
const printable=v=>{if(v===undefined||v===null)return '—';if(typeof v==='boolean')return v?'بله':'خیر';if(typeof v==='object')return JSON.stringify(v,null,2);return String(v)};
function eventNode(e){
 let card=el('article','td-event');append(card,row(el('strong','',kindNames[e.kind]||e.kind),el('span','td-grow'),sub(dt(e.created))),sub((e.name||'کاربر')+' · '+(channels[e.channel]||'نامشخص')));
 let changes=e.changes||{};if(Object.keys(changes).length){let details=el('details','td-diff');details.append(el('summary','','جزئیات تغییر'));for(const [k,v] of Object.entries(changes)){let prev=el('pre','td-value',printable(v?.before)),next=el('pre','td-value',printable(v?.after));append(details,el('h5','',fieldNames[k]||k),append(el('div','td-diffgrid'),append(el('div'),sub('قبل'),prev),append(el('div'),sub('بعد'),next)))}card.append(details)}return card
}
async function timeline(s,p){
 const d=await req(s,'/task-timeline',{});if(!own(s))return;const list=el('div','td-events');append(p,row(el('h4','','تاریخچه تغییرات'),el('span','td-grow'),btn('تازه‌سازی',()=>reload(s,'timeline'))),list);if(!d.timeline?.length)list.append(blank('سابقه‌ای ثبت نشده است.'));
 let before=d.timeline?.at(-1)?.id;list.append(...(d.timeline||[]).map(eventNode));const more=btn('موارد قبلی',()=>busy(s,more,async()=>{let past=await req(s,'/task-timeline',{before});list.append(...(past.timeline||[]).map(eventNode));before=past.timeline?.at(-1)?.id||before;more.hidden=!past.has_more_timeline}),'wide');more.hidden=!d.has_more_timeline;p.append(more)
}
const writeRoles=new Set(['owner','admin','manager','member']);
const canWrite=s=>writeRoles.has(s.cfg.user?.role);
const dur=x=>{let n=Math.floor(Number(x)||0);return num(Math.floor(n/3600))+' ساعت و '+num(Math.floor(n/60)%60)+' دقیقه'};
const tehranFormat=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tehran',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
const epochLocal=e=>{if(!e)return '';try{let m=Object.fromEntries(tehranFormat.formatToParts(new Date(e*1000)).map(x=>[x.type,x.value]));return m.year+'-'+m.month+'-'+m.day+'T'+m.hour+':'+m.minute+':'+m.second}catch{return ''}};
const toEpoch=(v,prior)=>{if(!v)return NaN;if(v.length===16)v+=':00';if(prior&&epochLocal(prior)===v)return prior;const raw=Date.parse(v+'Z');if(!Number.isFinite(raw))return NaN;let guess=raw;for(let i=0;i<4;i++){let shown=epochLocal(guess/1000);if(shown===v)return Math.floor(guess/1000);const parsed=Date.parse(shown+'Z');if(!Number.isFinite(parsed))return NaN;guess+=raw-parsed}return epochLocal(guess/1000)===v?Math.floor(guess/1000):NaN};
const faDate=v=>{if(!v)return 'انتخاب تاریخ';try{return new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'medium',timeZone:'Asia/Tehran'}).format(new Date(v+'T12:00:00+03:30'))}catch{return v}};
function dateControl(s,caption,initial='',clearable=true,disabled=false){
 let value=initial,control;
 if(typeof s.cfg.pickDate==='function'){
  control=btn(value?faDate(value):'انتخاب تاریخ',()=>s.cfg.pickDate(control,value,v=>{value=v||'';control.textContent=value?faDate(value):'انتخاب تاریخ'},clearable),'td-date');
  control.setAttribute('aria-label',caption);control.disabled=disabled;
 }else{control=input('date',caption,initial);control.disabled=disabled}
 return {node:control,get value(){return typeof s.cfg.pickDate==='function'?value:control.value}}
}
async function timePane(s,p){
 let [t,r]=await Promise.all([req(s,'/task-time',{}),req(s,'/task-recurrence',{}).catch(e=>({rule:null,error:e.message}))]);if(!own(s))return;let allow=canWrite(s);p.append(row(el('h4','','زمان‌بندی'),el('span','td-grow'),btn('تازه‌سازی',()=>reload(s,'time'))));
 const stats=el('div','td-statgrid');append(stats,append(el('div'),sub('زمان ثبت‌شده'),el('strong','',dur(t.total_seconds))),append(el('div'),sub('برآورد زمان'),el('strong','',dur(t.estimate_seconds))));p.append(stats);
 const timer=t.own_active_timer;const postTime=async(body)=>{await write(s,'/task-time',body);await reload(s,'time');await notify(s)};
 if(allow){const est=input('number','مدت برآورد (دقیقه)',Math.round((t.estimate_seconds||0)/60));est.min='0';est.max='525600';est.step='1';
 let save=btn('ثبت برآورد',()=>busy(s,save,()=>postTime({action:'estimate',seconds:Number(est.value)*60})),'primary');p.append(section('برآورد',row(label('دقیقه',est),save)));
 const note=input('text','توضیحات زمان');note.maxLength=500;note.placeholder='توضیح (اختیاری)';
 const timerSec=section('زمان‌سنج',timer?row(el('strong','',dur(timer.elapsed_seconds||0)),sub(timer.task===s.id?'در حال اجرا برای این کار':'زمان‌سنج کار دیگری فعال است')):note);
 if(timer){if(timer.task===s.id)timerSec.append(btn('توقف زمان‌سنج',()=>busy(s,null,()=>postTime({action:'stop',id:timer.id})),'primary'));else timerSec.append(btn('توقف زمان‌سنج فعال',()=>busy(s,null,()=>postTime({action:'stop_active'})),'primary'))}else timerSec.append(btn('شروع زمان‌سنج',()=>busy(s,null,()=>postTime({action:'start',description:note.value})),'primary'));p.append(timerSec);
 p.append(manualTime(s,null,postTime));
 }
 const logs=section('زمان‌های ثبت‌شده');if(!t.entries?.length)logs.append(blank('زمانی برای این کار ثبت نشده است.'));
 for(const e of t.entries||[]){const node=el('article','td-log');append(node,row(el('strong','',e.name||'کاربر'),el('span','td-grow'),el('strong','',dur(e.active?e.elapsed_seconds:e.duration_seconds))),sub(e.active?'در حال اجرا':dt(new Date((e.started_at||0)*1000).toISOString())),e.description?el('div','td-body',e.description):null);
 if(allow&&!e.active&&(Number(e.uid)===Number(s.cfg.user?.id)||['owner','admin'].includes(s.cfg.user?.role))){let acts=row(btn('ویرایش',()=>node.replaceChildren(manualTime(s,e,postTime,node))),btn('حذف',()=>confirmAction(s,'این زمان ثبت‌شده حذف می‌شود.','حذف',()=>busy(s,null,()=>postTime({action:'delete',id:e.id}))),'danger'));if(Number(e.uid)===Number(s.cfg.user?.id)&&!timer)acts.append(btn('ادامه',()=>busy(s,null,()=>postTime({action:'resume',id:e.id}))));node.append(acts)}logs.append(node)
 }if((t.total_count||0)>(t.entries?.length||0))logs.append(sub('فقط آخرین موارد نمایش داده شده‌اند.'));p.append(logs);if(!r.error)p.append(recurrencePane(s,r))
}
function manualTime(s,e,post,node){
 const minutes=input('number','مدت (دقیقه)',e?Math.round(e.duration_seconds/60):30);minutes.min='1';minutes.max='525600';minutes.step='1';
 const initial=epochLocal(e?.started_at||Math.floor(Date.now()/1000)-1800),note=input('text','شرح',e?.description||'');note.maxLength=500;
 let date,time,local;
 if(typeof s.cfg.pickDate==='function'){date=dateControl(s,'تاریخ شروع',initial.slice(0,10),false);time=input('time','ساعت شروع به وقت تهران',initial.slice(11));time.step='1';local=()=>date.value&&time.value?date.value+'T'+time.value:''}
 else{let start=input('datetime-local','شروع به وقت تهران',initial);start.step='1';date={node:start};local=()=>start.value}
 let box=section(e?'ویرایش زمان':'ثبت دستی زمان',row(label('مدت (دقیقه)',minutes),label(time?'تاریخ شروع':'شروع به وقت تهران',date.node)),time?label('ساعت تهران (۲۴ ساعته)',time):null,label('توضیح',note));
 const save=btn('ثبت',()=>{let sec=Number(minutes.value)*60,when=toEpoch(local(),e?.started_at);if(!Number.isFinite(when)||!Number.isInteger(sec)||sec<=0)return msg(s,'مدت و زمان شروع معتبر وارد کنید.',true);busy(s,save,()=>post({action:e?'edit':'manual',...(e?{id:e.id}:{}),seconds:sec,started_at:when,description:note.value}))},'primary');
 append(box,row(el('span','td-grow'),e?btn('انصراف',()=>reload(s,'time')):null,save));return box
}
function recurrencePane(s,d){
 const rule=d.rule,box=section('تکرار کار');if(rule){append(box,row(el('span','td-badge '+(rule.enabled?'done':''),rule.enabled?'فعال':'غیرفعال'),sub('تعداد ایجاد: '+num(rule.generated||0))));if(rule.next_due)box.append(sub('موعد بعدی: '+rule.next_due))}
 if(!canWrite(s)||(rule&&rule.can_edit===false)){if(!rule)box.append(blank('تکرار تنظیم نشده است.'));return box}
 const mode=choice([['calendar','تقویمی'],['completion','پس از تکمیل']],rule?.mode||'calendar'),
 freq=choice([['daily','روزانه'],['weekly','هفتگی'],['monthly','ماهانه'],['yearly','سالانه'],['custom','سفارشی']],rule?.frequency||'weekly'),
 unit=choice([['day','روز'],['week','هفته'],['month','ماه'],['year','سال']],rule?.unit||'week'),
 cal=choice([['jalali','شمسی'],['gregorian','میلادی']],rule?.calendar||'jalali'),
 interval=input('number','فاصله',rule?.interval||1),anchor=dateControl(s,'موعد اولین تکرار',s.cfg.due||rule?.anchor||'',false,true),
 endDate=dateControl(s,'تاریخ پایان',rule?.end_date||''),endCount=input('number','حداکثر دفعات',rule?.end_count||0);
 interval.min='1';interval.max='365';endCount.min='0';endCount.max='10000';
 let weekdayBox=el('div','td-weekdays'),days=[];for(let [n,t] of [[5,'ش'],[6,'ی'],[0,'د'],[1,'س'],[2,'چ'],[3,'پ'],[4,'ج']]){const x=input('checkbox',t);x.checked=(rule?.weekdays||[]).includes(n);x.value=String(n);days.push(x);weekdayBox.append(label(t,x))}
 const unitLabel=label('واحد فاصله',unit);let refresh=()=>{unitLabel.hidden=freq.value!=='custom';if(freq.value!=='custom')unit.value=({daily:'day',weekly:'week',monthly:'month',yearly:'year'})[freq.value];weekdayBox.hidden=!(mode.value==='calendar'&&unit.value==='week')};freq.addEventListener('change',refresh);mode.addEventListener('change',refresh);unit.addEventListener('change',refresh);refresh();
 append(box,row(label('روش تکرار',mode),label('تناوب',freq)),row(label('تقویم',cal),label('فاصله',interval),unitLabel),weekdayBox,s.cfg.due||rule?.anchor?row(label('موعد فعلی کار',anchor.node)):sub('تکرار از موعد همین کار آغاز می‌شود. ابتدا مهلت کار را مشخص کنید.'),row(label('تاریخ پایان (اختیاری)',endDate.node),label('حداکثر دفعات (۰ = بدون حد)',endCount)));
 let save=btn('ثبت تکرار',()=>{if(!interval.value)return msg(s,'فاصله را مشخص کنید.',true);if(endDate.value&&Number(endCount.value)>0)return msg(s,'فقط یکی از تاریخ پایان یا تعداد دفعات را مشخص کنید.',true);busy(s,save,async()=>{await write(s,'/task-recurrence',{action:'set',rule:{mode:mode.value,frequency:freq.value,unit:unit.value,calendar:cal.value,interval:Number(interval.value),weekdays:weekdayBox.hidden?[]:days.filter(x=>x.checked).map(x=>Number(x.value)),anchor:'',end_date:endDate.value,end_count:Number(endCount.value||0)}});await reload(s,'time');await notify(s)})},'primary');
 append(box,row(rule?.enabled?btn('غیرفعال کردن',()=>confirmAction(s,'تکرارهای آینده متوقف می‌شوند.','غیرفعال کردن',()=>busy(s,null,async()=>{await write(s,'/task-recurrence',{action:'disable'});await reload(s,'time');await notify(s)})),'danger'):null,el('span','td-grow'),save));return box
}
const temporalTypes=[['fs','پایان به شروع (FS)'],['ss','شروع به شروع (SS)'],['ff','پایان به پایان (FF)'],['sf','شروع به پایان (SF)']];
const temporalName=k=>temporalTypes.find(x=>x[0]===k)?.[1]||'وابستگی زمانی';
const eventName=c=>c==='s'?'شروع':'پایان';
function temporalPane(s,t,same,go,post){
 const box=section('وابستگی زمانی'),rows=t.temporal_relations||[];
 const targets=same.map(x=>[x.id,x.title]);const opts=[['','انتخاب کار'],...targets];
 function lagInput(v=0){const n=input('number','فاصله زمانی (روز)',v);n.min='-3650';n.max='3650';n.step='1';n.required=true;return n}
 function validLag(n){const v=Number(n.value);if(!String(n.value).trim()||!Number.isInteger(v)||v<-3650||v>3650){msg(s,'فاصله باید عدد صحیح بین منفی ۳۶۵۰ و مثبت ۳۶۵۰ روز باشد.',true);n.focus();return null}return v}
 const dateText=v=>v?faDate(v):'تعیین نشده';
 const desc=el('p','td-sub','زمان‌بندی بر اساس تاریخ‌های برنامه‌ریزی شده است. فاصله مثبت یعنی تأخیر و فاصله منفی یعنی هم‌پوشانی. تاریخ‌ها به‌طور خودکار جابه‌جا نمی‌شوند.');
 box.append(desc);
 if(!rows.length)box.append(blank('وابستگی زمانی ثبت نشده است.'));
 for(const r of rows){
  if(!r||!temporalTypes.some(x=>x[0]===r.kind)||!r.id||!r.source||!r.target)continue;
  const incoming=String(r.target)===s.id,peer=incoming?r.source:r.target;
  const card=el('article','td-temporal-card');card.dataset.relationId=String(r.id);
  const title=row(el('strong','',incoming?'پیش‌نیاز این کار':'کار وابسته'),el('span','td-grow'),sub(temporalName(r.kind)));
  const peerRow=row(go(peer));
  const lead=r.lag_days===0?'بدون فاصله':r.lag_days>0?num(r.lag_days)+' روز تأخیر':num(-r.lag_days)+' روز تقدم';
  const diagnostics=el('dl','td-temporal-dates');
  for(const [caption,v] of [[eventName(r.kind[0])+' برنامه‌ریزی‌شدهٔ کار مبدأ',r.source_date],['حداقل تاریخ '+eventName(r.kind[1])+' کار مقصد',r.required_date],[eventName(r.kind[1])+' برنامه‌ریزی‌شدهٔ کار مقصد',r.target_date]])append(diagnostics,el('dt','',caption),el('dd','',dateText(v)));
  const stateLabel={missing:'اطلاعات تاریخ ناقص است',violated:'تاریخ مقصد قبل از تاریخ لازم است',satisfied:'زمان‌بندی سازگار است'}[r.state]||'وضعیت نامشخص';
  const state=el('div','td-temporal-state '+(r.state==='satisfied'?'ok':r.state==='violated'?'bad':'warn'),stateLabel);
  append(card,title,peerRow,sub(lead),diagnostics,state);
  // A gate is an execution dependency, not a calendar date warning.
  if(r.blocked_on_start)card.append(el('div','td-temporal-gate','شروع کار مقصد تا احراز پیش‌نیاز محدود است.'));
  if(r.blocked_on_finish)card.append(el('div','td-temporal-gate','تکمیل کار مقصد تا احراز پیش‌نیاز محدود است.'));
  if(t.editable){
   const editHost=el('div','td-temporal-edit');const actions=row(el('span','td-grow'));
   actions.append(btn('ویرایش',()=>{const kind=choice(temporalTypes,r.kind),lag=lagInput(r.lag_days);
    const save=btn('ثبت تغییر',()=>{let days=validLag(lag);if(days===null)return;busy(s,save,()=>post({op:'temporal_update',id:r.source,relation_id:r.id,kind:kind.value,lag_days:days}))},'primary');
    editHost.replaceChildren(row(label('نوع وابستگی',kind),label('فاصله (روز)',lag)),row(el('span','td-grow'),btn('انصراف',()=>editHost.replaceChildren()),save));kind.focus()
   }),btn('حذف وابستگی',()=>confirmAction(s,'وابستگی زمانی این دو کار حذف شود؟','حذف وابستگی',()=>busy(s,null,()=>post({op:'temporal_remove',id:r.source,relation_id:r.id}))),'danger'));
   append(card,actions,editHost)
  }
  box.append(card)
 }
 if(t.editable){
  const form=el('div','td-temporal-form'),peer=choice(opts,''),direction=choice([['incoming','این کار وابسته به کار دیگر است'],['outgoing','کار دیگر وابسته به این کار است']],'incoming'),kind=choice(temporalTypes,'fs'),lag=lagInput();
  const save=btn('افزودن وابستگی زمانی',()=>{if(!peer.value)return msg(s,'کار مرتبط را انتخاب کنید.',true);let days=validLag(lag);if(days===null)return;const incoming=direction.value==='incoming';busy(s,save,()=>post({op:'temporal_add',id:incoming?peer.value:s.id,target:incoming?s.id:peer.value,kind:kind.value,lag_days:days}))},'primary');
  append(form,el('h5','','وابستگی جدید'),label('جهت وابستگی',direction),label('کار مرتبط',peer),row(label('نوع وابستگی',kind),label('فاصله (روز)',lag)),row(el('span','td-grow'),save));box.append(form)
 }
 return box
}
async function corePane(s,p){
 let d=await api(s,qurl('/task-core',{id:s.id}));if(!own(s))return;let t=d.tasks?.find(x=>String(x.id)===s.id);if(!t){p.append(blank('کار در دسترس نیست.'));return}
 if(s.cfg.user?.role==='guest'){p.append(blank('جزئیات تکمیلی برای این نقش در دسترس نیست.'));return}
 let candidates=await api(s,'/task-core?'+new URLSearchParams({project:t.project??''}));if(!own(s))return;
 let same=(candidates.tasks||[]).filter(x=>String(x.project??'')===String(t.project??'')&&String(x.id)!==s.id),byId=new Map(same.map(x=>[String(x.id),x])),name=id=>byId.get(String(id))?.title||'کار در دسترس';
 const opt=[['','انتخاب کار'],...same.map(x=>[x.id,x.title])];
 const post=async op=>{await api(s,'/task-core-action',{id:s.id,rev:d.rev,...op});await reload(s,'core');await notify(s)};
 const go=id=>s.cfg.openTask?btn(name(id),()=>s.cfg.openTask(id)):el('span','td-body',name(id));
 p.append(row(el('h4','','روابط و پیشرفت'),el('span','td-grow'),btn('تازه‌سازی',()=>reload(s,'core'))));
 if(t.blocked)p.append(el('div','td-warning','این کار به دلیل وابستگی‌های تکمیل‌نشده مسدود است.'));
 const wf=d.workflows?.find(x=>String(x.project??'')===String(t.project??''))||d.workflows?.[0];
 if(wf?.statuses?.length){
 let select=choice(wf.statuses.map(x=>[x.id,x.name]),t.workflow_status);select.disabled=!t.editable;
 const box=section('وضعیت گردش کار',row(label('وضعیت',select),t.editable?btn('ثبت',()=>busy(s,null,()=>post({op:'status_set',status:select.value})),'primary'):null));p.append(box)
 }
 let hierarchy=section('سلسله مراتب');if(t.parent)hierarchy.append(row(sub('کار والد'),go(t.parent)));else hierarchy.append(sub('بدون کار والد'));if(t.children?.length){hierarchy.append(sub('زیرکارها'));for(const id of t.children)hierarchy.append(row(go(id)))}else hierarchy.append(sub('زیرکاری تعریف نشده است.'));
 if(t.editable){const parent=choice([['','بدون والد'],...same.map(x=>[x.id,x.title])],t.parent||'');hierarchy.append(row(label('تغییر کار والد',parent),btn('ثبت',()=>busy(s,null,()=>post(parent.value?{op:'parent_set',parent:parent.value}:{op:'detach'})),'primary')));const child=choice(opt,'');hierarchy.append(row(label('افزودن زیرکار موجود',child),btn('افزودن',()=>{if(!child.value)return msg(s,'یک کار انتخاب کنید.',true);busy(s,null,async()=>{await api(s,'/task-core-action',{id:child.value,rev:d.rev,op:'parent_set',parent:s.id});await reload(s,'core');await notify(s)})})))}p.append(hierarchy);
 let rel=section('وابستگی‌ها');for(let [k,labelText,ids] of [['blocked_by','وابسته به',t.blockers],['blocks','مسدودکننده',t.blocks],['related','مرتبط',t.related]]){if(ids?.length){rel.append(sub(labelText));for(let id of ids)rel.append(row(go(id),el('span','td-grow'),t.editable?btn('حذف ارتباط',()=>confirmAction(s,'ارتباط این دو کار حذف شود؟','حذف ارتباط',()=>busy(s,null,()=>post({op:'dependency_remove',target:id,kind:k}))),'danger'):null))}}
 if(!(t.blockers?.length||t.blocks?.length||t.related?.length))rel.append(blank('وابستگی ثبت نشده است.'));
 if(t.editable){let target=choice(opt,''),kind=choice([['blocked_by','وابسته به'],['blocks','مسدودکننده'],['related','مرتبط']],'blocked_by');rel.append(row(label('کار مرتبط',target),label('نوع ارتباط',kind)),row(el('span','td-grow'),btn('افزودن ارتباط',()=>{if(!target.value)return msg(s,'یک کار انتخاب کنید.',true);busy(s,null,()=>post({op:'dependency_add',target:target.value,kind:kind.value}))},'primary')))}p.append(rel,temporalPane(s,t,same,go,post));
 const people=section('همکاران و دنبال‌کنندگان');if(t.assigner)people.append(row(personAvatar(t.assigner.name,t.assigner.id),sub('ارجاع‌دهنده: '+t.assigner.name)));const ownFollow=(t.followers||[]).some(x=>Number(x.id)===Number(s.cfg.user?.id));people.append(row(btn(ownFollow?'لغو دنبال کردن':'دنبال کردن کار',()=>busy(s,null,()=>post({op:'follow',enabled:!ownFollow})))));
 for(const [key,caption] of [['collaborators','همکاران'],['followers','دنبال‌کنندگان']]){let value=new Map((t[key]||[]).map(x=>[Number(x.id),x]));people.append(el('h5','',caption));if(!t.editable){people.append(...(value.size?[...value.values()].map(x=>row(personAvatar(x.name,x.id),sub(x.name))):[sub('بدون عضو')]));continue}const picker=mentionPicker(s,value);picker.querySelector('button').textContent='انتخاب '+caption;people.append(picker,row(el('span','td-grow'),btn('ثبت '+caption,()=>busy(s,null,()=>post({op:'people_set',[key]:[...value.keys()]})),'primary')))}p.append(people);
 const pr=t.progress||{},progress=section('پیشرفت');if(pr.value!==null&&pr.value!==undefined){const bar=el('progress','td-progress');bar.max=100;bar.value=pr.value;append(progress,row(bar,el('strong','',num(pr.value)+'٪')))}else progress.append(blank('پیشرفت قابل محاسبه نیست.'));
 if(t.editable){const mode=choice([['manual','دستی'],['subtasks','زیرکارها'],['checklist','چک‌لیست'],['time','زمان صرف‌شده']],pr.mode==='status'?'manual':pr.mode),weightMode=choice([['equal','مساوی'],['manual','وزن دستی'],['estimate','برآورد زمان']],t.weight_mode||'equal'),manual=input('number','درصد پیشرفت',pr.mode==='manual'?pr.value??0:0),weight=input('number','وزن کار',t.weight??1);manual.min='0';manual.max='100';manual.step='.01';weight.min='.01';weight.step='.01';
 let lman=label('درصد',manual),lwm=label('روش وزن‌دهی زیرکارها',weightMode);const refresh=()=>{lman.hidden=mode.value!=='manual';lwm.hidden=mode.value!=='subtasks'};mode.onchange=refresh;refresh();append(progress,row(label('روش محاسبه',mode),lman),row(lwm,label('وزن این کار',weight)),row(el('span','td-grow'),btn('ثبت پیشرفت',()=>busy(s,null,()=>post({op:'progress_set',mode:mode.value,weight_mode:weightMode.value,weight:Number(weight.value),...(mode.value==='manual'?{manual:Number(manual.value)}:{})})),'primary')))}p.append(progress)
}
const tabs=[['discussion','گفتگو',discussion],['attachments','پیوست‌ها',attachments],['timeline','تاریخچه',timeline],['time','زمان‌بندی',timePane],['core','روابط',corePane]];
async function show(s,tab,force=false){
 if(!own(s))return;
 s.tab=tab;if(s.cfg.main){s.cfg.main.hidden=tab!=='details';s.root.hidden=tab==='details'}for(const [k,b] of Object.entries(s.buttons)){b.classList.toggle('active',k===tab);b.setAttribute('aria-selected',String(k===tab));b.tabIndex=k===tab?0:-1}
 if(tab==='details')return;
 if(!force&&s.loaded[tab]){s.panel.replaceChildren(s.loaded[tab]);return}
 let panel=el('div','td-tabpanel');panel.id='simba-task-panel-'+tab;panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby','simba-task-tab-'+tab);s.panel.replaceChildren(panel);s.loaded[tab]=panel;
 panel.append(blank('در حال بارگیری…'));const target=el('div','td-tabcontent');try{let render=tabs.find(x=>x[0]===tab)[2];await render(s,target);if(own(s)&&s.loaded[tab]===panel)panel.replaceChildren(target)}catch(e){if(!own(s)||s.loaded[tab]!==panel)return;delete s.loaded[tab];panel.replaceChildren(el('p','td-error',e?.message||'بارگیری انجام نشد.'),btn('تلاش دوباره',()=>show(s,tab,true)))}
}
function unmount(){if(live){live.root.remove();live=null}}
function mount(host,cfg){
 if(!host||cfg?.task===undefined||typeof cfg.api!=='function')return;
 let id=String(cfg.task),user=String(cfg.user?.id??'')+':'+String(cfg.user?.role??'')+':'+String(cfg.project??'');
 if(live&&live.id===id&&live.user===user){live.cfg=cfg;if(!host.contains(live.root))host.replaceChildren(live.root);if(cfg.navHost)cfg.navHost.replaceChildren(live.nav);if(cfg.main){cfg.main.hidden=live.tab!=='details';live.root.hidden=live.tab==='details'}return}
 unmount();
 const root=el('section','simba-task-detail');root.lang='fa';root.dir='rtl';const status=el('div','td-status');status.setAttribute('role','status');
 const nav=el('div','td-tabs');nav.setAttribute('role','tablist');nav.setAttribute('aria-label','جزئیات تکمیلی کار');const panel=el('div','td-panel');
 let s={root,id,user,cfg,status,nav,panel,tab:cfg.main?'details':'discussion',buttons:{},loaded:{},busy:false};live=s;
 // Guests have no discussion/attachments/history; core route remains restricted.
 const useTabs=cfg.user?.role==='guest'?tabs.filter(x=>['time','core'].includes(x[0])):tabs;
 const allTabs=cfg.main?[['details','جزئیات'],...useTabs]:useTabs;
 const icons={details:'list',discussion:'chat',attachments:'paperclip',timeline:'clock',time:'calendar',core:'link-2'};
 for(const [k,title] of allTabs){let b=btn(title,()=>show(s,k));if(cfg.icon){const pic=el('span','td-tab-icon');pic.innerHTML=cfg.icon(icons[k]);b.prepend(pic)}b.id='simba-task-tab-'+k;b.setAttribute('role','tab');b.setAttribute('aria-controls','simba-task-panel-'+k);b.setAttribute('aria-selected','false');s.buttons[k]=b;nav.append(b)}
 nav.addEventListener('keydown',e=>{let keys=Object.keys(s.buttons),idx=keys.indexOf(s.tab);if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();let next=e.key==='Home'?0:e.key==='End'?keys.length-1:(idx+(e.key==='ArrowLeft'?1:-1)+keys.length)%keys.length;s.buttons[keys[next]].focus();show(s,keys[next])});
 root.addEventListener('submit',e=>{e.preventDefault();e.stopPropagation()});
 root.addEventListener('keydown',e=>{if(e.key==='Escape'&&e.target.closest('textarea,input,select'))e.stopPropagation()});
 if(cfg.navHost)cfg.navHost.replaceChildren(nav);else root.append(nav);append(root,status,panel);host.replaceChildren(root);show(s,allTabs[0][0])
}
window.SimbaTaskDetail={mount,unmount,refresh:()=>live&&reload(live),select:async(tab,focus=false)=>{const s=live;if(!s?.buttons[tab])return;await show(s,tab);s.buttons[tab].scrollIntoView({block:'nearest',inline:'nearest'});if(focus) s.panel.querySelector('textarea')?.focus();}};
})();
