const formats6={text:'متن',number:'عدد',url:'پیوند'}
function rules6(p){
 return form('rules6',field('','pid',p.id,'type=hidden')+sel('اعلان اتمام کار به سازنده پروژه','notify',{yes:'فعال',no:'خاموش'},p.notify_done?'yes':'no')+sel('ارتقای اولویت عادی در شروع کار','promote',{yes:'فعال',no:'خاموش'},p.promote?'yes':'no')+(p.restricted?'<details class="people6"><summary>افزودن عضو</summary>'+people.filter(u=>u.active&&!['owner','admin','guest'].includes(u.role)).map(u=>`<label><input type="checkbox" name="pm_${u.id}">${esc(u.name)}</label>`).join('')+'</details>':''))
}
function privacyFields(){
 return sel('دسترسی','privacy',{shared:'همه اعضای داخلی',private:'فقط اعضای منتخب و مدیران حساب'},'shared')+
 `<details class="people6"><summary>انتخاب اعضای پروژه خصوصی</summary><small>سازنده، مالک و مدیران حساب دسترسی دارند. انتخاب اعضا در زمان ساخت انجام می‌شود.</small>${people.filter(p=>!['owner','admin','guest'].includes(p.role)&&p.id!==me.id&&p.active).map(p=>`<label><input type="checkbox" name="pm_${p.id}">${esc(p.name)}</label>`).join('')}</details>`+
 sel('وقتی کار عادی وارد «در حال انجام» شد','promote',{no:'اولویت را حفظ کن',yes:'اولویت را بالا ببر'},'no')
}
function block6(line){
 let type=line.startsWith('## ')?'## ':line.startsWith('- ')?'- ':line.startsWith('> ')?'> ':''
 return `<div class="unit6">${sel('','blocktype',{'':'متن','## ':'تیتر','- ':'فهرست','> ':'نقل‌قول'},type)}<textarea rows="2" aria-label="محتوای بلوک">${esc(line.slice(type.length))}</textarea><div>${btn('block6:up','↑','','flat')+btn('block6:down','↓','','flat')+btn('block6:remove','حذف','','flat danger')}</div></div>`
}
function editor6(body){
 return '<div id="units6">'+String(body||'').split('\n').map(block6).join('')+'</div>'+btn('block6:add','بلوک جدید','plus','flat')
}
document.addEventListener('click',e=>{
 let a=e.target.closest('[data-act^="block6:"]')
 if(!a)return
 e.stopPropagation()
 let el=a.closest('.unit6'),op=a.dataset.act.split(':')[1]
 if(op==='add'){$('#units6').insertAdjacentHTML('beforeend',block6(''));$('#units6').lastElementChild.querySelector('textarea').focus()}
 if(op==='up')el.previousElementSibling?.before(el)
 if(op==='down')el.nextElementSibling?.after(el)
 if(op==='remove'&&(!el.querySelector('textarea').value||confirm('بلوک حذف شود؟')))el.remove()
},true)
function custom6(){
 return form('report6',sel('پروژه','project',{'*':'همه','':'بدون پروژه',...Object.fromEntries(projects.map(p=>[p.id,p.title]))},'*')+sel('مسئول','person',{'':'همه',...Object.fromEntries(people.map(p=>[p.id,p.name]))},'')+sel('وضعیت','status',{'':'همه',...states},'')+sel('اولویت','priority',{'':'همه',...levels},'')+sel('مهلت','period',{'':'همه',late:'گذشته و باز',soon:'هفت روز آینده',empty:'بدون تاریخ'},''),'مشاهده گزارش')
}
function results6(d){
 let day=today(),rows=db.tasks.filter(t=>(d.project==='*'||(t.project||'')===d.project)&&(!d.person||+d.person===t.uid)&&(!d.status||+d.status===t.state)&&(!d.priority||+d.priority===t.level)&&(!d.period||(d.period==='late'?t.due&&t.due<day&&t.state!==2:d.period==='soon'?t.due>=day&&t.due<shift(day,7):!t.due)))
 return btn('custom6','فیلترهای گزارش','settings-2','flat')+'<p>'+states.map((s,i)=>s+' '+num(rows.filter(t=>t.state===i).length)).join(' · ')+'</p>'+taskList(rows)
}
let projects=[],projectKey='',orderCol=-1,dirSort=1,sortSheet=''
function projectMenu(v){
 return sel('پروژه','project',{'':'بدون پروژه',...Object.fromEntries(projects.map(x=>[x.id,x.title]))},v)
}
function report(){
 const day=today(),late=t=>t.state!==2&&t.due&&t.due<day
 const groups=[...projects,{id:'',title:'بدون پروژه'}]
 const cards=groups.map(p=>{
 const tasks=db.tasks.filter(t=>String(t.project||'')===String(p.id)),done=tasks.filter(t=>t.state===2).length
 return `<div class="project6"><button class="pitem" data-act="scope:${p.id}"><strong>${p.restricted?"خصوصی · ":""}${esc(p.title)}</strong><small>${num(done)} از ${num(tasks.length)} انجام شده</small><progress max="${tasks.length||1}" value="${done}"></progress><small>${num(tasks.filter(late).length)} عقب‌افتاده · مشاهده وظایف ←</small></button>${p.id&&(manage||del&&p.created_by===me.id)?btn('rules6:'+p.id,'قواعد و اعضا','settings-2','flat'):''}</div>`
 }).join('')
 const names=[...new Set(db.tasks.map(owner))]
 return heading('پروژه‌ها و گزارش تیم',del?btn('newProject','پروژه جدید','plus','primary'):'')+btn('custom6','گزارش سفارشی','settings-2','flat')+`<div class="preport">${cards}</div><h3>تقسیم کار</h3><div class="workload">${names.map(name=>{
 let a=db.tasks.filter(t=>owner(t)===name)
 return `<div><strong>${esc(name)||'بدون مسئول'}</strong>${states.map((label,i)=>`<span>${label} <b>${num(a.filter(t=>t.state===i).length)}</b></span>`).join('')}</div>`
 }).join('')}</div><h3>مهلت‌های گذشته</h3>`+taskList(db.tasks.filter(late).sort((a,b)=>a.due.localeCompare(b.due)))
}
function agenda(){
 return Array.from({length:7},(_,i)=>shift(selected,i)).map(day=>{
 let a=db.tasks.filter(t=>t.due===day)
 return '<h4>'+esc(fa(day))+' · '+num(a.length)+' وظیفه</h4>'+(a.length?taskList(a):'')
 }).join('')
}
function blocks(body){
 return body.split('\n').map(line=>line.startsWith('> ')?'<blockquote>'+esc(line.slice(2))+'</blockquote>':line.startsWith('## ')?'<h3>'+esc(line.slice(3))+'</h3>':line.startsWith('- ')?'<div>• '+esc(line.slice(2))+'</div>':'<div dir="auto">'+(esc(line)||'<br>')+'</div>').join('')
}
function ordered(s,row){
 const rows=s.rows.map((r,j)=>({r,j}))
 if(sortSheet===s.id&&orderCol>=0)rows.sort((a,b)=>dirSort*String(a.r[orderCol]).localeCompare(String(b.r[orderCol]),'fa',{numeric:true}))
 return rows.map(({r,j})=>row(r,j)).join('')
}
const $=s=>document.querySelector(s),root=$('#root'),modal=$('#modal'),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const icon=n=>n?`<svg aria-hidden="true"><use href="#i-${n}"/></svg>`:'',btn=(k,t,i='',cls='')=>`<button type="button" class="${cls}" data-act="${esc(k)}">${icon(i)}${t}</button>`,mini=(a,i,t)=>btn(a,`<span class="desktop">${t}</span>`,i,'flat')
const num=n=>(+n).toLocaleString('fa-IR'),avatar=n=>`<span class="avatar">${esc(n?.[0]||'؟')}</span>`,empty=s=>`<div class="empty">${s}</div>`
const field=(l,k,v='',extra='')=>`<label>${l}<input name="${k}" value="${esc(v)}" ${extra}></label>`
const sel=(l,k,o,v)=>`<label>${l}<select name="${k}">${Object.entries(o).map(([id,t])=>`<option value="${esc(id)}" ${String(v)===id?'selected':''}>${esc(t)}</option>`).join('')}</select></label>`
const brand=`<div class="brand"><span class="mark"><svg viewBox="0 0 32 32"><path d="M24 7H12a5 5 0 0 0 0 10h8a4 4 0 0 1 0 8H7"/><path d="M20 11l3 3 6-7" stroke="#92f3d9"/></svg></span>سیمبا</div>`
const roles={owner:'مالک',admin:'مدیر',manager:'سرپرست',member:'عضو',viewer:'مشاهده‌گر',guest:'مهمان'},rights={owner:'مدیریت کامل تیم، مدیران و اتصال ربات',admin:'مدیریت اعضای عادی و همه محتوای تیم',manager:'افزودن، ویرایش و حذف محتوای تیم',member:'مشاهده، ایجاد و ویرایش محتوا بدون حذف رکورد',viewer:'فقط مشاهده همه محتوای تیم',guest:'فقط مشاهده وظایف ارجاع‌شده به خود'}
const pages={projects:['پروژه‌ها','table-2'],tasks:['وظایف','columns-3'],calendar:['تقویم','calendar-days'],sheets:['شیت‌ها','table-2'],docs:['مستندات','files'],alerts:['مرکز اعلان‌ها','bell'],chat:['گفت‌وگو و بله','messages-square'],team:['اعضای تیم','users-round'],prefs:['تنظیمات','settings-2']}
const levels=['عادی','بالا','فوری'],states=['برای انجام','در حال انجام','انجام شده'],tones=['var(--sub)','var(--accent)','var(--green)']
const today=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tehran'}).format(new Date()),date=d=>new Date(d+'T12:00:00Z'),fa=(d,o={day:'numeric',month:'long'})=>d?date(d).toLocaleDateString('fa-IR',{...o,timeZone:'UTC'}):'بدون مهلت',stamp=t=>new Date(t*1000).toLocaleString('fa-IR',{dateStyle:'short',timeStyle:'short',timeZone:'Asia/Tehran'})
let quick='all';const tehranDay=t=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tehran'}).format(new Date(t*1000));let me,people=[],db,rev,write,del,manage,page=['alerts','calendar','tasks'].includes(location.hash.slice(1))?location.hash.slice(1):'tasks',selected=today(),sheetId='',filter='',q='',list=false,feed={notes:[],chat:[]},timer,busy=false
const mode=matchMedia('(prefers-color-scheme: dark)')
function theme(t){let h=document.documentElement;h.classList.toggle('dark',t.theme==='dark'||t.theme==='system'&&mode.matches);h.style.setProperty('--font',t.font==='system'?'system-ui':t.font);h.style.fontSize=t.size+'px';h.dataset.accent=t.accent}
mode.onchange=()=>me&&theme(me)
function toast(t){let e=$('#toast');e.textContent=t;e.hidden=false;clearTimeout(timer);timer=setTimeout(()=>e.hidden=true,3500)}
function fail(e){let text=e.message||String(e);let target=modal.open?$('#modal .error'):$('.auth .error');if(target)target.textContent=text;else toast(text)}
async function api(url,data,method='POST'){
let r=await fetch(url,data===undefined?{}:{method,headers:{'Content-Type':'application/json','If-Match':String(rev)},body:JSON.stringify(data)})
if(!r.ok){
if(r.status===401&&url!='/login'){clearDevice();me=null;login();throw Error('لطفاً دوباره وارد شوید')}
throw Error(({401:'نام کاربری یا رمز صحیح نیست.',403:'مجوز کافی نیست یا رمز قبلی اشتباه است.',409:url==='/team'?'این نام کاربری قبلاً ثبت شده.':'نسخه جدیدتری ثبت شده. صفحه را تازه کنید و دوباره ویرایش کنید.',410:'لینک منقضی یا استفاده شده است.',429:'یک دقیقه بعد دوباره تلاش کنید.',502:'ارتباط با بله برقرار نشد. توکن و وضعیت ربات را بررسی کنید.'})[r.status]||'ثبت نشد. اطلاعات را بررسی کنید.')}
return r.json()}
function form(id,body,title='ذخیره'){return `<form id="${id}" class="stack">${body}<div class="error"></div>${title?`<button class="primary">${title}</button>`:''}</form>`}
function pop(title,html){modal.innerHTML=`<div class="row"><h2>${title}</h2>${btn('close','','x','flat')}</div><div style="height:1rem"></div>${html}<div class="error"></div>`;if(!modal.open)modal.showModal()}
function login(){modal.close();let invite=location.hash.startsWith('#join=')
root.innerHTML=`<div class="login"><div class="auth">${brand}${form('auth',`<h2>${invite?'تعیین رمز حساب':'ورود به فضای کار'}</h2>${invite?'<small>رمز شخصی با حداقل ۱۲ کاراکتر بسازید.</small>':field('نام کاربری','username','admin','required dir="ltr" autocomplete="username"')}${field('رمز عبور','password','','type="password" dir="ltr" minlength="12" maxlength="128" required')}`,invite?'تأیید و ورود':'ورود به سیمبا')}</div></div>`}
async function load(){
let data=await drafts(await api('/state'));({me,people,rev}=data);db=data.value;projects=data.projects||[]
manage=['owner','admin'].includes(me.role);del=manage||me.role==='manager';write=del||me.role==='member'
if((page==='team'&&!manage)||(me.role==='guest'&&['projects','sheets','docs'].includes(page)))page='tasks'
theme(me);remember();feed=await api('/feed');render()}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('aside.open')&&!modal.open)act('menu')})
function render(){
let menu=Object.entries(pages).filter(([k])=>!(k==='team'&&!manage)&&!(me.role==='guest'&&['projects','sheets','docs'].includes(k)))
root.innerHTML=`<aside><div class="row">${brand}${btn('menu','','x','mobile flat')}</div>${menu.map(([k,[t,i]])=>((k==='projects'||k==='tasks'&&me.role==='guest')?'<small>فضای کار</small>':k==='alerts'?'<small>ارتباطات</small>':k==='team'?'<small>مدیریت</small>':'')+btn('go:'+k,t,i,'flat '+(k===page?'active':''))).join('')}<div class="profile row"><div class="who">${avatar(me.name)}<div>${esc(me.name)}<br><small style="margin:0">${roles[me.role]}</small></div></div>${btn('logout','خروج','log-out','flat')}</div></aside><button class="scrim" data-act="menu" aria-label="بستن منو"></button><nav class="dock" aria-label="دسترسی سریع">${['tasks','calendar','alerts','chat','menu'].map(k=>btn(k==='menu'?'menu':'go:'+k,({tasks:'وظایف',calendar:'تقویم',alerts:'اعلان‌ها',chat:'گفت‌وگو',menu:'بیشتر'})[k],pages[k]?.[1]||'ellipsis',k===page?'active':'flat')).join('')}</nav>
<main><header class="row"><div class="line">${btn('menu','','menu','flat mobile')}<b>تیم محصول</b><span class="desktop muted"> /　 ${pages[page][0]}</span></div><div class="line"><small class="desktop">${persianDate(today())}</small>${btn('reload','<span class="sr">به‌روزرسانی</span>','refresh-cw','flat')}${btn('go:alerts','<span id="unread"></span>','bell','flat')}${btn('go:prefs','<span class="desktop">تنظیمات</span>','settings-2','flat')}</div></header><section id="view"></section></main>`
content();updateFeed()}
const heading=(t,a='')=>`<div class="row"><h1>${t}</h1>${a}</div>`
function content(){$('#view').dataset.page=page;$('#view').innerHTML=({projects:report,tasks:board,team:team,prefs:prefs,calendar:()=>btn('agenda','برنامه هفت روز','calendar-days','flat')+calendar(),sheets:sheets,docs:docs,alerts:alerts,chat:chat})[page]()}
const owner=t=>people.find(p=>p.id===t.uid)?.name||t.owner||'بدون مسئول'
const due=t=>`<small class="${t.due&&t.due<today()&&t.state!==2?'danger':''}">${fa(t.due)}</small>`
const match=s=>s.toLowerCase().includes(q.trim().toLowerCase())
const search=()=>`<input type="search" id="search" value="${esc(q)}" aria-label="جست‌وجو" placeholder="جست‌وجو…">`
function board(){
let nowDay=today(),filters={all:'همه',mine:'کارهای من',today:'امروز',late:'عقب‌افتاده'}
let a=db.tasks.filter(t=>(!projectKey||(t.project||'-')===projectKey)&&(quick==='all'||quick==='mine'&&t.uid===me.id||quick==='today'&&t.due===nowDay||quick==='late'&&t.due&&t.due<nowDay&&t.state!==2)&&(!filter||owner(t)===filter)&&match(t.title+owner(t)+t.body+(t.tags||'')+(t.steps||'')))
let done=a.filter(t=>t.state===2).length
return heading(esc(projects.find(p=>String(p.id)===projectKey)?.title||(projectKey==='-'?'بدون پروژه':'وظایف تیم')),write?btn('edit:tasks','وظیفه جدید','plus','primary'):'')+`<div class="completion"><small>${num(done)} از ${num(a.length)} وظیفه تکمیل شده</small><progress value="${done}" max="${a.length||1}"></progress></div><div class="row tools boardbar"><div class="line">${btn('board','کانبان','columns-3',list?'':'active')}${btn('list','فهرست','list',list?'active':'')}</div><div class="line">${search()}${sel('','filter',Object.fromEntries(['',...db.tasks.map(owner)].map(x=>[x,x||'همه اعضا'])),filter)}</div></div><div class="quick">${Object.entries(filters).map(([k,v])=>btn('quick:'+k,v,'',quick===k?'active':'flat')).join('')}<small>${num(a.length)} وظیفه</small></div>`+
(list?taskList(a):`<div class="cols">${states.map((s,i)=>{let g=a.filter(t=>t.state===i)
return `<div class="lane" style="--stage:${tones[i]}" data-state="${i}"><div class="row"><div class="line"><i class="dot" style="--c:${tones[i]}"></i><b>${s}</b></div><span class="number">${num(g.length)}</span></div>${g.map(t=>`<button class="card" draggable="${write}" data-id="${t.id}" data-act="edit:tasks:${t.id}"><div class="row"><span class="badge tag" style="--c:${['var(--sub)','var(--amber)','var(--red)'][t.level]}">${levels[t.level]}</span><small>${t.doc?icon('files'):''} ${t.sheet?icon('table-2'):''}</small></div><h3>${esc(t.title)}</h3>${t.project||t.tags?`<small class="meta6">${esc([projects.find(p=>String(p.id)===t.project)?.title,t.tags].filter(Boolean).join(' · '))}</small>`:''}${t.body?`<p class="brief">${esc(t.body.slice(0,120))}</p>`:''}<footer class="row"><span class="who">${avatar(owner(t))}${esc(owner(t))}</span>${due(t)}</footer></button>`).join('')}${write?btn('edit:tasks::'+i,'افزودن وظیفه','plus','add'):''}</div>`}).join('')}</div>`)}
function taskList(a){return a.length?`<div class="panel tasktable"><table><thead><tr><th>وظیفه</th><th>مسئول</th><th>مهلت</th><th>وضعیت</th></tr></thead><tbody>${a.map(t=>`<tr><td>${btn('edit:tasks:'+t.id,esc(t.title),'','flat')}</td><td>${esc(owner(t))}</td><td>${due(t)}</td><td>${states[t.state]}</td></tr>`).join('')}</tbody></table></div>`:empty('وظیفه‌ای پیدا نشد')}
const shift=(d,i)=>new Date(+date(d)+86400000*i).toISOString().slice(0,10)
const jd=d=>+date(d).toLocaleDateString('en-US-u-ca-persian',{day:'numeric',timeZone:'UTC'})
function calendar(){
let start=shift(selected,1-jd(selected)),d=start,html='',n=0
for(let i=0;i<(date(start).getUTCDay()+1)%7;i++)html+='<div></div>'
do{
let a=[...db.tasks.filter(t=>t.due===d),...feed.pending.filter(r=>r.personal&&tehranDay(r.ts)===d).map(r=>({title:'◷ '+r.text}))]
html+=`<button data-day="${d}" data-act="day:${d}" class="${selected===d?'active':''}"><span class="${d===today()?'today':''}">${num(jd(d))}</span>${a.slice(0,2).map(t=>`<span class="badge">${esc(t.title)}</span>`).join('')}${a.length>2?'+'+num(a.length-2):''}</button>`
d=shift(d,1);n++
}while(jd(d)!==1&&n<32)
return heading('تقویم شمسی',btn('day:'+today(),'امروز','calendar-days'))+`<div class="row tools monthnav">${btn('day:'+shift(start,-1),'قبل','chevron-right')}<h2>${fa(start,{month:'long'})+' '+fa(start,{year:'numeric'})}</h2>${btn('day:'+d,'بعد','chevron-left')}</div><div class="cal">${['شنبه','یکشنبه','دوشنبه','سه‌شنبه','چهارشنبه','پنجشنبه','جمعه'].map(x=>'<div>'+x+'</div>').join('')}${html}</div><div class="row tools"><h2>${persianDate(selected)}</h2>${write?btn('edit:tasks','وظیفه در این روز','plus','primary'):''}</div>`+btn('reminder:'+selected,'یادآوری در این روز','plus','flat')+feed.pending.filter(r=>r.personal&&tehranDay(r.ts)===selected).map(r=>`<div class="panel row"><span>${esc(r.text)}</span><small>${stamp(r.ts)}</small>${btn('cancel:'+r.id,'لغو')}</div>`).join('')+taskList(db.tasks.filter(t=>t.due===selected))}
const linked=(k,id)=>db.tasks.filter(t=>t[k]===id).map(t=>btn('edit:tasks:'+t.id,esc(t.title),'arrow-up-right','flat active')).join(' ')
let activeDoc=''
function docs(){
 const hits=db.docs.filter(d=>match(d.title+' '+d.body))
 const doc=hits.find(d=>d.id===activeDoc)||hits[0]
 return heading('مستندات',write?btn('edit:docs','سند جدید','plus','primary'):'')+`<div class="library"><nav>${search()}${hits.map(d=>btn('showdoc:'+d.id,esc(d.title),'files',doc===d?'active':'flat')).join('')}</nav>${doc?`<article><div class="row"><h2>${esc(doc.title)}</h2>${write?btn('edit:docs:'+doc.id,'ویرایش','pencil','flat'):''}</div><section class="docblocks">${blocks(doc.body)}</section><footer>${linked('doc',doc.id)}</footer></article>`:empty(q?'سندی پیدا نشد':'هنوز سندی ثبت نشده است.')}</div>`
}
function sheets(){
 const s=db.sheets.find(x=>x.id===sheetId)||db.sheets[0];sheetId=s?.id
 const tabs=db.sheets.map(x=>btn('sheet:'+x.id,esc(x.title),'table-2',s===x?'selected':'flat')).join('')
 const top=`<div class="gridtabs"><div>${tabs||'<b>شیت‌ها</b>'}</div>${write?btn('edit:sheets','شیت جدید','plus','flat'):''}</div>`
 if(!s)return top+empty('هنوز شیتی ندارید')
 const row=(r,j)=>`<tr><th scope="row"><span>${num(j+1)}</span>${del?`<button aria-label="حذف ردیف ${num(j+1)}" data-act="dropRow:${j}" class="flat danger">${icon('trash-2')}</button>`:''}</th>${r.map((v,i)=>`<td><input aria-label="${esc(s.cols[i])}، ردیف ${num(j+1)}" dir="auto" inputmode="${s.formats?.[i]==="number"?"decimal":s.formats?.[i]==="url"?"url":"text"}" data-cell="${j}:${i}" value="${esc(v)}" ${write?'':'readonly'}></td>`).join('')}</tr>`
 return `<section class="gridpage">${top}<div class="gridtools"><label>${icon('search')}<input type="search" id="findcells" placeholder="جست‌وجو در شیت" aria-label="جست‌وجو در شیت"></label><small id="savestatus" role="status"></small>${write?btn('edit:sheets:'+s.id,'تنظیمات','settings-2','flat'):''}</div>
 <div class="gridscroll"><table class="griddata" aria-label="${esc(s.title)}"><thead><tr><th>#</th>${s.cols.map((c,i)=>`<th scope="col">${btn("sortGrid:"+i,sortSheet===s.id&&orderCol===i?(dirSort===1?"↑":"↓"):"↕","","flat")}${write?btn('col:'+i,esc(c),'pencil','flat'):esc(c)}</th>`).join('')}${write?'<th>'+btn('col','ستون','plus','flat')+'</th>':''}</tr></thead>
 <tbody>${ordered(s,row)}</tbody></table>${write?btn('row','افزودن ردیف','plus','flat addrow'):''}</div><footer><small id="rowcount">${num(s.rows.length)} ردیف</small>${linked('sheet',s.id)}</footer></section>`
}
function filterCells(){
 const q=$('#findcells').value.trim().toLowerCase()
 let n=0
 document.querySelectorAll('.griddata tbody tr').forEach(tr=>{
 tr.hidden=!!q&&![...tr.querySelectorAll('input')].some(i=>i.value.toLowerCase().includes(q))
 if(!tr.hidden)n++
 })
 $('#rowcount').textContent=num(n)+' ردیف'
}
document.addEventListener('keydown',e=>{
 const t=e.target;if(!t.dataset.cell||e.isComposing)return
 const [j,i]=t.dataset.cell.split(':').map(Number)
 if(e.key==='Escape'){t.value=db.sheets.find(x=>x.id===sheetId).rows[j][i];t.blur();return}
 if(!['Enter','ArrowUp','ArrowDown'].includes(e.key))return
 e.preventDefault()
 let step=e.key==='ArrowUp'||e.shiftKey?-1:1,r=t.closest('tr')
 do{r=step===1?r.nextElementSibling:r.previousElementSibling}while(r?.hidden)
 const target=r?.querySelectorAll('input')[i]
 if(target){target.focus();target.select()}else t.blur()
})
let cellQueue=Promise.resolve(),pendingCells=0,cellError=false
function saveCell(t){
 const [j,i]=t.dataset.cell.split(':'),id=sheetId,v=t.value
 const tag=$('#savestatus')
 pendingCells++;tag.textContent='ذخیره…'
 cellQueue=cellQueue.then(async()=>{
 if(cellError)throw Error('صفحه را تازه کنید.')
 const next=structuredClone(db)
 next.sheets.find(x=>x.id===id).rows[j][i]=v
 const r=await api('/state',next,'PUT');rev=r.rev;db=next
 tag.textContent='ذخیره شد'
 }).catch(e=>{cellError=true;t.setAttribute('aria-invalid','true');tag.textContent='ذخیره نشد';fail(e)}).finally(()=>pendingCells--)
}
function edit(k,id,state){
let t=db[k].find(x=>x.id===id)||{state:+state||0,level:0,due:page==='calendar'?selected:''}
let rel=(key,l,arr)=>sel(l,key,{'':'بدون ارتباط',...Object.fromEntries(arr.map(x=>[x.id,x.title]))},t[key])+(t[key]?btn('open:'+key+':'+t[key],'باز کردن '+l,'arrow-up-right','flat'):'')
let body=field('عنوان','title',t.title,'required maxlength="300"')+(k==='sheets'?'':k==='docs'?editor6(t.body):`<label>متن<textarea name="body" rows="${k==='docs'?10:2}">${esc(t.body)}</textarea></label>`)
if(k==='tasks'){
let opts=Object.fromEntries(people.filter(p=>p.active||p.id===t.uid).map(p=>[p.id,p.name]))
if(!t.uid&&t.owner)opts.old=t.owner+' (قبلی)'
body+=`<div class="two">${sel('مسئول','uid',{'':'بدون مسئول',...opts},t.uid||(t.owner?'old':''))}${sel('وضعیت','state',states,t.state)}${sel('اولویت','level',levels,t.level)}${shamsi('سررسید','due',t.due)}${shamsi('یادآوری به وقت تهران','remind',t.remind||'')}</div>${rel('doc','سند',db.docs)}${rel('sheet','شیت',db.sheets)}`}
if(k==='tasks')body+=projectMenu(t.project??(projectKey==='-'?'':projectKey))+field('برچسب‌ها','tags',t.tags||'','maxlength="200"')+`<label>گام‌ها، هر مورد در یک خط<textarea name="steps" maxlength="5000">${esc(t.steps)}</textarea></label>`
if(k!=='tasks')body+=projectMenu(t.project||'')
pop(pages[k][0],form('editor',`<input type="hidden" name="kind" value="${k}"><input type="hidden" name="id" value="${id||''}">${body}${id&&del?btn('delete:'+k+':'+id,'حذف','trash-2','flat danger'):''}`,write?'ذخیره':''))
if(!write)modal.querySelectorAll('input,textarea,select').forEach(e=>e.disabled=true)
}
function team(){
return heading('اعضای تیم',btn('person','دعوت عضو','plus','primary'))+`<div class="row tools"><div class="line"><span class="badge">${num(people.filter(p=>p.active&&!p.pending).length)} فعال</span><small>${num(people.filter(p=>p.active&&p.pending).length)} در انتظار عضویت</small></div>${search()}</div><div class="members"><table><tr><th>نام و نام کاربری</th><th>نقش</th><th>وضعیت</th><th>آخرین ورود</th><th>عملیات</th></tr>${people.filter(p=>match(p.name+' '+p.username+' '+roles[p.role])).map(p=>`<tr><td><div class="who">${avatar(p.name)}<div><b>${esc(p.name)}</b><br><small dir="ltr">${esc(p.username)}</small></div></div></td><td>${roles[p.role]}</td><td class="${p.active?'ok':'danger'}">${!p.active?'غیرفعال':!p.pending?'فعال':p.expires>Date.now()/1000?'منتظر پذیرش':'نیازمند دعوت'}</td><td>${p.last?stamp(p.last):'—'}</td><td>${p.id===me.id?'حساب شما':p.role==='owner'||(me.role==='admin'&&p.role==='admin')?'—':btn('person:'+p.id,'مدیریت','settings-2')+(p.active?btn('signout:'+p.id,'خروج از دستگاه‌ها','','flat'):'')}</td></tr>`).join('')}</table></div><details class="rights"><summary>راهنمای سطح دسترسی نقش‌ها</summary><div class="two">${Object.keys(roles).map(r=>`<div class="panel"><b>${roles[r]}</b><p class="muted">${rights[r]}</p></div>`).join('')}</div></details>`}
function person(id){
let p=people.find(p=>p.id==id),o={...roles};delete o.owner;if(me.role!=='owner')delete o.admin
pop(p?'مدیریت '+esc(p.name):'دعوت عضو',form('personform',`<input type="hidden" name="id" value="${id||''}">${field('نام نمایشی','name',p?.name,'required maxlength="60"')}${field('نام کاربری','username',p?.username,'required dir="ltr" pattern="[a-zA-Z0-9][a-zA-Z0-9._\\-]{2,31}" '+(p?'readonly':''))}<small>۳ تا ۳۲ کاراکتر انگلیسی، عدد، نقطه، خط تیره یا زیرخط</small>${sel('نقش','role',o,p?.role||'member')}<small id="rights">${rights[p?.role||'member']}</small>`,p?'ذخیره تغییرات':'ساخت لینک دعوت')+(p?`<div class="line tools">${p.active?btn('invite:'+id,p.pending?'دعوت مجدد':'لینک تغییر رمز','link-2'):''}${p.expires>Date.now()/1000?btn('revoke:'+id,'لغو لینک'):''}${btn((p.active?'disable:':'enable:')+id,p.active?'غیرفعال کردن':'فعال کردن','','flat danger')}</div>`:''))}
function invite(key){pop('لینک اختصاصی عضو',`<div class="stack"><p>این لینک یک‌بارمصرف است و تا ۲۴ ساعت اعتبار دارد. فقط برای خود عضو بفرستید.</p><input readonly dir="ltr" id="link" value="${location.origin}/#join=${key}">${btn('copy','کپی لینک','copy','primary')}</div>`)}
function prefs(){
 const groups={look:['ظاهر','palette'],profile:['حساب','user-round'],device:['دستگاه','monitor'],integrations:['اتصال‌ها','link-2']}
 const choice=(key,values,layout)=>`<div class="choices ${layout}">${Object.entries(values).map(([v,label])=>`<label class="choice"><input type="radio" name="${key}" value="${v}" ${me[key]===v?'checked':''}><span>${label}</span></label>`).join('')}</div>`
 const themes=Object.fromEntries([['light','روشن','sun'],['dark','تیره','moon'],['system','سیستم','monitor']].map(([v,t,i])=>[v,`<i class="miniscreen ${v}"><i></i><i></i><i></i></i><strong>${icon(i)}${t}</strong>`]))
 const colors=Object.fromEntries([['iris','بنفش','#6758de'],['blue','آبی','#3174ed'],['sea','سبز','#138366'],['teal','فیروزه‌ای','#039faa'],['rose','ارغوانی','#cf467e'],['amber','کهربایی','#c5781c']].map(([v,t,c])=>[v,`<i style="background:${c}">${icon('check')}</i><small>${t}</small>`]))
 const fonts=Object.fromEntries(Object.entries({pinar:'پینار',vazir:'وزیرمتن',estedad:'استعداد',sahel:'ساحل',shabnam:'شبنم',noto:'نوتو',system:'دستگاه'}).map(([v,n])=>[v,`<b style="font-family:${v==='system'?'system-ui':v}">${n}</b>`]))
 let body=''
 if(settingsTab==='look')body=form('prefs',`<h3>حالت نمایش</h3>${choice('theme',themes,'themes')}<h3>رنگ تأکیدی</h3>${choice('accent',colors,'swatches')}<h3>قلم فارسی</h3>${choice('font',fonts,'fonts')}<label>اندازهٔ متن <output id="px">${num(me.size)}</output><input name="size" type="range" dir="ltr" min="13" max="21" value="${me.size}"></label><div class="specimen"><span>${icon('circle-check')}</span><div><b>مرور برنامهٔ امروز</b><br><small>پیش‌نمایش قلم و رنگ · ساعت ۱۰:۳۰</small></div></div><div class="actions">${btn('defaults','پیش‌فرض','','flat')}<button class="primary">ذخیرهٔ ظاهر</button></div>`,'')
 if(settingsTab==='profile')body=`<div class="identity">${avatar(me.name)}<div><b>${esc(me.name)}</b><br><small>${roles[me.role]} · <bdi>${esc(me.username)}</bdi></small></div></div>`+form('profile',field('نام نمایشی','name',me.name,'required maxlength="60"')+'<details><summary>تغییر رمز عبور</summary>'+field('رمز فعلی','old','','type="password" autocomplete="current-password"')+field('رمز جدید','password','','type="password" minlength="12" maxlength="128" autocomplete="new-password"')+'</details>','ذخیرهٔ حساب')+btn('logout','خروج از حساب','log-out','flat danger')
 if(settingsTab==='device')body=devicePanel()
 if(settingsTab==='integrations')body=`<div class="settingrow"><div><h3>ChatGPT و Codex</h3><small>اتصال به ابزارهای وظایف با مجوز حساب شما</small></div>${btn('plugin','راهنمای اتصال','link-2')}</div><div class="settingrow"><div><h3>ربات بله</h3><small>${feed.linked?'حساب متصل است':'حساب متصل نیست'}</small></div>${btn('go:chat','مدیریت بله','messages-square')}</div>${btn('disconnect','لغو همهٔ مجوزهای MCP','shield-check','flat danger')}`
 return `<div class="settings">${heading('تنظیمات')}<nav class="tabs">${Object.entries(groups).map(([k,[t,i]])=>btn('setting:'+k,t,i,k===settingsTab?'active':'flat')).join('')}</nav><div class="sheet stack">${body}</div></div>`
}

function alerts(){return `<section class="inbox"><div class="inboxhead"><div><h1>مرکز اعلان‌ها</h1><small>زمان‌ها به وقت تهران</small></div>${btn('reminder','یادآوری شخصی','plus','primary')}</div><div id="notes"></div></section>`}
const suggestions=['گزارش پروژه‌ها','اتصال ChatGPT','کارهای من','امروز','فردا','خلاصه','عقب افتاده','تاریخچه','یادآوری‌ها']
function chat(){
 const ownerTools=me.role==='owner'?'<div class="line">'+btn('aikey',feed.ai?'مدیریت API':'اتصال API','settings-2','flat')+btn('bot','تنظیم ربات','settings-2','flat')+'</div>':''
 return heading('گفت‌وگو و بله',ownerTools)+`<div class="talk">
 <div class="row botstate"><div><b dir="ltr">${esc(feed.bot?'@'+feed.bot:'ربات تنظیم نشده')}</b> <small>${feed.linked?'متصل به بله':'گفت‌وگوی خصوصی'}</small></div>${feed.linked?btn('unlink','قطع اتصال','link-2','flat'):feed.bot?btn('pair','اتصال به بله','link-2','primary'):''}</div>
 <small dir="rtl">${feed.eventCount===1?'ChatGPT متصل است · فقط متن بعد از ‎/gpt‎ ارسال می‌شود.':feed.eventCount?'چند اشتراک فعال است. ارسال متوقف است.':'برای راهنمای اتصال بدون کلید، «اتصال ChatGPT» را بزنید.'}</small>
 <div class="chat" role="log" id="history"></div><div class="quick">${suggestions.map((x,i)=>btn('hint:'+i,x)).join('')}</div>
 <form id="message"><input name="text" dir="auto" aria-label="پیام به دستیار" required maxlength="1500" placeholder="پیام به سیمبا…"><button class="primary">ارسال</button><div class="error"></div></form></div>`
}
function updateFeed(){
if($('#unread'))$('#unread').textContent=num(feed.notes.filter(n=>!n.seen).length)
if($('#history')){let h=$('#history'),near=h.scrollHeight-h.scrollTop-h.clientHeight<60
let snapshot=JSON.stringify(feed.chat);if(h._last!==snapshot){if(!h._last)near=true;h._last=snapshot;h.innerHTML=feed.chat.map(x=>`<div class="msg ${x.side==='bot'?'':'mine'}">${esc(x.text)}<br><small>${({bot:'سیمبا',web:'شما',bale:'شما در بله'})[x.side]} · ${stamp(x.ts)}</small></div>`).join('')||empty('برای شروع بنویسید «کارهای من»')
if(near)h.scrollTop=h.scrollHeight}}
if($('#notes')){let h=$('#notes'),html=notificationRows();if(h._last!==html){h.innerHTML=html;h._last=html}}}
async function save(next){
const out=await api('/state',next,'PUT');db=next;rev=out.rev;modal.close();await load();toast('ذخیره شد');await poll()}
async function poll(){if(!me||document.hidden)return;let f=await api('/feed');if(!me)return;let changed=f.linked!==feed.linked,dates=JSON.stringify(f.pending)!==JSON.stringify(feed.pending);feed=f;if(changed&&feed.linked&&$('#baleLink')){modal.close();toast('بله متصل شد')}if(dates&&page==='calendar')content();if(changed&&page==='chat'&&!$('#message input')?.value)content();updateFeed()}
setInterval(()=>{if(!busy)poll().catch(()=>{})},8000)
async function teamOp(d){let r=await api('/team',d);modal.close();await load();if(r.key)invite(r.key);else toast('تغییرات ذخیره شد')}
function pickForm(f){return Object.fromEntries(new FormData(f))}
function prefData(){let t=pickForm($('#prefs'));t.size=+t.size;return t}
async function submit(f){
let d=pickForm(f)
if(f.id==='rules6'){await api('/rules',d);modal.close();return load()}
if(f.id==='report6')return pop('نتیجه گزارش',results6(d))
if(f.getAttribute('id')==='editor'&&d.kind==='docs'){
d.body=Array.from(f.querySelectorAll('.unit6'),el=>el.querySelector('select').value+el.querySelector('textarea').value).join('\n');delete d.blocktype
}
if(f.id==='projectForm'){await api('/project',d);modal.close();return load()}
if(f.id==='colform'){const next=structuredClone(db),s=next.sheets.find(x=>x.id===sheetId),v=d.column.trim();if(!v)throw Error('نام ستون لازم است');if(!d.position){s.cols.push(v);s.rows.forEach(r=>r.push(''))}else s.cols[d.position]=v;s.formats=s.cols.map((_,i)=>i===(d.position===''?s.cols.length-1:+d.position)?d.format:s.formats?.[i]||'text');return save(next)}
if(f.getAttribute('id')==='auth'){
let join=location.hash.startsWith('#join=')
let res=await api(join?'/accept':'/login',{...d,key:location.hash.slice(6)})
history.replaceState(null,'','/');await load();if(join)pop('عضویت انجام شد','نام کاربری برای ورودهای بعدی <b dir="ltr">'+esc(res.username)+'</b>');return}
if(f.getAttribute('id')==='pluginform'){
let r=await api('/register',{redirect_uris:[d.callback.trim()]})
return pop('تنظیمات دستی اتصال',`<div class="stack"><label>OAuth client ID<input readonly id="link" dir="ltr" value="${r.client_id}"></label>${btn('copy','کپی شناسه','copy','primary')}<p>روش ثبت را User-Defined OAuth Client انتخاب کنید. Client secret خالی و Token endpoint auth method روی none باشد.</p><p class="badge">گزینه Server supports PKCE (S256) را فعال کنید.</p><label>Default scopes · هر مورد در یک خط<textarea dir="ltr" rows="2" readonly style="min-height:4rem">tasks.read
offline_access</textarea></label><small>Base scopes را خالی بگذارید. OIDC خاموش باشد.</small>${[['Server URL','/mcp'],['Auth URL','/authorize'],['Token URL','/token'],['Authorization server base',''],['Resource','/mcp']].map(([l,x])=>field(l,'endpoint','https://simba.example.invalid'+x,'readonly dir="ltr"')).join('')}<small>برای ثبت دستی، Registration URL لازم نیست. اگر Callback URL عوض شد شناسه تازه بگیرید.</small></div>`)}
if(f.getAttribute('id')==='editor'){
let {kind,id,...x}=d,next=structuredClone(db),t=next[kind].find(t=>t.id===id)
if(!t){t={id:crypto.randomUUID()};next[kind].unshift(t);if(kind==='sheets')Object.assign(t,{cols:['عنوان','توضیحات'],rows:[['','']]})}
if(kind==='tasks'){
x.level=+x.level;x.state=+x.state
if(x.remind&&(!x.due||!x.uid||x.uid==='old'))throw Error('برای یادآوری تاریخ و یک عضو تیم را انتخاب کنید.')
x.owner=x.uid==='old'?t.owner:people.find(p=>p.id===+x.uid)?.name||''
x.uid=+x.uid||null;if(x.due&&page==='calendar')selected=x.due}
Object.assign(t,x);if(kind==='docs')activeDoc=t.id;if(kind==='sheets')sheetId=t.id;q='';filter='';return save(next)}
if(f.getAttribute('id')==='personform')return teamOp({...d,id:+d.id,op:d.id?'edit':'create'})
if(f.getAttribute('id')==='prefs'||f.getAttribute('id')==='profile'){await api('/'+f.id,f.getAttribute('id')==='prefs'?prefData():d);await load();toast('ذخیره شد');return}
if(f.getAttribute('id')==='message'){await api('/message',d);f.reset();await poll();$('#history').scrollTop=1e7;return}
if(f.getAttribute('id')==='reminder'){
let ts=Date.parse(d.when+':00+03:30')/1000;if(!(ts>Date.now()/1000))throw Error('یک زمان در آینده انتخاب کنید')
await api('/reminder',{ts,text:d.text,period:+d.period});modal.close();return poll()}
if(f.id==='aikey'){await api('/ai-key',d);f.reset();modal.close();await load();toast('کلید ذخیره شد. برای شروع، دستیار GPT را بفرستید.');return}
if(f.getAttribute('id')==='bot'){await api('/bot',d);modal.close();await load();toast('ربات تأیید شد')}
}
async function act(key){
if(pendingCells)await cellQueue
if(key==='reload')cellError=false
if(cellError&&page==='sheets'&&key!=='reload')throw Error('ذخیره نشد. مقدار را کپی کنید و صفحه را تازه کنید.')
let [a,b,c,d]=key.split(':'),next=structuredClone(db),s=next?.sheets.find(x=>x.id===sheetId)
switch(a){
case 'close':modal.close();return
case 'menu':{let open=$('aside').classList.toggle('open');$('main').inert=open;$('.dock').inert=open;if(open)$('aside button').focus();return}
case 'setting':theme(me);settingsTab=b;return content()
case 'offline':if(enabled()){if((readLocal(queueKey(me.id))||[]).length&&!confirm('پیش‌نویس‌های ارسال‌نشده پاک شوند؟'))return;localStorage.removeItem(queueKey(me.id));clearDevice()}else{localStorage.setItem('simba-allow',JSON.stringify(me.id));remember()}return content()
case 'install':if(installPrompt){await installPrompt.prompt();installPrompt=null;return}return pop('نصب سیمبا','<p>در آیفون، در Safari از منوی اشتراک‌گذاری گزینهٔ Add to Home Screen را بزنید.</p><p>در اندروید یا دسکتاپ از منوی Chrome گزینهٔ Install app یا افزودن به صفحهٔ اصلی را انتخاب کنید.</p>')
case 'push':await changePush(b==='on');content();return toast('تنظیم اعلان ذخیره شد')
case 'plugin':return pop('اتصال سیمبا به ChatGPT و Codex',`<div class="stack">
<strong>ثبت خودکار (DCR)</strong>
<label>آدرس سرور MCP<input readonly id="link" dir="ltr" value="https://simba.example.invalid/mcp"></label>
${btn('copy','کپی آدرس سرور','copy','primary')}
<p>در بخش Plugins یک سرور MCP با نام Simba اضافه کنید. آدرس بالا را وارد کنید و OAuth را انتخاب کنید. بعد از شناسایی تنظیمات، روش Dynamic Client Registration را انتخاب کنید.</p>
<p>اگر تنظیمات شناسایی نشد، ثبت خودکار هنوز انجام نشده است. برای بررسی اتصال، متن خطا و زمان تلاش را یادداشت کنید.</p>
<small>فقط خواندن وظایف مجاز حساب شما، با امکان لغو دسترسی.</small>
${btn('manualoauth','تنظیم دستی با شناسه کلاینت','link-2')}
</div>`)
case 'manualoauth':return pop('اتصال سیمبا به ChatGPT',form('pluginform','<p>در بخش User-Defined OAuth Client آدرس Callback URL را کپی کنید و اینجا قرار دهید.</p>'+field('Callback URL','callback','','required type="url" dir="ltr" placeholder="https://chatgpt.com/connector/oauth/…"'),'دریافت شناسه اتصال'))
case 'disconnect':if(!confirm('همهٔ مجوزهای اتصال به ChatGPT لغو شوند؟'))return;await api('/disconnect',{});toast('دسترسی‌ها لغو شدند');return
case 'logout':if(readLocal('simba-push')===me.id){try{await changePush(false)}catch{localStorage.removeItem('simba-push')}}clearDevice();localStorage.removeItem(queueKey(me.id));await api('/logout',{});location.replace('/');return
case 'reload':return load()
case 'quick':quick=b;return content()
case 'rules6':return pop('تنظیمات پروژه',rules6(projects.find(p=>String(p.id)===b)))
case 'custom6':return pop('گزارش سفارشی',custom6())
case 'newProject':return pop('پروژه جدید',form('projectForm',field('نام پروژه','title','','maxlength="100" required')+sel('هنگام اتمام وظیفه در این پروژه','notify',{no:'اعلان معمول',yes:'به من هم اطلاع بده'},'no')+privacyFields(),'ذخیره'))
case 'scope':projectKey=b||'-';page='tasks';quick='all';filter=q='';return load()
case 'sortGrid':dirSort=sortSheet===sheetId&&orderCol===+b?-dirSort:1;orderCol=+b;sortSheet=sheetId;break
case 'agenda':return pop('هفت روز از تاریخ انتخابی',agenda())
case 'go':projectKey='';window.scrollTo(0,0);if(b==='prefs')settingsTab='look';quick='all';page=b;q='';filter='';modal.close();return load()
case 'edit':return edit(b,c,d)
case 'open':modal.close();if(b==='doc')return edit('docs',c);page='sheets';sheetId=c;render();return
case 'delete':if(confirm('حذف شود؟')){next[b]=next[b].filter(t=>t.id!==c);for(let t of next.tasks){if(b==='docs'&&t.doc===c)t.doc='';if(b==='sheets'&&t.sheet===c)t.sheet=''}return save(next)}return
case 'day':selected=b;break
case 'board':case 'list':list=a==='list';break
case 'showdoc':activeDoc=b;break
case 'sheet':sheetId=b;break
case 'row':s.rows.push(s.cols.map(()=>''));return save(next)
case 'dropRow':if(confirm('ردیف حذف شود؟')){s.rows.splice(+b,1);return save(next)}return
case 'col':return pop(b==null?'ستون جدید':'ویرایش ستون',form('colform',field('نام ستون','column',s.cols[b]||'','required maxlength=120')+field('','position',b??'','type=hidden')+sel('نوع ستون','format',formats6,s.formats?.[b]||'text')))
case 'person':return person(b)
case 'signout':if(confirm('نشست‌های وب و مجوزهای MCP این عضو لغو شوند؟'))return teamOp({op:a,id:+b});return
case 'invite':case 'disable':case 'enable':case 'revoke':if(confirm(a==='invite'?'لینک قبلی باطل و لینک جدید ساخته شود؟':'این تغییر اعمال شود؟'))return teamOp({op:a,id:+b});return
case 'copy':$('#link').select();await navigator.clipboard.writeText($('#link').value);modal.querySelector('[data-act=copy]').textContent='کپی شد';return
case 'defaults':{let el=$('#prefs');for(let [k,v] of Object.entries({theme:'system',font:'vazir',size:15,accent:'iris'})){if(k==='size')el.elements.size.value=v;else el.querySelector('input[name="'+k+'"][value="'+v+'"]').checked=true}preview();return}
case 'seen':case 'retry':case 'read':case 'cancel':await api('/'+a,{id:+b});return poll()
case 'reminder':return pop('یادآوری شخصی',form('reminder',field('متن','text','','required maxlength="500"')+shamsi('زمان تهران','when',b&&b>today()?b+'T09:00':'')+sel('تکرار','period',{0:'فقط یک بار',1:'هر روز',7:'هر هفته'},0)))
case 'bot':return pop('ربات اختصاصی تیم',form('bot',field('توکن جدید بازوی بله','token','','required type="password" autocomplete="off"')+'<small>فقط توکن همین ربات قابل جایگزینی است.</small>','تأیید و ذخیره'))
case 'aikey':return pop('دستیار هوشمند',form('aikey','<small>درخواست کاربران پس از فعال‌سازی شخصی به OpenAI ارسال می‌شود. مصرف API هزینه دارد. کلید فقط روی سرور ذخیره می‌شود.</small>'+field('کلید پروژهٔ OpenAI','key','','type="password" dir="ltr" autocomplete="off" required')+(feed.ai?btn('aioff','حذف کلید و توقف پردازش','','flat') : ''),'ذخیرهٔ کلید'))
case 'aioff':if(confirm('پردازش GPT برای تیم متوقف شود؟')){await api('/ai-key',{key:''});modal.close();await load()}return
case 'hint':{await api('/message',{text:suggestions[b]});await poll();$('#history').scrollTop=1e7;return}
case 'pair':{let w=window.open('about:blank','_blank');if(w)w.opener=null;let r;try{r=await api('/pair',{})}catch(e){w?.close();throw e}const url='https://ble.ir/'+encodeURIComponent(feed.bot)+'?start='+r.code;if(w)w.location.replace(url);return pop('اتصال به بله',`<div class="stack"><a id="baleLink" href="${url}" referrerpolicy="no-referrer" target="_blank" rel="noopener">باز کردن ربات در بله</a><p>در بله «شروع» را بزنید. اگر متصل نشدید، تا ۱۰ دقیقه دیگر این دستور را فقط در گفت‌وگوی خصوصی با ربات بفرستید. کد را به دیگران ندهید.</p><input dir="ltr" id="link" readonly value="/start ${r.code}">${btn('copy','کپی دستور','copy','primary')}</div>`)}
case 'unlink':if(confirm('همگام‌سازی با بله قطع شود؟')){await api('/unlink',{});await load()}return
}
content();updateFeed()}
async function run(fn){if(busy)return;busy=true;try{await fn()}catch(e){fail(e)}finally{busy=false}}
document.addEventListener('submit',e=>{e.preventDefault();run(()=>submit(e.target))})
document.addEventListener('click',e=>{let b=e.target.closest('[data-act]');if(b)run(()=>act(b.dataset.act))})
function preview(){let t=prefData();$('#px').textContent=num(t.size);theme(t)}
document.addEventListener('input',e=>{let t=e.target
if(t.id==='findcells')filterCells()
if(t.id==='search'){q=t.value;let pos=t.selectionStart;content();$('#search').focus();$('#search').setSelectionRange(pos,pos)}
if(t.closest('#prefs'))preview()
if(t.name==='role')$('#rights').textContent=rights[t.value]
})
document.addEventListener('change',e=>{let t=e.target
if(t.name==='filter'){filter=t.value;content()}
if(t.dataset.cell)saveCell(t)})
document.addEventListener('dragstart',e=>{if(e.target.dataset.id)e.dataTransfer.setData('text/plain',e.target.dataset.id)})
document.addEventListener('dragover',e=>{if(write&&e.target.closest('.lane'))e.preventDefault()})
document.addEventListener('drop',e=>{let lane=e.target.closest('.lane');if(!lane||!write)return;e.preventDefault();let next=structuredClone(db),t=next.tasks.find(x=>x.id===e.dataTransfer.getData('text/plain'));if(t){t.state=+lane.dataset.state;run(()=>save(next))}})
window.onhashchange=()=>{if(location.hash.startsWith('#join='))login()}
if(!navigator.onLine&&navigator.serviceWorker?.controller)location.replace('/offline.html');else if(location.hash.startsWith('#join='))login();else load().catch(e=>{if(!$('.auth'))fail(e)})
