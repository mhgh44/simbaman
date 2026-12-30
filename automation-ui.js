(()=>{'use strict';
const E=(tag,text,cls)=>{let n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
const B=(text,fn,cls='line-btn')=>{let b=E('button',text,cls);b.type='button';b.onclick=fn;return b};
const T={'task.created':'ایجاد وظیفه','task.status':'تغییر وضعیت','task.complete':'تکمیل وظیفه','task.completed':'تکمیل وظیفه','task.assignee':'تغییر مسئول','task.priority':'تغییر اولویت',manual:'اجرای دستی',schedule:'زمان‌بندی','task.comment':'ثبت نظر','task.mention':'منشن','task.due':'نزدیک موعد','task.late':'تأخیر','document.changed':'تغییر سند','record.created':'ایجاد رکورد','record.changed':'تغییر رکورد','field.changed':'تغییر فیلد','relation.created':'ایجاد ارتباط','meeting.created':'ثبت جلسه',webhook:'وب‌هوک ورودی'};
const A={'task.create':'ایجاد وظیفه','task.patch':'تغییر وضعیت، مسئول یا اولویت',approval:'درخواست تأیید',wait:'انتظار',branch:'شاخه شرطی','task.subtask':'ایجاد زیرکار',notification:'ارسال اعلان طبق تنظیمات کاربر',reminder:'یادآوری',comment:'ثبت نظر','record.create':'ایجاد رکورد','document.create':'ایجاد سند از قالب','relation.create':'ایجاد ارتباط','webhook.send':'ارسال وب‌هوک'};
const S={queued:'در صف',retry:'در انتظار تلاش مجدد',approval:'نیازمند تأیید',succeeded:'موفق',failed:'ناموفق',skipped:'شرط برقرار نبود',cancelled:'لغو شده',delivery_wait:'در انتظار تحویل وب‌هوک'};
async function api(d){let r=await fetch('/automation',d?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}:{cache:'no-store'});if(!r.ok)throw Error(r.status===403?'مجوز کافی ندارید.':'درخواست انجام نشد.');return r.json()}
function select(map,v){let x=E('select');for(const [id,t] of Object.entries(map)){let o=E('option',t);o.value=id;x.append(o)}if(v!=null)x.value=v;return x}
function input(v='',type='text'){let n=E('input');n.type=type;n.value=v;return n}
function field(name,x){let l=E('label',null,'aut-field');l.append(E('span',name),x);return l}
function open(pid,taskList=[],userList=[],sheetList=[],docList=[],meId=0){
 let d=E('dialog',null,'aut-dialog');d.dir='rtl';d.lang='fa';d.setAttribute('aria-label','اتوماسیون پروژه');let close=B('بستن',()=>d.close()),head=E('header',null,'aut-head'),main=E('main'),status=E('p',null,'aut-status');status.setAttribute('role','status');
 head.append(E('h2','اتوماسیون پروژه'),close);d.append(head,status,main);document.body.append(d);d.addEventListener('close',()=>d.remove());d.showModal();
 const taskOptions={'':'بدون وظیفه',...Object.fromEntries(taskList.map(x=>[x.id,x.title]))};
 const userOptions={'':'بدون مسئول',...Object.fromEntries(userList.map(x=>[x.id,x.name]))};
 const sheetOptions=Object.fromEntries(sheetList.map(x=>[x.id,x.title]));
 const refs=[{kind:'project',id:String(pid),title:'پروژه فعلی'},...taskList.map(x=>({kind:'task',id:x.id,title:x.title})),...sheetList.map(x=>({kind:'sheet',id:x.id,title:x.title})),...docList.map(x=>({kind:'document',id:x.id,title:x.title}))];
 const refOptions=Object.fromEntries(refs.map((x,i)=>[i,x.title]));
 let current=[],hooks={incoming:[],outgoing:[],io_enabled:false};
 async function perform(p,confirmText){if(confirmText&&!window.confirm(confirmText))return;try{status.textContent='در حال پردازش…';await api(p);await load();status.textContent='انجام شد.'}catch(e){status.textContent=e.message}}
 async function load(){status.textContent='در حال بارگذاری قوانین…';try{const data=await api();current=data.rules.filter(r=>r.project===Number(pid));hooks=data.webhooks||hooks;status.textContent='';draw()}catch(e){status.textContent=e.message;main.replaceChildren(B('تلاش دوباره',()=>load(),'line-btn'))}}
 function draw(){main.replaceChildren();let top=E('div',null,'aut-row aut-intro');top.append(E('p','قواعد قبلی پروژه (اعلان و اولویت) مستقل هستند.'));if(current.length)top.append(B('قانون جدید',()=>edit(), 'primary'));main.append(top);main.append(E('small',hooks.io_enabled?'وب‌هوک خروجی: فقط مقصدهای تأییدشده سرور، بعد از تأیید انسانی.':'وب‌هوک خروجی غیرفعال است؛ مدیر سرور باید مقصد و کلید را تنظیم کند.'));
 const templates=select({'':'انتخاب قالب','urgent':'هشدار اولویت فوری','test':'ایجاد کار تست بعد از تکمیل','late':'هشدار تأخیر','meeting':'کار پیگیری جلسه','pre_due':'یادآوری پیش از موعد','nodoc':'پیگیری بدون مستند'});
 const preset={urgent:{trigger:'task.priority',condition:{and:[{field:'level',op:'eq',value:2}]},actions:[{type:'notification',uid:meId,text:'یک وظیفه فوری شد.'}]},test:{trigger:'task.completed',condition:{and:[{field:'has_doc',op:'eq',value:true}]},actions:[{type:'task.create',title:'تست و ارزیابی'}]},late:{trigger:'task.late',condition:{},actions:[{type:'notification',uid:meId,text:'موعد یک وظیفه گذشته است.'}]},meeting:{trigger:'meeting.created',condition:{},actions:[{type:'task.create',title:'پیگیری مصوبات جلسه'}]},pre_due:{trigger:'task.due',days_before:2,condition:{},actions:[{type:'notification',uid:meId,text:'موعد یک وظیفه نزدیک است.'}]},nodoc:{trigger:'task.created',condition:{and:[{field:'has_doc',op:'eq',value:false}]},actions:[{type:'task.create',title:'تکمیل مستندات'}]}};
 if(!current.length){let empty=E('section',null,'aut-empty');empty.append(E('h3','هنوز قانونی برای این پروژه ندارید'),E('p','یک رخداد، شرط و عملیات تعیین کنید تا کارهای تکراری پروژه طبق قانون انجام شوند.'),B('ساخت قانون جدید',()=>edit(),'primary'));main.append(empty)}
 let tb=E('div',null,'aut-template-row');let use=B('استفاده از قالب',()=>{if(templates.value)edit({name:templates.options[templates.selectedIndex].text,definition:preset[templates.value]})});use.disabled=!templates.value;templates.onchange=()=>{use.disabled=!templates.value};templates.setAttribute('aria-label','قالب قانون');tb.append(field('شروع از قالب',templates),use);main.append(tb);
 for(const r of current){let card=E('section',null,'aut-card'),title=E('div',null,'aut-row');title.append(E('strong',r.name),E('span',r.archived?'آرشیو':r.active?'فعال':'غیرفعال','aut-pill'));if(r.definition.trigger==='webhook'){let info=E('small','شناسه قانون برای مدیر سرور: '+r.id+' | شناسه ورودی: '+r.definition.endpoint);info.dir='ltr';card.append(info)}card.append(title,E('p',T[r.definition.trigger]+' · نسخه '+r.version+' · '+r.definition.actions.map(a=>A[a.type]).join(' ← ')));
 let actions=E('div',null,'aut-actions');const op=(name,op,confirmText)=>B(name,()=>perform({op,id:r.id},confirmText));
 if(!r.archived)actions.append(B('ویرایش',()=>edit(r)),op(r.active?'توقف':'فعال‌سازی',r.active?'disable':'activate',r.active?'قانون و اجرای در صف متوقف شود؟':'این قانون بعد از رخدادهای جدید طبق تنظیمات اجرا می‌شود. فعال شود؟'),op('آرشیو','archive','قانون آرشیو شود؟'));
 if(r.archived)actions.append(op('بازیابی از آرشیو','restore_archive','قانون بدون فعال‌سازی بازیابی شود؟'));
 actions.append(op('کپی','copy'));
 if(r.versions?.length){let ver=select(Object.fromEntries(r.versions.map(v=>[v,'نسخه '+v])),r.version),viewer=E('section',null,'aut-preview');
 actions.append(ver,B('نمایش نسخه',async()=>{try{let x=await api({op:'version_info',id:r.id,version:Number(ver.value)});viewer.replaceChildren(E('strong','نسخه '+x.version),E('p',T[x.definition.trigger]+' · '+x.definition.actions.map(y=>A[y.type]).join(' ← ')),E('p',x.created_at?new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Tehran'}).format(new Date(x.created_at)):'تاریخ نسخه قدیمی ثبت نشده است'));viewer.append(B('جزئیات نسخه',()=>{let pre=E('pre',JSON.stringify(x.definition,null,2));pre.dir='ltr';viewer.append(pre)}));if(!r.archived&&x.version!==r.version)viewer.append(B('بازگردانی به‌عنوان نسخه جدید',()=>perform({op:'restore_version',id:r.id,version:r.version,selected:x.version},'نسخه جدیدِ غیرفعال ساخته و اجراهای در صف نسخه قبلی لغو شوند؟')));card.append(viewer)}catch(e){status.textContent=e.message}}))}

 let task=select(taskOptions),dryData=()=>({task:task.value||null}),dryControls=task;
 if(['record.changed','field.changed'].includes(r.definition.trigger)){let sh=select(sheetOptions,r.definition.sheet),rows=E('span'),cols=E('span'),row,fieldId;
 function fill(){const data=sheetList.find(x=>x.id===sh.value);row=select(Object.fromEntries((data?.rowIds||[]).slice(0,200).map((id,i)=>[id,'رکورد '+(i+1)])));fieldId=select(Object.fromEntries((data?.colIds||[]).map((id,i)=>[id,data.cols[i]])),r.definition.field);if(r.definition.trigger==='field.changed'){fieldId.disabled=true;sh.disabled=true}rows.replaceChildren(row);cols.replaceChildren(fieldId)}
 fill();sh.onchange=fill;dryControls=E('div',null,'aut-row');dryControls.append(sh,rows,cols,E('small','تا ۲۰۰ رکورد مجاز نخست'));dryData=()=>({record:{sheet:sh.value,row:row.value,field:fieldId.value}})
 }
 actions.append(dryControls,B('اجرای آزمایشی',async()=>{try{let x=await api({op:'dry',id:r.id,...dryData()});status.textContent=(x.matches?'شرط برقرار است: ':'شرط برقرار نیست. ')+x.steps.map(s=>A[s]).join('، ')+'؛ هیچ داده‌ای تغییر نکرد.';if(x.preview){const preview=E('section',null,'aut-preview');for(const item of x.preview){let line=E('div',null,'aut-row');line.append(E('strong',A[item.action]),E('span',item.permitted?'مجاز':'نامجاز'),E('span',item.recipient?'گیرنده: '+(userOptions[item.recipient]||'کاربر مجاز'):''));preview.append(line)}card.querySelector('.aut-preview')?.remove();card.append(preview)}}catch(e){status.textContent=e.message}}));
 if(r.active&&r.definition.trigger==='manual')actions.append(B('اجرا',()=>perform({op:'manual',id:r.id,task:task.value||null,key:crypto.randomUUID()},'قانون اجرا شود؟')));
 card.append(actions);
 if(r.runs.length){let det=E('details');det.append(E('summary','اجرای اخیر'));for(const run of r.runs){let row=E('div',null,'aut-row');row.append(E('span',S[run.status]+' · مرحله '+run.cursor+(run.error?' · '+(run.error==='permission_revoked'?'دسترسی لغو شد':'خطای عملیات'):'')));if(run.status==='approval')row.append(B('تأیید',()=>perform({op:'approve',id:r.id,run:run.id},'مرحله بعدی اجرا شود؟')),B('رد',()=>perform({op:'reject',id:r.id,run:run.id},'اجرا لغو شود؟')));if(run.deliveries?.length){for(const x of run.deliveries){row.append(E('small','تحویل '+x.target+' | '+({pending:'در صف',sending:'در حال ارسال',accepted:'پذیرفته شد',retry:'تلاش مجدد',failed:'ناموفق',uncertain:'نامشخص',cancelled:'لغو شده'}[x.status])+' | تلاش: '+x.attempt));if(['failed','uncertain'].includes(x.status))row.append(B('بررسی و تلاش مجدد تحویل',()=>perform({op:'retry_delivery',id:r.id,run:run.id},'تنها در صورت مجاز بودن تکرار امن، همان کلید تحویل استفاده شود؟')))}}else if(run.status==='failed')row.append(B('تلاش مجدد',()=>perform({op:'retry',id:r.id,run:run.id},'از مرحله ناموفق دوباره تلاش شود؟')));det.append(row)}card.append(det)}main.append(card)}
 }
 function edit(r=null){
  let def=r?.definition||{trigger:'task.completed',condition:{},actions:[{type:'task.create',title:''}]};
  if(def.actions.some(a=>a.type==='task.patch'&&Object.keys(a.patch).length>1||a.type==='record.create'&&Object.keys(a.values).length>1||a.type==='notification'&&a.urgent||a.type==='document.create'&&!a.template.startsWith('builtin-')||a.type==='relation.create'&&(!refs.some(x=>x.kind===a.source.kind&&x.id===a.source.id)||!refs.some(x=>x.kind===a.target.kind&&x.id===a.target.id)))){status.textContent='این قانون پیشرفته در سازنده ساده قابل ویرایش نیست.';return}
  main.replaceChildren();let frm=E('form',null,'aut-form'),name=input(r?.name||''),desc=input(r?.description||''),trigger=select(Object.fromEntries(Object.entries(T).filter(([k])=>k!=='task.complete')),def.trigger),conds=E('section'),acts=E('section');
  name.required=true;name.maxLength=120;desc.maxLength=500;
  let trigSettings=E('section'),readTrigger=()=>({});
function triggerExtra(v={}){
 trigSettings.replaceChildren();readTrigger=()=>({});
 if(trigger.value==='schedule'){
 let hour=input(v.schedule?.hour??9,'number'),minute=input(v.schedule?.minute??0,'number'),kind=select({daily:'هر روز',week:'روزهای انتخابی',monthly:'پایان ماه شمسی',monthly_day:'روز مشخص ماه شمسی',interval:'هر چند روز',workday:'روز کاری'},v.schedule?.monthly_end?'monthly':v.schedule?.month_day?'monthly_day':v.schedule?.interval_days?'interval':v.schedule?.workday?'workday':v.schedule?.days?.length===7?'daily':'week'),days=E('div'),checked=[];hour.min=0;hour.max=23;minute.min=0;minute.max=59;
 for(const [i,t] of ['دوشنبه','سه شنبه','چهارشنبه','پنجشنبه','جمعه','شنبه','یکشنبه'].entries()){let x=input('','checkbox');x.checked=(v.schedule?.days||[0,1,2,3,4,5,6]).includes(i);days.append(field(t,x));checked.push(x)}
 let extra=E('div'),dayNum=input(v.schedule?.month_day||15,'number'),interval=input(v.schedule?.interval_days||3,'number'),anchor=input(v.schedule?.anchor||new Date().toISOString().slice(0,10),'date'),clamp=input('','checkbox');dayNum.min=1;dayNum.max=31;interval.min=1;interval.max=366;clamp.checked=!!v.schedule?.clamp;
 function extraShow(){extra.replaceChildren();if(kind.value==='monthly_day')extra.append(field('روز ماه شمسی',dayNum),field('اگر ماه کوتاه است در آخر ماه اجرا شود',clamp));if(kind.value==='interval')extra.append(field('هر چند روز',interval),field('تاریخ شروع میلادی',anchor));days.hidden=kind.value!=='week'}
 kind.onchange=extraShow;extraShow();trigSettings.append(field('تکرار',kind),field('ساعت تهران',hour),field('دقیقه',minute),days,extra);
 readTrigger=()=>({schedule:{hour:Number(hour.value),minute:Number(minute.value),days:kind.value==='week'?checked.flatMap((x,i)=>x.checked?[i]:[]):[0,1,2,3,4,5,6],monthly_end:kind.value==='monthly',workday:kind.value==='workday',...(kind.value==='monthly_day'?{month_day:Number(dayNum.value),clamp:clamp.checked}:kind.value==='interval'?{interval_days:Number(interval.value),anchor:anchor.value}:{})}})
 }else if(trigger.value==='webhook'){let ep=input(v.endpoint||'');ep.dir='ltr';ep.placeholder='endpoint-id';ep.required=true;trigSettings.append(field('شناسه وب‌هوک تأییدشده توسط مدیر سرور',ep),E('small','پس از ذخیره پیش‌نویس، شناسه قانون برای تنظیم امن در سرور در دسترس است.'));readTrigger=()=>({endpoint:ep.value.trim()})
 }else if(trigger.value==='task.due'){
 let days=input(v.days_before??2,'number');days.min=0;days.max=30;trigSettings.append(field('روز پیش از موعد',days));readTrigger=()=>({days_before:Number(days.value)})
 }else if(trigger.value==='field.changed'){
 let sheet=select(sheetOptions,v.sheet),slot=E('span'),fid;
 function update(){const sh=sheetList.find(x=>x.id===sheet.value);fid=select(Object.fromEntries((sh?.colIds||[]).map((id,i)=>[id,sh.cols[i]])),v.field);slot.replaceChildren(fid)}
 update();sheet.onchange=update;trigSettings.append(field('کاربرگ',sheet),field('فیلد',slot));readTrigger=()=>({sheet:sheet.value,field:fid.value})
 }}
 trigger.onchange=()=>triggerExtra();triggerExtra(def);
 let logic=select({and:'همه شروط (AND)',or:'حداقل یک شرط (OR)'},def.condition?.or?'or':'and');
 frm.append(field('نام قانون',name),field('توضیح',desc),E('h3','۱. وقتی'),field('رویداد آغازگر',trigger),trigSettings,E('h3','۲. اگر این شرط‌ها برقرار بود'),conds);
  let rows=[],arows=[];
  function predicateEditor(obj={}){
   let row=E('div',null,'aut-form-row'),f=select({state:'وضعیت',level:'اولویت',has_doc:'سند دارد',uid:'مسئول',due:'موعد', 'record.text':'مقدار متنی فیلد','record.number':'مقدار عددی فیلد','record.date':'مقدار تاریخ فیلد','record.bool':'مقدار بله/خیر فیلد'},obj.field||'state'),ops=E('span'),box=E('div'),op,read=()=>null;
   const fieldType=()=>({state:'enum',level:'enum',uid:'uid',has_doc:'bool','record.bool':'bool',due:'date','record.date':'date','record.number':'decimal','record.text':'text'})[f.value];
   function valInput(v){const type=fieldType();let x;if(type==='enum'){x=select(f.value==='state'?{'':'نامشخص',0:'برای انجام',1:'در حال انجام',2:'انجام شده'}:{'':'نامشخص',0:'عادی',1:'مهم',2:'فوری'},v==null?'':v);return [x,()=>x.value===''?null:Number(x.value)]}
    if(type==='uid'){x=select(userOptions,v==null?'':v);return [x,()=>x.value===''?null:Number(x.value)]}
    if(type==='bool'){x=select({true:'بله',false:'خیر','':'نامشخص'},v==null?'':v);return [x,()=>x.value===''?null:x.value==='true']}
    x=input(v??'',type==='date'?'date':'text');if(type==='decimal')x.inputMode='decimal';return [x,()=>x.value===''&&type!=='text'?null:x.value]
   }
   function values(v={}){box.replaceChildren();let operation=op.value;read=()=>({field:f.value,op:operation});if(['empty','present'].includes(operation))return;
    const [x,xv]=valInput(v.value);box.append(field('مقدار',x));read=()=>({field:f.value,op:operation,value:xv()});
    if(operation==='changed'){const [old,ov]=valInput(v.old);box.prepend(field('مقدار قبلی',old));read=()=>({field:f.value,op:operation,value:xv(),old:ov()})}
    if(operation==='range'){const [upper,uv]=valInput(v.upper);box.append(field('تا',upper));read=()=>({field:f.value,op:operation,value:xv(),upper:uv()})}
   }
   function opList(v={}){const type=fieldType();let options={eq:'برابر',ne:'نابرابر',empty:'خالی',present:'دارای مقدار',changed:'تغییر از/به'};if(['enum','uid','date','decimal'].includes(type))Object.assign(options,{gt:'بزرگ‌تر / بعد از',ge:'بزرگ‌تر یا برابر',lt:'کوچک‌تر / قبل از',le:'کوچک‌تر یا برابر',range:'در بازه'});if(type==='text')Object.assign(options,{contains:'شامل',starts_with:'شروع با'});
    op=select(options,v.op||'eq');ops.replaceChildren(op);op.onchange=()=>values();values(v)
   }
   opList(obj);f.onchange=()=>opList();row.append(f,ops,box);return {node:row,get:()=>read()}
  }
  function groupEditor(obj={},depth=0){
   const container=E('div',null,'aut-condition-group'),kind=select({and:'همه (AND)',or:'حداقل یکی (OR)'},obj.or?'or':'and'),items=E('div');let children=[];
   function add(c={}){let item=c.and||c.or?groupEditor(c,depth+1):predicateEditor(c),wrap=E('div',null,'aut-condition-item');children.push(item);wrap.append(item.node,B('حذف',()=>{children=children.filter(x=>x!==item);wrap.remove()}));items.append(wrap)}
   (obj.and||obj.or||[]).forEach(add);container.append(kind,items,B('افزودن شرط',()=>add()));if(depth<3)container.append(B('افزودن گروه',()=>add({and:[]})));return {node:container,get:()=>children.length?{[kind.value]:children.map(x=>x.get())}:{}}
  }
  let ruleConditions=groupEditor(def.condition?.and||def.condition?.or?def.condition:Object.keys(def.condition||{}).length?{and:[def.condition]}:{and:[]});conds.append(ruleConditions.node);
  frm.append(E('h3','۳. آنگاه به‌ترتیب اجرا کن'),acts);acts.classList.add('uxSteps');
  function addAction(a={}){
   let row=E('div',null,'aut-form-row'),ty=select(Object.fromEntries(Object.entries(A)),a.type||'task.create'),fields=E('div'),read;
   function refresh(initial={}){fields.replaceChildren();
    if(['task.create','task.subtask'].includes(ty.value)){let title=input(initial.title||''),uid=select(userOptions,initial.uid);title.placeholder='عنوان وظیفه جدید';title.required=true;fields.append(title,uid);read=()=>({type:ty.value,title:title.value,uid:uid.value?Number(uid.value):null})}
    else if(ty.value==='task.patch'){let patch=select({state:'وضعیت',level:'اولویت',uid:'مسئول'},Object.keys(initial.patch||{})[0]),v=E('span'),val;let update=(x)=>{val=select(patch.value==='uid'?userOptions:patch.value==='state'?{0:'برای انجام',1:'در حال انجام',2:'انجام شده'}:{0:'عادی',1:'مهم',2:'فوری'},x);v.replaceChildren(val)};update(initial.patch?.[patch.value]);patch.onchange=()=>update();fields.append(patch,v);read=()=>({type:ty.value,patch:{[patch.value]:val.value===''?null:Number(val.value)}})}
    else if(['notification','reminder','comment'].includes(ty.value)){
     let tx=input(initial.text||''),uid=select(userOptions,initial.uid||meId),mins=input(initial.minutes||60,'number');tx.required=true;tx.placeholder='متن';fields.append(tx);if(ty.value!=='comment')fields.append(uid);if(ty.value==='reminder'){mins.min=1;mins.max=525600;fields.append(field('دقیقه دیگر',mins))}
     read=()=>ty.value==='comment'?{type:ty.value,text:tx.value}:ty.value==='reminder'?{type:ty.value,uid:Number(uid.value),text:tx.value,minutes:Number(mins.value)}:{type:ty.value,uid:Number(uid.value),text:tx.value}
    }else if(ty.value==='record.create'){
     let sheet=select(sheetOptions,initial.sheet),slot=E('span'),fid,tx=input('');tx.placeholder='مقدار';
     function update(){let sh=sheetList.find(x=>x.id===sheet.value);fid=select(Object.fromEntries((sh?.colIds||[]).map((id,i)=>[id,sh.cols[i]])),Object.keys(initial.values||{})[0]);tx.value=initial.values?.[fid.value]||'';slot.replaceChildren(fid)}
     update();sheet.onchange=update;fields.append(sheet,slot,tx);read=()=>({type:ty.value,sheet:sheet.value,values:fid.value?{[fid.value]:tx.value}:{}})
    }else if(ty.value==='document.create'){
     let templates=select({'builtin-requirement':'نیازمندی','builtin-meeting':'صورت جلسه','builtin-progress':'گزارش وضعیت','builtin-test':'سناریوی آزمون','builtin-bug':'باگ'},initial.template),title=input(initial.title||'');title.required=true;title.placeholder='عنوان سند';fields.append(templates,title);read=()=>({type:ty.value,template:templates.value,title:title.value})
    }else if(ty.value==='relation.create'){
     let relation=select({requires:'وابستگی',covered_by:'پوشش داده شده توسط',created_from:'ایجاد شده از',released_in:'منتشر شده در'},initial.relation_type),source=select(refOptions,refs.findIndex(x=>x.kind===initial.source?.kind&&x.id===initial.source?.id)),target=select(refOptions,refs.findIndex(x=>x.kind===initial.target?.kind&&x.id===initial.target?.id));
     if(source.selectedIndex<0)source.selectedIndex=0;if(target.selectedIndex<0)target.selectedIndex=Math.min(1,refs.length-1);
     let ref=x=>{const r=refs[Number(x.value)];return {kind:r.kind,id:r.id}};fields.append(relation,source,target);read=()=>({type:ty.value,relation_type:relation.value,source:ref(source),target:ref(target)})
    }
    else if(ty.value==='branch'){
     const group=groupEditor(initial.condition?.and||initial.condition?.or?initial.condition:Object.keys(initial.condition||{}).length?{and:[initial.condition]}:{and:[]});let skip=input(initial.skip||1,'number');skip.min=1;skip.max=15;fields.append(group.node,field('اگر شرط برقرار نبود، چند مرحله بعدی رد شود؟',skip));read=()=>({type:'branch',condition:group.get(),skip:Number(skip.value)})
    }
    else if(ty.value==='webhook.send'){
     const list=hooks.outgoing.filter(x=>x.project===Number(pid)),target=select(Object.fromEntries(list.map(x=>[x.id,x.id])),initial.target),slot=E('div');let readPayload=()=>({});
     function fill(v={}){slot.replaceChildren();let conf=list.find(x=>x.id===target.value),map={};if(!conf){slot.append(E('small','مقصد مجاز از سرور دریافت نشده است.'));readPayload=()=>({});return}
      for(const [k,typ] of Object.entries(conf.schema)){let x=typ==='boolean'?select({true:'بله',false:'خیر'},v[k]===true?'true':'false'):input(v[k]||'',typ==='date'?'date':typ==='integer'?'number':'text');x.required=true;slot.append(field(k,x));map[k]=()=>typ==='boolean'?x.value==='true':typ==='integer'?Number(x.value):x.value}
      readPayload=()=>Object.fromEntries(Object.entries(map).map(([k,fn])=>[k,fn()]))
     }
     fill(initial.payload||{});target.onchange=()=>fill();fields.append(target,slot,E('small','مرحله قبلی باید تأیید انسانی باشد؛ نشانی و کلید فقط در سرور نگهداری می‌شوند.'));read=()=>({type:'webhook.send',target:target.value,payload:readPayload()})
    }
    else if(ty.value==='wait'){let sec=input(initial.seconds||60,'number');sec.min=1;sec.max=604800;fields.append(field('مدت انتظار (ثانیه)',sec));read=()=>({type:ty.value,seconds:Number(sec.value)})}
    else{fields.append(E('span','منتظر تأیید مالک قانون'));read=()=>({type:ty.value})}
   }
   refresh(a);ty.onchange=()=>refresh();const val=()=>read();arows.push(val);row.append(ty,fields,B('حذف',()=>{arows=arows.filter(x=>x!==val);row.remove()}));acts.append(row)
  }
  def.actions.forEach(addAction);frm.append(B('افزودن مرحله',()=>addAction()),B('انصراف',draw));
  let submit=E('button','ذخیره پیش‌نویس','primary');submit.type='submit';frm.append(submit);
  frm.onsubmit=async e=>{e.preventDefault();await perform({op:'save',id:r?.id,version:r?.version,project:Number(pid),name:name.value,description:desc.value,definition:{trigger:trigger.value,...readTrigger(),condition:ruleConditions.get(),actions:arows.map(f=>f())}})};
  main.append(frm)
 }
 load();
}
window.SimbaAutomation={open};
})();
