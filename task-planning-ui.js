/* Simba task planning panels; standalone, no global event delegation. */
(()=>{
"use strict";
const W=new Set(["owner","admin","manager","member"]), A=new Set(["owner","admin"]);
const prCache=new Map(),tkCache=new Map(),tabCache=new Map(),openCache=new Map(),tmplCache=new Map(),fieldCache=new Map();
const fa=n=>Number(n||0).toLocaleString("fa-IR");
const iso=x=>typeof x==="string"&&/^\d{4}-\d\d-\d\d$/.test(x)?x:"";
const day=x=>{if(!iso(x))return "تعیین نشده";try{return new Intl.DateTimeFormat("fa-IR",{year:"numeric",month:"short",day:"numeric",timeZone:"Asia/Tehran"}).format(new Date(x+"T12:00:00Z"))}catch{return x}};
const nowDay=()=>{const p=Object.fromEntries(new Intl.DateTimeFormat("en-US",{calendar:"gregory",numberingSystem:"latn",year:"numeric",month:"2-digit",day:"2-digit",timeZone:"Asia/Tehran"}).formatToParts(new Date()).map(x=>[x.type,x.value]));return p.year+"-"+p.month+"-"+p.day};
const mins=n=>{if(n==null)return "ثبت نشده";n=Number(n);return [Math.floor(Math.abs(n)/60)?fa(Math.floor(Math.abs(n)/60))+" ساعت":"",Math.abs(n)%60?fa(Math.abs(n)%60)+" دقیقه":""].filter(Boolean).join(" و ")||"۰ دقیقه"};
const pid=x=>String(x&&typeof x==="object"?x.id??"":x??"");
const same=(a,b)=>String(a??"")===String(b??"");
const write=c=>W.has(c.me?.role);
const admin=c=>A.has(c.me?.role);
const manager=(c,p)=>admin(c)||(c.me?.role==="manager"&&same(c.me.id,p?.created_by));
const nameOf=(c,id)=>id==null?"بدون مسئول":c.people?.find(p=>same(p.id,id))?.name||"عضو تیم";
const entityTitle=(xs,id)=>xs?.find(x=>same(x.id,id))?.title||"مورد مرتبط";
const latin=s=>String(s??"").replace(/[۰-۹]/g,x=>String(x.charCodeAt(0)-1776)).replace(/[٠-٩]/g,x=>String(x.charCodeAt(0)-1632));
function N(tag,attrs={},...children){
 const e=document.createElement(tag);
 for(const [k,v] of Object.entries(attrs)){
  if(v===undefined||v===null||v===false)continue;
  if(k==="class")e.className=v;
  else if(k==="text")e.textContent=String(v);
  else if(k==="on")for(const [event,fn] of Object.entries(v))e.addEventListener(event,fn);
  else if(k==="value")e.value=v;
  else if(k in e&&typeof v==="boolean")e[k]=v;
  else e.setAttribute(k,v===true?"":String(v));
 }
 for(const child of children.flat(Infinity))if(child!==undefined&&child!==null&&child!==false)e.append(child instanceof Node?child:document.createTextNode(String(child)));
 return e;
}
const clear=(node,...content)=>node.replaceChildren(...content.flat(Infinity).filter(x=>x!=null&&x!==false));
const B=(text,fn,cls="line-btn",disabled=false)=>N("button",{type:"button",class:cls,disabled,on:{click:e=>{e.stopPropagation();fn(e)}}},text);
const S=(text,cls="muted")=>N("small",{class:cls},text);
const row=(...xs)=>N("div",{class:"tp-row"},...xs);
const stack=(...xs)=>N("div",{class:"tp-stack"},...xs);
const input=(value="",attrs={})=>N("input",{type:"text",value:value??"",...attrs});
const textarea=(value="",attrs={})=>N("textarea",{rows:3,...attrs,value:value??""});
function select(options,value="",attrs={}){
 const x=N("select",attrs);
 for(const opt of options){const [v,l,disabled]=Array.isArray(opt)?opt:[opt,opt,false];x.append(N("option",{value:v??"",disabled:!!disabled},l))}
 if(attrs.multiple){const vals=new Set((Array.isArray(value)?value:[]).map(String));for(const o of x.options)o.selected=vals.has(o.value)}
 else x.value=String(value??"");
 return x;
}
const L=(title,field,hint)=>N("label",{class:"tp-label"},N("span",{},title),field,hint?S(hint):null);
const hint=(text,cls="tp-note")=>N("p",{class:cls},text);
const error=e=>String(e?.message||"خطای ارتباط با سامانه");
const wait=()=>N("p",{class:"tp-muted",role:"status"},"در حال دریافت اطلاعات…");
const failure=(err,retry)=>row(N("p",{class:"tp-error",role:"alert"},error(err)),B("تلاش مجدد",retry));
function qp(path,items){const q=new URLSearchParams();for(const [k,v] of Object.entries(items||{}))if(v!=null)q.set(k,String(v));return path+"?"+q}
async function request(path,data){
 const r=await fetch(path,{credentials:"same-origin",...(data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)})});
 let out;try{out=await r.json()}catch{out=null}
 if(!r.ok||out?.error){
  const messages={400:"مقدار یا تنظیم وارد شده معتبر نیست.",401:"نشست شما پایان یافته است.",403:"به این عملیات یا داده دسترسی ندارید.",404:"مورد پیدا نشد.",409:"داده تغییر کرده یا با وضعیت فعلی سازگار نیست. دوباره بارگیری کنید.",413:"حجم درخواست بیش از حد مجاز است."};
  throw Error(typeof out?.error==="string"&&out.error.length<500?out.error:messages[r.status]||"درخواست انجام نشد.");
 }
 if(out==null)throw Error("پاسخ سامانه نامعتبر است.");
 return out;
}
async function changed(c){try{await c.onChange?.()}catch{}}
function dialog(title,content,submit,buttonText="ذخیره"){
 const d=N("dialog",{class:"tp-dialog",dir:"rtl",lang:"fa"});
 const err=N("p",{role:"alert",class:"tp-error"});
 const button=N("button",{type:"submit",class:"primary"},buttonText);
 const f=N("form",{class:"tp-stack"},content,err,row(button,B("انصراف",()=>d.close(),"")));
 const close=B("بستن",()=>d.close(),"");
 d.append(row(N("h2",{},title),close),f);
 f.addEventListener("submit",async e=>{
  e.preventDefault();e.stopPropagation();err.textContent="";button.disabled=true;
  try{const keep=await submit(d,f,err,button);if(keep!==false&&d.open)d.close()}catch(ex){err.textContent=error(ex)}finally{button.disabled=false}
 });
 d.addEventListener("close",()=>d.remove(),{once:true});
 document.body.append(d);d.showModal();return d;
}
function confirmAction(title,text,yes,fn){return dialog(title,hint(text),fn,yes)}
function dateControl(c,value=""){
 const hidden=input(iso(value),{type:"hidden"});
 const wrap=N("div",{class:"tp-date"});
 if(typeof c.pickDate==="function"){
  const b=B(day(value),()=>c.pickDate(b,hidden.value,v=>{hidden.value=v||"";b.textContent=day(hidden.value);hidden.dispatchEvent(new Event("change",{bubbles:true}))}));
  wrap.append(hidden,b,B("پاک کردن",()=>{hidden.value="";b.textContent=day("");hidden.dispatchEvent(new Event("change",{bubbles:true}))},"tp-quiet"));
  return {node:wrap,get:()=>hidden.value||null,set:v=>{hidden.value=iso(v);b.textContent=day(v)},control:hidden};
 }
 const x=input(iso(value),{type:"date",dir:"ltr"});
 const text=S(day(value));x.addEventListener("change",()=>text.textContent=day(x.value));
 wrap.append(x,text);
 return {node:wrap,get:()=>x.value||null,set:v=>{x.value=iso(v);text.textContent=day(v)},control:x};
}
function numberControl(v,{min=0,max=2000000,step=1,optional=true}={}){
 const x=input(v??"",{type:"number",min,max,step,dir:"ltr",inputmode:"numeric"});
 return {node:x,get:()=>{const s=latin(x.value).trim();if(!s){if(optional)return null;throw Error("عدد لازم است.")}const n=Number(s);if(!Number.isInteger(n)||n<min||n>max)throw Error("عدد صحیح در بازه مجاز وارد کنید.");return n}};
}
function peopleOptions(c,optional=true){return [...(optional?[["","بدون مسئول"]]:[]),...(c.people||[]).filter(x=>x.active!==0&&x.active!==false&&x.role!=="guest").map(p=>[p.id,p.name])]}
function entityOptions(c,key,project){return [["","بدون ارتباط"],...(c[key]||[]).filter(x=>same(x.project,project)).map(x=>[x.id,x.title])]}
const KIND_LABEL={text:"متن کوتاه",long_text:"متن بلند",rich_text:"متن غنی",number:"عدد",currency:"مبلغ",percentage:"درصد",date:"تاریخ",datetime:"تاریخ و ساعت",duration:"مدت زمان",checkbox:"بله / خیر",single_select:"تک انتخابی",multiple_select:"چند انتخابی",user:"عضو تیم",url:"پیوند",email:"ایمیل",phone:"تلفن"};
const PRESETS=[["شماره نیازمندی","text"],["شماره مستند","text"],["نام سرویس","text"],["نسخه","text"],["محیط","single_select"],["نوع تست","single_select"],["شدت باگ","single_select"],["نتیجه بررسی","single_select"]];
function fieldInput(c,f,value){
 const kind=f.kind,s=f.settings||{};
 if(kind==="date"){const d=dateControl(c,value);return {node:d.node,get:d.get,control:d.control}}
 if(kind==="checkbox"){const x=select([["","تعیین نشده"],["1","بله"],["0","خیر"]],value==null?"":value?"1":"0");return {node:x,get:()=>x.value===""?null:x.value==="1",control:x}}
 if(kind==="single_select"||kind==="multiple_select"){
  const multi=kind==="multiple_select",opts=(s.options||[]).map(x=>[x.id,x.label]);
  const x=select(multi?opts:[["","تعیین نشده"],...opts],value,{multiple:multi,size:multi?Math.min(5,Math.max(2,opts.length)):undefined});
  return {node:x,get:()=>multi?[...x.selectedOptions].map(o=>o.value):x.value||null,control:x};
 }
 if(kind==="user"){const x=select(peopleOptions(c),value);return {node:x,get:()=>x.value||null,control:x}}
 if(kind==="long_text"||kind==="rich_text"){
  const structured=value&&typeof value==="object",orig=structured?JSON.stringify(value,null,2):String(value??"");
  const x=textarea(orig,{dir:"auto",maxlength:100000});
  return {node:x,get:()=>{if(!x.value)return null;if(structured){try{return JSON.parse(x.value)}catch{throw Error("ساختار متن غنی معتبر نیست.")}}return x.value},control:x};
 }
 const x=input(value??"",{dir:["number","currency","percentage","url","email","phone","datetime","duration"].includes(kind)?"ltr":"auto",
   inputmode:["number","currency","percentage"].includes(kind)?"decimal":kind==="phone"?"tel":kind==="email"?"email":"text",
   maxlength:s.max_length||10000,placeholder:kind==="datetime"?"2026-12-29T09:00:00+03:30":kind==="duration"?"01:30":""});
 return {node:x,get:()=>x.value===""?null:x.value,control:x};
}
const STATUS={planned:"برنامه‌ریزی",active:"در حال انجام",done:"تکمیل",open:"باز",mitigated:"کاهش یافته",resolved:"حل شده"};
const SEVERITY=["کم","متوسط","زیاد"];
const TASK_STATUS=["برای انجام","در حال انجام","انجام شده"];
function statusMark(status,archived=false){return N("span",{class:"tp-tag "+(archived?"":status==="done"||status==="resolved"?"tp-green":status==="open"?"tp-amber":"")},archived?"آرشیو":STATUS[status]||status)}
function progress(m){
 const p=N("progress",{max:Math.max(1,m.total),value:m.completed||0,"aria-label":"کارهای انجام شده"});
 p.value=m.completed||0;
 return stack(N("div",{class:"tp-stat-line"},N("b",{},fa(m.completed)+" از "+fa(m.total)),S("کار تکمیل شده")),p);
}
function getProject(project,force=false){
 const key=pid(project),old=prCache.get(key);
 if(old?.promise&&!force)return old.promise;
 if(old?.value&&!force&&Date.now()-old.at<15000)return Promise.resolve(old.value);
 const e={value:old?.value,at:0};
 e.promise=request(qp("/project-planning",{project:key})).then(x=>{e.value=x;e.at=Date.now();return x}).finally(()=>e.promise=null);
 prCache.set(key,e);return e.promise;
}
function updateProject(project){prCache.delete(pid(project))}
function getTask(t,force=false){
 const key=String(t.id),found=tkCache.get(key),old=found?.scope===pid(t.project)?found:null;
 if(old?.promise&&!force)return old.promise;
 if(old?.value&&!force&&Date.now()-old.at<10000)return Promise.resolve(old.value);
 const e={value:old?.value,at:0,scope:pid(t.project)};
 e.promise=Promise.all([request(qp("/task-fields",{task:key})),request(qp("/task-plan",{task:key})),t.project?getProject(t.project).catch(()=>null):null]).then(([fields,plan,project])=>{e.value={fields,plan,project};e.at=Date.now();return e.value}).finally(()=>e.promise=null);
 tkCache.set(key,e);return e.promise;
}
function mountTask(host,c){
 if(!host||!c?.task?.id||c.me?.role==="guest")return;
 host.classList.add("tp-shell","tp-task");
 const key=String(c.task.id),section=N("details",{class:"tp-task-details"}),body=N("div",{class:"tp-stack tp-task-body"});
 section.append(N("summary",{},N("span",{},"برنامه‌ریزی و فیلدهای اختصاصی")),body);
 host.replaceChildren(section);
 let busy=false;
 async function load(force=false){
  if(busy||!section.open)return;busy=true;clear(body,wait());
  try{const d=await getTask(c.task,force);if(host.isConnected&&section.open)renderTask(body,c,d,load)}
  catch(e){if(host.isConnected)clear(body,failure(e,()=>load(true)))}finally{busy=false}
 }
 section.open=!!openCache.get(key);
 section.addEventListener("toggle",()=>{openCache.set(key,section.open);if(section.open)load()});
 if(section.open)load();
}
function renderTask(body,c,d,reload){
 const archived=d.project?.planning?.archived||false,can=write(c)&&!archived;
 const plan=d.plan||{},fields=d.fields||{fields:[]};
 const canPlan=can&&!plan.locked&&(!c.task.project||!!d.project),controls=[];
 const start=dateControl(c,plan.planned_start),end=dateControl(c,plan.planned_end);
 const milestones=d.project?.milestones||[],sprints=d.project?.sprints||[];
 const choices=(xs,value)=>[["","تعیین نشده"],...xs.map(x=>[x.id,x.title+(x.archived?" (آرشیو)":""),x.archived&&!same(x.id,value)])];
 const ms=select(choices(milestones,plan.milestone),plan.milestone);
 const ss=select(choices(sprints,plan.sprint),plan.sprint);
 const planForm=N("form",{class:"tp-stack"});
 const labels=[L("شروع برنامه‌ریزی‌شده",start.node),L("پایان برنامه‌ریزی‌شده",end.node)];
 if(c.task.project)labels.push(L("نقطه عطف",ms),L("اسپرینت",ss));
 planForm.append(N("h3",{},"برنامه‌ریزی"),N("div",{class:"tp-grid"},labels));
 if(plan.locked)planForm.append(hint("برنامه قبلی در پروژه‌ای با دسترسی محدود محفوظ است.","tp-warn"));
 if(c.task.project&&!d.project)planForm.append(hint("اطلاعات برنامه پروژه دریافت نشد؛ برای جلوگیری از حذف ارتباط‌ها، برنامه قابل تغییر نیست.","tp-warn"));
 const pErr=N("p",{class:"tp-error",role:"alert"});
 if(canPlan){const save=N("button",{type:"submit",class:"line-btn"},"ذخیره برنامه");
  planForm.append(row(save,pErr));
  planForm.addEventListener("submit",async e=>{e.preventDefault();e.stopPropagation();save.disabled=true;pErr.textContent="";
   try{await request("/task-plan",{task:c.task.id,rev:plan.rev,planned_start:start.get(),planned_end:end.get(),milestone:ms.value||null,sprint:ss.value||null});tkCache.delete(String(c.task.id));updateProject(c.task.project);await reload(true);await changed(c)}catch(ex){pErr.textContent=error(ex)}finally{save.disabled=false}
  });
 }else for(const x of planForm.querySelectorAll("input,select,button"))x.disabled=true;
 const custom=N("form",{class:"tp-stack"});
 custom.append(N("h3",{},"فیلدهای اختصاصی"));
 if(!fields.fields?.length)custom.append(hint("فیلدی برای این کار تعریف نشده است."));
 const items=[];
 for(const f of fields.fields||[]){
  const control=fieldInput(c,f,f.value),label=f.label+(f.settings?.required?" *":"");
  const extra=f.locked?"مقدار قبلی در پروژه دیگری محفوظ است.":f.missing?"تکمیل این فیلد ضروری است.":f.settings?.description||"";
  const l=L(label,control.node,extra);
  if(!can||f.locked)for(const x of l.querySelectorAll("input,select,textarea,button"))x.disabled=true;
  items.push({f,control});custom.append(l);
 }
 const fErr=N("p",{class:"tp-error",role:"alert"});
 if(can&&items.some(x=>!x.f.locked)){
  const save=N("button",{type:"submit",class:"line-btn"},"ذخیره فیلدها");custom.append(row(save,fErr));
  custom.addEventListener("submit",async e=>{e.preventDefault();e.stopPropagation();save.disabled=true;fErr.textContent="";
   try{const values={};for(const {f,control} of items){if(f.locked)continue;const v=control.get();if(JSON.stringify(Array.isArray(v)&&!v.length?null:v)!==JSON.stringify(Array.isArray(f.value)&&!f.value.length?null:(f.value??null)))values[f.id]=v}
    if(!Object.keys(values).length){fErr.textContent="تغییری برای ذخیره نیست.";return}
    await request("/task-fields",{task:c.task.id,rev:fields.rev,values});tkCache.delete(String(c.task.id));await reload(true);await changed(c)
   }catch(ex){fErr.textContent=error(ex)}finally{save.disabled=false}
  });
 }
 clear(body,row(S(archived?"پروژه آرشیو است؛ فقط مشاهده.":""),B("به‌روزرسانی",()=>reload(true),"tp-quiet")),planForm,custom);
}


function projectCtx(c,d){return {...c,project:pid(d.project),projectInfo:d.project}}
function mountProject(host,c){
 if(!host||!pid(c?.project)||c.me?.role==="guest")return;
 host.classList.add("tp-shell","tp-project");
 const key=pid(c.project);let busy=false;
 async function load(force=false){
  if(busy)return;busy=true;clear(host,wait());
  try{const data=await getProject(key,force);if(host.isConnected)renderProject(host,projectCtx(c,data),data,load)}
  catch(e){if(host.isConnected)clear(host,failure(e,()=>load(true)))}finally{busy=false}
 }
 load();
}
function renderProject(host,c,d,reload){
 const plan=d.planning,m=d.metrics,canManage=manager(c,d.project),canWrite=write(c)&&!plan.archived;
 const tabs=[["overview","برنامه"],["cycles","نقاط عطف و اسپرینت"],["risks","ریسک و مانع"],["fields","فیلدهای اختصاصی"],["templates","قالب‌های کار"]];
 let selected=tabCache.get(pid(c.project))||"overview";
 const body=N("div",{class:"tp-project-body"});
 const buttons=N("div",{class:"tp-tabs",role:"tablist","aria-label":"برنامه‌ریزی پروژه"});
 const header=N("div",{class:"tp-head"},row(N("h2",{},"برنامه‌ریزی پروژه"),plan.archived?statusMark("",true):null,
   B("به‌روزرسانی",()=>reload(true),"tp-quiet")));
 if(canManage){
  const archiveText=plan.archived?"بازیابی پروژه":"آرشیو پروژه";
  header.append(row(plan.archived?null:B("تنظیم برنامه",()=>editProject(c,d,reload),"line-btn"),
    B(archiveText,async()=>{const run=async()=>{await request("/project-planning",{action:plan.archived?"project_restore":"project_archive",project:c.project,rev:plan.rev});updateProject(c.project);await reload(true);await changed(c)};if(!plan.archived&&window.SimbaRelations?.confirmRemoval){if(await SimbaRelations.confirmRemoval({kind:"project",id:String(c.project)},d.project?.title||"پروژه",archiveText,true))await run()}else confirmAction(archiveText,plan.archived?"پروژه و همه داده‌ها به حالت فعال برمی‌گردند.":"کارها، اسناد و تاریخچه حذف نمی‌شوند؛ پروژه از حالت فعال خارج می‌شود.",archiveText,run)},plan.archived?"line-btn":"tp-quiet danger")));
 }
 function choose(key){
  selected=key;tabCache.set(pid(c.project),key);
  for(const b of buttons.children)b.setAttribute("aria-selected",String(b.dataset.key===key));
  const pane=N("div",{class:"tp-pane"});clear(body,pane);
  if(key==="overview")pane.append(projectOverview(c,d));
  else if(key==="cycles")pane.append(projectCycles(c,d,reload,canManage&&canWrite));
  else if(key==="risks")pane.append(projectRisks(c,d,reload,canWrite,canManage));
  else if(key==="fields")renderFieldList(pane,c,d,reload);
  else if(key==="templates")renderTemplateList(pane,c,d,reload);
 }
 for(const [key,label] of tabs){const b=B(label,()=>choose(key),"tp-tab");b.dataset.key=key;b.setAttribute("role","tab");buttons.append(b)}
 clear(host,header,buttons,body);choose(selected);
}
function projectOverview(c,d){
 const m=d.metrics,p=d.planning;
 const total=N("div",{class:"tp-overview-primary"},progress(m),row(S("آمار تا "+day(m.as_of)),m.project_late?N("span",{class:"tp-tag tp-red"},"پایان برنامه گذشته"):null));
 const stats=N("div",{class:"tp-stat-grid"},
  N("div",{},N("small",{},"کار عقب‌افتاده"),N("b",{class:m.overdue?"tp-red":""},fa(m.overdue))),
  N("div",{},N("small",{},"تأخیر برنامه"),N("b",{class:m.planned_late?"tp-amber":""},fa(m.planned_late))),
  N("div",{},N("small",{},"ریسک باز"),N("b",{},fa(m.open_risks))),
  N("div",{},N("small",{},"مانع باز"),N("b",{class:m.open_blockers?"tp-red":""},fa(m.open_blockers))));
 const dates=N("dl",{class:"tp-def-grid"},
   N("dt",{},"شروع برنامه"),N("dd",{},day(p.planned_start)),N("dt",{},"پایان برنامه"),N("dd",{},day(p.planned_end)),
   N("dt",{},"زمان تخمینی"),N("dd",{},m.total&&m.unestimated_tasks===m.total?"ثبت نشده":mins(m.estimated_minutes),m.unestimated_tasks?S(" · "+fa(m.unestimated_tasks)+" کار بدون برآورد"):null),
   N("dt",{},"زمان ثبت‌شده"),N("dd",{},m.total&&m.untracked_tasks===m.total?"ثبت نشده":mins(m.actual_minutes),m.untracked_tasks?S(" · "+fa(m.untracked_tasks)+" کار بدون ثبت زمان"):null),
   N("dt",{},"نشان پروژه"),N("dd",{},p.color?N("span",{class:"tp-swatch",style:"--tp-color:"+(/^#[\da-f]{6}$/i.test(p.color)?p.color:"#777")}):null,p.icon||"بدون آیکن"));
 return stack(total,stats,dates,p.archived?hint("این پروژه آرشیو شده است. اطلاعات بدون حذف قابل مشاهده است.","tp-warn"):null);
}
function editProject(c,d,reload){
 const p=d.planning,start=dateControl(c,p.planned_start),end=dateControl(c,p.planned_end);
 const color=input(p.color||"#397f84",{type:"color"}),hasColor=input("",{type:"checkbox",checked:!!p.color});
 const icon=input(p.icon||"",{maxlength:32,dir:"auto",placeholder:"مثلاً 🚀"});
 dialog("تنظیم برنامه پروژه",stack(N("div",{class:"tp-grid"},L("شروع",start.node),L("پایان",end.node)),row(N("label",{class:"tp-check"},hasColor,"رنگ اختصاصی"),color),L("آیکن / نماد",icon)),async()=>{
  await request("/project-planning",{action:"project_update",project:c.project,rev:p.rev,planned_start:start.get(),planned_end:end.get(),color:hasColor.checked?color.value:null,icon:icon.value||null});
  updateProject(c.project);await reload(true);await changed(c)
 });
}
function editCycle(c,kind,item,reload){
 const m=item||{},title=input(m.title||"",{required:true,maxlength:180,dir:"auto"}),desc=textarea(m.description||"",{maxlength:10000,dir:"auto"}),status=select([["planned","برنامه‌ریزی"],["active","در حال انجام"],["done","تکمیل"]],m.status||"planned");
 const dates=kind==="sprint"?{starts:dateControl(c,m.starts),ends:dateControl(c,m.ends)}:{due:dateControl(c,m.due)};
 const dateNodes=kind==="sprint"?N("div",{class:"tp-grid"},L("شروع اسپرینت",dates.starts.node),L("پایان اسپرینت",dates.ends.node)):L("تاریخ هدف",dates.due.node);
 dialog((item?"ویرایش ":"افزودن ")+(kind==="sprint"?"اسپرینت":"نقطه عطف"),stack(L("عنوان",title),dateNodes,L("وضعیت",status),L("توضیحات",desc)),async()=>{
  const vals={};for(const [k,v] of Object.entries(dates))vals[k]=v.get();
  await request("/project-planning",{project:c.project,action:kind+"_save",...(item?{id:m.id,rev:m.rev}:{rev:0}),title:title.value,description:desc.value,status:status.value,...vals});
  updateProject(c.project);await reload(true);await changed(c);
 });
}
function changeItemArchive(c,kind,item,reload){
 const title=item.archived?"بازیابی":"آرشیو";
 return confirmAction(title+" "+item.title,"رکورد و ارتباط‌های آن حذف نمی‌شوند.",title,async()=>{
  await request("/project-planning",{action:kind+(item.archived?"_restore":"_archive"),project:c.project,id:item.id,rev:item.rev});
  updateProject(c.project);await reload(true);await changed(c)
 });
}
function capacityDialog(c,s,reload,entry){
 const person=select(peopleOptions(c,false),entry?.uid??"",{disabled:!!entry});
 const minutes=numberControl(entry?.minutes??"",{optional:false});
 if(entry)person.value=String(entry.uid);
 const prior=()=>entry||s.capacity?.find(x=>same(x.uid,person.value));
 if(!entry)person.addEventListener("change",()=>{const p=prior();minutes.node.value=p?.minutes??""});
 dialog("ظرفیت عضو در "+s.title,stack(L("عضو",person),L("ظرفیت زمانی (دقیقه)",minutes.node,"ظرفیت برنامه‌ریزی‌شده در کل این اسپرینت؛ برای نمونه ۴۸۰ دقیقه = ۸ ساعت.")),async()=>{
  if(!person.value)throw Error("عضو را انتخاب کنید.");
  await request("/project-planning",{action:"capacity_set",project:c.project,sprint:s.id,uid:Number(person.value),minutes:minutes.get(),rev:prior()?.rev||0});
  updateProject(c.project);await reload(true);await changed(c)
 });
}
function capacityList(c,s,reload,can){
 const details=N("details",{class:"tp-capacity"});
 details.append(N("summary",{},N("span",{},"ظرفیت اعضا"),S(mins(s.capacity_total_minutes)+" ظرفیت · "+mins(s.allocation_known_minutes)+" برآورد")));
 const trs=[];
 for(const a of s.capacity||[]){
  trs.push(N("tr",{},N("td",{},nameOf(c,a.uid)),N("td",{},mins(a.minutes)),N("td",{},mins(a.allocated_minutes),a.unestimated_tasks?S(" + "+fa(a.unestimated_tasks)+" بدون برآورد"):null),
    N("td",{class:a.overloaded?"tp-red":""},a.overloaded?"اضافه‌بار "+mins(Math.abs(a.capacity_remaining_minutes)):mins(a.capacity_remaining_minutes)),
    N("td",{},can?B("ویرایش",()=>capacityDialog(c,s,reload,a),"tp-quiet"):null)));
 }
 const table=N("div",{class:"tp-scroll"},N("table",{class:"tp-table"},N("thead",{},N("tr",{},["عضو","ظرفیت","برآورد تخصیص‌یافته","ظرفیت مانده",""].map(x=>N("th",{scope:"col"},x)))),N("tbody",{},trs)));
 details.append(stack(trs.length?table:hint("هنوز ظرفیت عضوی ثبت نشده است."),s.tasks_without_capacity?S(fa(s.tasks_without_capacity)+" کار بدون ظرفیت تعیین‌شده"):null,can&&!s.archived?B("تعیین ظرفیت عضو",()=>capacityDialog(c,s,reload), "line-btn"):null));
 return details;
}
function cycleGroup(c,kind,items,reload,can){
 const label=kind==="sprint"?"اسپرینت‌ها":"نقاط عطف";
 const list=N("div",{class:"tp-list"});
 for(const x of items||[]){
  const text=kind==="sprint"?day(x.starts)+" تا "+day(x.ends):"تاریخ هدف: "+day(x.due);
  list.append(N("article",{class:"tp-item"},row(N("h3",{},x.title),statusMark(x.status,x.archived),x.late?N("span",{class:"tp-tag tp-red"},"عقب‌افتاده"):null),
   S(text),x.description?N("p",{class:"tp-description"},x.description):null,progress(x.metrics||{total:0,completed:0}),
   can?row(!x.archived?B("ویرایش",()=>editCycle(c,kind,x,reload),"tp-quiet"):null,B(x.archived?"بازیابی":"آرشیو",()=>changeItemArchive(c,kind,x,reload),"tp-quiet")):null,
   kind==="sprint"?capacityList(c,x,reload,can&&!x.archived):null));
 }
 if(!list.children.length)list.append(hint("موردی تعریف نشده است."));
 return N("section",{class:"tp-subsection"},row(N("h3",{},label+" ("+fa(items?.length)+")"),can?B("افزودن",()=>editCycle(c,kind,null,reload),"line-btn"):null),list);
}
function projectCycles(c,d,reload,can){return stack(cycleGroup(c,"milestone",d.milestones,reload,can),cycleGroup(c,"sprint",d.sprints,reload,can))}
function riskDialog(c,item,reload){
 const r=item||{},kind=select([["risk","ریسک"],["blocker","مانع"]],r.kind||"risk"),
 title=input(r.title||"",{required:true,maxlength:180}),desc=textarea(r.description||"",{maxlength:10000}),
 severity=select(SEVERITY.map((x,i)=>[i,x]),r.severity??1),
 status=select([["open","باز"],["mitigated","کاهش یافته"],["resolved","حل شده"]],r.status||"open"),
 owner=select(peopleOptions(c),r.owner),task=select([["","بدون کار مرتبط"],...(c.tasks||[]).filter(x=>same(x.project,c.project)).map(x=>[x.id,x.title])],r.task),
 due=dateControl(c,r.due);
 dialog(item?"ویرایش ریسک یا مانع":"ثبت ریسک یا مانع",stack(L("عنوان",title),N("div",{class:"tp-grid"},L("نوع",kind),L("شدت",severity),L("وضعیت",status),L("مهلت رسیدگی",due.node)),L("مسئول پیگیری",owner),L("کار مرتبط",task),L("شرح",desc)),async()=>{
  await request("/project-planning",{action:"risk_save",project:c.project,...(item?{id:r.id,rev:r.rev}:{rev:0}),kind:kind.value,title:title.value,description:desc.value,severity:Number(severity.value),status:status.value,...(!item||!same(owner.value,r.owner)?{owner:owner.value?Number(owner.value):null}:{}),...(!item||!same(task.value,r.task)?{task:task.value||null}:{}),due:due.get()});
  updateProject(c.project);await reload(true);await changed(c)
 });
}
function projectRisks(c,d,reload,canWrite,canManage){
 const list=N("div",{class:"tp-list"});
 for(const r of d.risks||[]){
  const edit=canWrite&&(canManage||same(r.created_by,c.me.id));
  list.append(N("article",{class:"tp-item"},row(N("h3",{},r.title),N("span",{class:"tp-tag "+(r.kind==="blocker"?"tp-red":"tp-amber")},r.kind==="blocker"?"مانع":"ریسک"),statusMark(r.status,r.archived)),
   row(S("شدت: "+(SEVERITY[r.severity]||"")),S(nameOf(c,r.owner)),r.due?S("مهلت: "+day(r.due)):null),
   r.task?S("کار مرتبط: "+entityTitle(c.tasks,r.task)):null,r.description?N("p",{class:"tp-description"},r.description):null,
   edit?row(!r.archived?B("ویرایش",()=>riskDialog(c,r,reload),"tp-quiet"):null,B(r.archived?"بازیابی":"آرشیو",()=>changeItemArchive(c,"risk",r,reload),"tp-quiet")):null));
 }
 if(!list.children.length)list.append(hint("ریسک یا مانعی ثبت نشده است."));
 return stack(row(N("h3",{},"ریسک‌ها و موانع"),canWrite?B("ثبت مورد",()=>riskDialog(c,null,reload),"line-btn"):null),list)
}


async function defs(c,archived=false,force=false){
 const key=pid(c.project)+":"+archived,old=fieldCache.get(key);
 if(old&&!force)return old;
 const x=await request(qp("/task-field-defs",{project:pid(c.project),archived:archived?1:0}));
 fieldCache.set(key,x);return x;
}
function clearDefs(){fieldCache.clear()}
function fieldDialog(c,projectData,fields,f,done){
 const isAdmin=admin(c),label=input(f?.label||"",{required:true,maxlength:120}),
  kind=select((fields.types||Object.keys(KIND_LABEL)).map(k=>[k,KIND_LABEL[k]||k]),f?.kind||"text",{disabled:!!f}),
  scope=select([...(pid(c.project)?[[pid(c.project),"این پروژه"]]:[]),...(isAdmin?[["","فضای کاری"]]:[])],f?.project??pid(c.project),{disabled:!!f||!isAdmin}),
  s=f?.settings||{},description=textarea(s.description||"",{maxlength:1000,rows:2}),
  required=input("",{type:"checkbox",checked:!!s.required}),unique=input("",{type:"checkbox",checked:!!s.unique}),
  advanced=N("div",{class:"tp-stack"}),preset=select([["","انتخاب نمونه"],...PRESETS.map(([n])=>[n,n])],"");
 let controls={},optionRows=[],lastKind=null;
 function paint(){
  const k=kind.value;if(lastKind===k)return;lastKind=k;controls={};optionRows=[];clear(advanced);
  if(["single_select","multiple_select"].includes(k)){
   const list=N("div",{class:"tp-list"});
   const add=(o={})=>{const x=input(o.label??"",{maxlength:120,placeholder:"عنوان گزینه"}),r={id:o.id||crypto.randomUUID().replace(/-/g,""),x};
    optionRows.push(r);const line=row(x,B("حذف",()=>{optionRows=optionRows.filter(v=>v!==r);line.remove()},"tp-quiet"));list.append(line)};
   for(const o of (f?.kind===k?s.options:[])||[])add(o);
   advanced.append(N("h4",{},"گزینه‌ها"),list,B("افزودن گزینه",()=>add(),"line-btn"));
  }
  if(["number","currency","percentage"].includes(k)){
   controls.precision=numberControl(s.precision??"",{min:0,max:12});
   controls.min=input(s.min??"",{inputmode:"decimal",dir:"ltr"});controls.max=input(s.max??"",{inputmode:"decimal",dir:"ltr"});
   advanced.append(N("div",{class:"tp-grid"},L("دقت اعشار",controls.precision.node),L("حداقل",controls.min),L("حداکثر",controls.max)));
   if(k==="currency"){controls.currency=input(s.currency||"ریال",{maxlength:16});advanced.append(L("واحد پول",controls.currency))}
  }
  if(k==="text"||k==="long_text"){
   controls.max_length=numberControl(s.max_length??"",{min:1,max:100000});advanced.append(L("حداکثر طول",controls.max_length.node));
  }
  if(k==="date"||k==="datetime"){
   controls.calendar=select([["gregorian","میلادی (ISO)"],["jalali","شمسی"]],s.calendar||"gregorian");
   advanced.append(L("تقویم ورودی",controls.calendar));
   if(k==="datetime"){controls.timezone=input(s.timezone||"Asia/Tehran",{dir:"ltr",maxlength:64});advanced.append(L("منطقه زمانی",controls.timezone))}
  }
  let defVal=s.default;
  if(["single_select","multiple_select"].includes(k)){
   const labelFor=id=>(s.options||[]).find(o=>same(o.id,id))?.label||id;
   defVal=Array.isArray(defVal)?defVal.map(labelFor).join(", "):labelFor(defVal);
   const x=input(defVal??"",{dir:"auto",placeholder:k==="multiple_select"?"گزینه‌ها با ویرگول":"نام گزینه"});
   controls.default={node:x,get:()=>x.value||null};
  }else controls.default=fieldInput(c,{kind:k,settings:s},s.default);
  advanced.append(L("مقدار پیش‌فرض (اختیاری)",controls.default.node,"اگر خالی باشد، مقدار خودکار تنظیم نمی‌شود."));
 }
 kind.addEventListener("change",paint);
 preset.addEventListener("change",()=>{const p=PRESETS.find(x=>x[0]===preset.value);if(p){label.value=p[0];kind.value=p[1];paint()}});
 paint();
 dialog(f?"ویرایش فیلد":"تعریف فیلد اختصاصی",stack(!f?L("نمونه‌های پیشنهادی",preset):null,L("نام فیلد",label),N("div",{class:"tp-grid"},L("نوع فیلد",kind),L("دامنه",scope)),L("توضیح",description),
   row(N("label",{class:"tp-check"},required,"الزامی"),N("label",{class:"tp-check"},unique,"یکتا")),advanced,
   f?hint("نوع فیلد و دامنه تغییر نمی‌کنند؛ برای نوع جدید فیلد جداگانه بسازید. تغییر ناسازگار گزینه‌ها رد می‌شود."):null),async()=>{
  const cfg={required:required.checked,unique:unique.checked};
  if(description.value)cfg.description=description.value;
  for(const key of ["precision","max_length"])if(controls[key]){const v=controls[key].get();if(v!==null)cfg[key]=v}
  for(const key of ["min","max","currency","timezone","calendar"])if(controls[key]&&controls[key].value!=="")cfg[key]=controls[key].value;
  if(["single_select","multiple_select"].includes(kind.value)){
   cfg.options=optionRows.map(x=>({id:x.id||crypto.randomUUID(),label:x.x.value.trim()})).filter(o=>o.label);
  }
  const v=controls.default?.get();if(v!==null&&v!==undefined&&v!=="")cfg.default=v;
  await request("/task-field-defs",{action:f?"update":"create",...(f?{id:f.id,rev:f.rev}:{project:scope.value||null}),label:label.value,kind:kind.value,settings:cfg});
  clearDefs();tkCache.clear();await done();await changed(c)
 });
}
async function renderFieldList(host,c,d,reload){
 const canManage=manager(c,d.project)&&!d.planning.archived;clear(host,wait());
 async function draw(force=false){
  try{
   const data=await defs(c,canManage,force);if(!host.isConnected)return;
   const list=N("div",{class:"tp-list"});
   for(const f of data.fields||[]){
    const editable=!d.planning.archived&&(f.project==null?admin(c):canManage);
    list.append(N("article",{class:"tp-item"},row(N("h3",{},f.label),S(KIND_LABEL[f.kind]||f.kind),f.active?null:statusMark("",true)),
      row(S(f.project==null?"فضای کاری":"این پروژه"),f.settings?.required?S("الزامی"):null,f.settings?.unique?S("یکتا"):null),
      f.settings?.description?N("p",{class:"tp-description"},f.settings.description):null,
      editable?row(f.active?B("ویرایش",()=>fieldDialog(c,d,data,f,()=>draw(true)),"tp-quiet"):null,
       B(f.active?"آرشیو":"بازیابی",()=>confirmAction(f.active?"آرشیو فیلد":"بازیابی فیلد","مقادیر قبلی کارها حفظ می‌شوند.",f.active?"آرشیو":"بازیابی",async()=>{await request("/task-field-defs",{action:f.active?"archive":"restore",id:f.id,rev:f.rev});clearDefs();tkCache.clear();await draw(true);await changed(c)}),"tp-quiet")):null));
   }
   if(!list.children.length)list.append(hint("فیلدی تعریف نشده است. می‌توانید شماره نیازمندی، نام سرویس یا نتیجه بررسی را اضافه کنید."));
   clear(host,row(N("h3",{},"تعریف فیلدهای کار"),canManage?B("فیلد جدید",()=>fieldDialog(c,d,data,null,()=>draw(true)),"line-btn"):null),list);
  }catch(e){if(host.isConnected)clear(host,failure(e,()=>draw(true)))}
 }
 await draw();
}
function templateEditable(c,row,project){return write(c)&&(row.visibility==="private"?same(row.owner,c.me.id):row.project==null?admin(c):manager(c,project))}
const newKey=()=>crypto.randomUUID().replace(/-/g,"");
function customEditor(c,defs,values={},requiredDefaults=false){
 const list=N("div",{class:"tp-stack"}),controls=[];
 for(const f of defs||[]){
  if(f.active===false)continue;
  const has=Object.prototype.hasOwnProperty.call(values,f.id),missing=requiredDefaults&&f.settings?.required&&!has&&f.settings?.default==null,
      use=input("",{type:"checkbox",checked:has||missing}),control=fieldInput(c,f,has?values[f.id]:f.settings?.default),box=N("div",{class:"tp-custom-input"},control.node);
  box.hidden=!use.checked;use.addEventListener("change",()=>box.hidden=!use.checked);
  list.append(N("div",{class:"tp-custom-row"},N("label",{class:"tp-check"},use,f.label,missing?" *":""),box));
  controls.push({f,use,control});
 }
 return {node:list,get:()=>{const out={};for(const x of controls)if(x.use.checked)out[x.f.id]=x.control.get();return out}};
}
function checklistText(xs){return (xs||[]).map(x=>typeof x==="string"?x:(x.checked?"[x] ":"[ ] ")+x.title).join("\n")}
function checklistValues(text){return text.split(/\r?\n/).map(x=>x.trim()).filter(Boolean).map(x=>{const m=x.match(/^\[(x| )\]\s*/i);return {title:m?x.slice(m[0].length):x,checked:!!m&&m[1].toLowerCase()==="x"}})}
function treeEditor(c,fieldDefs,data,onNodes){
 const all=new Map();
 function build(n={},depth=0,parentArray=null){
  const key=n.key||newKey(),title=input(n.title||"",{required:true,maxlength:300,dir:"auto"}),body=textarea(n.body||"",{maxlength:20000,dir:"auto"}),
    assignee=select(peopleOptions(c),n.default_assignee??""),priority=select(TASK_STATUS.map((_,i)=>[i,["عادی","مهم","فوری"][i]]),n.priority||0),
    tags=input(n.tags||"",{maxlength:200}),checks=textarea(checklistText(n.checklist),{placeholder:"هر مورد در یک خط"}),
    start=numberControl(n.start_offset??"",{min:-3650,max:3650}),due=numberControl(n.due_offset??"",{min:-3650,max:3650}),end=numberControl(n.planned_end_offset??"",{min:-3650,max:3650}),
    estimate=numberControl(n.estimate_minutes??"",{}),doc=select(entityOptions(c,"docs",c.project),n.doc??""),sheet=select(entityOptions(c,"sheets",c.project),n.sheet??""),
    custom=customEditor(c,fieldDefs,n.custom||{}),children=[],childBox=N("div",{class:"tp-template-children"}),label=N("span",{},depth?"زیرکار":"کار اصلی"),detail=N("details",{class:"tp-template-node",open:true});
  const obj={key,title,children,detail,get:()=>({key,title:title.value,body:body.value,default_assignee:assignee.value?Number(assignee.value):null,priority:Number(priority.value),tags:tags.value,
    checklist:checklistValues(checks.value),start_offset:start.get(),due_offset:due.get(),planned_end_offset:end.get(),estimate_minutes:estimate.get(),
    doc:doc.value||null,sheet:sheet.value||null,custom:custom.get(),children:children.map(x=>x.get())})};
  title.addEventListener("input",()=>{label.textContent=(depth?"زیرکار: ":"کار اصلی: ")+title.value;onNodes?.()});
  all.set(key,obj);label.textContent=(depth?"زیرکار: ":"کار اصلی: ")+(n.title||"عنوان جدید");
  const extra=N("details",{class:"tp-extra"},N("summary",{},"جزئیات و زمان نسبی"),stack(L("شرح کار",body),L("برچسب‌ها",tags),L("چک‌لیست",checks,"هر خط یک مورد؛ [x] برای موردی که باید صریحاً تکمیل باشد."),
    N("div",{class:"tp-grid"},L("شروع نسبت به مبنا (روز)",start.node),L("مهلت نسبت به مبنا (روز)",due.node),L("پایان برنامه نسبت به مبنا (روز)",end.node),L("برآورد زمان (دقیقه)",estimate.node)),
    L("سند مرتبط (اختیاری)",doc),L("کاربرگ مرتبط (اختیاری)",sheet),N("h4",{},"فیلدهای پیش‌فرض"),custom.node));
  const buttons=row(depth<8?B("افزودن زیرکار",()=>{const x=build({},depth+1,children);children.push(x);childBox.append(x.detail);onNodes?.()},"tp-quiet"):null,
    parentArray?B("حذف زیرکار",()=>{const rm=x=>{all.delete(x.key);for(const y of x.children)rm(y)};rm(obj);parentArray.splice(parentArray.indexOf(obj),1);detail.remove();onNodes?.()},"tp-quiet danger"):null);
  detail.append(N("summary",{},label),stack(L("عنوان کار",title),N("div",{class:"tp-grid"},L("مسئول پیش‌فرض",assignee),L("اولویت",priority)),extra,buttons,childBox));
  for(const ch of n.children||[]){const x=build(ch,depth+1,children);children.push(x);childBox.append(x.detail)}
  return obj;
 }
 const root=build(data||{},0);
 return {node:root.detail,get:root.get,nodes:()=>[...all.values()].map(x=>[x.key,x.title.value||"کار بدون عنوان"])};
}
function relationEditor(c,nodes,existing=[]){
 const box=N("div",{class:"tp-list"}),entries=[];
 const nodeOpts=()=>nodes().map(([k,t])=>["node:"+k,t]);
 const targets=()=>[...nodeOpts(),...(c.tasks||[]).filter(t=>same(t.project,c.project)).map(t=>["task:"+t.id,"کار موجود: "+t.title])];
 function add(r={}){
  const from=select(nodeOpts(),r.from?"node:"+r.from:""),to=select(targets(),r.to?"node:"+r.to:r.task?"task:"+r.task:""),kind=select([["related","مرتبط"],["blocks","مسدودکننده"],["depends_on","وابسته به"]],r.kind||"related");
  const item={from,to,kind},x=N("div",{class:"tp-relation-row"},L("از کار",from),L("نوع رابطه",kind),L("به",to),B("حذف",()=>{entries.splice(entries.indexOf(item),1);x.remove()},"tp-quiet"));
  entries.push(item);box.append(x);
 }
 for(const r of existing)add(r);
 const refresh=()=>{for(const r of entries){for(const [x,opts] of [[r.from,nodeOpts()],[r.to,targets()]]){const old=x.value;x.replaceChildren(...opts.map(([v,l])=>N("option",{value:v},l)));x.value=old}}};
 return {node:stack(box,B("افزودن رابطه",()=>add(),"line-btn")),refresh,get:()=>entries.map(r=>{
  if(!r.from.value||!r.to.value)throw Error("دو طرف رابطه را تعیین کنید.");
  return {from:r.from.value.slice(5),kind:r.kind.value,...(r.to.value.startsWith("node:")?{to:r.to.value.slice(5)}:{task:r.to.value.slice(5)})}
 })};
}
async function buildTemplate(c,d,item,done){
 const data=await defs(c,false),full=item?await request(qp("/task-template",{id:item.id})):null;
 // Editing a workspace-level template from a project uses its original scope.
 if(full&&full.project==null)c={...c,project:"",projectInfo:null};
 const actualDefs=full&&full.project==null?(await defs(c,false)).fields:data.fields;
 const title=input(full?.title||"",{required:true,maxlength:180}),sharedAllowed=pid(c.project)?manager(c,d.project):admin(c),
   visibility=select([["private","فقط خودم"],...(sharedAllowed?[["shared","مشترک"]]:[])],full?.visibility||"private");
 let rel=null;
 const tree=treeEditor(c,actualDefs,full?.payload?.task||{},()=>rel?.refresh());
 rel=relationEditor(c,tree.nodes,full?.payload?.relations||[]);
 const relations=N("details",{class:"tp-extra"},N("summary",{},"روابط اختیاری"),rel.node);
 dialog(full?"ویرایش قالب کار":"ساخت قالب کار",stack(L("نام قالب",title),L("دسترسی",visibility),hint("تاریخ‌ها بر حسب تعداد روز نسبت به تاریخ مبنا هستند؛ عدد منفی یعنی قبل از مبنا."),tree.node,relations),async()=>{
  await request("/task-template",{action:full?"update":"create",...(full?{id:full.id,rev:full.rev}:{project:pid(c.project)||null}),title:title.value,visibility:visibility.value,payload:{task:tree.get(),relations:rel.get()}});
  tmplCache.clear();await done();await changed(c)
 });
}
async function useTemplate(c,templateRow,done){
 const full=await request(qp("/task-template",{id:templateRow.id})),data=await defs(c,false);
 const base=dateControl(c,nowDay()),refs=input("",{type:"checkbox"}),rel=input("",{type:"checkbox",checked:true}),preview=N("div",{class:"tp-preview"}),overrides=[];
 const nodeList=[];
 function walk(n){nodeList.push(n);for(const ch of n.children||[])walk(ch)}
 walk(full.payload.task);
 const over=N("details",{class:"tp-extra"},N("summary",{},"تنظیم عنوان، مسئول و فیلدهای هر کار"));
 for(const n of nodeList){
  const title=input(n.title,{maxlength:300}),owner=select(peopleOptions(c),n.default_assignee??""),overrideOwner=input("",{type:"checkbox"}),
    editable=customEditor(c,data.fields,n.custom||{},true);
  over.append(N("section",{class:"tp-item"},N("h4",{},n.title),L("عنوان",title),row(N("label",{class:"tp-check"},overrideOwner,"تغییر مسئول پیش‌فرض"),owner),
    editable.node));
  overrides.push({n,title,owner,overrideOwner,editable});
 }
 let stored=null,submitBtn=null;
 function payload(){
  if(!base.get())throw Error("تاریخ مبنا را تعیین کنید.");
  const changes={};
  for(const x of overrides){const ov={};
   if(x.title.value!==x.n.title)ov.title=x.title.value;
   if(x.overrideOwner.checked)ov.default_assignee=x.owner.value?Number(x.owner.value):null;
   const values=x.editable.get();
   if(Object.keys(values).length)ov.custom=values;
   if(Object.keys(ov).length)changes[x.n.key]=ov;
  }
  return {template:full.id,rev:full.rev,project:pid(c.project)||null,base_date:base.get(),include_references:refs.checked,include_relations:rel.checked,overrides:changes};
 }
 const dialogEl=dialog("استفاده از قالب "+full.title,stack(L("تاریخ مبنا",base.node),row(N("label",{class:"tp-check"},refs,"شامل پیوندهای سند / کاربرگ و کارهای موجود"),N("label",{class:"tp-check"},rel,"شامل روابط قالب")),over,preview),async(d,f,err,button)=>{
  submitBtn=button;
  if(!stored){
   const req=payload(),p=await request("/task-template-preview",req);
   if(!Array.isArray(p.tasks))throw Error("پیش‌نمایش نامعتبر است.");
   if(JSON.stringify(payload())!==JSON.stringify(req))throw Error("اطلاعات هنگام بررسی تغییر کرد. دوباره پیش‌نمایش بگیرید.");
   stored=req;
   const list=N("div",{class:"tp-list"});
   for(const x of p.tasks){const t=x.task;
    list.append(N("article",{class:"tp-item"},row(N("b",{},t.title),S(x.parent?"زیرکار":"کار اصلی")),row(S(nameOf(c,t.uid)),t.due?S("مهلت: "+day(t.due)):null,x.estimate_minutes!=null?S("برآورد: "+mins(x.estimate_minutes)):null),
      x.planned_start||x.planned_end?S("برنامه: "+day(x.planned_start)+" تا "+day(x.planned_end)):null,t.steps?N("p",{class:"tp-description"},t.steps):null,Object.keys(x.custom||{}).length?S(fa(Object.keys(x.custom).length)+" فیلد اختصاصی"):null));
   }
   clear(preview,N("h3",{},"پیش‌نمایش "+fa(p.tasks.length)+" کار"),list,S(fa(p.relations?.length)+" رابطه · "+fa(p.parent_links?.length)+" زیرکار"));
   button.textContent="تأیید و ایجاد "+fa(p.tasks.length)+" کار";return false;
  }
  if(JSON.stringify(payload())!==JSON.stringify(stored)){stored=null;clear(preview);button.textContent="پیش‌نمایش قالب";throw Error("اطلاعات تغییر کرد؛ دوباره پیش‌نمایش بگیرید.")}
  const out=await request("/task-template-apply",{...stored,confirmed:true});
  if(!Array.isArray(out.created))throw Error("نتیجه ایجاد نامعتبر است.");
  tkCache.clear();updateProject(c.project);await changed(c);await done();
 }, "پیش‌نمایش قالب");
 const f=dialogEl.querySelector("form");
 const invalidate=()=>{if(stored){stored=null;clear(preview);if(submitBtn)submitBtn.textContent="پیش‌نمایش قالب"}};
 f.addEventListener("input",invalidate);f.addEventListener("change",invalidate);
}
async function renderTemplateList(host,c,d,reload){
 const canWrite=write(c)&&!d.planning?.archived;clear(host,wait());
 async function draw(){
  try{
   const x=await request(qp("/task-template",{project:pid(c.project),archived:1}));if(!host.isConnected)return;
   const list=N("div",{class:"tp-list"});
   for(const item of x.templates||[]){
    const editable=canWrite&&templateEditable(c,item,d.project);
    const action=(fn)=>{Promise.resolve().then(fn).catch(e=>{clear(msg,N("span",{class:"tp-error",role:"alert"},error(e)))})};
    const msg=N("div",{});
    list.append(N("article",{class:"tp-item"},row(N("h3",{},item.title),item.active?null:statusMark("",true)),
      row(S(item.visibility==="private"?"شخصی":"مشترک"),S(item.project==null?"فضای کاری":"این پروژه")),
      row(canWrite&&item.active?B("استفاده",()=>action(()=>useTemplate(c,item,draw)),"primary"):null,
        editable&&item.active?B("ویرایش",()=>action(()=>buildTemplate(c,d,item,draw)),"tp-quiet"):null,
        editable?B(item.active?"آرشیو":"بازیابی",()=>confirmAction(item.active?"آرشیو قالب":"بازیابی قالب","قالب و داده‌های آن حذف نمی‌شوند.",item.active?"آرشیو":"بازیابی",async()=>{await request("/task-template",{action:item.active?"archive":"restore",id:item.id,rev:item.rev});await draw()}),"tp-quiet"):null),msg));
   }
   if(!list.children.length)list.append(hint("هنوز قالبی ندارید. یک قالب برای کارهای تکرارشونده بسازید."));
   const msg=N("p",{class:"tp-error",role:"alert"});
   clear(host,row(N("h3",{},"قالب‌های کار"),canWrite?B("قالب جدید",()=>buildTemplate(c,d,null,draw).catch(e=>msg.textContent=error(e)),"line-btn"):null),msg,list);
  }catch(e){if(host.isConnected)clear(host,failure(e,draw))}
 }
 await draw()
}
function openTemplates(c){
 if(c.me?.role==="guest")return;
 const d=N("dialog",{class:"tp-dialog tp-template-chooser",dir:"rtl",lang:"fa"}),body=N("div",{class:"tp-stack"});
 d.append(row(N("h2",{},"قالب‌های کار"),B("بستن",()=>d.close(),"")),body);
 document.body.append(d);d.addEventListener("close",()=>d.remove(),{once:true});d.showModal();
 const project=pid(c.project);
 if(project)getProject(project).then(data=>renderTemplateList(body,projectCtx(c,data),data,()=>{})).catch(e=>clear(body,failure(e,()=>{d.close();openTemplates(c)})));
 else renderTemplateList(body,{...c,project:""},{project:null,planning:{archived:false}},()=>{});
}
function invalidate(project,task){if(project!=null)updateProject(project);if(task!=null)tkCache.delete(String(task));else tkCache.clear();clearDefs();tmplCache.clear()}
window.SimbaTaskPlanning={mountProject,mountTask,openTemplates,invalidate};
})();

