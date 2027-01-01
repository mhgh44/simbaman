// سیمبا — رابط کاربری. APIها و ساختار داده همان نسخهٔ قبلی است.
/* ========== ابزارها ========== */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)]
const root=$('#root'),modal=$('#modal')
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const ICON={
 mic:'<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M9 22h6"/>',
 sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M6.3 17.7l-1.4 1.4M19.1 4.9l-1.4 1.4"/>',
 board:'<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18M15 3v18"/>',
 list:'<path d="M3 5h.01M3 12h.01M3 19h.01M8 5h13M8 12h13M8 19h13"/>',
 calendar:'<path d="M8 2v3M16 2v3M3 9h18"/><rect x="3" y="3" width="18" height="18" rx="2"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',disk:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 13h18M16 16h.01M19 16h.01"/>',filter:'<path d="M4 6h16M7 12h10M10 18h4"/>',
 table:'<path d="M3 9h18M9 3v18"/><rect x="3" y="3" width="18" height="18" rx="2"/>',
 doc:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
 folder:'<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8l-2-3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2z"/>',lock:'<rect width="16" height="11" x="4" y="11" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
 bell:'<path d="M10.3 21a2 2 0 0 0 3.4 0"/><path d="M3.3 15.3A1 1 0 0 0 4 17h16a1 1 0 0 0 .7-1.7C19.4 14 18 12.5 18 8A6 6 0 0 0 6 8c0 4.5-1.4 6-2.7 7.3"/>',
 chat:'<path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
 users:'<path d="M18 21a8 8 0 0 0-16 0"/><circle cx="10" cy="8" r="5"/><path d="M22 20c0-3.4-2-6.5-4-8a5 5 0 0 0-.5-8.3"/>',
 settings:'<path d="M14 17H5M19 7h-9"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/>',
 plus:'<path d="M5 12h14M12 5v14"/>',search:'<path d="m21 21-4.3-4.3"/><circle cx="11" cy="11" r="8"/>',
 left:'<path d="m15 18-6-6 6-6"/>',right:'<path d="m9 18 6-6-6-6"/>',x:'<path d="M18 6 6 18M6 6l12 12"/>',check:'<path d="M20 6 9 17l-5-5"/>',
 more:'<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
 trash:'<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
 pencil:'<path d="M21.2 6.8a1 1 0 0 0-4-4L3.8 16.2l-1.8 5.9 5.9-1.8z"/>',send:'<path d="M20.7 3.3 2.5 10l7.7 3.8L14 21.5z"/><path d="M20.7 3.3 10.2 13.8"/>',
 undo:'<path d="M9 5 4 10l5 5M4 10h10a6 6 0 0 1 6 6v2"/>',upload:'<path d="M12 16V4m-5 5 5-5 5 5M4 17v4h16v-4"/>',
 download:'<path d="M12 15V3M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5"/>',exit:'<path d="m16 17 5-5-5-5M21 12H9M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>',
 up:'<path d="m5 12 7-7 7 7M12 19V5"/>',down:'<path d="m19 12-7 7-7-7M12 5v14"/>',disclosure:'<path d="m6 9 6 6 6-6" stroke-linecap="round" stroke-linejoin="round"/>'
}
const icon=n=>window.SimbaIcons?.app(n,{className:n==='disclosure'?'disclosure-chevron':''})||(ICON[n]?`<svg viewBox="0 0 24 24" aria-hidden="true"${n==='disclosure'?' class="disclosure-chevron"':''}>${ICON[n]}</svg>`:'')
const btn=(act,text,i='',cls='',extra='')=>`<button type="button" class="${cls}" data-act="${esc(act)}" ${extra}>${icon(i)}${text?`<span>${text}</span>`:''}</button>`
const ibtn=(act,label,i,cls='')=>`<button type="button" class="ic ${cls}" data-act="${esc(act)}" aria-label="${esc(label)}" title="${esc(label)}">${icon(i)}</button>`
const tab8=(act,text,on,id,controls,tooltip='')=>btn(act,text,'','',`role="tab" id="${esc(id)}" aria-selected="${!!on}" aria-controls="${esc(controls)}" tabindex="${on?0:-1}" ${on?'aria-current="true"':''} ${tooltip?`title="${esc(tooltip)}"`:''}`)
const seg=(label,items)=>`<div class="seg" role="group" aria-label="${label}">${items.map(([act,text,on])=>`<button type="button" data-act="${esc(act)}" aria-pressed="${!!on}">${text}</button>`).join('')}</div>`
const setting=(t,d,control)=>`<div class="set"><div><h3>${t}</h3>${d?`<small>${d}</small>`:''}</div>${control}</div>`
const toggle=(act,on,label)=>`<button type="button" class="switch" role="switch" aria-checked="${!!on}" aria-label="${esc(label)}" data-act="${act}"><i></i></button>`
const num=n=>(+n).toLocaleString('fa-IR',{useGrouping:false}),digits=s=>String(s).replace(/[0-9]/g,n=>'۰۱۲۳۴۵۶۷۸۹'[n])
const latin=s=>String(s).replace(/[۰-۹]/g,c=>c.charCodeAt(0)-1776)
const field=(l,k,v='',extra='')=>`<label>${l}<input name="${k}" value="${esc(v)}" ${extra}></label>`
const opts=(o,v)=>o.map(([id,t])=>`<option value="${esc(id)}" ${String(v??'')===String(id)?'selected':''}>${esc(t)}</option>`).join('')
/* Searchable native select adapter: retains form values and dispatches input + change. */
const choiceNames={owner:'مسئول',project:'پروژه',person:'مسئول',taskuid:'مسئول',taskproject:'پروژه',scope:'محدوده',view:'نما',boardorder:'ترتیب کارت‌ها',docproject:'پروژه سند',uid:'مسئول',doc:'سند',sheet:'کاربرگ'}
const choiceOwnLabel=l=>l&&([...l.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).filter(Boolean).join(' ')||[...l.children].find(n=>n.matches('span,strong,b,small')&&!n.querySelector('select,input,button'))?.textContent?.trim())
const choiceLabel=s=>s.getAttribute('aria-label')||choiceNames[s.id]||choiceNames[s.name]||choiceNames[s.dataset.f]||choiceOwnLabel(s.closest('label'))||'انتخاب'
function choiceMatch8(text,q){if(!q.trim())return true;if(window.SimbaSearch)return window.SimbaSearch.matches(text,q);const norm=x=>String(x).replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[\u064B-\u065F\u0670]/g,'').replace(/[\u200c\s]+/g,' ').toLowerCase().trim();return norm(text).includes(norm(q))}
function choiceButton8(b,s){const label=choiceLabel(s),v=s.selectedOptions[0]?.textContent?.trim()||'انتخاب';b.setAttribute('aria-label',label+'، '+v);b.innerHTML=(choiceAvatar(s,v,s.value))+'<span>'+esc(v)+'</span><i></i>';b.disabled=s.disabled}
function searchChoice8(b,s){
 const box=$('#pop');if(!box||s.disabled||!s.isConnected)return;if(box.open)box.close();
 const label=choiceLabel(s),options=Array.from(s.options);box.classList.add('list8');box.setAttribute('aria-label',label);if(b.closest('.task95-toolbar'))b.setAttribute('aria-expanded','true');
 box.innerHTML='<input type="search" aria-label="جست‌وجوی '+esc(label)+'" placeholder="جست‌وجوی '+esc(label)+'…" autocomplete="off"><div role="listbox" aria-label="'+esc(label)+'"></div>';
 const input=box.firstElementChild,list=box.lastElementChild;
 function paint(){const visible=options.filter(o=>!o.disabled&&choiceMatch8(o.textContent,input.value));list.innerHTML=visible.map(o=>'<button type="button" role="option" aria-selected="'+o.selected+'" data-index="'+o.index+'">'+(choiceAvatar(s,o.textContent,o.value))+'<span>'+esc(o.textContent)+'</span>'+(o.selected?icon('check'):'')+'</button>').join('')||'<small>موردی پیدا نشد</small>'}
 input.oninput=paint;paint();
 box.onclick=e=>{const item=e.target.closest('[data-index]');if(!item){if(e.target===box)box.close();return}const index=+item.dataset.index;box.close();if(!s.isConnected||s.disabled||s.selectedIndex===index)return;s.selectedIndex=index;choiceButton8(b,s);s.dispatchEvent(new Event('input',{bubbles:true}));if(s.isConnected)s.dispatchEvent(new Event('change',{bubbles:true}))};
 box.onkeydown=e=>{const a=[...list.querySelectorAll('button')],i=a.indexOf(e.target);if(e.key==='Enter'&&i<0){e.preventDefault();a[0]?.click()}if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();(a[i+(e.key==='ArrowDown'?1:-1)]||input).focus()}};
 box.addEventListener('close',()=>setTimeout(()=>{if(b.closest('.task95-toolbar'))b.setAttribute('aria-expanded','false');if(b.isConnected)b.focus({preventScroll:true});else if(b.id)document.getElementById(b.id)?.focus({preventScroll:true})},0),{once:true});
 align8(b,box);input.focus({preventScroll:true})
}
function enhanceChoice8(scope,selector){if(!scope)return;for(const s of scope.querySelectorAll(selector)){if(s.multiple||!s.options.length||s.required&&!s.value)continue;let b=s.nextElementSibling;if(!b?.classList.contains('choose8')){b=document.createElement('button');b.type='button';b.className='choose8 line-btn';b.setAttribute('aria-haspopup','dialog');if(s.id)b.id='choice8-'+s.id;s.hidden=true;s.after(b);b.onclick=()=>searchChoice8(b,s);s.addEventListener('change',()=>choiceButton8(b,s))}choiceButton8(b,s);if(b.closest('.task95-toolbar'))b.setAttribute('aria-expanded','false')}}
const choiceAvatar=(s,n,id)=>['uid','taskuid','person','owner'].includes(s.dataset.f||s.name||s.id)&&id&&Number.isSafeInteger(+id)&&+id>0?avatar(n.trim(),id):''
const hue=s=>[...String(s)].reduce((a,c)=>(a*31+c.charCodeAt(0))%360,7)
const avatar=(n,id)=>{const p=id==null?null:(String(me?.id)===String(id)?me:me?.role==='guest'?null:people.find(x=>String(x.id)===String(id))),v=p?.avatar;n=String(n??'');return `<span class="avatar" style="--h:${hue(n)}" title="${esc(n)}">${v&&/^[a-f0-9]{24}$/.test(v)&&Number.isSafeInteger(+id)?`${esc(n?.trim()[0]||"؟")}<img class="avatar-photo" src="/avatar?id=${+id}&v=${v}" alt="">`:esc(n?.trim()[0]||'؟')}</span>` }

window.SimbaUserAvatar={render:avatar,node(name,id){const t=document.createElement('template');t.innerHTML=avatar(name,id);return t.content.firstElementChild}};

/* تاریخ */
const isoDay=d=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tehran'}).format(d)
const today=()=>isoDay(new Date()),tehranDay=t=>isoDay(new Date(t*1000)),date=d=>new Date(d+'T12:00:00Z')
const fa=(d,o={day:'numeric',month:'long'})=>date(d).toLocaleDateString('fa-IR',{...o,timeZone:'UTC'})
const shift=(d,i)=>new Date(+date(d)+864e5*i).toISOString().slice(0,10),diff=(a,b)=>Math.round((date(a)-date(b))/864e5)
const jd=d=>+date(d).toLocaleDateString('en-US-u-ca-persian',{day:'numeric',timeZone:'UTC'})
const WD=['شنبه','یکشنبه','دوشنبه','سه‌شنبه','چهارشنبه','پنجشنبه','جمعه'],wk=d=>(date(d).getUTCDay()+1)%7
const longDay=d=>`${WD[wk(d)]} ${fa(d)}`
const near=d=>{const n=diff(d,today());return n===0?'امروز':n===1?'فردا':n===-1?'دیروز':n<0?num(-n)+' روز گذشته':n<7?WD[wk(d)]:fa(d)}
const clock=t=>new Date(t*1000).toLocaleTimeString('fa-IR',{hour:'2-digit',minute:'2-digit',hourCycle:'h23',timeZone:'Asia/Tehran'})
const stamp=t=>near(tehranDay(t))+'، '+clock(t)

/* ========== وضعیت برنامه ========== */
const ROLES={owner:'مالک',admin:'مدیر',manager:'سرپرست',member:'عضو',viewer:'مشاهده‌گر',guest:'مهمان'}
const RIGHTS={owner:'مدیریت کامل تیم، مدیران و اتصال ربات',admin:'مدیریت اعضای عادی و همهٔ محتوا',manager:'افزودن، ویرایش و حذف محتوا',member:'ایجاد و ویرایش محتوا، بدون حذف',viewer:'فقط مشاهدهٔ محتوا',guest:'فقط مشاهدهٔ وظایف ارجاع‌شده به خودش'}
const PAGES={reports:["گزارش‌ها","board"],disk:['فضای ذخیره‌سازی','disk'],home:['پیشخوان','sun'],projects:['پروژه‌ها','folder'],project:['پروژه','folder'],tasks:['کارها','board'],calendar:['تقویم','calendar'],sheets:['کاربرگ‌ها','table'],docs:['اسناد','doc'],alerts:['اعلان‌ها','bell'],chat:['دستیار','chat'],team:['تیم','users'],prefs:['تنظیمات','settings']}
const STATES=['برای انجام','در حال انجام','انجام شده'],LEVELS=['عادی','مهم','فوری']
const TYPES={text:'متن (تشخیص خودکار)',number:'عدد',url:'پیوند'} // فقط همین سه قالب را سرور می‌پذیرد
let me,people=[],projects=[],db,base,rev,write,del,manage,page='home',feed={notes:[],chat:[],pending:[],menu:[]}
let boardOrder='due',taskViewRows=[],taskViewFilter={active:false}
let lastUid=0,pending=[],flushing=false,down=false,later=false,toastTimer,tick=0
const S={project:'',hubId:'',hubMine:false,docProject:'',sheetProject:'',view:matchMedia('(max-width:820px)').matches?'list':'board',quick:'all',owner:'',q:'',day:today(),week:today(),peek:'',sheet:'',sort:{},cell:null,cq:'',rows:200,doc:'',edit:false,note:'new',tab:'look',ctx:{},just:''}
const allowed=k=>PAGES[k]&&(!window.SimbaDelegation?.active()||!['prefs','disk'].includes(k))&&(k!=='disk'||me.role==='owner')&&!(me.role==='guest'&&['projects','project','sheets','docs','team','reports'].includes(k))&&(k!=='project'||!!project(S.hubId))
const find=(d,k,id)=>d[k].find(x=>x.id===id),task=id=>find(db,'tasks',id)
const project=id=>projects.find(p=>String(p.id)===String(id||'')),projectList=()=>[['','بدون پروژه'],...projects.map(p=>[p.id,projectChoice(p)])]
const projectMatch=(item,filter)=>!filter||String(item?.project||'-')===String(filter)
// Workbook navigation is scoped independently of the workbook's own record views.
const wbScopeOf=x=>String(x?.project||'-')
const wbScopeKnown=id=>id==='-'||!!project(id)
const wbScopeLabel=id=>id==='-'?'بدون پروژه':project(id)?.title||'پروژه در دسترس نیست'
let wbScopeUid=null
function wbRestoreScope(){
 if(!me||wbScopeUid===me.id)return
 wbScopeUid=me.id;S.wbViewOpen=false;S.wbPickerQuery='';S.sheetMode='project';S.sheetProject='';S.sheet=''
 try{const v=JSON.parse(sessionStorage.getItem('simba-workbook-scope-'+me.id)||'null');if(v){S.sheetMode=v.mode==='all'?'all':'project';S.sheetProject=wbScopeKnown(String(v.project))?String(v.project):'';S.sheet=find(db,'sheets',v.sheet)?.id||''}}catch{}
}
function wbRememberScope(){
 if(!me)return
 try{sessionStorage.setItem('simba-workbook-scope-'+me.id,JSON.stringify({mode:S.sheetMode==='all'?'all':'project',project:S.sheetProject,sheet:S.sheet}))}catch{}
}
function wbNormalizeScope(){
 wbRestoreScope();const current=find(db,'sheets',S.sheet)
 if(S.sheetMode==='all'){S.sheetProject='';return}
 {
  S.sheetMode='project'
  if(!wbScopeKnown(S.sheetProject))S.sheetProject=current&&wbScopeKnown(wbScopeOf(current))?wbScopeOf(current):db.sheets.map(wbScopeOf).find(id=>id!=='-'&&wbScopeKnown(id))||(db.sheets.some(x=>wbScopeOf(x)==='-')?'-':String(projects[0]?.id||'-'))
 }
}
const wbVisibleSheets=()=>S.sheetMode==='all'?db.sheets:db.sheets.filter(x=>projectMatch(x,S.sheetProject))
function wbSelectScope(id='-',selection=''){
 S.sheetMode='project';S.sheetProject=wbScopeKnown(String(id))?String(id):'-';S.sheet=selection;S.record=null;S.cell=null;S.cq='';S.rows=200
}
function wbOpenSelection(x){
 if(!x)return
 const scope=wbScopeOf(x)
 if(wbScopeKnown(scope))wbSelectScope(scope,x.id)
 else{S.sheetMode='all';S.sheet=x.id;S.record=null;S.cell=null;S.cq='';S.rows=200}
}
function wbCanNavigate(){
 if(page==='sheets'&&window.SimbaWorkbook?.active()){toast('پس از پایان ویرایش یا ذخیره کاربرگ، نما را تغییر دهید.',null,true);return false}
 return true
}
function wbFilterChooser(){
 const list=$('#sheet-workbook-list'),query=$('#sheet-workbook-search')?.value||'';if(!list)return
 let any=false
 for(const group of list.querySelectorAll('[data-wb-group]')){let show=false
  for(const node of group.querySelectorAll('[data-wb-node]')){
   const entry=node.querySelector('[data-wb-entry]');const base=choiceMatch8(entry?.dataset.wbQuery||'',query)
   let child=false;for(const view of node.querySelectorAll('[data-wb-tree-view]')){const match=base||choiceMatch8(view.textContent||'',query);view.hidden=!match;child||=match}
   node.hidden=!(base||child);show||=!node.hidden
  }group.hidden=!show;any||=show
 }const empty=list.querySelector('[data-wb-empty]');if(empty)empty.hidden=any
}
function wbReleaseDeepLink(){if(location.hash.startsWith('#workbook='))try{history.replaceState(null,'','#sheets')}catch{}}
function wbSetPicker(open,focus=false){
 S.wbViewOpen=!!open;const tree=$('#wb-tree-holder'),layout=$('#wb-layout'),toggle=$('[data-act=wbtreetoggle]');if(!tree||!layout)return
 tree.hidden=!open;layout.classList.toggle('wb-tree-open',!!open);toggle?.setAttribute('aria-expanded',String(!!open))
 if(!open){S.wbPickerQuery='';const field=$('#sheet-workbook-search');if(field)field.value='';wbFilterChooser()}
 if(focus)(open?$('#sheet-workbook-search'):toggle)?.focus({preventScroll:true})
}
function wbClosePicker(focus=false){wbSetPicker(false,focus)}
document.addEventListener('input',e=>{if(e.target.id==='sheet-workbook-search'){S.wbPickerQuery=e.target.value;wbFilterChooser()}})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&page==='sheets'&&S.wbViewOpen&&e.target.closest?.('#wb-tree-holder')&&!document.querySelector('dialog[open]')){e.preventDefault();e.stopPropagation();wbClosePicker(true)}},true)


const preferredProject=kind=>{const id=page==='project'?S.hubId:page===kind?({tasks:S.project,docs:S.docProject,sheets:S.sheetProject})[kind]:'';return project(id)?String(id):''}
const projectFilterOptions=()=>[['','همهٔ پروژه‌ها'],['-','بدون پروژه'],...projects.map(p=>[p.id,projectChoice(p)])]
const projectContentFilter=(id,value)=>projects.length?'<div class="project-content-filter"><select id="'+esc(id)+'" aria-label="فیلتر پروژه">'+opts(projectFilterOptions(),value)+'</select></div>':''
const projectReminderCache=new Map()
const hubReminderKey=id=>String(me?.id??'')+':'+String(id)
function hubReminderState(id){return projectReminderCache.get(hubReminderKey(id))}
async function loadProjectReminders(id,force=false){
 if(!me||!project(id)||me.role==='guest')return
 id=String(id);const uid=me.id,key=hubReminderKey(id),prior=projectReminderCache.get(key)
 if(prior?.loading){if(force){await prior.promise;return loadProjectReminders(id,true)}return prior.promise}
 if(prior&&!force)return
 const entry={rows:prior?.rows||[],loading:true,error:''};projectReminderCache.set(key,entry)
 entry.promise=(async()=>{try{const result=await api('/project-reminders?id='+encodeURIComponent(id));if(result.error)throw Error(result.error);if(!Array.isArray(result.rows))throw Error('پاسخ یادآوری‌ها معتبر نبود.');entry.rows=result.rows.filter(x=>String(x.project)===id).sort((a,b)=>a.ts-b.ts)}catch(err){entry.error=err.message||'دریافت یادآوری‌ها ناموفق بود.'}finally{entry.loading=false;if(me?.id===uid&&page==='project'&&S.hubId===id&&project(id))render()}})()
 return entry.promise
}
function openProject(id,push=true){if(!me||me.role==='guest'||!project(id))return;const next=String(id);if(S.hubId!==next){S.hubMine=false;S.hubView='all';S.hub108Query=''}S.hubId=next;go('project',push)}

// گام‌ها در فیلد متنی steps، هر مورد یک خط؛ مورد انجام‌شده با [x] شروع می‌شود
const steps=t=>(t.steps||'').split('\n').filter(l=>l.trim()).map(l=>{const m=l.match(/^\[(x| )\] ?(.*)/);return{t:m?m[2]:l,d:m?.[1]==='x'}})
const packSteps=a=>a.map(c=>(c.d?'[x] ':'')+c.t).join('\n')
const ownerOf=t=>people.find(p=>p.id===t.uid)?.name||t.owner||''
const active=()=>people.filter(p=>p.active)
const late=t=>t.due&&t.due<today()&&t.state!==2
const byDue=(a,b)=>(a.due||'9')<(b.due||'9')?-1:(a.due||'9')>(b.due||'9')?1:b.level-a.level

const FONT_OPTIONS=[['vazir','وزیرمتن'],['estedad','استعداد'],['pinar','پینار'],['sahel','ساحل'],['shabnam','شبنم'],['noto','نوتو'],['system','قلم دستگاه'],['iranyekanx','ایران یکان X'],['dana','دانا'],['iransans','ایران سنس']]
const FONT_ROLES=['font','font_heading','font_controls']
const fontAllowed=()=>FONT_OPTIONS.filter(([id])=>(me.available_fonts||FONT_OPTIONS.slice(0,7).map(x=>x[0])).includes(id))
const fontFace=id=>fontAllowed().some(([v])=>v===id)?(id==='system'?'system-ui':id):'vazir'
const fontSaved=()=>({font:me.font||'vazir',font_heading:me.font_heading||'',font_controls:me.font_controls||''})
let fontDraft=null,fontSaving=false
function ensureFontDraft(){if(fontDraft?.uid!==me.id)fontDraft={uid:me.id,...fontSaved()};return fontDraft}
function fontChanged(){const d=ensureFontDraft(),saved=fontSaved();return FONT_ROLES.some(k=>d[k]!==saved[k])}
function fontRoleTokens(el,p){const body=fontFace(p.font);el.style.setProperty('--font',body);el.style.setProperty('--font-heading',p.font_heading?fontFace(p.font_heading):body);el.style.setProperty('--font-controls',p.font_controls?fontFace(p.font_controls):body)}
function refreshFontSample(){const d=ensureFontDraft(),e=document.getElementById('font-preview');if(e)fontRoleTokens(e,d);const b=document.getElementById('font-save');if(b)b.disabled=fontSaving||!fontChanged();const status=document.getElementById('font-change-status');if(status)status.textContent=fontChanged()?'تغییرات هنوز ذخیره نشده‌اند.':'تنظیمات فعلی ذخیره شده‌اند.'}
function typographyPanel(){
 const d=ensureFontDraft(),fonts=fontAllowed(),roles=[['font','قلم بدنه','متن‌ها، توضیحات و داده‌ها'],['font_heading','قلم عنوان‌ها','عنوان صفحه، کارت و پنجره'],['font_controls','قلم کنترل‌ها','دکمه، برچسب فیلد، منو و ورودی']]
 const selectRole=([k,title,desc])=>`<label class="font-role" for="font-role-${k}"><span><strong>${title}</strong><small>${desc}</small></span><select id="font-role-${k}" data-font-role="${k}">${opts(k==='font'?fonts:[['','همان قلم بدنه'],...fonts],d[k])}</select></label>`
 const body=fontFace(d.font),head=d.font_heading?fontFace(d.font_heading):body,control=d.font_controls?fontFace(d.font_controls):body
 return `<section class="font-settings" aria-labelledby="font-settings-heading"><header><h2 id="font-settings-heading">قلم و نوشتار</h2><p class="muted">قلم هر بخش را مستقل انتخاب کنید؛ ابتدا پیش‌نمایش ببینید و سپس ذخیره کنید.</p></header><div class="font-role-grid">${roles.map(selectRole).join('')}</div><div id="font-preview" class="font-preview" style="--font:${body};--font-heading:${head};--font-controls:${control}"><small>پیش‌نمایش</small><h3>جلسه تیم محصول · ۱۴۰۵</h3><p>پیشرفت کارها و وظایف هفته را در سیمبا مرور کنید.</p><div class="font-example"><span class="font-example-input">نام پروژه <span dir="ltr">Simba 24</span></span><span class="font-example-button">مشاهده کارها</span></div></div><footer><span id="font-change-status" role="status">${fontChanged()?'تغییرات هنوز ذخیره نشده‌اند.':'تنظیمات فعلی ذخیره شده‌اند.'}</span><div class="line"><button type="button" class="line-btn" data-act="fontreset">پیش‌فرض</button><button type="button" class="line-btn" data-act="fontcancel">انصراف</button><button type="button" class="primary" data-act="fontapply" id="font-save" ${fontChanged()&&!fontSaving?'':'disabled'}>ذخیره قلم‌ها</button></div></footer></section>`
}
async function applyTypography(){if(fontSaving||!fontChanged())return;const d=ensureFontDraft(),uid=me.id,data=Object.fromEntries(FONT_ROLES.map(k=>[k,d[k]]));fontSaving=true;refreshFontSample();try{await api('/prefs',data);if(me?.id!==uid)return;Object.assign(me,data);fontDraft={uid,...data};theme();render(true);toast('قلم‌ها ذخیره شدند.')}catch(e){if(me?.id===uid)fail(e)}finally{fontSaving=false;if(me?.id===uid)refreshFontSample()}}
const systemDark=matchMedia('(prefers-color-scheme: dark)')
function theme(){
 const accent=['amber','iris','teal','sea','blue','rose'].includes(me.accent)?me.accent:'rose';
 window.SimbaBoot?.theme(me.theme,accent);const h=document.documentElement;h.classList.toggle('dark',me.theme==='dark'||me.theme==='system'&&systemDark.matches)
 fontRoleTokens(h,fontSaved());h.style.fontSize=me.size+'px';h.dataset.accent=accent
 if(!window.SimbaBoot?.pending())$('meta[name=theme-color]').content=getComputedStyle(h).getPropertyValue('--bg').trim()
}
systemDark.onchange=()=>me&&theme()

function toast(text,undo,bad){
 const e=$('#toast');e.setAttribute('role',bad?'alert':'status');e.setAttribute('aria-live',bad?'assertive':'polite');e.className=bad?'bad':'';e.innerHTML=`<span>${esc(text)}</span>${undo?'<button type="button">برگرداندن</button>':''}`
 e.hidden=false;if(undo)$('button',e).onclick=()=>{e.hidden=true;undo()}
 clearTimeout(toastTimer);toastTimer=setTimeout(()=>e.hidden=true,undo||bad?7000:2800)
}
function fail(e){const box=modal.open?$('.error',modal):$('.auth .error');if(box)box.textContent=e.message;else toast(e.message||String(e),null,true)}

/* ========== ارتباط با سرور ========== */
function knownSession(){try{return sessionStorage.getItem('simba-session-active')==='1'}catch{return false}}
function markSession(active){try{if(active)sessionStorage.setItem('simba-session-active','1');else sessionStorage.removeItem('simba-session-active')}catch{}}
async function api(url,data,method='POST'){
 let r
 try{r=await fetch(url,data===undefined?{}:{method,headers:{'Content-Type':'application/json','If-Match':String(rev)},body:JSON.stringify(data)})}
 catch{throw Object.assign(Error('ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کنید.'),{status:0})}
 if(r.ok)return r.json()
 const text={401:url==='/login'?'نام کاربری یا رمز صحیح نیست.':'نشست شما تمام شده است. دوباره وارد شوید.',403:'مجوز این کار را ندارید یا رمز قبلی اشتباه است.',400:url==='/state'&&projects.some(p=>p.restricted)?'ثبت نشد. در پروژهٔ خصوصی، مسئول باید عضو پروژه باشد و سند یا کاربرگ مرتبط هم در همان پروژه باشد.':'',409:url==='/project'?'پروژه‌ای با این نام وجود دارد.':url==='/team'?'این نام کاربری تکراری است یا عضو در یک پروژهٔ خصوصی کار دارد.':'اطلاعات هم‌زمان تغییر کرد. دوباره تلاش کنید.',410:'این لینک منقضی یا استفاده شده است.',413:'حجم اطلاعات بیش از حد مجاز است.',429:'یک دقیقهٔ دیگر دوباره تلاش کنید.',502:'ارتباط با بله برقرار نشد. توکن ربات را بررسی کنید.'}[r.status]||'ثبت نشد. مقدارهای واردشده را بررسی کنید.'
 if(r.status===401&&url!=='/login'){const expired=!!me||knownSession();markSession(false);clearDevice();login(expired?text:'')}
 const detail=r.status===409&&url.startsWith('/api/v1/tasks/')?(await r.json().catch(()=>null))?.error:null;throw Object.assign(Error(text),{status:r.status,detail:typeof detail==='string'?detail:null})
}
const rebuild=()=>{db=structuredClone(base);for(const p of pending)p(db)}
let entityVersions=new Map(),deletedVersions=new Map()
let displayCodes={projects:{},docs:{},sheets:{}}
const readDisplayCode=(group,id)=>{const map=displayCodes[group]||{};return Object.hasOwn(map,String(id||''))?String(map[id]||''):''}
const projectCode=id=>readDisplayCode('projects',id)
const entityCode=(kind,id)=>readDisplayCode(kind,id)
const codeChip=code=>code?'<bdi class="entity-code-chip" dir="ltr">'+esc(code)+'</bdi>':''
const projectChoice=p=>p.title+(projectCode(p.id)?' · '+projectCode(p.id):'')
async function pull(){
 const d=await api('/state?compact=1');if(me&&me.id===d.me.id&&d.rev<rev)return false
 const fresh=d.rev!==rev;if(lastUid&&lastUid!==d.me.id){S.project108Query='';S.project108View='map';S.hub108Query='';S.projectMap='';taskFilterReset116();S.q='';S.uxTools=false;pending=[];homeCal={key:'',seq:homeCal.seq+1,rows:[],notes:[],holidays:[]};S.homeAll=false;S.homeQuick101=false;S.homeFoldOpen={};S.homeOverdueOpen=false;S.homeAgendaMore='';S.homeDay=S.week=today();projectReminderCache.clear();dkReset();uxGroups=null;uxOwner=null;S.teamFilters={};S.peopleOpen=S.showCrew=S.showWeek=S.uxDates=false;S.uxTools=undefined;S.uxBaseFilters=false;S.hubView='all';S.hubId='';S.hubMine=false;S.docProject='';S.sheetProject=''}
 if(lastUid!==d.me.id)deletedVersions.clear()
 lastUid=d.me.id
 entityVersions=new Map(d.value.tasks.map((t,i)=>[t.id,d.taskVersions?.[i]??d.versions?.[t.id]]))
 displayCodes={projects:d.projectCodes||{},docs:d.entityCodes?.docs||{},sheets:d.entityCodes?.sheets||{}}
 ;({me,people,rev}=d);markSession(true);base=d.value;const oldProjectIds=projects.map(x=>String(x.id)).sort().join(',');projects=d.projects||[];if(oldProjectIds!==projects.map(x=>String(x.id)).sort().join(',')){DK.cache.clear();DK.results=[]}rebuild()
 for(const k of ['docProject','sheetProject'])if(S[k]&&S[k]!=='-'&&!project(S[k]))S[k]=''
 manage=['owner','admin'].includes(me.role);del=manage||me.role==='manager';write=del||me.role==='member'
 return fresh
}
// هر تغییر فوراً نمایش داده می‌شود؛ در صورت تداخل، روی نسخهٔ تازه دوباره اعمال می‌شود
function commit(mut,msg,undo){
 if(mut(db)===false)return
 pending.push(mut);render();if(msg)toast(msg,undo);flush()
}
function delta(a,b){
 const changes=[]
 for(const k of ['tasks','sheets','docs']){
  if(a[k].length!==b[k].length)return b
  for(let i=0;i<b[k].length;i++){
   const prev=a[k][i],value=b[k][i],id=value.id
   if(prev.id!==id)return b
   if(JSON.stringify(prev)===JSON.stringify(value))continue
   if(k==='sheets'&&prev.rows.length===value.rows.length&&JSON.stringify({...prev,rows:null})===JSON.stringify({...value,rows:null})){
    const cells=[]
    value.rows.forEach((row,y)=>row.forEach((v,x)=>{if(prev.rows[y][x]!==v)cells.push([y,x,v])}))
    changes.push({kind:k,id,cells})
   }else changes.push({kind:k,id,value})
  }
 }
 return changes.length&&changes.length<=500?{changes}:b
}
function taskCommand(a,b){
 const incoming=new Map(b.tasks.map(t=>[t.id,t]))
 const previous=new Map(a.tasks.map(t=>[t.id,t]))
 const changes=[...new Set([...incoming.keys(),...previous.keys()])].filter(id=>JSON.stringify(incoming.get(id))!==JSON.stringify(previous.get(id)))
 if(changes.length!==1||JSON.stringify(a.docs)!==JSON.stringify(b.docs)||JSON.stringify(a.sheets)!==JSON.stringify(b.sheets))return
 const id=changes[0],old=previous.get(id),item=incoming.get(id)
 const order=b.tasks.filter(v=>v.id!==id);if(a.tasks.filter(t=>t.id!==id).some((t,i)=>t.id!==order[i]?.id))return
 if(old&&item&&a.tasks.indexOf(old)!==b.tasks.indexOf(item))return
 const action=!item?'delete':old?'patch':deletedVersions.has(id)?'restore':'create'
 const version=action==='create'?0:action==='restore'?deletedVersions.get(id):entityVersions.get(id)
 if(!Number.isInteger(version))return
 const patch={}
 if(item&&action!=='restore')for(const [k,v] of Object.entries(item)){
  if(k!=='id'&&JSON.stringify(v)!==JSON.stringify(old?.[k]))patch[k]=v
 }
 if(Object.keys(patch).some(k=>!['title','owner','uid','level','state','due','body','sheet','doc','project','tags','steps','remind','notifyBefore'].includes(k)))return
 if(old&&item&&Object.keys(old).some(k=>!(k in item)))return
 return {id,request:{action,version,patch,key:crypto.randomUUID()}}
}
function showUnsent(command){
 const dialog=document.createElement('dialog'),title=document.createElement('h3'),area=document.createElement('textarea'),close=document.createElement('button')
 title.textContent='تغییر هم‌زمان یا محدودیت گردش کار'
 const hint=document.createElement('p')
 hint.textContent='نسخهٔ فعلی حفظ شد. متن تغییر ذخیره‌نشده را می‌توانید کپی کنید.'
 area.readOnly=true;area.rows=6;area.dir='auto';area.value=JSON.stringify(command.request.patch,null,2)
 close.textContent='بستن';close.onclick=()=>dialog.close()
 dialog.append(title,hint,area,close);document.body.append(dialog)
 dialog.onclose=()=>dialog.remove();dialog.showModal()
}
async function flush(){
 if(flushing||!pending.length)return
 flushing=true;let tries=0
 try{
  while(pending.length){
   const next=structuredClone(base)
   try{
    let reload=false
    const op=pending[0]
    if(op(next)!==false){
     const cmd=op.arc??=taskCommand(base,next)
     const r=cmd?await api('/api/v1/tasks/'+cmd.id,cmd.request):await api('/state',{...delta(base,next),compact:true},'PUT')
     reload=!cmd||r.replayed||r.rev!==rev+1||r.action==='restore'
     if(cmd){
      entityVersions.set(cmd.id,r.version)
      if(r.action==='delete')deletedVersions.set(cmd.id,r.version);else deletedVersions.delete(cmd.id)
     }
     if(r.warnings?.length)toast('این کار وابستگی تکمیل‌نشده دارد.',null,true)
     base=next;rev=Math.max(rev,r.rev)
     if(op.cycleId&&!r.replayed&&find(next,'tasks',op.cycleId)?.state===2)window.SimbaDecor3D?.celebrate(op.cycleId)
    }
    pending.shift();tries=0
    // قاعدهٔ «ارتقای اولویت» روی سرور اجرا می‌شود؛ نتیجه‌اش را قبل از ذخیرهٔ بعدی می‌گیریم
    if(reload||projects.some(p=>p.promote))try{await pull();render()}catch{}
   }catch(e){
    if(e.status===409){
     const failed=pending.shift()
     await pull();render()
     if(failed.cycleId)toast(e.detail||'تغییر وضعیت ذخیره نشد؛ گردش کار یا وابستگی‌ها را در جزئیات کار بررسی کنید.',null,true);else if(failed.arc)showUnsent(failed.arc);else toast(e.message,null,true)
     continue
    }
    if(e.status===0){toast('ذخیره نشد؛ با برقراری اتصال دوباره ارسال می‌شود.',null,true);setTimeout(flush,6000);return}
    if(e.status===401)return
    pending.shift();rebuild();render();toast(e.message,null,true)
   }
  }
  rebuild();remember()
 }catch(e){setTimeout(flush,6000)}finally{flushing=false}
}
addEventListener('beforeunload',e=>{if(pending.length)e.preventDefault()})
let chatPages={uid:null,expanded:false,more:false,loading:false,error:false};
const chatIds=rows=>rows.filter(x=>Number.isSafeInteger(x.id)&&x.id>0);
function mergeChatRows(rows){const byId=new Map();for(const x of chatIds(rows))byId.set(x.id,x);return [...byId.values()].sort((a,b)=>a.id-b.id)}
function chatFeed(f){if(chatPages.uid!==me?.id||feed.guard_epoch!==f.guard_epoch||!!feed.restricted!==!!f.restricted)chatPages={uid:me?.id,expanded:false,more:false,loading:false,error:false};const recent=chatIds(f.chat||[]);if(chatPages.expanded){const cutoff=recent[0]?.id??Infinity;const older=chatIds(feed.chat||[]).filter(x=>x.id<cutoff&&!x.ephemeral);f.chat=mergeChatRows([...older,...recent])}else chatPages.more=!!f.chat_more;return f}
const chat115VisibleTop=h=>h.getBoundingClientRect().top+(parseFloat(getComputedStyle(h).scrollPaddingTop)||0);
function chat115FocusSnapshot(h){const el=document.activeElement,msg=el?.closest?.('.msg[data-msg-id]');if(!h||!msg||!h.contains(msg))return null;const selector=el===msg?'':el.matches('.voice-play')?'.voice-play':el.matches('.voice-seek')?'.voice-seek':el.matches('summary')?'summary':el.dataset.act?'[data-act="'+CSS.escape(el.dataset.act)+'"]':'';return {id:msg.dataset.msgId,selector}}
function chat115AlignFocus(h,el){if(!h||!el?.isConnected||!h.contains(el)||document.activeElement!==el)return;const delta=chat115VisibleTop(h)-el.getBoundingClientRect().top;if(delta>0)h.scrollTo({top:Math.max(0,h.scrollTop-delta-4),behavior:'instant'})}
function chat115RestoreFocus(h,snap){if(!h||!snap)return;const current=document.activeElement;if(current&&current!==document.body&&current.isConnected&&!h.contains(current))return;const msg=h.querySelector('[data-msg-id="'+CSS.escape(snap.id)+'"]'),el=(snap.selector&&msg?.querySelector(snap.selector))||msg;if(!el)return;el.focus({preventScroll:true});chat115AlignFocus(h,el);requestAnimationFrame(()=>chat115AlignFocus(h,el))}
function chatAnchor(h){if(!h)return null;const top=chat115VisibleTop(h),el=[...h.querySelectorAll('[data-msg-id]')].find(x=>x.getBoundingClientRect().bottom>=top);return {id:el?.dataset.msgId,offset:el?el.getBoundingClientRect().top-top:0,top:h.scrollTop,stick:h.scrollHeight-h.scrollTop-h.clientHeight<80}}
function restoreChat(h,a){if(!h||!a)return;if(a.stick){h.scrollTop=h.scrollHeight;return}const el=a.id?h.querySelector('[data-msg-id="'+CSS.escape(a.id)+'"]'):null;if(el)h.scrollTop+=el.getBoundingClientRect().top-chat115VisibleTop(h)-a.offset;else h.scrollTop=a.top}
async function loadOlderChat(){if(!me||page!=='chat'||!chatPages.more||chatPages.loading)return;const before=chatIds(feed.chat||[])[0]?.id;if(!before)return;const uid=me.id,state=chatPages;state.expanded=true;state.loading=true;state.error=false;live(true);try{const p=await api('/chat-history?before='+encodeURIComponent(before));if(chatPages!==state||me?.id!==uid)return;feed.chat=mergeChatRows([...(p.messages||[]),...feed.chat]);state.more=!!p.has_more}catch(e){state.error=true}finally{state.loading=false;if(chatPages===state&&page==='chat')live(true)}}
function chatHints(){return (Array.isArray(feed.menu)?feed.menu.flat():[]).filter(x=>typeof x==='string').map(x=>btn('say:'+x,esc(x))).join('')}
let bootRouteTasks=null;function trackBoot(p){if(bootRouteTasks&&p?.then)bootRouteTasks.push(p);return p}
async function load(){
 const startup=window.SimbaBoot?.pending();
 await window.SimbaDelegation.ready();await pull();if(!SimbaDelegation.active()&&await drafts(me.id))await pull()
 theme();remember();if(!SimbaDelegation.active()&&readLocal('simba-push')===me.id)await SimbaOffline.pushOwner(me.id).catch(()=>{});feed=chatFeed(await api('/feed'))
 const deepMember=location.hash.match(/^#member=([a-zA-Z0-9_-]{1,64})$/);if(deepMember&&allowed('team')){const p=people.find(x=>String(x.id)===deepMember[1]);if(p){page='team';S.q=p.name||p.username||''}}
 const deepProject=location.hash.match(/^#project=([a-zA-Z0-9_-]{1,64})$/)
 if(deepProject){if(me.role!=='guest'&&project(deepProject[1])){page='project';S.hubId=String(deepProject[1]);S.hubMine=false}else{page=me.role==='guest'?'home':'projects';S.hubId='';history.replaceState(null,'','#'+page)}}
 wbRestoreScope();const deepWorkbook=location.hash.match(/^#workbook=([a-zA-Z0-9_-]{1,64})(?:&row=([a-zA-Z0-9_-]{1,64}))?$/)
 if(deepWorkbook&&find(db,'sheets',deepWorkbook[1])){page='sheets';wbOpenSelection(find(db,'sheets',deepWorkbook[1]));S.record=deepWorkbook[2]||null}
 const deepDoc=location.hash.match(/^#document=([a-zA-Z0-9_-]{1,64})(?:&block=([a-zA-Z0-9_-]{1,64}))?$/)
 if(deepDoc&&find(db,'docs',deepDoc[1])){page='docs';DK.mode='project';S.docProject=dkScopeFor(find(db,'docs',deepDoc[1]));DK.lastProject=S.docProject;S.doc=deepDoc[1];DK.folder='';DK.pendingBlock=deepDoc[2]||''}
 const deepNotification=location.hash.match(/^#notification=([0-9]+)$/);if(deepNotification&&allowed('alerts'))page='alerts';
 const deepMeeting=location.hash.match(/^#meeting=([a-f0-9]{32}:\d{4}-\d{2}-\d{2})$/);if(deepMeeting&&allowed('calendar'))page='calendar';
 if(!allowed(page))page='home'
 if(startup){if(!window.SimbaBoot.pending()||!me)return;if(page==='docs')await loadDocTree(false,false);if(!window.SimbaBoot.pending()||!me)return;bootRouteTasks=[]}
 shell();render(true);
 if(startup){const waits=bootRouteTasks;bootRouteTasks=null;await Promise.allSettled(waits);if(!window.SimbaBoot.pending()||!me)return;window.SimbaBoot.done()}
 flush();if(deepMeeting&&page==='calendar')window.SimbaCalendar?.open(deepMeeting[1]);if(deepNotification&&page==='alerts')window.SimbaNotifications?.openEvent(deepNotification[1]);
 if(/^#alert=[0-9]+$/.test(location.hash))openAlert(location.hash.slice(7))
 const deep=location.hash.match(/^#task=([a-zA-Z0-9_-]{1,64})$/)
 if(deep){if(task(deep[1]))openPeek(deep[1]);else toast('این کار در دسترس نیست.',null,true)}
 window.SimbaReleaseGuide?.onReady?.(me?.id);
}
async function poll(){
 if(!me||document.hidden)return
 const f=await api('/feed');if(!me)return
 const notesChanged=JSON.stringify(f.notes)!==JSON.stringify(feed.notes)
 const menuChanged=JSON.stringify(f.menu)!==JSON.stringify(feed.menu),linked=f.linked!==feed.linked,dates=JSON.stringify(f.pending)!==JSON.stringify(feed.pending);feed=chatFeed(f)
 if(menuChanged&&page==='chat'&&$('#chat-hints'))$('#chat-hints').innerHTML=chatHints()
 if(linked&&f.linked&&$('#baleLink')){modal.close();toast('حساب بله متصل شد')}
 if(++tick%4===0&&!pending.length&&await pull()){remember();render()}
 else if(linked||dates||notesChanged&&['alerts','home'].includes(page))render()
 live();paintNav();if(page==='home')loadHomeAgenda()
}
let polling8=false
async function refresh8(){
 if(polling8||!me||document.hidden||window.SimbaBoot?.blocked())return
 polling8=true
 try{await poll()}catch{}finally{polling8=false}
}
setInterval(refresh8,4000)
document.addEventListener('visibilitychange',refresh8)
document.addEventListener('visibilitychange',()=>{if(!document.hidden){tick=3;poll().catch(()=>{})}})

/* تغییر وظیفه */
function fix(t,p={}){
 if(t.remind&&(!t.uid||!t.due))t.remind=''
 if(t.remind&&t.state!==2&&(['uid','due','remind'].some(k=>t[k]!==p[k])||p.state===2)&&Date.parse(t.due+'T'+t.remind+':00+03:30')<Date.now())t.remind=''
}
function patch(id,ch,msg,cycle=false){
 const t=task(id);if(!t||!write)return
 const old={remind:t.remind||''};for(const k in ch)old[k]=structuredClone(t[k])
 const expected=t.state;
 const change=d=>{const x=find(d,'tasks',id);if(!x||cycle&&x.state!==expected)return false;const p={...x};Object.assign(x,structuredClone(ch));fix(x,p)}
 if(cycle)change.cycleId=id;
 commit(change,msg,msg&&(()=>patch(id,old,'')))
}
function create(o){
 const t={id:crypto.randomUUID(),body:'',state:0,level:0,due:'',doc:'',sheet:'',project:'',tags:'',steps:'',uid:null,...o}
 t.owner=people.find(p=>p.id===t.uid)?.name||''
 commit(d=>{if(!find(d,'tasks',t.id))d.tasks.unshift(structuredClone(t))},'«'+t.title+'» ثبت شد')
 return t.id
}
function remove(kind,id){
 const rec=structuredClone(find(db,kind,id)),key={docs:'doc',sheets:'sheet'}[kind],links=key?db.tasks.filter(t=>t[key]===id).map(t=>t.id):[]
 if(S.peek===id)closePeek()
 commit(d=>{d[kind]=d[kind].filter(x=>x.id!==id);if(key)for(const t of d.tasks)if(t[key]===id)t[key]=''},'«'+rec.title+'» حذف شد',
  ()=>commit(d=>{if(find(d,kind,id))return false;d[kind].unshift(structuredClone(rec));fix(d[kind][0]);for(const t of d.tasks)if(links.includes(t.id))t[key]=id},'برگردانده شد'))
}

/* ========== چارچوب و رسم ========== */
const brand=`<div class="brand"><span class="mark"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M24 7H12a5 5 0 0 0 0 10h8a4 4 0 0 1 0 8H7"/><path class="d" d="M20 11l3 3 6-7"/></svg></span>سیمبا</div>`
function login(note=''){
 window.SimbaReleaseGuide?.disconnect?.();
 const invite=location.hash.startsWith('#join=');modal.close();closePeek({history:false,focus:false});me=null;displayCodes={projects:{},docs:{},sheets:{}};S.peek='';document.documentElement.classList.remove('ux-peek-modal')
 root.innerHTML=`<div class="login"><div class="auth">${brand}<form id="auth" class="stack"><h1>${invite?'رمز حسابتان را بسازید':'ورود به فضای کار'}</h1>${note?`<p class="muted">${esc(note)}</p>`:''}${invite?'':field('نام کاربری','username','','required dir="ltr" autocomplete="username" autocapitalize="none"')}${field('رمز عبور','password','',`type="password" dir="ltr" minlength="12" maxlength="128" required autocomplete="${invite?'new-password':'current-password'}"`)}${invite?'<small>دست‌کم ۱۲ کاراکتر</small>':''}<p class="error" role="alert"></p><button class="primary">${invite?'ساخت رمز و ورود':'ورود'}</button></form></div></div>`
 window.SimbaBoot?.done(false)
}
document.addEventListener('invalid',e=>{const el=e.target;if(!el.matches('#auth input'))return;el.setCustomValidity('');if(el.validity.valueMissing)el.setCustomValidity(el.name==='username'?'نام کاربری را وارد کنید.':'رمز عبور را وارد کنید.');else if(el.validity.tooShort)el.setCustomValidity('رمز عبور باید دست‌کم ۱۲ کاراکتر باشد.')},true)
document.addEventListener('input',e=>{if(e.target.matches('#auth input'))e.target.setCustomValidity('')},true)
const nav=k=>btn('go:'+k,PAGES[k][0],PAGES[k][1],'','data-nav="'+k+'" aria-label="'+esc(PAGES[k][0])+'" title="'+esc(PAGES[k][0])+'"')
const UX_NAV_SECTIONS=[
 ['روز و برنامه‌ریزی',['home','tasks','projects','calendar']],
 ['دانش و داده',['docs','sheets']],
 ['پیگیری و ارتباط',['alerts','chat','reports']],
 ['مدیریت',['team','prefs','disk']]
];
const uxNavLabel={home:'پیشخوان و برنامهٔ روز',tasks:'کارها و نماها',projects:'فضاهای پروژه',calendar:'تقویم و زمان‌بندی',docs:'اسناد و دانش',sheets:'کاربرگ‌ها',alerts:'اعلان‌ها',chat:'دستیار',reports:'گزارش‌ها',team:'اعضای تیم',prefs:'تنظیمات حساب',disk:'فضای ذخیره‌سازی'};
const uxNavAliases={home:'امروز برنامه روز پیشخوان',tasks:'تسک وظیفه کانبان برد',projects:'پروژه فضای کاری',docs:'مستند دانش یادداشت',sheets:'شیت جدول داده',alerts:'اعلان یادآوری پیام',chat:'چت ربات هوش مصنوعی',prefs:'تنظیمات پروفایل حساب'};
function uxProject(){
 if(!me||me.role==='guest')return null;
 const id=page==='project'?S.hubId:page==='tasks'?S.project:page==='docs'?(find(db,'docs',S.doc)?.project||S.docProject):page==='sheets'?(find(db,'sheets',S.sheet)?.project||S.sheetProject):'';
 return id&&project(id)||null;
}
function uxNavGroups(mobile=false){
 return UX_NAV_SECTIONS.map(([title,keys])=>{const list=keys.filter(k=>allowed(k)&&(mobile?k!=='chat':k!=='disk'));if(!list.length)return '';return '<section class="ux-nav-group" aria-label="'+esc(title)+'"><h2>'+esc(title)+'</h2><div>'+list.map(k=>mobile?btn('go:'+k,esc(PAGES[k][0]),PAGES[k][1],'ux-menu-link','data-nav="'+k+'" '+(k===page?'aria-current="page"':'')):nav(k)).join('')+'</div></section>'+(!mobile&&keys.includes('projects')?'<div id="uxCurrentProject" aria-live="polite">'+uxProjectMarkup()+'</div>':'');}).join('');
}
function uxProjectMarkup(compact=false){
 const p=uxProject();if(!p)return '';
 return '<div class="ux-project-context '+(compact?'ux-project-mobile':'')+'"><small>پروژهٔ جاری</small>'+btn('scope:'+p.id,'<bdi dir="auto">'+esc(p.title)+'</bdi>',p.restricted?'lock':'folder','ux-context-link','aria-label="'+esc('باز کردن پروژه '+p.title)+'"')+'</div>';
}
let uxSidebarMode=null;
const uxMedium=matchMedia('(min-width:821px) and (max-width:1100px)');
function uxSidebarApply(){
 const app=$('.app'),toggle=$('[data-act=uxside]');if(!app||!toggle)return;
 const compact=uxSidebarMode===null?uxMedium.matches:uxSidebarMode;app.dataset.sidebar=compact?'rail':'full';toggle.setAttribute('aria-expanded',String(!compact));const label=compact?'باز کردن منوی کناری':'جمع کردن منوی کناری';toggle.setAttribute('aria-label',label);toggle.title=label;toggle.innerHTML=icon(compact?'left':'right');
}
uxMedium.addEventListener('change',uxSidebarApply);
function shell(){
 root.innerHTML=`<div class="app"><aside class="side" aria-label="ناوبری سیمبا"><div class="ux-brand-row">${brand}${ibtn('uxside','جمع کردن منوی کناری','right','ux-side-toggle')}</div>${write?btn('new','کار جدید','plus','primary','aria-label="کار جدید" title="کار جدید"'):''}<button type="button" class="find ux-find" data-act="palette" aria-haspopup="dialog" aria-label="جستجو و فرمان" title="جستجو و فرمان (Ctrl+K)">${icon('search')}<span>جستجو و فرمان</span><kbd dir="ltr">Ctrl K</kbd></button>
 <nav class="ux-nav" aria-label="منوی اصلی">${uxNavGroups()}</nav><div class="gap"></div>
 <button type="button" class="meb" data-act="account" aria-label="تنظیمات حساب" title="تنظیمات حساب">${avatar(me.name,me.id)}<span><bdi dir="auto">${esc(me.name)}</bdi><br><small>${ROLES[me.role]}</small></span></button></aside>
 <main id="ux-main" tabindex="-1">${SimbaDelegation.active()?`<section class="simba-delegate-banner" role="status"><div><strong>ورود نیابتی · ${esc(me.name)}</strong><small>عملیات مجاز حساب جاری با هویت واقعی مالک ثبت می‌شوند؛ تنظیمات امنیتی و اتصال‌ها غیرفعال‌اند.</small></div>${btn('delegateReturn','بازگشت به حساب خودم','right','line-btn')}</section>`:''}<div id="view"></div></main></div><div id="peek-backdrop" hidden aria-hidden="true"></div><aside id="peek" tabindex="-1" aria-label="جزئیات کار"></aside>
 <nav class="dock" aria-label="ناوبری گوشی">${nav('home')}${nav('tasks')}${nav('chat')}${nav('calendar')}${btn('more','بیشتر','more','','aria-haspopup="dialog"')}</nav>`
 uxSidebarApply();paintNav()
}
function uxPaintContext(){
 const c=$('#uxCurrentProject');if(c){const p=uxProject(),key=p?JSON.stringify([p.id,p.title,!!p.restricted]):'';if(c.dataset.key!==key){c.dataset.key=key;c.innerHTML=uxProjectMarkup()}}
 const b=$('.dock [data-act="more"]');if(b){const other=!['home','tasks','chat','calendar'].includes(page);b.classList.toggle('ux-more-current',other);b.setAttribute('aria-label',other?'بیشتر؛ صفحه جاری '+(page==='project'?project(S.hubId)?.title||'پروژه':PAGES[page][0]):'بیشتر')}
}
function uxMore(){
 const p=uxProject();pop('فضای کار',`<div class="ux-more-sheet"><button type="button" class="ux-more-search" data-act="palette">${icon('search')}<span>جستجو در سیمبا و فرمان‌ها</span>${icon('left')}</button>${p?uxProjectMarkup():''}<nav aria-label="همه بخش‌ها">${uxNavGroups(true)}</nav></div>`);
 modal.classList.add('ux-more-modal');paintNav();
}
function paintNav(){
 const n=feed.notes.filter(x=>!x.seen).length
 $$('[data-nav]').forEach(b=>{
  (b.dataset.nav===page||page==='project'&&b.dataset.nav==='projects')?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current')
  if(b.dataset.nav==='alerts'){let c=$('.count',b);if(!c)b.insertAdjacentHTML('beforeend','<span class="count"></span>'),c=$('.count',b);c.textContent=n?num(n):'';b.setAttribute('aria-label',n?'اعلان‌ها، '+num(n)+' اعلان خوانده‌نشده':'اعلان‌ها')}
 })
 uxPaintContext();
 document.title=(n?`(${num(n)}) `:'')+(page==='project'?project(S.hubId)?.title||'پروژه':PAGES[page][0])+' | سیمبا'
}
const typing=(box)=>{const a=document.activeElement;return box?.contains(a)&&a.matches('textarea,select,input:not([type=search]):not([type=checkbox])')}
function keepFocus(box,draw){
 const a=document.activeElement,inside=box.contains(a),key=!inside?'':a.id?'#'+a.id:a.dataset.act?`[data-act="${CSS.escape(a.dataset.act)}"]`:a.dataset.r?`td[data-r="${a.dataset.r}"][data-c="${a.dataset.c}"]`:'',pos=inside&&a.type==='search'?a.selectionStart:null
 draw();if(!key)return
 const b=$(key,box);if(b){b.focus({preventScroll:true});if(pos!==null)b.setSelectionRange(pos,pos)}
}
let uxGroups=null,uxOwner=null
function uxStatus(p){return !p.active?'off':!p.pending?'on':p.expires>Date.now()/1000?'wait':'past'}
document.addEventListener('change',e=>{const k=e.target.dataset.userFilter;if(page==='team'&&['role','status','sort','group','project'].includes(k)){S.teamFilters={...S.teamFilters,[k]:e.target.value};S.peopleOpen=true;render(true);document.querySelector('[data-user-filter="'+k+'"]')?.focus({preventScroll:true})}})
document.addEventListener('toggle',e=>{if(e.target.dataset?.uxState==='people')S.peopleOpen=e.target.open;if(e.target.matches?.('[data-reminders-fold]')){S.remindersOpen=e.target.open;e.target.querySelector('summary')?.setAttribute('aria-expanded',String(e.target.open))};if(e.target.matches?.('.home-agenda-more'))S.homeAgendaMore=e.target.open?S.homeDay||today():'';if(e.target.matches?.('.home-done'))S.homeDoneOpen=e.target.open?S.homeDay||today():'';if(e.target.matches?.('.home-overdue-more'))S.homeOverdueOpen=e.target.open;if(e.target.dataset?.homeFold){S.homeFoldOpen={...(S.homeFoldOpen||{}),[e.target.dataset.homeFold]:e.target.open}}},true)
async function uxDocSaved(id){
 try{
  await pull();remember();const tree=await loadDocTree(true,false);
  if(!me||page!=='docs'||S.doc!==id)return;
  if(tree?.error){
   const canonical=find(db,'docs',id);
   if(canonical)for(const n of tree.nodes||[]){if(n.id===id)n.title=canonical.title;for(const b of n.breadcrumb||[])if(b.id===id)b.title=canonical.title}
   toast('سند ذخیره شد؛ فهرست اسناد کامل به‌روزرسانی نشد.');
  }
  refreshDocChrome();if(DK.panel==='versions')await dkLoadPanel('versions',true,true);
 }catch{if(me&&page==='docs'&&S.doc===id)toast('سند ذخیره شد؛ برای به‌روزرسانی نمایش صفحه را تازه کنید.')}
}
/* Owner-only browser package download; native app exposes only narrow settings/update messages. */
let androidNativePort=null,androidNativeStatus=null,androidStatusTimer=0,androidStatusWaiting=false,androidStatusFailed=false,androidStatusStamp=0;
const androidAppUA=/(?:^|\s)SimbaManAndroid\/[1-9][0-9]*(?:\s|$)/.test(navigator.userAgent);
function androidNormalAccount(){return !!me&&!window.SimbaDelegation?.active?.()}
function androidPilotAllowed(){return androidNormalAccount()}
function androidNativeDevice(){return androidAppUA||!!androidNativePort}
function androidBrowserPlatform(){
 const ua=navigator.userAgent;
 const android=/Android/i.test(ua),ios=/iPhone|iPad|iPod/i.test(ua)||navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1;
 return android?'android':ios?'ios':navigator.userAgentData?.mobile||/Mobile/i.test(ua)?'mobile':'desktop'
}
function androidNativeCommand(type){
 if(!androidNativePort||!['bridge_ready','alarm_settings','check_update','status','session_closed'].includes(type)||['alarm_settings','check_update'].includes(type)&&!androidNormalAccount())return false;
 try{androidNativePort.postMessage(JSON.stringify({type}));return true}catch{return false}
}
function androidSettingsVisible(){return typeof page!=='undefined'&&page==='prefs'&&S.tab==='device'&&androidNormalAccount()}
function androidNativeNodes(){
 const n=document.querySelector('#android-pilot-card [data-native-status]');if(n&&androidSettingsVisible())paintAndroidNativeStatus(n)
}
function androidRequestStatus(force=false){
 if(!androidNativeDevice()||!androidSettingsVisible()||androidStatusWaiting)return;
 if(!force&&androidNativeStatus&&Date.now()-androidStatusStamp<4000)return;
 androidStatusWaiting=true;androidStatusFailed=false;let attempt=0;
 const ask=()=>{if(!androidSettingsVisible()){androidStatusWaiting=false;return}
  if(attempt++>=5){androidStatusWaiting=false;androidStatusFailed=true;androidNativeStatus=null;androidNativeNodes();return}
  androidNativeCommand('status');androidStatusTimer=setTimeout(ask,[500,1000,1700,2200,2400][attempt-1])
 };
 androidNativeNodes();ask()
}
window.addEventListener('message',e=>{
 // UA only classifies UI. An actual port can be transferred only by the trusted native main document.
 if(window.top!==window||location.protocol!=='https:'||!e.isTrusted||e.source!==null||!['','null',location.origin].includes(e.origin)||e.data!=='SIMBAMAN_ANDROID_V1'||e.ports?.length!==1)return;
 const port=e.ports[0];if(port===androidNativePort)return;
 try{androidNativePort?.close()}catch{}
 androidNativePort=port;androidNativeStatus=null;androidStatusFailed=false;androidStatusWaiting=false;androidStatusStamp=0;clearTimeout(androidStatusTimer);
 port.onmessage=event=>{
  if(port!==androidNativePort)return;
  try{const x=JSON.parse(event.data);if(x.type!=='status'||!Number.isInteger(x.version_code)||x.version_code<1||x.version_code>2147483647||typeof x.version_name!=='string'||!/^([0-9]{1,6}[.]){2}[0-9]{1,6}-pilot$/.test(x.version_name)||!['notifications','exact','fullscreen','alarm_sync'].every(k=>typeof x[k]==='boolean'))return;
   androidNativeStatus=x;androidStatusStamp=Date.now();androidStatusFailed=false;androidStatusWaiting=false;clearTimeout(androidStatusTimer);androidNativeNodes()
  }catch{/* Unknown or malformed status is not permission. */}
 };port.start();androidNativeCommand('bridge_ready');androidNativeCommand('status');
 if(androidSettingsVisible())render(true)
});
function androidResumeStatus(){if(!document.hidden&&androidSettingsVisible()&&androidNativeDevice())androidRequestStatus(true)}
addEventListener('focus',androidResumeStatus);document.addEventListener('visibilitychange',androidResumeStatus);
function paintAndroidNativeStatus(n){
 const x=androidNativeStatus,card=n.closest('#android-pilot-card');
 if(!card)return;
 n.textContent=x?'نسخهٔ نصب‌شده: '+x.version_name:androidStatusFailed?'ارتباط با بخش بومی برنامه برقرار نشد. دوباره بررسی کنید.':'در حال بررسی وضعیت دستگاه…';
 for(const item of card.querySelectorAll('[data-native-permission]')){
  const val=x?.[item.dataset.nativePermission];item.textContent=val===true?'فعال':val===false?'غیرفعال':'نامشخص';item.dataset.state=val===true?'on':val===false?'off':'unknown'
 }
 for(const button of card.querySelectorAll('[data-native-command]'))button.disabled=!androidNativePort;
 const c=card.querySelector('[data-native-latest]');if(!c||!c.dataset.versionCode)return;
 const latest=Number(c.dataset.versionCode);c.textContent='آخرین نسخهٔ سرور: '+c.dataset.versionName+' · '+(!x?'نسخهٔ نصب‌شده نامشخص است':x.version_code<latest?'نسخه جدید موجود است':x.version_code===latest?'به‌روز است':'نسخهٔ نصب‌شده جدیدتر است')
}
function androidPilotCard(){
 if(androidNativeDevice()&&androidNormalAccount())return '<section class="android-device-settings" aria-label="برنامهٔ اندروید"><div class="android-device-heading"><b>سیمبا من برای اندروید</b><small>برنامهٔ نصب‌شده روی این دستگاه</small></div><div id="android-pilot-card" aria-live="polite"></div></section>';
 return !androidNativeDevice()&&androidPilotAllowed()&&androidBrowserPlatform()==='android'?setting('اپ اندروید سیمبا من (APK)','بستهٔ نصب برنامهٔ اندروید؛ متفاوت با نصب تحت وب (PWA).','<div id="android-pilot-card" class="line" aria-live="polite"><small>در حال بررسی نسخه…</small></div>'):''
}
function deviceSettingsForPlatform(){
 if(!androidNormalAccount())return '';
 if(androidNativeDevice()){
  const offlineAvailable=typeof indexedDB!=='undefined'&&'serviceWorker' in navigator,off=enabled();
  return androidPilotCard()+setting('کارهای من در حالت آفلاین',offlineAvailable?'فقط روی دستگاه شخصی روشن کنید. عنوان، مهلت و وضعیت تا ۸ ساعت روی همین دستگاه ذخیره می‌شود.':'ذخیرهٔ آفلاین روی این نسخه از دستگاه در دسترس نیست.',offlineAvailable?toggle('offline',off,'کارهای من در حالت آفلاین'):'')+(offlineAvailable&&off?'<a href="/offline.html">کارهای آفلاین و صف تغییرات</a>':'')
 }
 const platform=androidBrowserPlatform(),mobile=platform!=='desktop',installed=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
 const on=readLocal('simba-push')===me.id&&window.Notification?.permission==='granted',off=enabled();
 const supported=!!window.Notification&&'PushManager' in window&&'serviceWorker' in navigator;
 const install=setting(mobile?'نسخهٔ تحت وب گوشی (PWA)':'نسخهٔ تحت وب رایانه (PWA)',installed?'نسخهٔ تحت وب روی این دستگاه نصب شده است.':mobile?'دسترسی سریع از صفحهٔ اصلی گوشی.':'دسترسی سریع از میزکار یا منوی برنامه‌ها.',installed?'':btn('install','راهنمای نصب','download','line-btn'));
 const notifications=setting(mobile?'اعلان مرورگر گوشی':'اعلان مرورگر رایانه',supported?'متن کار روی صفحهٔ قفل نشان داده نمی‌شود.':'اعلان تحت وب روی این مرورگر در دسترس نیست.',supported?toggle('push:'+(on?'off':'on'),on,'اعلان مرورگر'):'')+
 (supported?setting('دستگاه‌های اعلان مرورگر','مشاهدهٔ وضعیت و مدیریت اعلان‌های تحت وب.',btn('pushdevices','مدیریت دستگاه‌ها','settings','line-btn')):'');
 const offline=setting('کارهای من در حالت آفلاین','فقط روی دستگاه شخصی روشن کنید. عنوان، مهلت و وضعیت تا ۸ ساعت در مرورگر می‌ماند.',toggle('offline',off,'کارهای من در حالت آفلاین'))+(off?'<a href="/offline.html">کارهای آفلاین و صف تغییرات</a>':'');
 return install+androidPilotCard()+notifications+offline
}
async function androidPilotLatest(){
   const r=await fetch('/android-pilot/latest.json',{cache:'no-store',credentials:'same-origin'});
   if(!r.ok)throw Error('unavailable');const d=await r.json();
   if(d.schema!==1||d.package!=='ir.simbaman.android.pilot'||!Number.isInteger(d.version_code)||d.version_code<1||d.version_code>2147483647||typeof d.version_name!=='string'||!/^([0-9]{1,6}[.]){2}[0-9]{1,6}-pilot$/.test(d.version_name)||!Number.isInteger(d.size_bytes)||d.size_bytes<1||d.size_bytes>25*1024*1024)throw Error('invalid metadata');
 return d;
}
function mountAndroidPilot(v){
 const node=v.querySelector('#android-pilot-card');if(!node||node.dataset.mounted||!androidNormalAccount())return;
 node.dataset.mounted='1';const uid=String(me.id);
 const current=()=>node.isConnected&&androidNormalAccount()&&String(me.id)===uid&&page==='prefs'&&S.tab==='device';
 const nodeOf=(tag,label)=>{const n=document.createElement(tag);n.textContent=label;return n};
 if(androidNativeDevice()){
  const button=(label,type)=>{const el=nodeOf('button',label);el.type='button';el.className='line-btn';el.dataset.nativeCommand=type;el.addEventListener('click',()=>{if(current())androidNativeCommand(type)});return el};
  const retry=nodeOf('button','بررسی دوباره وضعیت دستگاه');retry.type='button';retry.className='line-btn';retry.addEventListener('click',()=>{if(current())androidRequestStatus(true)});
  const status=nodeOf('p','در حال بررسی وضعیت دستگاه…');status.dataset.nativeStatus='';status.className='android-native-version';
  const permissions=nodeOf('dl','');permissions.className='android-native-permissions';
  for(const [k,label] of [['notifications','اعلان‌ها'],['exact','زمان‌بندی دقیق'],['fullscreen','هشدار تمام‌صفحه'],['battery_unrestricted','فعالیت بدون محدودیت باتری'],['install_packages','اجازه نصب به‌روزرسانی'],['alarm_sync','همگام‌سازی هشدارها']]){
   const name=nodeOf('dt',label),value=nodeOf('dd','نامشخص');value.dataset.nativePermission=k;permissions.append(name,value)
  }
  const actions=nodeOf('div','');actions.className='line android-native-actions';actions.append(button('تنظیم مجوزهای هشدار','alarm_settings'),retry);
  const latest=nodeOf('p','در حال بررسی آخرین نسخه…');latest.dataset.nativeLatest='';latest.className='android-native-version';
  const update=nodeOf('div','');update.className='line android-native-actions';update.append(button('بررسی و نصب به‌روزرسانی','check_update'));
  const checkLatest=async()=>{try{const d=await androidPilotLatest();if(!current()||!androidPilotAllowed())return;latest.dataset.versionCode=String(d.version_code);latest.dataset.versionName=d.version_name;paintAndroidNativeStatus(status)}
   catch{if(current()){delete latest.dataset.versionCode;latest.textContent='امکان بررسی آخرین نسخهٔ سرور نیست.'}}};
  node.replaceChildren(status,permissions,actions,latest,update);paintAndroidNativeStatus(status);checkLatest();androidRequestStatus();return
 }
 const browserCurrent=()=>current()&&!androidNativeDevice()&&androidPilotAllowed()&&androidBrowserPlatform()==='android';
 const load=async()=>{if(!browserCurrent())return;node.replaceChildren(nodeOf('small','در حال بررسی نسخه…'));
  try{
   const d=await androidPilotLatest();
   if(!browserCurrent())return;
   const info=nodeOf('small','نسخهٔ '+d.version_name+' · '+num(Math.ceil(d.size_bytes/1024))+' کیلوبایت');info.dir='auto';
   const link=nodeOf('a','دانلود APK');link.className='line-btn';link.href='/android-pilot/app-'+d.version_code+'.apk';link.download='SimbaMan-Android-'+d.version_name+'.apk';link.setAttribute('aria-label','دانلود نسخه آزمایشی سیمبا من برای اندروید');node.replaceChildren(info,link)
  }catch{if(browserCurrent()){const info=nodeOf('small','نسخهٔ آزمایشی اکنون در دسترس نیست.');const retry=nodeOf('button','بررسی دوباره');retry.type='button';retry.className='line-btn';retry.addEventListener('click',load);node.replaceChildren(info,retry)}}
 };load()
}
function render(force){
 const v=$('#view');if(!me||!v)return
 if(page==='project'&&!allowed('project')){page=allowed('projects')?'projects':'home';S.hubId='';history.replaceState(null,'','#'+page)}
 if(page==='reports'&&$('#rpt-holder')?.dataset.mounted==='1')return;
 if(page!=='reports')window.SimbaReports?.destroy();
 if(page==='chat'&&window.SimbaWebVoice?.active()){later=true;return}
 if(page!=='chat'){window.SimbaWebVoice?.cancel();chat115HeaderObserver?.disconnect();chat115HeaderNode=null}
 if(page==='sheets'&&!force&&window.SimbaWorkbook?.active()){later=true;return}
 if(page==='docs'&&window.SimbaNativeDocs?.active(S.doc)&&$('#native-doc-holder')){later=true;return}
 if(!force&&(down||typing(v)||window.SimbaKanban?.active())){later=true;return}
 later=false
 const same=v.dataset.page===page,oldChat=same&&page==='chat'?chatAnchor($('#history')):null,oldChatFocus=same&&page==='chat'?chat115FocusSnapshot($('#history')):null,chatDraft=same&&page==='chat'?($('#message textarea',v)?.value||''):null,rects=new Map(),boardScroll=same?window.SimbaKanban?.snapshot?.(v):null,grid=$('.grid',v),gp=grid&&[grid.scrollLeft,grid.scrollTop]
 if(same)$$('[data-flip]',v).forEach(e=>rects.set(e.dataset.flip,e.getBoundingClientRect()))
 window.SimbaKanban?.destroy();
 window.SimbaProjectCharts?.destroy();
 dkSaveCommentDraft();keepFocus(v,()=>{v.innerHTML=VIEW[page]();v.dataset.page=page;v.toggleAttribute('data-kanban-fit',page==='tasks'&&S.view==='board');if(!v.hasAttribute('data-kanban-fit'))delete v._simbaBoardScroll;if(['tasks','docs'].includes(page)&&uxProject()){const context=uxProjectMarkup(true);const h=v.querySelector('.head,.dk-workspace');if(h)h.insertAdjacentHTML('beforebegin',context);else v.insertAdjacentHTML('afterbegin',context)}})
 if(page!=='team'||uxOwner!==me.id||me.role!=='owner')uxGroups=null
 if(page!=='team'||uxOwner!==me.id){uxOwner=me.id;S.teamFilters={}}
 if(page==='team'&&me?.role==='owner'){
  const group=v.querySelector('[data-user-filter=group]')
  if(group&&!uxGroups){group.disabled=true;const details=group.closest('details');const loadGroups=()=>{if(!details.open||!details.isConnected||group.dataset.fetching)return;group.dataset.fetching='1';api('/access-admin').then(res=>{
   if(!group.isConnected||!me||me.role!=='owner')return
   uxGroups=res.groups.map(g=>({id:String(g.id),name:g.name,members:new Set(g.members.map(String))}))
   for(const g of uxGroups)group.add(new Option(g.name,g.id))
   group.disabled=false
  }).catch(()=>{group.options[0].text='دسترسی به گروه‌ها ممکن نیست'})};details.addEventListener('toggle',loadGroups);loadGroups()}
 }
 if(page==='prefs')mountAndroidPilot(v);
 if(page==='home'){paintHomeAgenda();trackBoot(loadHomeAgenda())}
 if(page==='reports')window.SimbaReports?.mount($('#rpt-holder'));
 if(page==='disk')drawDisk(v);
 if(page==='calendar')trackBoot(window.SimbaCalendar?.mount($('#calendar-holder'),{me,projects,people,tasks:db.tasks,docs:db.docs,reminders:feed.pending,write,api,toast,day:S.day,openTask:(id,d)=>id?openPeek(id):newTask(0,d),openReminder:(d)=>A.reminder(d),openReminderList:()=>go('alerts')}));
 if(page==='tasks'){enhanceChoice8(v,'#project,#owner');const drawer=$('#uxTools');if(S.uxTools&&drawer){const dock=task105Dock.matches;drawer.toggleAttribute('data-docked',dock);if(dock)drawer.show();else drawer.showModal();drawer.addEventListener('cancel',e=>{e.preventDefault();A.uxtools()});drawer.addEventListener('click',e=>{if(e.target===drawer)A.uxtools()})}window.SimbaTaskFilter?.mount($('#task-filter-holder'),{uid:me.id,base:taskBase95(),rev,view:S.view,tasks:db.tasks,api,toast,pickDate,drawer:$('#task95-drawer-body'),closeDrawer:()=>{S.uxTools=false;requestAnimationFrame(()=>$('#view .ux-base-filters')?.focus({preventScroll:true}))},open:id=>{if(S.uxTools){S.uxTools=false;$('#uxTools')?.close();$('#view .task95-advanced')?.setAttribute('aria-expanded','false')}openPeek(id)},redraw:()=>render(true),refresh:async()=>{await pull();render(true)},setBase:taskRestore116});const h=$('#task-views-holder');if(h)window.SimbaTaskViews?.mount(h,{view:S.view,tasks:taskViewRows,allTasks:db.tasks,planData:me.role==='guest'?[]:undefined,project:S.project,user:me,people,projects,api,today:today(),rev,write,ownerOf,toast,legacy:true,serverFiltered:taskViewFilter.active,serverSort:k=>window.SimbaTaskFilter?.sort(k),serverOrder:taskViewFilter.sort,serverDirection:taskViewFilter.direction,refresh:async()=>{await pull();render(true)}})}
 if(page==='docs'){enhanceChoice8(v,'#docproject,#doc-project-filter,#dk-category');loadDocTree();dkPresence();if(DK.panel)dkLoadPanel(DK.panel);if(dkCurrent()){dkRestoreCommentDraft();trackBoot(dkLoadComments())}}
 if(page==='sheets')wbFilterChooser();
 if(page==='project'){loadProjectReminders(S.hubId);loadHubDocTree(S.hubId);const p=project(S.hubId);if(p)window.SimbaTaskPlanning?.mountProject($('#task-planning-project'),{project:p,me,people,tasks:db.tasks,docs:db.docs,sheets:db.sheets,pickDate,onChange:async()=>{await pull();render(true)}})}
 if(page==='sheets'&&$('#workbook-holder')&&window.SimbaWorkbook){trackBoot(window.SimbaWorkbook.mount($('#workbook-holder'),{sheetId:S.sheet,recordId:S.record,write,del,api,people,me,sheets:db.sheets,toast,treeHolder:()=>$('#sheet-workbook-list [data-wb-tree-views]'),filterTree:wbFilterChooser,refresh:async()=>{await pull()}}))}
 // Related information uses stable entity identifiers, independent of title/order.
 const relRef=page==='project'&&project(S.hubId)?{kind:'project',id:String(S.hubId)}:
  page==='sheets'&&S.sheet&&find(db,'sheets',S.sheet)?{kind:'sheet',id:String(S.sheet)}:null;
 if(relRef&&window.SimbaRelations){const rh=document.createElement('div');rh.className='rl-context-bar';const place=page==='sheets'?v.querySelector('.ux-sheet-menu .ux-page-menu-options'):page==='docs'?(v.querySelector('.dk-doc-actions')||v.querySelector('.dk-doc-top')):page==='project'?v.querySelector('.project-hub>.head>.line'):null;place?place.prepend(rh):v.prepend(rh);window.SimbaRelations.mount(rh,{ref:relRef,user:me,api})}

 markLoadedAlerts103(v);
 if(page==='projects'){const fold=v.querySelector('.project-analytics-fold'),draw=()=>window.SimbaProjectCharts?.draw(v,window.SimbaProjectCharts.data(db.tasks,people),STATES);if(fold){fold.addEventListener('toggle',()=>{if(fold.open)draw();else window.SimbaProjectCharts?.destroy()});if(fold.open)draw()}else draw()}
 if(page==='tasks'&&S.view==='board'&&write)window.SimbaKanban?.init(v,boardOrder==='manual',({id,state,prev,next,manual})=>{
  const t=task(id);if(!t)return render(true);
  if(!manual){patch(id,{state},'وضعیت: '+STATES[state]);return}
  commit(d=>window.SimbaKanban.move(d.tasks,id,state,prev,next,true,fix),'ترتیب یا وضعیت کار ذخیره شد');render(true)
 },()=>{if(later)render(true)});

 if(same){if(boardScroll)window.SimbaKanban?.restore?.(v,boardScroll);if(gp)$('.grid',v)?.scrollTo({left:gp[0],top:gp[1],behavior:'instant'})}
 if(rects.size&&rects.size<150&&!matchMedia('(prefers-reduced-motion: reduce)').matches)$$('[data-flip]',v).forEach(e=>{
  const o=rects.get(e.dataset.flip);if(!o)return
  const r=e.getBoundingClientRect(),x=o.left-r.left,y=o.top-r.top
  if(x||y)e.animate([{transform:`translate(${x}px,${y}px)`},{transform:'none'}],{duration:260,easing:'cubic-bezier(.2,.8,.2,1)'})
 })
 if(page==='chat'){const f=$('#message'),field=f?.querySelector('textarea[name=text]');if(field&&chatDraft!==null&&field.value!==chatDraft)field.value=chatDraft;chat115SyncComposer(f)}
 S.just='';live(true);if(oldChat)restoreChat($('#history'),oldChat);if(oldChatFocus)chat115RestoreFocus($('#history'),oldChatFocus);drawPeek();paintNav();window.SimbaDecor3D?.mount(v,page);if(page==='docs'&&S.doc&&$('#native-doc-holder')){const nativeId=S.doc;trackBoot(window.SimbaNativeDocs?.mount($('#native-doc-holder'),{id:nativeId,editing:S.edit&&dkCanEdit(dkCurrent()),onRelationBlock:ref=>window.SimbaRelations?.open(ref,{user:me,api}),onEditBlock:dkCanEdit(dkCurrent())?block=>{if(S.doc===nativeId&&!S.edit&&docSafeId(block)){S.edit=true;DK.pendingBlock=block;render(true);dkPresence(true)}}:null,onSaved:()=>uxDocSaved(nativeId)}));if(DK.pendingBlock){const block=DK.pendingBlock,id=S.doc;DK.pendingBlock='';dkFocusBlock(id,block)}}else window.SimbaNativeDocs?.detach()
}

document.addEventListener('focusout',()=>setTimeout(()=>later&&render(),0))
function go(p,push=true){
 if(!me||!allowed(p))return
 if(page==='docs'&&p!=='docs'&&window.SimbaNativeDocs?.active(S.doc)){window.SimbaNativeDocs.finish().then(ok=>{if(ok)go(p,push)});return}
 if(page==='sheets'&&p!=='sheets')wbClosePicker();const replacePeekEntry=!!history.state?.simbaPeek;if(modal.open)modal.close();closePeek({history:false,focus:false});S.uxTools=false;if(p!==page)S.uxBaseFilters=false;if(page==='home'&&p!=='home'){homeCal={key:'',seq:homeCal.seq+1,rows:[],notes:[],holidays:[]}}page=p;if(p==='home')S.week=S.homeDay||today();S.q='';S.edit=false;S.cell=null;S.record=null
 if(push)try{history[replacePeekEntry?'replaceState':'pushState'](null,'',p==='project'?'#project='+encodeURIComponent(S.hubId):'#'+p)}catch{}
 scrollTo(0,0);if(p==='project'){loadProjectReminders(S.hubId,true);loadHubDocTree(S.hubId,true)}if(p==='docs')loadDocTree(true,false).then(()=>{if(page==='docs'){if(window.SimbaNativeDocs?.active(S.doc))refreshDocChrome();else render(true)}});render(true)
}
addEventListener('popstate',()=>{if(me&&restorePeekHistory())return;const h=location.hash.slice(1);if(h.startsWith('join='))return login();if(me){const mt=h.match(/^meeting=([a-f0-9]{32}:\d{4}-\d{2}-\d{2})$/);if(mt&&allowed('calendar')){go('calendar',false);window.SimbaCalendar?.open(mt[1]);return}const nt=h.match(/^notification=([0-9]+)$/);if(nt&&allowed('alerts')){go('alerts',false);window.SimbaNotifications?.openEvent(nt[1]);return}const pid=h.match(/^project=([a-zA-Z0-9_-]{1,64})$/);if(pid){if(project(pid[1])&&me.role!=='guest')return openProject(pid[1],false);return go(allowed('projects')?'projects':'home',false)}const doc=h.match(/^document=([a-zA-Z0-9_-]{1,64})(?:&block=([a-zA-Z0-9_-]{1,64}))?$/);if(doc&&me.role!=='guest'&&(find(db,'docs',doc[1])||dkNode(doc[1])))return dkOpenNode(doc[1],doc[2]||'',false);const wb=h.match(/^workbook=([a-zA-Z0-9_-]{1,64})(?:&row=([a-zA-Z0-9_-]{1,64}))?$/);if(wb&&me.role!=='guest'&&find(db,'sheets',wb[1])){wbOpenSelection(find(db,'sheets',wb[1]));go('sheets',false);S.record=wb[2]||null;render(true);return}const member=h.match(/^member=([a-zA-Z0-9_-]{1,64})$/);if(member&&allowed('team')){const person=people.find(x=>String(x.id)===member[1]);if(person){go('team',false);S.q=person.name||person.username||'';render(true);return}}const t=h.match(/^task=([a-zA-Z0-9_-]{1,64})$/);if(t&&task(t[1])){go('tasks',false);openPeek(t[1],{history:false});return}if(S.peek&&h===page)return closePeek();go(PAGES[h]&&h!=='project'?h:'home',false)}})

/* ========== اجزای مشترک ========== */
const head=(t,sub='',acts='')=>`<div class="head"><div><h1>${t}</h1>${sub?`<p>${sub}</p>`:''}</div><div class="line">${acts}</div></div>`
const search=(ph='جست‌وجو')=>`<input type="search" id="search" value="${esc(S.q)}" placeholder="${ph}" aria-label="${ph}">`
const has=s=>window.SimbaSearch?window.SimbaSearch.matches(s,S.q):String(s||'').toLowerCase().includes(S.q.trim().toLowerCase())
const empty=(t,a='')=>`<div class="empty ux-empty"><span class="ux-empty-symbol" aria-hidden="true">${icon('search')}</span><p>${t}</p>${a?`<div class="ux-empty-actions">${a}</div>`:''}</div>`
const cycleNext=t=>(t.state+1)%3
const cycleRecent=new Set()
const check=t=>{const label='وضعیت '+t.title+': '+STATES[t.state]+'؛ تغییر به '+STATES[cycleNext(t)];return `<button type="button" class="check s${t.state} ${S.just===t.id?'just':''}" data-act="done:${t.id}" data-current-state="${t.state}" aria-label="${esc(label)}" title="${esc(label)}" ${write?'':'disabled'}>${icon('check')}</button>`}
const dueTag=(t,full=false)=>t.due?`<span class="task-due ${late(t)?'late':diff(t.due,today())<2&&t.state!==2?'soon':''}">${full?esc(fa(t.due,{year:'numeric',month:'short',day:'numeric'})):near(t.due)}</span>`:''
function meta(t,who=true,fullDue=false,hideProject=false){
 const c=steps(t),pr=project(t.project),tags=(t.tags||'').split(/[,،]/).map(x=>x.trim()).filter(Boolean)
 return `<span class="meta">${pr&&!hideProject&&page!=='projects'&&page!=='project'&&S.project!==String(pr.id)?`<span class="tagp" title="${esc(pr.title)}">${esc(pr.title)}</span>`:''}${tags.slice(0,2).map(x=>`<span class="pill" title="${esc(x)}" style="--h:${hue(x)}">${esc(x)}</span>`).join('')}${t.level?`<span class="pri${t.level}">${LEVELS[t.level]}</span>`:''}${dueTag(t,fullDue)}${c.length?`<span class="prog">${icon('check')}${num(c.filter(x=>x.d).length)}/${num(c.length)}</span>`:''}${t.doc?icon('doc'):''}${t.sheet?icon('table'):''}${who&&ownerOf(t)?avatar(ownerOf(t),t.uid):''}</span>`
}
const drag=t=>write?`data-drag="${t.id}"`:''
const row=t=>`<div class="trow ${t.state===2?'done':''}" data-flip="${t.id}" data-act="task:${t.id}" ${drag(t)}>${check(t)}<button type="button" class="ttl" data-act="task:${t.id}" dir="auto">${esc(t.title)}</button>${meta(t)}</div>`
const card=t=>{const pr=project(t.project);return `<article class="card ${t.state===2?'done':''}" data-flip="${t.id}" data-act="task:${t.id}" ${drag(t)}><div class="top mvp-card-top"><span class="mvp-card-project"><i aria-hidden="true" style="--h:${hue(pr?.title||'بدون پروژه')}"></i><bdi dir="auto">${esc(pr?.title||'بدون پروژه')}</bdi></span>${write?'<button type="button" class="drag-handle ic" aria-label="جابه‌جایی کار" title="جابه‌جایی کار"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="5" r="1.5"/><circle cx="15" cy="5" r="1.5"/><circle cx="9" cy="12" r="1.5"/><circle cx="15" cy="12" r="1.5"/><circle cx="9" cy="19" r="1.5"/><circle cx="15" cy="19" r="1.5"/></svg></button>':''}</div><button type="button" class="ttl mvp-card-title" data-act="task:${t.id}" dir="auto" title="${esc(t.title)}">${esc(t.title)}</button><div class="mvp-card-bottom">${check(t)}${meta(t,true,false,true)}</div></article>`}
const group=(t,a,extra='')=>a.length?`<section class="group"><h2>${t} <small>${num(a.length)}</small>${extra}</h2>${a.map(row).join('')}</section>`:''
const bars=(a,max=9)=>`<span class="bars" aria-hidden="true">${a.slice(0,max).map(t=>`<i class="${t.state===2?'d':'l'+t.level}"></i>`).join('')}</span>`
function week(act,sel){
 const s=shift(S.week,-wk(S.week))
 return `<div class="week">${ibtn('week:-7','هفتهٔ قبل','right')}${WD.map((n,i)=>{const d=shift(s,i),a=db.tasks.filter(t=>t.due===d&&(act!=='homeday'||homeTeam()||String(t.uid)===String(me.id))),open=a.filter(t=>t.state!==2).length
 return `<button type="button" class="day ${d===today()?'now':''} ${i===6?'off':''}" data-act="${act}:${d}" data-drop="day:${d}" aria-pressed="${sel===d}" aria-label="${longDay(d)}، ${num(open)} کار باز" ${act==='homeday'?'data-home-week-label="'+esc(longDay(d)+'، '+num(open)+' کار باز')+'"':''}><span class="uxDayLong">${n}</span><span class="uxDayShort" aria-hidden="true">${n[0]}</span><b>${num(jd(d))}</b>${bars(a.sort((x,y)=>x.state-y.state))}${act==='homeday'?`<small class="home-week-event" data-home-week-day="${d}" hidden></small>`:''}</button>`}).join('')}${ibtn('week:7','هفتهٔ بعد','left')}</div>`
}

/* ========== دانش سازمانی: درخت، ناوبری و عملیات اسناد ========== */
const DK={cache:new Map(),mode:'project',lastProject:'',tab:'all',category:'',folder:'',expanded:new Set(),panel:'',search:'',results:[],searching:false,searchError:'',seq:0,mobileTree:false,pendingBlock:'',presence:null,presenceKey:'',panelState:null,commentState:null,commentDraft:new Map(),drag:null,mentions:new WeakMap(),mentionSeq:0}
const dkScopeFor=n=>n?.project&&project(n.project)?String(n.project):'-'
function dkEnsureScope(){
 if(DK.mode==='all'){S.docProject='';return}
 if(S.docProject==='-'||project(S.docProject))return
 const selected=S.doc&&find(db,'docs',S.doc)
 S.docProject=selected?dkScopeFor(selected):project(DK.lastProject)?String(DK.lastProject):String(projects.find(p=>db.docs.some(d=>String(d.project)===String(p.id)))?.id||projects[0]?.id||'-')
 DK.lastProject=S.docProject
}
const dkKey=()=>String(me?.id??'')+':'+String(S.docProject||'')
const dkTree=()=>DK.cache.get(dkKey())
const dkNodes=()=>(dkTree()?.nodes||[]).filter(n=>!n.project||!!project(n.project))
const dkNode=id=>dkNodes().find(x=>String(x.id)===String(id))
const dkCurrent=()=>dkNode(S.doc)
const dkFolder=()=>dkNode(DK.folder)
const dkActive=n=>n?.status==='active'
const dkCanEdit=n=>!!(write&&n?.editable&&dkActive(n))
const docTabs={all:'همه',favorite:'پین‌شده‌ها',recent:'اخیر',archived:'بایگانی',trash:'زباله‌دان'}
const docSafeId=x=>/^[a-zA-Z0-9_-]{1,64}$/.test(String(x||''))
const dkAction=async(op,body={})=>{const r=await api('/doc-tree-action',{op,...body});if(r?.error)throw Error(r.error);return r||{}}
const dkProjectLabel=n=>n?.project?(project(n.project)?.title||'پروژه در دسترس نیست'):'بدون پروژه'
function dkReset(){DK.cache.clear();DK.mode='project';DK.lastProject='';S.docProject='';DK.tab='all';DK.category='';DK.folder='';DK.expanded.clear();DK.panel='';DK.search='';DK.results=[];DK.searching=false;DK.searchError='';DK.seq++;DK.mobileTree=false;DK.pendingBlock='';DK.presence=null;DK.presenceKey='';DK.panelState=null;DK.commentState=null;DK.commentDraft.clear();dkAnchor={type:'document'};DK.capturedAnchor=null;DK.drag=null}
async function loadDocTree(force=false,redraw=true){
 if(!me||me.role==='guest')return
 dkEnsureScope();const scope=S.docProject,uid=me.id,key=dkKey(),prior=DK.cache.get(key)
 if(prior?.loading){if(force){await prior.promise;return loadDocTree(true,redraw)}return prior.promise}
 if(prior&&!force)return prior
 const entry={nodes:prior?.nodes||[],templates:prior?.templates||[],categories:prior?.categories||[],loading:true,error:'',ready:!!prior?.ready};DK.cache.set(key,entry)
 const query=scope?'?project='+encodeURIComponent(scope==='-'?'':scope):''
 entry.promise=(async()=>{try{
  const result=await api('/doc-tree'+query);if(result.error)throw Error(result.error);if(!Array.isArray(result.nodes))throw Error('پاسخ درخت اسناد معتبر نبود.')
  entry.nodes=result.nodes.filter(n=>docSafeId(n.id)&&['document','folder'].includes(n.kind)&&projectMatch(n,scope))
  entry.templates=Array.isArray(result.templates)?result.templates:[];entry.categories=Array.isArray(result.categories)?result.categories:[];entry.ready=true
 }catch(err){entry.error=err.message||'بارگذاری اسناد ناموفق بود.'}finally{entry.loading=false;if(redraw&&me?.id===uid&&page==='docs'&&dkKey()===key){if(window.SimbaNativeDocs?.active(S.doc)&&$('#native-doc-holder'))refreshDocChrome();else render(true)}}return entry})()
 return entry.promise
}
function dkHubTree(id){return DK.cache.get(String(me?.id??'')+':'+String(id))}
function dkHubDocs(id){const entry=dkHubTree(id);if(!entry?.ready)return [];const ids=new Set(entry.nodes.filter(n=>n.kind==='document'&&n.status==='active'&&String(n.project)===String(id)).map(n=>n.id));return db.docs.filter(x=>ids.has(x.id)&&projectMatch(x,id))}
async function loadHubDocTree(id,force=false){
 if(!me||!project(id)||me.role==='guest')return
 id=String(id);const uid=me.id,key=String(uid)+':'+id,prior=DK.cache.get(key)
 if(prior?.loading)return prior.promise;if(prior&&!force)return prior
 const entry={nodes:prior?.nodes||[],templates:prior?.templates||[],categories:prior?.categories||[],loading:true,ready:force?false:!!prior?.ready,error:''};DK.cache.set(key,entry)
 entry.promise=(async()=>{try{const r=await api('/doc-tree?project='+encodeURIComponent(id));if(r.error)throw Error(r.error);if(!Array.isArray(r.nodes))throw Error('پاسخ درخت اسناد معتبر نبود.');entry.nodes=r.nodes.filter(n=>docSafeId(n.id)&&['document','folder'].includes(n.kind)&&String(n.project)===id);entry.templates=r.templates||[];entry.categories=r.categories||[];entry.ready=true}catch(e){entry.error=e.message||'دریافت اسناد پروژه ناموفق بود.'}finally{entry.loading=false;if(me?.id===uid&&page==='project'&&S.hubId===id&&project(id))render()}return entry})()
 return entry.promise
}
function dkVisibleNodes(){
 let list=dkNodes()
 if(DK.tab==='all')list=list.filter(n=>dkActive(n))
 else if(DK.tab==='favorite')list=list.filter(n=>n.favorite&&dkActive(n))
 else if(DK.tab==='recent')list=list.filter(n=>n.last_opened&&dkActive(n)).sort((a,b)=>Number(b.last_opened)-Number(a.last_opened))
 else list=list.filter(n=>n.status===DK.tab)
 if(DK.category)list=list.filter(n=>String(n.category||'')===DK.category)
 return list
}
function dkAncestors(n){return Array.isArray(n?.breadcrumb)?n.breadcrumb.filter(x=>docSafeId(x.id)):[]}
function dkOpenAncestors(n){for(const x of dkAncestors(n))if(x.id!==n.id)DK.expanded.add(String(x.id))}
const dkPinIcon=()=>window.SimbaIcons?.render('pin')||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 4 5 5-4 2-2 4-2 2-5-5 2-2 4-2zM9 15l-5 5"/></svg>'
const dkGlyphs={doc:'سند',book:'کتاب',bulb:'ایده',rocket:'موشک',flag:'نشان',pencil:'قلم'}
const dkGlyphText={doc:'📄',book:'📘',bulb:'💡',rocket:'🚀',flag:'🚩',pencil:'✏️'}
const dkCoverNames={'':'بدون جلد',lake:'دریاچه',mist:'مه صبحگاهی',dusk:'غروب'}
const dkGlyphPaths={doc:'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h5',book:'M12 6q-4-3-10-2v15q6-1 10 2 4-3 10-2V4q-6-1-10 2v15',bulb:'M9 17c0-4-4-4-4-9a7 7 0 0 1 14 0c0 5-4 5-4 9ZM9 20h6M11 23h2',rocket:'M7 14 5 10 12 4Q15 1 22 2q1 6-2 10l-6 7-4-2ZM5 11H2l3-5h5m8 8v5l-5 3v-4M2 22l1-5 4 4zM17 7a2 2 0 1 0 0 .1',flag:'M5 22V3q4-2 8 0 3 2 7 0v11q-3 2-7 0-4-2-8 0',pencil:'M21.2 6.8a1 1 0 0 0-4-4L3.8 16.2l-1.8 5.9 5.9-1.8z'};
function dkFaceHTML(n){const k=Object.hasOwn(dkGlyphs,n.glyph)?n.glyph:'doc';return '<span class="dk-glyph dk-glyph-'+k+'" aria-hidden="true">'+(window.SimbaIcons?.render({doc:'file-text',book:'book-open',bulb:'lightbulb',rocket:'rocket',flag:'flag',pencil:'pencil'}[k])||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="'+dkGlyphPaths[k]+'"/></svg>')+'</span>'}
function dkAppearanceHTML(n){const c=Object.hasOwn(dkCoverNames,n.cover)?n.cover:'';return c?'<div class="dk-cover-art" data-cover="'+esc(c)+'" role="img" aria-label="'+esc(dkCoverNames[c])+'"></div>':''}
function dkPinButton(n){return '<button type="button" class="ic line-btn dk-pin-action" aria-label="'+(n.favorite?'برداشتن پین سند':'پین سند')+'" title="'+(n.favorite?'برداشتن پین سند':'پین سند')+'" aria-pressed="'+!!n.favorite+'" data-act="dkfavorite:'+esc(n.id)+'">'+dkPinIcon()+'</button>'}
function dkLinkedTasks(n){return db.tasks.filter(t=>String(t.doc||'')===String(n?.id||''))}
function dkAppearanceForm(){const n=dkCurrent();if(!dkCanEdit(n))return;pop('جلد و نشان سند',form('dkappearance','<input type="hidden" name="id" value="'+esc(n.id)+'">'+picks('cover','جلد',Object.entries(dkCoverNames),n.cover||'')+picks('glyph','نشان',Object.entries(dkGlyphs).map(([k,v])=>[k,v]),n.glyph||'doc'),'ذخیره ظاهر'))}
function dkNewSubpage(){const n=dkCurrent();if(!dkCanEdit(n))return;pop('زیرصفحه جدید',form('dknewsubpage','<input type="hidden" name="parent" value="'+esc(n.id)+'">'+field('عنوان','title','','required maxlength="300" autofocus'),'ساخت زیرصفحه'))}
function dkTreeRow(n,list,depth=0,visited=new Set()){
 const id=String(n.id);if(visited.has(id)||depth>16)return ''
 const next=new Set(visited);next.add(id)
 const children=list.filter(x=>String(x.parent||'')===id).sort((a,b)=>Number(a.position||0)-Number(b.position||0))
 const branch=n.kind==='folder'||children.length>0,expanded=DK.expanded.has(id),selected=n.kind==='folder'?DK.folder===id&&!S.doc:S.doc===id
 const canDrag=dkCanEdit(n)&&DK.tab==='all'&&!DK.category
 const iconName=n.kind==='folder'?'folder':'doc'
 const sub=DK.tab==='all'&&!DK.category?'':dkProjectLabel(n)
 return `<li role="none"><div class="dk-tree-row ${selected?'dk-selected':''}" data-dk-node="${esc(id)}" draggable="${canDrag}" style="--dk-depth:${depth}"><button type="button" class="dk-tree-expand" data-act="dkexpand:${esc(id)}" aria-label="${expanded?'بستن':'باز کردن'} شاخه" ${branch?'':'disabled'} style="visibility:${branch?'visible':'hidden'}">${branch?(expanded?(window.SimbaIcons?.render('chevron-down',{size:14})||'▾'):(window.SimbaIcons?.render('chevron-left',{size:14})||'◂')):''}</button><button type="button" role="treeitem" class="dk-tree-item" data-act="dknode:${esc(id)}" data-dk-treeitem aria-selected="${selected}" aria-level="${depth+1}" ${branch?'aria-expanded="'+expanded+'"':''} tabindex="${selected||id===String(list[0]?.id)?0:-1}" title="${esc(n.title)}">${n.kind==='document'?'<span class="dk-tree-glyph">'+dkFaceHTML(n)+'</span>':icon(iconName)}<span><b dir="auto" class="dk-title">${esc(n.title)}</b>${n.kind==='document'?codeChip(entityCode('docs',id)):''}${sub?`<small>${esc(sub)}</small>`:''}</span>${n.favorite?'<span class="dk-star" aria-label="پین‌شده">'+dkPinIcon()+'</span>':''}</button>${ibtn('dkmenu:'+id,'عملیات '+n.title,'more','dk-node-menu')}</div>${branch&&expanded&&children.length?'<ul role="group">'+children.map(x=>dkTreeRow(x,list,depth+1,next)).join('')+'</ul>':''}</li>`
}
function dkModeControls(){
 const current=DK.mode==='project',scope=current?S.docProject:DK.lastProject
 return '<div class="dk-scope-controls" aria-label="نمای اسناد"><div class="dk-mode-switch" role="group" aria-label="نوع نمایش اسناد">'+btn('dkmode:project','پروژه‌محور','','line-btn','aria-pressed="'+current+'"')+btn('dkmode:all','همه اسناد','','line-btn','aria-pressed="'+(!current)+'"')+'</div>'+(current?'<label class="dk-scope-field"><span>پروژه</span><select id="doc-project-filter" aria-label="پروژه اسناد">'+opts([['-','بدون پروژه'],...projects.map(p=>[String(p.id),projectChoice(p)])],scope)+'</select></label>':'<small class="dk-scope-hint">اسناد مجاز، دسته‌بندی‌شده براساس پروژه</small>')+'</div>'
}
function dkGroupedRoots(roots,list,flat){
 if(DK.mode!=='all')return '<ul role="tree" aria-label="درخت اسناد">'+roots.map(n=>dkTreeRow(n,flat?[n]:list)).join('')+'</ul>'
 const groups=new Map();for(const n of roots){const key=dkScopeFor(n);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(n)}
 return [...groups].map(([key,nodes])=>'<section class="dk-project-group" data-dk-project-group="'+esc(key)+'"><h3>'+icon('folder')+'<span>'+esc(key==='-'?'بدون پروژه':project(key)?.title||'پروژه در دسترس نیست')+'</span><small>'+num(list.filter(n=>dkScopeFor(n)===key&&n.kind==='document').length)+' سند</small></h3><ul role="tree" aria-label="'+esc(key==='-'?'اسناد بدون پروژه':'اسناد '+(project(key)?.title||''))+'">'+nodes.map(n=>dkTreeRow(n,flat?[n]:list)).join('')+'</ul></section>').join('')
}
async function dkSwitchScope(mode,scope){
 if(!['project','all'].includes(mode))return
 if(mode==='project'){scope=scope==='-'||project(scope)?String(scope):DK.lastProject; if(scope!=='-'&&!project(scope))scope=String(projects.find(p=>db.docs.some(d=>String(d.project)===String(p.id)))?.id||projects[0]?.id||'-')}
 if(DK.mode===mode&&(mode==='all'||String(S.docProject)===scope))return
 if(!await dkFinishCurrent())return false
 if(DK.mode==='project'&&S.docProject)DK.lastProject=S.docProject
 DK.mode=mode;S.docProject=mode==='all'?'':scope;if(mode==='project')DK.lastProject=scope
 const n=dkCurrent()||find(db,'docs',S.doc);if(mode==='project'&&(!n||!projectMatch(n,scope)))S.doc=''
 S.edit=false;DK.folder='';DK.tab='all';DK.category='';DK.search='';DK.results=[];DK.searchError='';DK.searching=false;DK.seq++;DK.panel='';DK.panelState=null;DK.expanded.clear();DK.mobileTree=true;render(true);return true
}
function dkTreeHTML(){
 const state=dkTree(),cats=state?.categories||[],list=dkVisibleNodes(),query=DK.search.trim()
 const ctl=`<div class="dk-tree-toolbar"><div class="row"><strong>فضای دانش</strong><span class="line">${write?ibtn('docnew','سند جدید','plus'):''}${write?ibtn('dknewfolder','پوشه جدید','folder'):''}</span></div><div class="dk-search"><input type="search" id="dk-search" value="${esc(DK.search)}" placeholder="جست‌وجو در متن و بلوک‌ها…" aria-label="جست‌وجوی اسناد" autocomplete="off"></div>${dkModeControls()}<div class="dk-tree-shortcuts">${btn('dktemplates','الگوها','table','dk-face-control')}${write?btn('dkimportnew','ورود سند','upload','dk-face-control'):''}</div><div class="dk-tabs" role="tablist" aria-label="دسته اسناد">${Object.entries(docTabs).map(([k,t])=>tab8('dktab:'+k,t,DK.tab===k,'dk-tab-'+k,'dk-tree-list')).join('')}</div>${cats.length?`<label class="dk-category">دسته<select id="dk-category" aria-label="فیلتر دسته">${opts([['','همهٔ دسته‌ها'],...cats.map(x=>[x.title,x.title+' · '+num(x.count)])],DK.category)}</select></label>`:''}</div>`
 if(query){
  const found=DK.results.filter(x=>docSafeId(x.doc)&&(!S.docProject||projectMatch(x,S.docProject)))
  return ctl+`<div id="dk-tree-list" class="dk-search-results" role="tabpanel" aria-labelledby="dk-tab-${esc(DK.tab)}"><small>${DK.searching?'در حال جست‌وجو…':num(found.length)+' نتیجه'}</small>${DK.searchError?`<p class="danger">${esc(DK.searchError)}</p>`:''}${found.map((r,i)=>`<button type="button" class="dk-search-hit" data-act="dkhit:${DK.results.indexOf(r)}"><strong>${esc(r.title)} ${codeChip(r.displayCode||entityCode('docs',r.doc))}</strong><small dir="auto">${esc(r.snippet||'')}</small><span class="muted">${esc(dkProjectLabel(r))}</span></button>`).join('')||(!DK.searching&&!DK.searchError?'<p class="muted">نتیجه‌ای یافت نشد.</p>':'')}</div>`
 }
 if(state?.loading&&!state.ready)return ctl+'<p class="dk-loading muted" role="status">در حال بارگذاری درخت اسناد…</p>'
 if(state?.error&&!state.ready)return ctl+`<div class="dk-loading"><p class="danger">${esc(state.error)}</p>${btn('dkretry','تلاش دوباره','refresh','line-btn')}</div>`
 const flat=DK.tab!=='all'||!!DK.category
 const roots=flat?list:list.filter(n=>!n.parent||!list.some(x=>x.id===n.parent)).sort((a,b)=>String(a.project||'').localeCompare(String(b.project||''))||Number(a.position||0)-Number(b.position||0))
 return ctl+`<div id="dk-tree-list" class="dk-tree-list" role="tabpanel" aria-labelledby="dk-tab-${esc(DK.tab)}">${state?.error?`<p class="danger">${esc(state.error)} ${btn('dkretry','تلاش دوباره','refresh')}</p>`:''}${dkGroupedRoots(roots,list,flat)}${!roots.length?'<p class="muted dk-loading">موردی در این نما وجود ندارد.</p>':''}</div>`
}
function dkProjectContext(n){const pid=dkScopeFor(n),name=dkProjectLabel(n),label='<small>پروژه</small><strong dir="auto">'+esc(name)+'</strong>';return '<div class="dk-project-context" data-dk-project="'+esc(pid)+'">'+(pid==='-'?icon('folder')+label:btn('scope:'+pid,label,'folder','dk-project-link','aria-label="'+esc('باز کردن پروژه '+name)+'"'))+'</div>'}
function dkBreadcrumb(n){
 const list=dkAncestors(n);if(list.length<2)return '';return `<nav class="dk-breadcrumb" aria-label="مسیر سند">${list.map((x,i)=>`${i?'<span class="dk-bc-sep" aria-hidden="true">/</span>':''}${i===list.length-1?`<strong dir="auto">${esc(x.title)}</strong>`:btn('dknode:'+x.id,esc(x.title),'','dk-crumb')}`).join('')}</nav>`
}
function dkFolderHTML(n){
 const children=dkNodes().filter(x=>String(x.parent||'')===String(n?.id||'')&&dkActive(x)).sort((a,b)=>Number(a.position||0)-Number(b.position||0))
 return `<article class="dk-folder">${dkProjectContext(n)}<div class="row">${dkBreadcrumb(n)}${n.editable?ibtn('dkmenu:'+n.id,'عملیات پوشه','more'):''}</div><h1>${icon('folder')} ${esc(n.title)}</h1><p class="muted">${num(children.length)} سند یا پوشه</p><div class="line">${dkCanEdit(n)?btn('docnew','سند جدید','plus','primary')+btn('dknewfolder','پوشه جدید','folder','line-btn'):''}</div><div class="dk-folder-items">${children.map(x=>btn('dknode:'+x.id,esc(x.title),x.kind==='folder'?'folder':'doc','dk-folder-item line-btn')).join('')||'<p class="muted">این پوشه خالی است.</p>'}</div></article>`
}
function dkDocHTML(n){
 const editable=dkCanEdit(n),archived=n.status!=='active',title=n.title||'سند بدون عنوان'
 if(!editable)S.edit=false
 const pid=dkScopeFor(n),projectName=dkProjectLabel(n),projectText=pid==='-'?'بدون پروژه':('پروژه: '+projectName)
 const projectLabel=pid!=='-'&&project(pid)?btn('scope:'+pid,esc(projectText),'','dk-small-project','aria-label="'+esc('باز کردن '+projectText)+'"'):'<small class="dk-small-project">'+esc(projectText)+'</small>'
 const titleHTML=S.edit&&editable?`<input class="title" id="native-doc-title" disabled aria-describedby="ux-native-doc-status" aria-label="عنوان سند" maxlength="300" value="${esc(title)}">`:`<h1 dir="auto">${esc(title)}</h1>`
 const navToggle='<button type="button" class="ic line-btn dk-tree-toggle" data-act="dktree-toggle" aria-label="نمایش یا بستن فهرست اسناد" title="فهرست اسناد" aria-controls="dk-tree-holder" aria-expanded="'+String(!!DK.mobileTree)+'">'+icon('list')+'</button>'
 return `<article class="doc native-document dk-document dk-notion"><header class="dk-doc-top"><div class="row doc-native-head"><div class="dk-title-path dk-top-crumb">${projectLabel}${dkBreadcrumb(n)}</div><div class="line dk-doc-actions">${S.edit&&editable?'<div id="dk-history-top" class="dk-history-top" role="group" aria-label="بازگشت و انجام دوباره"></div>':''}<div id="dk-presence" class="dk-presence" aria-label="افراد حاضر در سند" aria-live="polite">${dkPresenceHTML()}</div>${dkPinButton(n)}${editable?btn('docedit',S.edit?'پایان ویرایش':'ویرایش',S.edit?'check':'pencil','primary'):''}${archived&&n.can_archive&&n.own_status!=='active'?btn('dkrestore:'+n.id,'بازیابی','undo','line-btn'):''}${ibtn('dkdocactions','عملیات سند','more','line-btn')}${navToggle}</div></div>${archived?`<p class="dk-notice">${n.status==='trash'?'این سند در زباله‌دان است.':'این سند بایگانی شده است.'} فقط خواندنی.</p>`:''}</header><div id="dk-appearance-cover">${dkAppearanceHTML(n)}</div><div class="dk-reading-canvas"><div class="dk-page-face" id="dk-page-face">${editable?'<button type="button" class="dk-face-button" data-act="dkappearance" aria-label="تغییر جلد و نشان">'+dkFaceHTML(n)+'</button>':'<span class="dk-face-button">'+dkFaceHTML(n)+'</span>'}${editable?btn('dkappearance',n.cover?'تغییر جلد':'افزودن جلد','image','dk-face-control'):''}</div><div class="dk-title-meta dk-reading-title">${titleHTML}</div><div class="dk-page-properties">${projectLabel}${codeChip(entityCode('docs',n.id))}${btn('dkpanel:tasks','کارهای مرتبط · '+num(dkLinkedTasks(n).length),'link','dk-face-control')}${editable?btn('dknewsubpage','زیرصفحه جدید','plus','dk-face-control'):''}</div><div id="native-doc-holder" class="native-doc-holder" aria-live="off"><p class="muted">در حال بارگذاری سند…</p></div><div id="ux-native-doc-status" class="native-doc-status" role="status" aria-live="polite">${S.edit&&editable?'در حال آماده‌سازی ویرایشگر…':''}</div>${dkCommentsSection()}</div></article>`
}
function dkView(){
 dkEnsureScope();const state=dkTree();let n=dkCurrent(),folder=dkFolder()
 if(state?.ready){
  if(S.doc&&!n){S.doc='';S.edit=false}
  if(!n&&!folder&&!S.doc){n=dkNodes().find(x=>x.kind==='document'&&dkActive(x));if(n)S.doc=n.id}
  if(n)dkOpenAncestors(n);if(folder)dkOpenAncestors(folder)
 }
 const documentNode=n?.kind==='document'?n:null
 if(DK.panelState?.doc&&DK.panelState.doc!==S.doc){DK.panel='';DK.panelState=null}
 const main=documentNode?dkDocHTML(documentNode):folder?.kind==='folder'?dkFolderHTML(folder):`<article class="dk-welcome"><h1>فضای دانش سیمبا</h1><p class="muted">${state?.loading?'در حال بارگذاری اسناد…':'سندها و پوشه‌ها را سازمان‌دهی کنید یا از یک الگو شروع کنید.'}</p><div class="line">${write?btn('docnew','سند جدید','plus','primary')+btn('dknewfolder','پوشه جدید','folder','line-btn'):''}${btn('dktemplates','الگوها','table','line-btn')}${write?btn('dkimportnew','ورود سند JSON','upload','line-btn'):''}</div></article>`
 return `<div class="dk-workspace ${DK.panel&&documentNode?'dk-panel-open':''} ${DK.mobileTree||!documentNode?'dk-tree-open':''} ${documentNode?'dk-document-open':''}"><div class="dk-mobile-bar">${btn('dktree-toggle','فهرست اسناد','list','line-btn','aria-controls="dk-tree-holder" aria-expanded="'+String(DK.mobileTree||!documentNode)+'"')}${documentNode?'':`<small>${esc(folder?.title||'فضای دانش')}</small>`}</div><aside class="dk-tree" id="dk-tree-holder" aria-label="درخت اسناد">${dkTreeHTML()}</aside><div class="dk-main">${main}</div><aside id="dk-panel-holder" class="dk-panel" aria-label="جزئیات سند" ${DK.panel&&documentNode?'':'hidden'}>${DK.panel&&documentNode?dkPanelHTML():''}</aside></div>`
}

function refreshDocChrome(){
 if(page!=='docs')return
 const root=$('.dk-workspace'),tree=$('#dk-tree-holder'),panel=$('#dk-panel-holder');if(!root||!tree||!panel)return
 const oldSearch=$('#dk-search',tree),focused=oldSearch===document.activeElement,pos=focused?[oldSearch.selectionStart,oldSearch.selectionEnd]:null,scroll=$('.dk-tree-list',tree)?.scrollTop||0,act=tree.contains(document.activeElement)?document.activeElement.dataset.act:null,focusId=tree.contains(document.activeElement)?document.activeElement.id:null
 tree.innerHTML=dkTreeHTML();enhanceChoice8(tree,'#doc-project-filter,#dk-category')
 const list=$('.dk-tree-list',tree);if(list)list.scrollTop=scroll
 if(focused){const x=$('#dk-search',tree);x?.focus({preventScroll:true});try{x?.setSelectionRange(...pos)}catch{}}else if(focusId){tree.querySelector('#'+CSS.escape(focusId))?.focus({preventScroll:true})}else if(act){tree.querySelector('[data-act="'+CSS.escape(act)+'"]')?.focus({preventScroll:true})}
 const current=dkCurrent();root.classList.toggle('dk-tree-open',DK.mobileTree||!current);root.querySelectorAll('[data-act=dktree-toggle]').forEach(x=>{x.setAttribute('aria-expanded',String(DK.mobileTree||!current));x.setAttribute('aria-label',DK.mobileTree||!current?'بستن فهرست اسناد':'باز کردن فهرست اسناد')});root.classList.toggle('dk-panel-open',!!DK.panel&&!!current)
 panel.hidden=!DK.panel||!current
 if(!panel.hidden)dkPanelRefresh(false);else panel.innerHTML=''
 const pin=$('.dk-pin-action');if(pin&&current){pin.setAttribute('aria-pressed',String(!!current.favorite));pin.title=current.favorite?'برداشتن پین سند':'پین سند';pin.setAttribute('aria-label',pin.title)}
 const cover=$('#dk-appearance-cover');if(cover&&current)cover.innerHTML=dkAppearanceHTML(current);
 const face=$('#dk-page-face .dk-face-button');if(face&&current)face.innerHTML=dkFaceHTML(current);
 const presence=$('#dk-presence');if(presence)presence.innerHTML=dkPresenceHTML();if(current)dkRefreshComments(false)
}
async function dkFinishCurrent(){if(page==='docs'&&S.doc&&window.SimbaNativeDocs?.active(S.doc)){const ok=await window.SimbaNativeDocs.finish();if(!ok)return false}return true}
async function dkFocusBlock(id,block){if(!docSafeId(block))return;for(let i=0;i<20;i++){if(page!=='docs'||S.doc!==id)return;try{if(await window.SimbaNativeDocs?.focusBlock?.(id,block))return}catch{}await new Promise(r=>setTimeout(r,200))}toast('بلوک در نسخه کنونی پیدا نشد.',null,true)}
function dkPushDocument(id,block=''){try{history.pushState(null,'','#document='+encodeURIComponent(id)+(block?'&block='+encodeURIComponent(block):''))}catch{}}
async function dkOpenNode(id,block='',push=true){
 id=String(id);if(!docSafeId(id)||!me||me.role==='guest')return
 const n=dkNode(id)||find(db,'docs',id);if(!n)return toast('سند یا پوشه در دسترس نیست.',null,true)
 if(n.kind==='folder'){
  if(!await dkFinishCurrent())return;DK.folder=id;DK.expanded.add(id);dkOpenAncestors(n);S.doc='';S.edit=false;DK.panel='';DK.panelState=null;DK.mobileTree=false;render(true);return
 }
 if(S.doc===id&&page==='docs'&&block&&window.SimbaNativeDocs?.active(id)){if(push)dkPushDocument(id,block);dkFocusBlock(id,block);return}
 if(!await dkFinishCurrent())return
 if(DK.mode==='project'&&!projectMatch(n,S.docProject)){S.docProject=dkScopeFor(n);DK.lastProject=S.docProject;DK.search='';DK.results=[];DK.seq++}
 S.doc=id;S.edit=false;DK.folder='';DK.panel='';DK.panelState=null;DK.mobileTree=false;DK.pendingBlock=docSafeId(block)?block:''
 dkOpenAncestors(n);if(page!=='docs')go('docs',false);else render(true)
 if(push)dkPushDocument(id,docSafeId(block)?block:'')
 dkAction('recent',{id}).then(()=>{const x=dkNode(id);if(x)x.last_opened=Math.floor(Date.now()/1000);if(page==='docs'&&DK.tab==='recent')refreshDocChrome()}).catch(()=>{})
}
let dkSearchTimer
function dkSearch(q){
 DK.search=String(q).slice(0,200);const n=++DK.seq;clearTimeout(dkSearchTimer);DK.results=[];DK.searchError='';DK.searching=!!DK.search.trim();refreshDocChrome();if(!DK.search.trim())return
 const uid=me?.id,key=dkKey(),scope=S.docProject,val=DK.search.trim();dkSearchTimer=setTimeout(async()=>{try{const r=await api('/doc-search',{q:val,...(scope?{project:scope==='-'?'':scope}:{})});if(r.error)throw Error(r.error);if(n!==DK.seq||me?.id!==uid||page!=='docs'||dkKey()!==key)return;DK.results=Array.isArray(r.results)?r.results:[]}catch(e){if(n===DK.seq)DK.searchError=e.message||'جست‌وجو انجام نشد.'}finally{if(n===DK.seq&&page==='docs'){DK.searching=false;refreshDocChrome()}}},250)
}
function dkContext(){
 if(page==='project')return {project:preferredProject('docs'),parent:null}
 const folder=dkFolder();if(folder?.kind==='folder')return {project:String(folder.project||''),parent:folder.id}
 if(DK.mode==='all')return {project:'',parent:null}
 const n=dkCurrent(),pid=S.docProject==='-'?'':preferredProject('docs'),parent=n&&projectMatch(n,S.docProject)?n.parent||null:null
 return {project:pid||'',parent}
}
function dkProjectChoices(){return '<label>پروژه<select name="project" required>'+opts([['','انتخاب پروژه'],['-','بدون پروژه'],...projects.map(p=>[String(p.id),projectChoice(p)])],'')+'</select></label>'}
function dkNewDocument(){
 const ctx=dkContext();if(page==='docs'&&DK.mode==='all'&&!ctx.parent){pop('سند جدید',form('dknewdoc',field('عنوان سند','title','','required maxlength="300" autofocus')+dkProjectChoices(),'ساخت سند'));return}
 return dkCreateDocument()
}
async function dkCreateDocument(title='سند بدون عنوان',template='',ctx=dkContext()){
 if(!write||!await dkFinishCurrent())return
 const inHub=page==='project',r=await dkAction('document_create',{title,project:ctx.project,parent:ctx.parent,...(template?{template}:{})}),id=String(r.id||r.node?.id||'')
 if(!docSafeId(id))throw Error('شناسه سند جدید معتبر نیست.')
 await pull();if(inHub||DK.mode==='project'){DK.mode='project';S.docProject=ctx.project||'-';DK.lastProject=S.docProject}
 S.doc=id;DK.folder='';DK.panel='';DK.panelState=null;DK.tab='all';DK.search='';DK.mobileTree=false;S.edit=false
 if(page!=='docs')go('docs',false)
 if(ctx.parent)DK.expanded.add(String(ctx.parent))
 await loadDocTree(true,false)
 S.doc=id;S.edit=true;dkPushDocument(id);render(true);toast('سند ساخته شد')
}
async function dkAfterMutation({close=false,finish=false}={}){
 if(close)modal.close();await pull();await loadDocTree(true,false)
 if(page==='docs'){if(finish||!window.SimbaNativeDocs?.active(S.doc))render(true);else refreshDocChrome()}
}
function dkNodeMenu(id){
 const n=dkNode(id);if(!n)return
 const active=dkActive(n),items=`<div class="dk-menu">${btn('dkfavorite:'+id,n.favorite?'برداشتن پین':'پین کردن','','line-btn')}${active&&n.editable?btn('dkrename:'+id,'تغییر نام','pencil','line-btn')+btn('dkmove:'+id,'انتقال به پوشه','folder','line-btn')+btn('dkreorder:'+id+':up','انتقال به بالا','up','line-btn')+btn('dkreorder:'+id+':down','انتقال به پایین','down','line-btn')+btn('dkcategory:'+id,'دسته‌بندی','','line-btn'):''}${n.can_transfer&&!window.SimbaDelegation?.active()?btn('dktransfer:'+id,'انتقال به پروژه دیگر','folder','line-btn'):''}${n.can_archive?(active?btn('dkarchive:'+id,'بایگانی','','line-btn')+btn('dktrash:'+id,'انتقال به زباله‌دان','trash','danger'):n.own_status!=='active'?btn('dkrestore:'+id,'بازیابی','up','line-btn'):'') :''}</div>`
 pop(esc(n.title),items);modal.classList.add('dk-menu-dialog')
}
function dkFolderForm(){if(!write)return;const ctx=dkContext();pop('پوشه جدید',form('dkfolder',field('نام پوشه','title','','required maxlength="300" autofocus')+(ctx.parent?'<input type="hidden" name="project" value="'+esc(ctx.project)+'"><input type="hidden" name="parent" value="'+esc(ctx.parent)+'">':(page==='docs'&&DK.mode==='all'?dkProjectChoices():picks('project','پروژه',projectList(),ctx.project))),'ساخت پوشه'))}
function dkRenameForm(id){const n=dkNode(id);if(!dkCanEdit(n))return;pop('تغییر نام',form('dkrename','<input type="hidden" name="id" value="'+esc(id)+'">'+field('عنوان','title',n.title,'required maxlength="300" autofocus'),'ذخیره'))}
function dkCategoryForm(id){const n=dkNode(id);if(!dkCanEdit(n))return;pop('دسته‌بندی',form('dkcategory','<input type="hidden" name="id" value="'+esc(id)+'">'+field('دسته','category',n.category||'','maxlength="100" list="dk-cat-options"')+'<datalist id="dk-cat-options">'+(dkTree()?.categories||[]).map(x=>'<option value="'+esc(x.title)+'">').join('')+'</datalist>','ذخیره'))}
function dkMoveForm(id){
 const n=dkNode(id);if(!dkCanEdit(n))return
 const candidates=dkNodes().filter(x=>x.kind==='folder'&&x.id!==n.id&&dkActive(x)&&String(x.project||'')===String(n.project||'')&&!dkAncestors(x).some(a=>a.id===n.id)).map(x=>[x.id,dkAncestors(x).map(a=>a.title).join(' / ')||x.title])
 pop('انتقال '+esc(n.title),form('dkmove','<input type="hidden" name="id" value="'+esc(id)+'">'+picks('parent','پوشه مقصد',[['','ریشه پروژه'],...candidates],n.parent||'')+'<small>انتقال فقط در همین پروژه انجام می‌شود.</small>','انتقال'));enhanceChoice8(modal,'select[name=parent]')
}
let dkTransferChoices=null
async function dkTransferForm(id){
 const n=dkNode(id);if(!manage||!n?.can_transfer||window.SimbaDelegation?.active())return
 if(!await dkFinishCurrent())return
 const r=await dkAction('transfer_options',{id});dkTransferChoices={id,projects:r.projects||[]}
 if(!dkTransferChoices.projects.length){pop('انتقال به پروژه دیگر','<p class="muted">پروژه مقصد واجد شرایط وجود ندارد. انتقال به مقصدی با دسترسی گسترده‌تر مجاز نیست.</p>');return}
 const projectsAvailable=dkTransferChoices.projects.map(x=>[x.id,projectChoice(project(x.id))]);pop('انتقال به پروژه دیگر',form('dktransferProject','<input type="hidden" name="id" value="'+esc(id)+'"><p class="muted">سند و تمام زیرصفحه‌های آن با تاریخچه به مقصد منتقل می‌شوند.</p>'+picks('project','پروژه مقصد',projectsAvailable,projectsAvailable[0][0]),'انتخاب پوشه مقصد'))
}
async function dkStatus(id,op){
 const n=dkNode(id);if(!n?.can_archive)return
 const labels={archive:'بایگانی',trash:'انتقال به زباله‌دان',restore:'بازیابی'}
 if(!(op!=='restore'&&(n.kind==='document'||n.kind==='folder')&&window.SimbaRelations?.confirmRemoval?await SimbaRelations.confirmRemoval({kind:n.kind,id},n.title,labels[op],true):await ask(n.title+' — '+labels[op]+' انجام شود؟',labels[op],op!=='restore')))return
 const current=dkCurrent(),affected=current&&(current.id===id||dkAncestors(current).some(a=>a.id===id))
 if(affected&&!await dkFinishCurrent())return
 await dkAction(op,{id});if(affected){S.doc='';S.edit=false;DK.folder='';DK.panel='';DK.panelState=null}
 if(op==='restore')DK.tab='all';await dkAfterMutation({close:true,finish:!!affected})
}
async function dkReorder(id,dir){
 const n=dkNode(id);if(!dkCanEdit(n))return
 const sib=dkNodes().filter(x=>String(x.parent||'')===String(n.parent||'')&&String(x.project||'')===String(n.project||'')).sort((a,b)=>Number(a.position||0)-Number(b.position||0)),i=sib.findIndex(x=>x.id===n.id),position=i+(dir==='up'?-1:1)
 if(position<0||position>=sib.length)return toast('جای دیگری برای انتقال نیست.')
 await dkAction('reorder',{id,position});await dkAfterMutation({close:true})
}
async function dkDrop(source,target){
 const n=dkNode(source),t=dkNode(target);if(!dkCanEdit(n)||!t||source===target||!dkActive(t)||String(n.project||'')!==String(t.project||'')||dkAncestors(t).some(x=>x.id===source))return
 const parent=t.kind==='folder'?t.id:t.parent||null
 const siblings=dkNodes().filter(x=>x.id!==source&&String(x.parent||'')===String(parent||'')&&String(x.project||'')===String(n.project||'')).sort((a,b)=>Number(a.position||0)-Number(b.position||0)),position=t.kind==='folder'?siblings.length:Math.max(0,siblings.findIndex(x=>x.id===target))
 await dkAction('move',{id:source,parent,position});if(parent)DK.expanded.add(String(parent));await dkAfterMutation()
}
function dkTemplates(){
 const show=()=>{const list=dkTree()?.templates||[];pop('کتابخانه الگوها',`<div class="dk-template-list">${list.map(t=>`<article><div><h3>${esc(t.title)}</h3><small>${num(t.block_count)} بلوک · ${t.scope==='builtin'?'آماده':t.scope==='project'?'پروژه':'شخصی'}</small><p>${esc(t.description||'')}</p></div><div class="line">${btn('dktemplate:'+t.id,'پیش‌نمایش','doc','line-btn')}${t.editable?ibtn('dktemplatedelete:'+t.id,'حذف الگو','trash','danger'):''}</div></article>`).join('')||'<p class="muted">الگویی تعریف نشده است.</p>'}</div>${dkCurrent()&&write?btn('dksavetemplate','ذخیره سند فعلی به‌عنوان الگو','plus','line-btn'):''}`);modal.classList.add('dk-template-dialog')}
 if(!dkTree()?.ready)loadDocTree(false,false).then(show).catch(fail);else show()
}
async function dkTemplatePreview(id){
 const t=await dkAction('template_get',{id}),blocks=t.blocks||t.template?.blocks||[],title=t.title||t.template?.title||'الگو',desc=t.description||t.template?.description||''
 const preview=Array.isArray(blocks)?blocks.slice(0,12).map(b=>`<p dir="auto">${esc(String(b?.data?.text||b?.data?.caption||b?.type||'بلوک').replace(/<[^>]*>/g,' ').slice(0,250))}</p>`).join(''):''
 pop('پیش‌نمایش '+esc(title),`<p class="muted">${esc(desc)}</p><div class="dk-template-preview">${preview}</div>${write?form('dktemplatecreate','<input type="hidden" name="template" value="'+esc(id)+'">'+field('عنوان سند جدید','title',title,'required maxlength="300"')+(page==='docs'&&DK.mode==='all'&&!dkContext().parent?dkProjectChoices():''),'ساخت سند از الگو'):''}`)
}
let dkTemplateDraft=null
async function dkSaveTemplate(){
 if(!dkCurrent()||!write||!await dkFinishCurrent())return
 const id=S.doc,r=await api('/native-doc?id='+encodeURIComponent(id)),blocks=r.blocks?.blocks||r.blocks
 if(!Array.isArray(blocks)||!blocks.length)return toast('ابتدا سند را در ویرایشگر داخلی ذخیره کنید.',null,true)
 dkTemplateDraft={doc:id,blocks,project:dkCurrent()?.project||''}
 pop('ذخیره سند به‌عنوان الگو',form('dksavetemplate',field('نام الگو','title',dkCurrent()?.title||'','required maxlength="300"')+field('توضیح','description','','maxlength="500"')+(dkTemplateDraft.project?'<label class="todo"><input type="checkbox" name="shared" value="yes"><span>اشتراک با اعضای مجاز همین پروژه</span></label>':'')+'<small>الگو به‌صورت پیش‌فرض خصوصی است.</small>','ذخیره الگو'))
}

/* ========== پنل دانش: نظرات، نسخه‌ها، خروجی و حضور ========== */
const dkPanelTitles={tasks:'کارهای مرتبط',comments:'نظرات و گفتگو',versions:'تاریخچه نسخه‌ها',storage:'فضای مصرف‌شده'}
let dkAnchor={type:'document'},dkMentionContext=null,dkMentionTimer,dkImportDraft=null
function dkPresenceHTML(){
 const rows=DK.presenceKey.startsWith(String(me?.id??'')+':'+String(S.doc)+':')?(DK.presence?.users||DK.presence?.rows||[]):[]
 const limit=matchMedia('(max-width:760px)').matches?2:3;const label=x=>String(x.name||'همکار')+'، '+(x.editing?'در حال ویرایش':'در حال مشاهده')
 return rows.slice(0,limit).map(x=>`<span class="dk-presence-user" tabindex="0" role="img" aria-label="${esc(label(x))}" title="${esc(label(x))}">${avatar(x.name,x.id).replace(/ title="[^"]*"/,'')}</span>`).join('')+(rows.length>limit?`<span class="dk-presence-more" tabindex="0" title="${esc(rows.slice(limit).map(label).join('؛ '))}" aria-label="${esc(rows.slice(limit).map(label).join('؛ '))}">+${num(rows.length-limit)}</span>`:'')
}
async function dkPresence(force=false){
 if(!me||page!=='docs'||document.hidden||!S.doc||!dkCurrent())return
 const id=S.doc,uid=me.id,editing=!!(S.edit&&dkCanEdit(dkCurrent())),key=String(uid)+':'+id+':'+editing,now=Date.now()
 if(!force&&DK.presenceKey===key&&now-(DK.presenceAt||0)<18000)return
 if(DK.presenceKey!==key)DK.presence=null;DK.presenceKey=key;DK.presenceAt=now
 try{const r=await api('/doc-presence',{doc:id,editing});if(me?.id!==uid||S.doc!==id||page!=='docs'||DK.presenceKey!==key)return;DK.presence=r;const box=$('#dk-presence');if(box)box.innerHTML=dkPresenceHTML()}catch{}
}
setInterval(()=>dkPresence(),20000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)dkPresence(true)})
function dkReadAnchor(){
 try{const a=window.SimbaNativeDocs?.selectionAnchor?.(S.doc);if(!a||!docSafeId(a.block))return {type:'document'}
  const out={type:'block',block:String(a.block)}
  const column=a.column??a.col;if(Number.isInteger(a.row)&&Number.isInteger(column)&&a.row>=0&&column>=0)Object.assign(out,{type:'cell',row:a.row,column})
  else if(Number.isInteger(a.start)&&Number.isInteger(a.end)&&a.start>=0&&a.end>=a.start)Object.assign(out,{type:'text',start:a.start,end:a.end})
  if(typeof a.quote==='string'&&a.quote)out.quote=a.quote.slice(0,500);return out
 }catch{return {type:'document'}}
}
function dkAnchorLabel(a){if(!a||a.type==='document')return 'کل سند';if(a.type==='cell')return 'سلول جدول '+num(a.row+1)+'، '+num(a.column+1);if(a.type==='text')return 'بخش انتخاب‌شده از متن';return 'بلوک انتخاب‌شده'}
function dkCommentKey(doc=S.doc){return String(me?.id??'')+':'+String(doc||'')}
function dkCurrentComments(){
 const key=dkCommentKey();if(DK.commentState?.key!==key){DK.commentState={key,doc:S.doc,data:null,error:'',loading:false,checkedAt:0};dkAnchor={type:'document'};DK.capturedAnchor=null}
 return DK.commentState
}
function dkSaveCommentDraft(){
 const f=$('#dk-comment-form'),t=f?.querySelector('[name=text]');if(!f||!t||f.dataset.user!==String(me?.id))return
 const key=dkCommentKey(f.dataset.doc);if(t.value)DK.commentDraft.set(key,{text:t.value,mentions:DK.mentions.get(f)||[]});else DK.commentDraft.delete(key)
}
function dkRestoreCommentDraft(){
 const f=$('#dk-comment-form'),draft=DK.commentDraft.get(dkCommentKey());if(!f||!draft||f.dataset.doc!==String(S.doc)||f.dataset.user!==String(me?.id))return
 f.querySelector('[name=text]').value=draft.text;DK.mentions.set(f,draft.mentions)
}
function dkCommentsBody(){
 const state=dkCurrentComments()
 if(state.error)return '<p class="danger" role="alert">'+esc(state.error)+'</p>'+btn('dkcommentsrefresh','تلاش دوباره','refresh','line-btn')+(state.data?dkCommentsHTML(state.data):'')
 if(!state.data)return '<p class="muted" role="status">در حال بارگذاری نظرات…</p>'
 return dkCommentsHTML(state.data)
}
function dkCommentsSection(){return '<section id="dk-comments" class="dk-comments-section" aria-labelledby="dk-comments-title"><header><h2 id="dk-comments-title">نظرات و گفتگو</h2>'+'<button type="button" class="ic line-btn dk-comments-refresh" data-act="dkcommentsrefresh" title="تازه‌سازی نظرات" aria-label="تازه‌سازی نظرات">'+(window.SimbaIcons?.render('refresh-cw',{size:20})||'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 0 1 16-6l2 2M21 3v5h-5M21 12a9 9 0 0 1-16 6l-2-2M3 21v-5h5"/></svg>')+'</button>'+'</header><div id="dk-comments-body">'+dkCommentsBody()+'</div></section>'}
function dkRefreshComments(force=false){
 const el=$('#dk-comments-body');if(!el||page!=='docs'||!dkCurrent())return
 const input=$('#dk-comment-form [name=text]',el),focus=input===document.activeElement,pos=focus?[input.selectionStart,input.selectionEnd]:null
 if(!force&&el.contains(document.activeElement)&&document.activeElement?.matches('input,textarea,select'))return
 dkSaveCommentDraft();el.innerHTML=dkCommentsBody();dkRestoreCommentDraft()
 if(focus){const t=$('#dk-comment-form [name=text]',el);t?.focus({preventScroll:true});try{t?.setSelectionRange(...pos)}catch{}}
}
async function dkLoadComments(force=false){
 if(!me||page!=='docs'||!S.doc||!dkCurrent())return
 const id=S.doc,uid=me.id,state=dkCurrentComments();if(state.loading){if(force)state.again=true;return state.promise}if(!force&&(state.data||state.error))return
 const valid=()=>DK.commentState===state&&me?.id===uid&&S.doc===id&&page==='docs'&&!!dkCurrent()
 state.loading=true;const priorError=state.error;state.error='';const previous=state.data
 if(!previous)dkRefreshComments(true)
 state.promise=(async()=>{try{const result=await api('/doc-comments?id='+encodeURIComponent(id));if(result.error)throw Error(result.error);if(!valid())return;state.data=result;state.error=''}catch(e){if(valid()){state.error=e.message||'دریافت نظرات ناموفق بود.';if([403,404].includes(e.status))state.data=null}}finally{state.loading=false;state.checkedAt=Date.now();if(valid()){if(!previous||priorError!==state.error||JSON.stringify(previous)!==JSON.stringify(state.data))dkRefreshComments(true);if(state.again){state.again=false;dkLoadComments(true)}}}})()
 return state.promise
}
function dkPanelRefresh(force=false){
 const el=$('#dk-panel-holder');if(!el||page!=='docs'||!dkCurrent())return
 const old=$('#dk-comment-form',el),input=old?.querySelector('[name=text]'),draft=old?.dataset.doc===String(S.doc)?input?.value||'':'',mentions=old&&old.dataset.doc===String(S.doc)?DK.mentions.get(old):null,focus=input===document.activeElement,pos=focus?[input.selectionStart,input.selectionEnd]:null
 if(!force&&el.contains(document.activeElement)&&document.activeElement?.matches('input,textarea,select'))return
 const compare=DK.panel==='versions'?Object.fromEntries([...el.querySelectorAll('#dkcompare select')].map(x=>[x.name,x.value])):{},bodyScroll=el.querySelector('.dk-panel-body')?.scrollTop||0;
 el.innerHTML=dkPanelHTML();el.hidden=!DK.panel
 if(DK.panel==='versions'){for(const x of el.querySelectorAll('#dkcompare select'))if(compare[x.name]&&[...x.options].some(o=>o.value===compare[x.name]))x.value=compare[x.name];const body=el.querySelector('.dk-panel-body');if(body)body.scrollTop=bodyScroll}
 const f=$('#dk-comment-form',el);if(f&&draft){const t=$('[name=text]',f);t.value=draft;if(mentions)DK.mentions.set(f,mentions);if(focus){t.focus({preventScroll:true});try{t.setSelectionRange(...pos)}catch{}}}
}
async function dkLoadPanel(kind=DK.panel,force=false,background=false){
 if(!me||page!=='docs'||DK.panel!==kind||!S.doc||!dkCurrent()||!dkPanelTitles[kind]||(kind==='versions'&&!manage))return
 const id=S.doc,uid=me.id,key=uid+':'+id+':'+kind,prior=DK.panelState
 if(prior?.key===key&&prior.loading){if(force)prior.again=true;return prior.promise}
 if(!force&&prior?.key===key)return
 const same=prior?.key===key,prevData=same?prior.data:null,prevError=same?prior.error:'',state={key,kind,doc:id,loading:true,data:prevData,error:prevError,checkedAt:same?prior.checkedAt||0:0,again:false};DK.panelState=state
 const valid=()=>DK.panelState===state&&me?.id===uid&&S.doc===id&&page==='docs'&&DK.panel===kind
 if(!prevData&&!background){refreshDocChrome();dkPanelRefresh(true)}
 if(kind==='tasks'){dkPanelRefresh(true);return}
 const path={comments:'/doc-comments',versions:'/doc-versions',storage:'/doc-storage'}[kind]
 state.promise=(async()=>{try{const result=await api(path+'?id='+encodeURIComponent(id));if(result.error)throw Error(result.error);if(!valid())return;state.data=result;state.error=''}catch(err){if(!valid())return;state.error=err.message||'دریافت اطلاعات ناموفق بود.'}
 finally{state.loading=false;state.checkedAt=Date.now();if(valid()){const changed=!prevData||prevError!==state.error||JSON.stringify(prevData)!==JSON.stringify(state.data);if(changed)dkPanelRefresh(true);if(state.again)dkLoadPanel(kind,true,true)}}})();return state.promise
}
function dkRefreshVersions(minAge=12000){
 if(document.hidden||page!=='docs'||DK.panel!=='versions'||!manage||!me||!dkCurrent())return
 if(DK.panelState?.loading||Date.now()-(DK.panelState?.checkedAt||0)<minAge)return
 dkLoadPanel('versions',true,true)
}
setInterval(()=>dkRefreshVersions(),20000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)dkRefreshVersions(3000)})
window.addEventListener('focus',()=>dkRefreshVersions(3000))
function dkOpenPanel(kind){if(!dkCurrent()||!dkPanelTitles[kind]||kind==='versions'&&!manage)return;if(kind==='comments'){if(S.edit){DK.capturedAnchor=null;toast('برای مشاهده نظرات، پایان ویرایش را بزنید.');return}dkAnchor=DK.capturedAnchor||dkReadAnchor();DK.capturedAnchor=null;dkRefreshComments(true);$('#dk-comments')?.scrollIntoView({block:'start'});dkLoadComments();return}if(DK.panel===kind){DK.panel='';DK.panelState=null;refreshDocChrome();return}DK.panel=kind;DK.panelState=null;refreshDocChrome();if(kind==='tasks'){$('#dk-panel-holder button')?.focus({preventScroll:true});return}if(matchMedia('(max-width:1180px)').matches)$('#dk-panel-holder')?.scrollIntoView({block:'nearest'});dkLoadPanel(kind,true)}
function dkPanelHTML(){
 const title=dkPanelTitles[DK.panel]||'جزئیات',state=DK.panelState
 if(!DK.panel)return ''
 if(DK.panel==='tasks'){const tasks=dkLinkedTasks(dkCurrent());return '<header class="dk-panel-head"><h2>کارهای مرتبط · '+num(tasks.length)+'</h2>'+ibtn('dkpanelclose','بستن پنل','x')+'</header><div class="dk-panel-body dk-linked-tasks">'+(tasks.length?tasks.map(row).join(''):'<p class="muted">هنوز کاری به این سند مرتبط نشده است.</p>')+'</div>'}
 const content=!state||state.loading&&!state.data?'<p class="dk-loading muted">در حال بارگذاری…</p>':state.error?`<p class="danger" role="alert">${esc(state.error)}</p>${btn('dkpanelrefresh','تلاش دوباره','refresh','line-btn')}${DK.panel==='versions'&&state.data?dkVersionsHTML(state.data):''}`:DK.panel==='comments'?dkCommentsHTML(state.data||{}):DK.panel==='versions'?dkVersionsHTML(state.data||{}):dkStorageHTML(state.data||{})
 return `<header class="dk-panel-head"><h2>${title}</h2><span class="line">${DK.panel==='versions'?'':ibtn('dkpanelrefresh','تازه‌سازی','refresh')}${ibtn('dkpanelclose','بستن پنل','x')}</span></header><div class="dk-panel-body">${content}</div>`
}
const dkSafeHref=href=>/^\/?#(?:document=[a-zA-Z0-9_-]{1,64}(?:&block=[a-zA-Z0-9_-]{1,64})?|task=[a-zA-Z0-9_-]{1,64}|workbook=[a-zA-Z0-9_-]{1,64}(?:&row=[a-zA-Z0-9_-]{1,64})?|project=[a-zA-Z0-9_-]{1,64}|member=[a-zA-Z0-9_-]{1,64})$/.test(String(href||''))?String(href):''
function dkStamp(value){if(value==null||value==='')return '—';try{let time;if(typeof value==='number'||/^\d+$/.test(String(value)))time=new Date(Number(value)*(Number(value)<1e11?1000:1));else time=new Date(String(value));if(!Number.isFinite(time.getTime()))return '—';return new Intl.DateTimeFormat('fa-IR',{dateStyle:'short',timeStyle:'short',timeZone:'Asia/Tehran'}).format(time)}catch{return '—'}}
const dkMentionKinds={user:'عضو',task:'کار',document:'سند',workbook:'کاربرگ',record:'رکورد'}
function dkMentionLinks(items){return (Array.isArray(items)?items:[]).filter(x=>x&&x.label).map(x=>{const href=dkSafeHref(x.href);return href?`<a href="${esc(href)}" class="dk-mention" title="${esc(dkMentionKinds[x.kind]||'ارجاع')}">@${esc(x.label)}</a>`:`<span class="dk-mention">@${esc(x.label)}</span>`}).join(' ')}
function dkCommentInput(id='dk-comment-text'){return `<label>متن نظر<textarea id="${id}" name="text" data-dk-mention="true" rows="3" maxlength="4000" required placeholder="نظر یا @ارجاع به همکار، کار یا سند…"></textarea></label><div class="dk-mention-results" aria-live="polite"></div>`}
function dkCommentsHTML(data){
 const threads=Array.isArray(data.threads)?data.threads:[],n=dkCurrent()
 const formHTML=dkCanEdit(n)?`<form id="dk-comment-form" class="dk-comment-form stack" data-doc="${esc(S.doc)}" data-user="${esc(me?.id)}"><div class="row"><small>پیوند نظر: <strong>${esc(dkAnchorLabel(dkAnchor))}</strong></small>${btn('dkanchor:selection','انتخاب فعلی','','line-btn')}${dkAnchor.type!=='document'?btn('dkanchor:document','کل سند','','line-btn'):''}</div>${dkAnchor.quote?`<blockquote dir="auto">${esc(dkAnchor.quote)}</blockquote>`:''}${dkCommentInput()}<button type="submit" class="primary">ثبت نظر</button></form>`:'<p class="muted">این سند فقط خواندنی است.</p>'
 return formHTML+`<div class="dk-thread-list">${threads.map(t=>`<article class="dk-thread ${t.resolved?'dk-thread-resolved':''}"><div class="row"><strong>${esc(dkAnchorLabel(t.anchor))}</strong><small>${t.resolved?'حل‌شده':'باز'}</small></div>${t.anchor_missing?'<small class="danger">بلوک مرتبط در نسخه فعلی موجود نیست.</small>':t.anchor?.block?btn('dkfocusblock:'+t.anchor.block,'رفتن به بلوک','','line-btn'):''}${t.anchor?.quote?`<blockquote dir="auto">${esc(t.anchor.quote)}</blockquote>`:''}${(t.items||[]).map(c=>`<div class="dk-message"><div class="row"><strong>${esc(c.name||'عضو تیم')}</strong><small>${c.created?dkStamp(c.created):''}</small></div><p dir="auto">${esc(c.body||'')}</p><div class="dk-mentions">${dkMentionLinks(c.mentions)}</div></div>`).join('')}${dkCanEdit(n)?`<div class="line dk-thread-actions">${!t.resolved?btn('dkreply:'+t.id,'پاسخ','chat','line-btn'):''}${btn('dkthread:'+t.id+':'+(t.resolved?'reopen':'resolve'),t.resolved?'بازگشایی':'حل‌شده','check','line-btn')}</div>`:''}</article>`).join('')||'<p class="muted dk-loading">هنوز نظری ثبت نشده است.</p>'}</div>`
}
function dkMentionInput(input){
 const f=input.form;if(!f||!S.doc)return;const box=$('.dk-mention-results',f);if(!box)return
 clearTimeout(dkMentionTimer);const pre=input.value.slice(0,input.selectionStart),m=pre.match(/@([^\s@]{0,40})$/),seq=++DK.mentionSeq;if(!m){box.innerHTML='';return}
 const q=m[1],doc=S.doc,start=pre.length-m[0].length,end=input.selectionStart;box.innerHTML='<small>در حال یافتن ارجاع…</small>'
 dkMentionTimer=setTimeout(async()=>{try{const r=await api('/doc-mentions?id='+encodeURIComponent(doc)+'&q='+encodeURIComponent(q));if(seq!==DK.mentionSeq||!input.isConnected||S.doc!==doc)return;const items=(r.items||[]).filter(x=>dkMentionKinds[x.kind]&&x.id!=null&&typeof x.label==='string');dkMentionContext={input,form:f,items,doc,start,end,seq};box.innerHTML=items.map((x,i)=>`<button type="button" class="dk-mention-option" data-act="dkmention:${i}"><strong>${esc(x.label)}</strong><small>${esc(dkMentionKinds[x.kind])}</small></button>`).join('')||'<small class="muted">مورد مجازی پیدا نشد.</small>'}catch(e){if(seq===DK.mentionSeq)box.textContent=e.message||'دریافت ارجاع‌ها ممکن نشد.'}},250)
}
function dkPickMention(i){
 const c=dkMentionContext,x=c?.items?.[Number(i)];if(!c||!x||!c.input.isConnected||c.doc!==S.doc||c.seq!==DK.mentionSeq)return
 const {input,form,start,end}=c;input.setRangeText('@'+x.label+' ',start,end,'end');const a=DK.mentions.get(form)||[];if(!a.some(y=>y.kind===x.kind&&String(y.id)===String(x.id)&&String(y.row||'')===String(x.row||'')))a.push(x);DK.mentions.set(form,a);$('.dk-mention-results',form).innerHTML='';DK.mentionSeq++;dkMentionContext=null;input.focus()
}
function dkMentionsFor(f,text){return (DK.mentions.get(f)||[]).filter(x=>text.includes('@'+x.label)).map(x=>({kind:x.kind,id:x.id,...(x.row?{row:x.row}:{})}))}
async function dkSubmitComment(f,op,thread=null){
 const input=$('[name=text]',f),text=input.value.trim(),doc=S.doc;if(!dkCanEdit(dkCurrent())||!text)throw Error('متن نظر را وارد کنید.')
 const data={doc,op,text,mentions:dkMentionsFor(f,text),...(thread?{thread}:{anchor:dkAnchor})};const r=await api('/doc-comment-action',data);if(r.error)throw Error(r.error);input.value='';DK.mentions.delete(f);DK.commentDraft.delete(dkCommentKey(doc));if(S.doc===doc&&page==='docs'){dkAnchor={type:'document'};if(modal.open)modal.close();await dkLoadComments(true)}toast('نظر ثبت شد')
}
function dkReplyForm(thread){if(!dkCanEdit(dkCurrent()))return;pop('پاسخ به گفتگو',form('dkreply','<input type="hidden" name="thread" value="'+esc(thread)+'">'+dkCommentInput('dk-reply-text'),'ثبت پاسخ'))}
async function dkThreadState(id,op){if(!dkCanEdit(dkCurrent())||!['resolve','reopen'].includes(op))return;const r=await api('/doc-comment-action',{doc:S.doc,op,thread:id});if(r.error)throw Error(r.error);await dkLoadComments(true)}

function dkVersionsHTML(data){
 if(!manage)return '<p class="muted">دسترسی نمایش نسخه‌ها ویژه مدیران است.</p>'
 const rows=Array.isArray(data.rows)?data.rows:[],items=rows.map(v=>[v.id,(v.name||v.title||'نسخه')+(v.ts?' · '+dkStamp(v.ts):'')])
 return `${rows.length>=2?form('dkcompare',picks('left_id','نسخه اول',items,rows[1]?.id)+picks('right_id','نسخه دوم',items,rows[0]?.id),'مقایسه دو نسخه'):''}<div class="dk-version-list">${rows.map(v=>`<article><div class="row"><strong dir="auto">${esc(v.name||v.title||'نسخه '+v.id)}</strong><small>${v.ts?dkStamp(v.ts):''}</small></div><small>${esc(v.author_name||'عضو تیم')} · ${num(v.block_count||0)} بلوک</small><p dir="auto">${esc(v.preview||'')}</p><div class="line">${btn('dkversionview:'+v.id,'مشاهده نسخه','doc','line-btn')}${btn('dkversionname:'+v.id,'نام‌گذاری','','line-btn')}${v.restorable?btn('dkversionrestore:'+v.id,'بازگردانی','up','line-btn'):''}</div></article>`).join('')||'<p class="muted dk-loading">هنوز نسخه ذخیره شده‌ای وجود ندارد.</p>'}</div>`
}
async function dkVersionView(id){if(!manage||!dkCurrent())return;const doc=S.doc,r=await api('/doc-version-action',{doc,op:'view',version_id:id});if(r.error)throw Error(r.error);if(S.doc!==doc)return;let val=typeof r.content==='string'?r.content:typeof r.body==='string'?r.body:'';if(!val&&Array.isArray(r.blocks))val=r.blocks.map(b=>typeof b.data?.text==='string'?b.data.text:typeof b.data?.code==='string'?b.data.code:JSON.stringify(b.data||{})).join('\n\n');pop('مشاهده نسخه',`<div class="stack"><strong dir="auto">${esc(r.name||r.title||'نسخه سند')}</strong><small class="muted">${dkStamp(r.ts)}</small><pre class="dk-version-full" dir="auto">${esc(val||'نسخه بدون متن')}</pre></div>`)}
function dkVersionName(id){if(!manage)return;const v=DK.panelState?.data?.rows?.find(x=>String(x.id)===String(id));if(!v)return;pop('نام نسخه',form('dkversionname','<input type="hidden" name="version_id" value="'+esc(id)+'">'+field('نام نسخه','name',v.name||'','required maxlength="120" autofocus'),'ذخیره نام'))}
function dkDiffValue(v){if(v===null||v===undefined)return '—';if(typeof v==='string')return v;try{return JSON.stringify(v,null,2)}catch{return String(v)}}
async function dkCompare(left,right){
 if(!manage||String(left)===String(right))throw Error('دو نسخه متفاوت انتخاب کنید.')
 const r=await api('/doc-version-action',{doc:S.doc,op:'compare',left_id:left,right_id:right});if(r.error)throw Error(r.error)
 const changes=Array.isArray(r.changes)?r.changes:[],status={added:'افزوده',deleted:'حذف‌شده',changed:'تغییر یافته',moved:'جابه‌جا شده'}
 const content=r.comparable===false?`<p class="muted">شناسه بلوک‌ها قابل مقایسه نیست؛ پیش‌نمایش دو نسخه:</p><div class="dk-diff-two"><pre dir="auto">${esc(r.left_preview||'')}</pre><pre dir="auto">${esc(r.right_preview||'')}</pre></div>`:changes.map(c=>`<details class="dk-diff-item"><summary><b class="dk-diff-${esc(c.status)}">${esc(status[c.status]||c.status)}</b> · ${esc(c.type||'بلوک')} ${c.before_index!=null?num(c.before_index+1):''} ${c.after_index!=null?' ← '+num(c.after_index+1):''}</summary><div class="dk-diff-two"><div><small>قبل</small><pre dir="auto">${esc(dkDiffValue(c.before).slice(0,8000))}</pre></div><div><small>بعد</small><pre dir="auto">${esc(dkDiffValue(c.after).slice(0,8000))}</pre></div></div>${(c.cells||[]).length?`<div class="dk-diff-cells">${c.cells.map(x=>`<p>سلول ${num(x.row+1)}، ${num(x.column+1)}: <del>${esc(dkDiffValue(x.before))}</del> <ins>${esc(dkDiffValue(x.after))}</ins></p>`).join('')}</div>`:''}</details>`).join('')||'<p class="muted">تغییر بلوکی پیدا نشد.</p>'
 pop('مقایسه نسخه‌ها',`<p>${r.title_changed?'عنوان تغییر کرده است. ':''}${r.body_changed?'محتوا تغییر کرده است.':''}${r.truncated?' · نمایش محدود شده است.':''}</p><div class="dk-diff">${content}</div>`);modal.classList.add('dk-wide-dialog')
}
async function dkFingerprint(id){
 const remote=await api('/native-doc?id='+encodeURIComponent(id)),local=window.SimbaNativeDocs?.state?.(id)||{}
 const token={};for(const k of ['rev','legacy_rev','base','body_sha'])token[k]=Object.prototype.hasOwnProperty.call(remote,k)?remote[k]:local[k]
 if(Object.values(token).some(x=>x===undefined))throw Error('نسخه فعلی سند قابل شناسایی نیست. صفحه را دوباره بررسی کنید.')
 return token
}
async function dkRestoreVersion(version){
 if(!manage||!dkCurrent()||!await ask('محتوای فعلی با نسخه انتخابی جایگزین می‌شود. بازگردانی انجام شود؟','بازگردانی'))return
 const id=S.doc;if(!await dkFinishCurrent())return;const token=await dkFingerprint(id),r=await api('/doc-version-action',{doc:id,op:'restore',version_id:version,...token})
 if(r.error)throw Error(r.error);S.edit=false;window.SimbaNativeDocs?.detach();await pull();await loadDocTree(true,false);DK.panelState=null;render(true);await dkLoadPanel('versions',true);toast('نسخه بازگردانی شد.')
}
function dkBytes(n){n=Number(n);if(!Number.isFinite(n))return '—';const i=n>0?Math.min(4,Math.max(0,Math.floor(Math.log(n)/Math.log(1024)))):0;return (n/1024**i).toLocaleString('fa-IR',{maximumFractionDigits:2})+' '+['بایت','KiB','MiB','GiB','TiB'][i]}
function dkStorageHTML(data){return `<div class="dk-storage-list">${[['حجم منطقی سند',dkBytes(data.logical_bytes)],['حجم ذخیره‌شده',dkBytes(data.stored_bytes)],['پیوست‌های خام',dkBytes(data.attachment_raw_bytes)],['پیوست‌های یکتا',dkBytes(data.unique_attachment_bytes)],['تاریخچه نسخه‌ها',dkBytes(data.history_bytes)],['پیوست‌های فقط تاریخچه',data.history_only_attachment_count==null?'—':num(data.history_only_attachment_count)],['اسناد ساخته‌شده توسط شما',data.user_created_documents==null?'—':num(data.user_created_documents)],['حجم منطقی شما',dkBytes(data.user_logical_bytes)],['سقف فضا',dkBytes(data.limit_bytes)]].map(([label,value])=>`<div><span>${label}</span><b dir="auto">${esc(value)}</b></div>`).join('')}</div>`}
function dkDocumentActions(){
 const n=dkCurrent();if(!n)return
 pop('عملیات سند',`<div class="dk-menu">${manage?btn('dkpanel:versions','تاریخچه نسخه‌ها','clock','line-btn'):''}${window.SimbaRelations?btn('dkrelated','اطلاعات مرتبط','link','line-btn'):''}${btn('dkmenu:'+n.id,'مدیریت نام، دسته و پوشه','folder','line-btn')}${btn('dkexport','خروجی سند','download','line-btn')}${dkCanEdit(n)?btn('dkimportreplace','ورود و جایگزینی JSON','upload','line-btn')+btn('dksavetemplate','ذخیره به‌عنوان الگو','table','line-btn'):''}${btn('dkpanel:storage','جزئیات حجم سند','disk','line-btn')}${btn('dkcopylink','کپی پیوند سند','','line-btn')}</div>`)
}
function dkExportForm(){if(!dkCurrent())return;pop('دریافت سند',form('dkexport',picks('kind','قالب',[['json','JSON (قابل بازیابی)'],['md','Markdown'],['html','HTML'],['pdf','PDF']],'json')+picks('source','منبع',[['current','نسخه فعلی'],['blocks','نسخه بلوکی ذخیره‌شده']],'blocks'),'دریافت فایل'))}
function dkExport(d){const doc=S.doc;if(!dkCurrent()||!['json','md','html','pdf'].includes(d.kind)||!['current','blocks'].includes(d.source))throw Error('قالب خروجی معتبر نیست.');const a=document.createElement('a');a.href='/doc-export?id='+encodeURIComponent(doc)+'&kind='+encodeURIComponent(d.kind)+'&source='+encodeURIComponent(d.source);a.download=(dkCurrent().title||'سند')+'.'+d.kind;a.hidden=true;document.body.append(a);a.click();a.remove();modal.close()}
async function dkImportForm(replace=false){
 if(!write||replace&&!dkCanEdit(dkCurrent()))return
 if(replace&&!await dkFinishCurrent())return
 DK.importContext={doc:replace?S.doc:'',project:replace?dkCurrent()?.project||'':dkContext().project};dkImportDraft=null
 pop(replace?'ورود JSON و جایگزینی سند':'ورود سند JSON',form('dkimport',`<p class="muted">${replace?'پیش‌نمایش را بررسی کنید؛ جایگزینی فقط بعد از تأیید شما انجام می‌شود.':'فایل خروجی JSON سیمبا را انتخاب کنید. سند جدید در پروژه انتخابی ساخته می‌شود.'}</p><label>فایل سند<input type="file" name="file" accept=".json,application/json" required></label>${replace?'':page==='docs'&&DK.mode==='all'&&!dkContext().parent?dkProjectChoices():picks('project','پروژه',projectList(),DK.importContext.project)}<div id="dk-import-preview"></div>`,'پیش‌نمایش'))
}
function dkImportPreviewHTML(r){
 const errors=r.errors||r.validation_errors||[],warnings=r.warnings||r.compatibility_warnings||[],total=r.totals||{},summary=Object.entries(total).filter(([,v])=>typeof v==='number').map(([k,v])=>`<p>${esc(({blocks:'بلوک‌ها',attachments:'پیوست‌ها',bytes:'حجم بایت',rows:'ردیف‌ها'})[k]||k)}: ${num(v)}</p>`).join('')
 return `<div class="dk-import-summary"><strong>پیش‌نمایش ورود</strong>${r.title?`<p>عنوان: ${esc(r.title)}</p>`:''}${summary}${Array.isArray(warnings)?warnings.map(x=>`<p class="muted">${esc(x.message||x)}</p>`).join(''):''}${Array.isArray(errors)?errors.map(x=>`<p class="danger">${esc(x.message||x)}</p>`).join(''):''}${r.preview?`<p dir="auto">${esc(typeof r.preview==='string'?r.preview.slice(0,1000):'')}</p>`:''}</div>`
}
async function dkImport(d,f){
 const file=f.elements.file.files[0],ctx=DK.importContext;if(!file||!ctx)throw Error('فایل JSON را انتخاب کنید.')
 if(file.size>8*1024*1024)throw Error('حداکثر حجم فایل ورودی ۸ مگابایت است.')
 const projectId=ctx.doc?ctx.project:d.project==='-'?'':d.project||'',sig=[file.name,file.size,file.lastModified,ctx.doc,projectId].join('|')
 if(!dkImportDraft||dkImportDraft.sig!==sig){
  let data;try{data=JSON.parse(await file.text())}catch{throw Error('فایل JSON معتبر نیست.')}
  if(data?.format!=='simba.document'||data.version!==1)throw Error('فایل باید خروجی JSON نسخه ۱ سیمبا باشد.')
  const token=ctx.doc?await dkFingerprint(ctx.doc):{},payload={...(ctx.doc?{doc:ctx.doc}:{project:projectId}),data,...token},r=await api('/doc-import',{...payload,preview:true})
  if(r.error)throw Error(r.error);$('#dk-import-preview',f).innerHTML=dkImportPreviewHTML(r)
  if((r.errors||r.validation_errors||[]).length||r.compatible===false||r.ok===false)return
  dkImportDraft={sig,payload,ctx};$('button:not([type=button])',f).textContent=ctx.doc?'جایگزینی نهایی':'ورود نهایی';return
 }
 const draft=dkImportDraft;if(ctx.doc&&!await ask('محتوای فعلی سند با فایل انتخاب‌شده جایگزین شود؟','جایگزینی'))return
 const r=await api('/doc-import',{...draft.payload,preview:false});if(r.error)throw Error(r.error);const id=String(ctx.doc||r.doc?.id||r.doc||r.id||r.document?.id||'');if(!docSafeId(id))throw Error('شناسه سند واردشده معتبر نیست.')
 modal.close();dkImportDraft=null;window.SimbaNativeDocs?.detach();await pull();S.docProject=projectId||'-';S.doc=id;S.edit=false;DK.folder='';DK.tab='all';DK.search='';DK.panel='';DK.panelState=null
 await loadDocTree(true,false);dkPushDocument(id);if(page!=='docs')go('docs',false);else render(true);toast('سند وارد شد')
}

/* ========== صفحه‌ها ========== */
function taskProjects116(){return Array.isArray(S.taskProjects)&&S.taskProjects.length?[...new Set(S.taskProjects.map(String))]:(S.project?[String(S.project)]:[])}
function taskMembers116(){return Array.isArray(S.taskMembers)?[...new Set(S.taskMembers.map(String))]:[]}
function taskMine116(){return !!S.taskMine||S.quick==='mine'}
function taskScope116(){return S.quick==='mine'?'all':S.quick}
function taskProjectSet116(ids){S.taskProjects=[...new Set(ids.map(String))];S.project=S.taskProjects.length===1?S.taskProjects[0]:''}
function taskMemberSet116(ids){S.taskMembers=[...new Set(ids.map(String))];S.owner=''}
function taskBase95(){return {project:S.project,projects:taskProjects116(),scope:taskScope116(),mine:taskMine116(),members:taskMembers116(),owner:S.owner,q:S.q,...(S.dueFilter?{due:S.dueFilter}:{})}}
function taskRestore116(b,w){taskProjectSet116(Array.isArray(b.projects)?b.projects:(b.project?[String(b.project)]:[]));taskMemberSet116(Array.isArray(b.members)?b.members:[]);S.owner=b.owner||'';S.taskMine=!!b.mine||b.scope==='mine';S.quick=b.scope==='mine'?'all':b.scope||'all';S.q=b.q||'';S.dueFilter=b.due||null;if(window.SimbaTaskViews?.isView(w))S.view=w}
function taskFilterReset116(){taskProjectSet116([]);taskMemberSet116([]);S.taskMine=false;S.quick='all';S.dueFilter=null}
function taskProjectOptions116(){return [['-','بدون پروژه'],...projects.map(p=>[String(p.id),projectChoice(p)])]}
function taskMemberOptions116(){const list=active().filter(p=>me.role!=='guest'||String(p.id)===String(me.id));return [['-','بدون مسئول'],...list.map(p=>[String(p.id),p.name])]}
function taskChoice116(kind){const isProject=kind==='projects',options=isProject?taskProjectOptions116():taskMemberOptions116(),sel=isProject?taskProjects116():taskMembers116(),label=isProject?'پروژه':'مسئول',all=isProject?'همهٔ پروژه‌ها':'همهٔ اعضا',selected=sel.length===1?options.find(x=>x[0]===sel[0])?.[1]||label:sel.length?num(sel.length)+' '+(isProject?'پروژه':'عضو'):(!isProject&&S.owner?S.owner:all);
 return '<details class="task116-multi" name="task116-choices" data-task116-kind="'+kind+'"><summary aria-label="'+esc('انتخاب '+label+'، '+selected)+'"><span>'+esc(selected)+'</span>'+icon('disclosure')+'</summary><div class="task116-options"><input data-task116-search type="search" autocomplete="off" placeholder="جست‌وجو…" aria-label="جست‌وجوی '+label+'"><div class="task116-option-list" role="group" aria-label="'+label+'">'+options.map(([id,n])=>'<label class="task116-option" data-task116-label="'+esc(n)+'"><input type="checkbox" value="'+esc(id)+'" '+(sel.includes(id)?'checked':'')+'><span dir="auto">'+esc(n)+'</span></label>').join('')+'<p class="muted task116-no-results" hidden>نتیجه‌ای یافت نشد.</p></div><div class="task116-choice-actions"><button type="button" class="line-btn" data-act="task116clear:'+kind+'">'+all+'</button><button type="button" class="primary" data-act="task116apply:'+kind+'">اعمال</button></div><small class="muted">بدون انتخاب، همهٔ موارد مجاز نمایش داده می‌شوند.</small></div></details>'
}
function taskScopeControl116(){const mine=taskMine116();return me.role==='guest'?'':'<div class="task116-scope" role="group" aria-label="دامنهٔ کارها">'+['mine','all'].map((k,i)=>'<button type="button" data-act="task116mine:'+k+'" aria-pressed="'+(k==='mine'?mine:!mine)+'" title="'+(i?'همه کارها':'کارهای من')+'" aria-label="'+(i?'همه کارها':'کارهای من')+'"><span class="task116-wide">'+(i?'همه کارها':'کارهای من')+'</span><span class="task116-narrow" aria-hidden="true">'+(i?'همه':'من')+'</span></button>').join('')+'</div>'}
ICON.tasktimeline='<path d="M3 5v14M3 7h8M3 12h14M3 17h9"/><circle cx="11" cy="7" r="1.5"/><circle cx="17" cy="12" r="1.5"/><circle cx="12" cy="17" r="1.5"/>';ICON.taskgantt='<path d="M4 3v18M10 3v18M16 3v18M22 3v18"/><rect x="5" y="5" width="9" height="3" rx="1"/><rect x="10" y="11" width="10" height="3" rx="1"/><rect x="7" y="17" width="8" height="3" rx="1"/>';const task116ViewIcons={board:'board',list:'list',table:'table',calendar:'calendar',timeline:'tasktimeline',gantt:'taskgantt'};
function dueMatch95(t){const f=S.dueFilter,d=t.due,n=today();if(!f)return true;if(f.mode==='undated')return !d;if(f.mode==='overdue')return late(t);if(!d)return false;if(f.mode==='today')return d===n;if(f.mode==='this_week'){const lo=shift(n,-wk(n));return d>=lo&&d<=shift(lo,6)}return d>=f.from&&d<=(f.to||f.from)}
function dueLabel95(f=S.dueFilter){if(!f)return /^\d{4}-/.test(S.quick)?longDay(S.quick):'مهلت';return ({today:'امروز',this_week:'این هفته',undated:'بدون مهلت',overdue:'عقب‌افتاده'})[f.mode]||(f.mode==='range'?longDay(f.from)+' تا '+longDay(f.to):longDay(f.from))}
function pickTaskDue95(anchor){const box=$('#pop');if(box.open)box.close();let cur=S.dueFilter?.from||(/^\d{4}-/.test(S.quick)?S.quick:today()),range=S.dueFilter?.mode==='range',first=range?S.dueFilter.from:'',last=range?S.dueFilter.to:'';const apply=f=>{box.close();S.dueFilter=f;if(/^\d{4}-/.test(S.quick))S.quick='all';render(true)};function draw(focus=false){let start=shift(cur,1-jd(cur)),d=start,cells='<i></i>'.repeat(wk(start));do{const selected=range&&first&&d>=first&&d<=(last||first)||!range&&d===(S.dueFilter?.from||S.quick);cells+=`<button type="button" data-d="${d}" tabindex="${d===cur?0:-1}" class="${selected?'sel ':''}${d===today()?'now':''}" aria-label="${fa(d,{dateStyle:'full'})}" aria-pressed="${!!selected}">${num(jd(d))}</button>`;d=shift(d,1)}while(jd(d)!==1);box.innerHTML=`<div class="due95-modes" role="group" aria-label="نوع انتخاب مهلت"><button data-mode="single" type="button" aria-pressed="${!range}">یک روز</button><button data-mode="range" type="button" aria-pressed="${range}">بازه</button></div><div class="phead"><button type="button" class="ic" data-m="${shift(start,-1)}" aria-label="ماه قبل">${icon('right')}</button><strong aria-live="polite">${fa(start,{month:'long'})} ${fa(start,{year:'numeric'})}</strong><button type="button" class="ic" data-m="${d}" aria-label="ماه بعد">${icon('left')}</button></div><div class="jdays">${WD.map(x=>`<small aria-hidden="true">${x[0]}</small>`).join('')}${cells}</div>${range?`<p class="due95-range" role="status">${first?longDay(first):'ابتدای بازه را انتخاب کنید'}${last?' تا '+longDay(last):first?' · پایان بازه را انتخاب کنید':''}</p>`:''}<div class="due95-presets">${[['today','امروز'],['this_week','این هفته'],['overdue','عقب‌افتاده'],['undated','بدون مهلت'],['clear','پاک کردن فیلتر']].map(([m,l])=>`<button type="button" data-preset="${m}">${l}</button>`).join('')}</div>`;if(focus)box.querySelector('.jdays [tabindex="0"]')?.focus({preventScroll:true})}box.classList.add('due95-pop');box.setAttribute('aria-label','فیلتر مهلت');anchor.setAttribute('aria-expanded','true');draw();box.onclick=e=>{if(e.target===box){box.close();return}const b=e.target.closest('button');if(!b)return;if(b.dataset.mode){range=b.dataset.mode==='range';first=last='';draw();box.querySelector('[data-mode="'+b.dataset.mode+'"]')?.focus();return}if(b.dataset.preset){apply(b.dataset.preset==='clear'?null:{mode:b.dataset.preset});return}if(b.dataset.m){cur=b.dataset.m;draw();return}if(b.dataset.d){const day=b.dataset.d;cur=day;if(!range){apply({mode:'date',from:day});return}if(!first||last){first=day;last='';draw(true);return}last=day;let lo=first,hi=last;if(lo>hi)[lo,hi]=[hi,lo];apply({mode:'range',from:lo,to:hi})}};box.onkeydown=e=>{const step=e.target.closest('.jdays')&&{ArrowLeft:1,ArrowRight:-1,ArrowDown:7,ArrowUp:-7}[e.key];if(step){e.preventDefault();cur=shift(cur,step);draw(true)}};box.addEventListener('close',()=>{box.classList.remove('due95-pop');anchor.setAttribute('aria-expanded','false');setTimeout(()=>{if(anchor.isConnected)anchor.focus({preventScroll:true});else $('#view .task95-due')?.focus({preventScroll:true})},0)},{once:true});align8(anchor,box);box.querySelector('.jdays [tabindex="0"]')?.focus({preventScroll:true})}
const task105Dock=matchMedia('(min-width:1100px)');task105Dock.addEventListener('change',()=>{if(page==='tasks'&&S.uxTools)render(true)});
function task105Panel(open,focus=false){S.uxBaseFilters=!!open;const host=$('#uxBasicFilters'),toggle=$('#view .ux-base-filters');if(host){host.hidden=!open;if(!open){for(const detail of host.querySelectorAll('.task116-multi')){detail.open=false;const ids=detail.dataset.task116Kind==='projects'?taskProjects116():taskMembers116();detail.querySelectorAll('input[type=checkbox]').forEach(x=>x.checked=ids.includes(x.value));const q=detail.querySelector('[data-task116-search]');if(q)q.value='';detail.querySelectorAll('.task116-option').forEach(x=>x.hidden=false);const empty=detail.querySelector('.task116-no-results');if(empty)empty.hidden=true}}}if(toggle)toggle.setAttribute('aria-expanded',String(!!open));if(focus)(open?host?.querySelector('button:not(:disabled),select:not(:disabled)'):toggle)?.focus({preventScroll:true})}
function uxTaskFilterSummary(){
 const chips=[];
 if(S.q.trim())chips.push(['q','جستجو: '+S.q.trim()]);
 for(const id of taskProjects116())chips.push(['project@'+id,'پروژه: '+(id==='-'?'بدون پروژه':project(id)?.title||'پروژهٔ انتخابی')]);
 for(const id of taskMembers116())chips.push(['owner@'+id,'مسئول: '+(id==='-'?'بدون مسئول':taskMemberOptions116().find(x=>x[0]===id)?.[1]||'عضو انتخابی')]);if(S.owner)chips.push(['owner','مسئول: '+S.owner]);
 if(taskScope116()!=='all')chips.push(['quick',S.quick==='late'?'عقب‌افتاده':/^\d{4}-\d{2}-\d{2}$/.test(S.quick)?'موعد: '+longDay(S.quick):'فیلتر موعد']);
 if(S.dueFilter)chips.push(['due',dueLabel95()]);
 if(taskViewFilter.active)chips.push(['advanced','فیلتر پیشرفته']);
 if(!chips.length)return '';
 return '<div class="ux-filter-summary" role="group" aria-label="فیلترهای فعال"><span class="ux-filter-label">فیلترهای فعال</span>'+chips.map(([key,label])=>'<button type="button" class="ux-filter-chip" data-act="uxfilterclear:'+key+'" aria-label="'+esc('حذف فیلتر '+label)+'"><bdi dir="auto">'+esc(label)+'</bdi>'+icon('x')+'</button>').join('')+'<button type="button" class="ux-filter-reset" data-act="uxfilterclear:all">پاک کردن همه</button></div>';
}
/* Dashboard agenda: authorized calendar rows only, distinct occurrences, no duplicate task list. */
let homeCal={key:'',seq:0,loaded:0,loading:false,error:'',rows:[],notes:[],holidays:[]};
const homeCompact=matchMedia('(max-width:620px)');homeCompact.addEventListener('change',()=>{if(page==='home')paintHomeAgenda()});
const homeTeam=()=>!!S.homeAll&&me?.role!=='guest';
const homeMinute=ts=>{const [h,m]=latin(clock(ts/1000)).split(':').map(Number);return h*60+m};
function homeRange(){const d=S.homeDay||today(),lo=S.showWeek?shift(d,-wk(d)):d;return [lo,S.showWeek?shift(lo,6):d]}
function homeCalendarKey(){const [lo,hi]=homeRange();return JSON.stringify([me?.id,me?.role,feed.guard_epoch,rev,homeTeam(),lo,hi])}
function homeCalendarData(){return homeCal.key===homeCalendarKey()?homeCal:null}
function homeDayItems(d,calendar=homeCalendarData()){
 const events=[],seen=new Set(),add=(k,x)=>{if(!seen.has(k)){seen.add(k);events.push(x)}};
 for(const r of feed.pending||[]){const ts=Number(r.ts);if(Number.isFinite(new Date(ts*1000).getTime())&&tehranDay(ts)===d)add('r:'+r.id,{kind:'reminder',id:String(r.id),title:r.text,time:clock(ts),sort:homeMinute(ts*1000),meta:r.personal?'یادآوری شخصی':'یادآوری کار'})}
 if(calendar&&!calendar.error){
  for(const m of calendar.rows){const st=Date.parse(m.start),en=Date.parse(m.end);if(!Number.isFinite(st)||!Number.isFinite(en)||en<=st)continue;const first=isoDay(new Date(st)),last=isoDay(new Date(en-1));if(d<first||d>last)continue;
   const time=first===d?clock(st/1000):'ادامه',end=isoDay(new Date(en))===d?clock(en/1000):last>d?'ادامه در روز بعد':'';
   const org=typeof m.organization==='string'?m.organization:'',external=Array.isArray(m.external_participants)?m.external_participants.length:0;
   add('m:'+m.id+':'+m.anchor,{kind:'meeting',id:String(m.id),anchor:String(m.anchor),title:m.title,time:time+(end?' تا '+end:''),sort:first===d?homeMinute(st):0,meta:[project(m.project)?.title,org,external?num(external)+' مهمان بیرونی':''].filter(Boolean).join(' · ')})
  }
  for(const n of calendar.notes){if(n.day!==d||String(n.creator)!==String(me.id))continue;const t=typeof n.time==='string'&&/^([01]\d|2[0-3]):[0-5]\d$/.test(n.time)?n.time:'';add('n:'+n.id,{kind:'note',id:String(n.id),title:n.title,time:t?digits(t):'بدون ساعت',sort:t?Number(t.slice(0,2))*60+Number(t.slice(3)):0,meta:'یادداشت شخصی'})}
  for(const h of calendar.holidays){if(h.date===d)add('h:'+d,{kind:'holiday',id:d,title:h.title||'تعطیل',time:'تمام روز',sort:0,meta:'تقویم'})}
 }
 return events.sort((a,b)=>a.sort-b.sort||a.kind.localeCompare(b.kind)||String(a.id).localeCompare(String(b.id)))
}
function homeAgendaRow(x){const labels={meeting:'جلسه',reminder:'یادآوری',note:'یادداشت',holiday:'تعطیل'},icons={meeting:'calendar',reminder:'bell',note:'doc',holiday:'sun'},action=x.kind==='meeting'?'homeMeeting:'+x.id+':'+x.anchor:x.kind==='note'?'homeNote:'+x.id:x.kind==='reminder'?'homeReminder:'+x.id:'';
 const content=`<span class="home-event-icon ${x.kind}" aria-hidden="true">${icon(icons[x.kind])}</span><span class="home-event-text"><strong dir="auto">${esc(x.title||labels[x.kind])}</strong><small>${labels[x.kind]}${x.meta?' · '+esc(x.meta):''}</small></span><time>${esc(x.time)}</time>`;
 return action?`<button type="button" class="home-event" data-act="${esc(action)}" aria-label="${esc(labels[x.kind]+'، '+x.title+'، '+x.time)}">${content}${icon('left')}</button>`:`<div class="home-event">${content}</div>`
}
function homeAgendaPartition(items,d){const kinds=['meeting','reminder','note'],limit=homeCompact.matches?(items.some(x=>x.kind==='note')?3:2):3,from=d===today()?homeMinute(Date.now()):0,picked=new Set(),upcoming=items.filter(x=>x.sort>=from);for(const k of kinds){const x=upcoming.find(x=>x.kind===k)||items.find(x=>x.kind===k);if(x&&picked.size<limit)picked.add(x)}for(const x of [...upcoming,...items]){if(picked.size>=limit)break;picked.add(x)}return [items.filter(x=>picked.has(x)),items.filter(x=>!picked.has(x))]}
function homeAgendaHTML(){const d=S.homeDay||today(),c=homeCalendarData(),items=homeDayItems(d,c),[preview,rest]=homeAgendaPartition(items,d),loading=!c||c.loading&&!c.loaded,error=c?.error||'';return (loading?'<p class="home-agenda-state" role="status">در حال دریافت برنامهٔ تقویم…</p>':error?`<div class="home-agenda-state" role="alert"><span>برنامهٔ تقویم دریافت نشد.</span>${btn('homeAgendaRetry','تلاش دوباره','refresh','line-btn')}</div>`:'')+preview.map(homeAgendaRow).join('')+(rest.length?`<details class="home-agenda-more" ${S.homeAgendaMore===d?'open':''}><summary>${num(rest.length)} رویداد دیگر</summary>${rest.map(homeAgendaRow).join('')}</details>`:'')+(!items.length&&!loading&&!error?'<p class="home-agenda-state">برای این روز رویداد ثبت نشده است.</p>':'')}
function homeOverdueRow(t){return `<div class="trow home-overdue-row" data-flip="${t.id}" data-act="task:${t.id}" ${drag(t)}>${check(t)}<button type="button" class="ttl" data-act="task:${t.id}" dir="auto">${esc(t.title)}</button>${meta(t,true,true)}</div>`}
function homeOverdue(tasks,selected){const list=[...tasks].sort((a,b)=>(b.due===selected)-(a.due===selected)||byDue(a,b)),limit=homeCompact.matches?2:3;return `<section class="home-overdue" aria-labelledby="homeOverdueTitle"><div class="row home-overdue-head"><h2 id="homeOverdueTitle">کارهای عقب‌افتادهٔ انجام‌نشده <span data-home-overdue-count>${num(list.length)}</span></h2></div>${list.length?list.slice(0,limit).map(t=>home101Row(t,true)).join(''):'<p class="home-overdue-empty">کار عقب‌افتاده‌ای ندارید.</p>'}${list.length>limit?`<details class="home-overdue-more" ${S.homeOverdueOpen?'open':''}><summary>${num(list.length-limit)} کار عقب‌افتادهٔ دیگر</summary>${list.slice(limit).map(t=>home101Row(t,true)).join('')}</details>`:''}</section>`}
function homeRelative(d,baseDay=today()){const n=diff(d,baseDay),abs=Math.abs(n);if(n===0)return 'امروز';if(n===-1)return 'دیروز';if(n===1)return 'فردا';if(abs<=6)return num(abs)+' روز '+(n<0?'پیش':'بعد');if(abs===7)return 'یک هفته '+(n<0?'قبل':'بعد');return ''}
const homeExact=d=>WD[wk(d)]+' '+fa(d,{year:'numeric',month:'long',day:'numeric'});
let alertVisit103=null,alertSeenUid103='',alertSeenCache103=new Map(),alertSeenInflight103=new Map();
function alertVisitFor103(rows){const uid=String(me?.id||'');if(alertSeenUid103!==uid){alertSeenUid103=uid;alertVisit103=null;alertSeenCache103.clear();alertSeenInflight103.clear()}if(!alertVisit103)alertVisit103={uid,fresh:new Set(),retries:0};for(const x of rows){const id=String(x.id),inflight=alertSeenInflight103.get(id);if(!x.viewed_at&&!alertSeenCache103.has(id)&&(!inflight||inflight===alertVisit103))alertVisit103.fresh.add(id)}return alertVisit103}
function markLoadedAlerts103(view){if(page!=='alerts'){alertVisit103=null;return}if(document.visibilityState!=='visible'||!view?.isConnected||!me||!alertVisit103)return;const visit=alertVisit103,uid=visit.uid,ids=[...view.querySelectorAll('[data-ux-note][data-note-id]')].map(e=>Number(e.dataset.noteId)).filter(id=>Number.isSafeInteger(id)&&id>0&&visit.fresh.has(String(id))&&!alertSeenCache103.has(String(id))&&!alertSeenInflight103.has(String(id)));if(!ids.length)return;ids.forEach(id=>alertSeenInflight103.set(String(id),visit));api('/notification-viewed',{ids:ids.slice(0,100)}).then(r=>{if(String(me?.id||'')!==uid||alertSeenUid103!==uid)return;for(const x of r.viewed||[]){const key=String(x.id);alertSeenCache103.set(key,x.viewed_at);const note=feed.notes.find(n=>String(n.id)===key);if(note)note.viewed_at=x.viewed_at;if(alertVisit103&&alertVisit103!==visit){alertVisit103.fresh.delete(key);document.querySelector('[data-note-id="'+CSS.escape(key)+'"]')?.classList.remove('is-new-visit')}}while(alertSeenCache103.size>500)alertSeenCache103.delete(alertSeenCache103.keys().next().value)}).catch(()=>{if(alertVisit103===visit&&visit.retries++<2)setTimeout(()=>markLoadedAlerts103($('#view')),2500)}).finally(()=>{if(alertSeenUid103===uid)ids.forEach(id=>{if(alertSeenInflight103.get(String(id))===visit)alertSeenInflight103.delete(String(id))})})}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&page==='alerts')markLoadedAlerts103($('#view'))});
function releasePreview93(x){const header=String(x.text||'').split('\n')[0];const match=header.match(/^(.*?) نسخه ([0-9]+(?:-ux[0-9]+)?)(.*)$/);return match?esc(match[1]+' نسخه ')+'<bdi dir="ltr">'+esc(match[2])+'</bdi>'+esc(match[3]):esc(header)}
function homeSummary(dayAll,part){const c=homeCalendarData(),ready=!!c&&!c.error&&(!c.loading||c.loaded>0),items=homeDayItems(S.homeDay||today(),c),counts={meeting:items.filter(x=>x.kind==='meeting').length,reminder:items.filter(x=>x.kind==='reminder').length,note:items.filter(x=>x.kind==='note').length};
 const stats=part==='tasks'?[['todo','برای انجام',dayAll.filter(t=>t.state===0).length],['doing','در حال انجام',dayAll.filter(t=>t.state===1).length],['done','تکمیل‌شده',dayAll.filter(t=>t.state===2).length]]:[['meeting','جلسه',ready?counts.meeting:c?.error?'—':'…'],['reminder','یادآوری',counts.reminder],['note','یادداشت',ready?counts.note:c?.error?'—':'…']];
 return `<div class="home-metrics home-metrics-inline" role="group" aria-label="${part==='tasks'?'وضعیت کارهای دارای موعد این روز':'رویدادهای این روز'}">${stats.map(([k,label,value])=>`<div class="home-metric ${k}" ${k==='note'&&!c?.notesSupported?'hidden':''}><b data-home-count="${k}">${typeof value==='number'?num(value):value}</b><span>${label}</span></div>`).join('')}</div>`
}
function homeTaskFold(key,label,tasks){if(!tasks.length)return '';return `<details class="home-task-fold" data-home-fold="${esc(key)}" ${S.homeFoldOpen?.[key]?'open':''}><summary><span>${esc(label)}</span><small>${num(tasks.length)} کار</small>${icon('disclosure')}</summary><div class="home-fold-rows">${tasks.map(row).join('')}</div></details>`}
function homeDayList(selected,dayTasks,doneDay,next,free,orphans,all){const open=dayTasks.filter(t=>!late(t)),limit=homeCompact.matches?4:5,list=open.length?open.slice(0,limit).map(row).join(''):dayTasks.length?'<p class="home-inline-empty">کارهای عقب‌افتادهٔ این روز در بخش بالا نمایش داده شده‌اند.</p>':'<p class="home-inline-empty">برای این روز کار بازی ثبت نشده است.</p>';
 return `<div class="today-list" id="homeDayList">${list}${homeTaskFold('day:'+selected,'کارهای دیگر این روز',open.slice(limit))}${homeTaskFold('done:'+selected,'تکمیل‌شده‌های این روز',doneDay)}${selected===today()?homeTaskFold('ahead','پیش رو',next)+homeTaskFold('free','بدون مهلت',free)+(!all?homeTaskFold('orphans','بدون مسئول',orphans):''):''}</div>`
}
function mvp101Bar(title,extra='',leading=null){return `<header class="mvp101-bar">${leading===null?`<div class="mvp101-crumb"><span>فضای کار</span>${icon('left')}<b>${esc(title)}</b></div>`:leading}<div class="mvp101-tools">${extra}<button type="button" class="mvp101-search" data-act="palette" aria-label="جستجو و فرمان" aria-haspopup="dialog">${icon('search')}<span>جست‌وجو</span><kbd dir="ltr">Ctrl K</kbd></button>${allowed('prefs')?ibtn('go:prefs','تنظیمات','settings','mvp101-pref'):''}${btn('go:alerts','','bell','ic mvp101-alert','aria-label="اعلان‌ها" data-nav="alerts"')}${write?btn('new','کار جدید','plus','primary mvp101-new'):''}</div></header>`}
const HOME113_ORDER=['late','today','ahead','free','done'],HOME113_LABEL={late:'عقب‌افتاده',today:'امروز',ahead:'پیش رو',free:'بدون مهلت',done:'تکمیل‌شده'};
function home113Prefs(raw){const order=Array.isArray(raw?.order)?raw.order:[],valid=order.length===HOME113_ORDER.length&&new Set(order).size===HOME113_ORDER.length&&order.every(k=>HOME113_ORDER.includes(k));return {order:valid?[...order]:[...HOME113_ORDER],sort:raw?.sort==='priority'?'priority':'date',tags:raw?.tags!==false}}
const home113Key=()=>`simba.homeTaskOrder.v113.${String(me?.id||'')}`;
function home113Read(){try{return home113Prefs(JSON.parse(localStorage.getItem(home113Key())||'null'))}catch{return home113Prefs(null)}}
function home113Class(t,n=today()){return t.state===2?'done':!t.due?'free':t.due<n?'late':t.due===n?'today':'ahead'}
function home113List(scoped,selected,pref=home113Read(),n=today()){const items=scoped.filter(t=>t.state!==2||t.due===selected);const rank=k=>pref.order.indexOf(k);return items.slice().sort((a,b)=>{const ga=home113Class(a,n),gb=home113Class(b,n),g=rank(ga)-rank(gb);if(g)return g;const pri=pref.sort==='priority'?Number(b.level||0)-Number(a.level||0):0;if(pri)return pri;const sel=+(b.due===selected)-+(a.due===selected);if(sel)return sel;return byDue(a,b)||String(a.id).localeCompare(String(b.id))})}
function home113Row(t,all,pref,selected){const k=home113Class(t),pr=project(t.project),owner=ownerOf(t),checklist=steps(t);const chip=pref.tags?`<span class="home113-chip is-${k}" title="${esc(HOME113_LABEL[k])}">${esc(HOME113_LABEL[k])}</span>`:'';const date=t.due&&(k!=='today'||!pref.tags)?`<span class="home113-due" title="مهلت">${esc(fa(t.due,{year:'numeric',month:'short',day:'numeric'}))}</span>`:'';return `<div class="trow home113-row ${t.state===2?'done':''} ${k==='late'?'home-overdue-row':''}" data-home113-group="${k}" ${t.due===selected?'data-home113-selected-day':''} data-flip="${esc(t.id)}" data-act="task:${esc(t.id)}" ${drag(t)}>${check(t)}<div class="home113-copy"><button type="button" class="ttl" data-act="task:${esc(t.id)}" dir="auto">${esc(t.title)}</button><div class="home113-meta">${chip}${date}${pr?`<span class="home113-project" title="${esc(pr.title)}">${esc(pr.title)}</span>`:''}${t.level?`<span class="pri${t.level}">${esc(LEVELS[t.level])}</span>`:''}${checklist.length?`<span class="prog" title="چک‌لیست">${icon('check')}${num(checklist.filter(x=>x.d).length)}/${num(checklist.length)}</span>`:''}</div></div>${all&&owner?`<span class="home101-owner">${avatar(owner,t.uid)}</span>`:''}</div>`}
function home113Work(scoped,selected,all){const pref=home113Read(),rows=home113List(scoped,selected,pref);return `<div id="homeDayList" class="today-list home101-list home113-list${all?' is-team':''}">${rows.map(t=>home113Row(t,all,pref,selected)).join('')||'<p class="home-inline-empty">کاری برای نمایش ندارید.</p>'}</div>`}
let home113Draft=null;
function home113OrderPaint(focusKey=''){const d=home113Draft;if(!d||d.uid!==String(me?.id||''))return;const el=$('#home113Options');if(!el)return;el.innerHTML=`<p class="muted">فقط ترتیب نمایش کارها تغییر می‌کند؛ اولویت و مهلت ثبت‌شدهٔ کارها دست‌نخورده می‌ماند.</p><ol class="home113-order">${d.order.map((k,i)=>`<li><span><b>${num(i+1)}.</b> ${esc(HOME113_LABEL[k])}</span><div class="line"><button type="button" class="ic line-btn" data-act="homeorder113move:${k}:up" aria-label="${esc(HOME113_LABEL[k])}، بالاتر" ${i===0?'disabled':''}>${icon('up')}</button><button type="button" class="ic line-btn" data-act="homeorder113move:${k}:down" aria-label="${esc(HOME113_LABEL[k])}، پایین‌تر" ${i===d.order.length-1?'disabled':''}>${icon('down')}</button></div></li>`).join('')}</ol><label class="home113-sort">ترتیب داخل هر دسته<select id="home113Sort"><option value="date" ${d.sort==='date'?'selected':''}>بر اساس مهلت</option><option value="priority" ${d.sort==='priority'?'selected':''}>بر اساس اولویت کار</option></select></label><label class="todo home113-tag-option"><input id="home113Tags" type="checkbox" ${d.tags?'checked':''}><span>نمایش برچسب دسته کنار کار</span></label><div class="line home113-options-actions"><button type="button" class="primary" data-act="homeorder113save">ذخیره تنظیمات</button><button type="button" class="line-btn" data-act="homeorder113reset">بازنشانی پیش‌فرض</button></div>`;if(focusKey){const target=el.querySelector('[data-act="'+CSS.escape(focusKey)+'"]:not(:disabled)')||el.querySelector('[data-act^="homeorder113move:'+CSS.escape(focusKey.split(':')[1])+'"]:not(:disabled)');target?.focus({preventScroll:true})}}
function home113ReadDraft(){if(!home113Draft)return;home113Draft.sort=$('#home113Sort')?.value==='priority'?'priority':'date';home113Draft.tags=$('#home113Tags')?.checked!==false}
function homeSecondary(rem,notes,team,selected){const first=notes[0],label=first?String(first.text||'').replace(/\s+/g,' ').slice(0,92):'',hasMore=first&&String(first.text||'').length>92;
 return `<section class="home-secondary" aria-label="اطلاعات بیشتر پیشخوان">
 <details class="home-secondary-fold" data-home-fold="reminders" ${S.homeFoldOpen?.reminders?'open':''}><summary><span class="home-secondary-name">${icon('bell')} یادآوری‌های پیش رو <b>${num(rem.length)}</b></span><small>${rem.length?'نزدیک‌ترین: '+esc(stamp(rem[0].ts)):'یادآوری آتی ندارد'}</small>${icon('disclosure')}</summary><div class="home-secondary-body">${rem.slice(0,4).map(r=>`<button type="button" class="home-secondary-item" data-act="homeReminder:${esc(r.id)}"><span dir="auto">${esc(r.text)}</span><small>${esc(stamp(r.ts))}</small></button>`).join('')||'<p class="home-inline-empty">یادآوری فعالی در روزهای دیگر ندارید.</p>'}<div class="line home-secondary-actions">${btn('reminder:'+selected,'یادآوری جدید','plus','line-btn')}${btn('go:alerts','همهٔ یادآوری‌ها','bell','line-btn')}</div></div></details>
 <details class="home-secondary-fold" data-home-fold="news" ${S.homeFoldOpen?.news?'open':''}><summary><span class="home-secondary-name">${icon('chat')} تازه‌ها <b>${num(notes.length)}</b></span><small class="home-news-preview" dir="auto">${first?esc(label)+(hasMore?'…':''):'اعلان تازه‌ای ندارید'}</small>${icon('disclosure')}</summary><div class="home-secondary-body">${notes.slice(0,2).map(r=>`<button type="button" class="home-secondary-item" data-act="homeNews:${esc(r.id)}"><span dir="auto">${esc(String(r.text||'').replace(/\s+/g,' ').slice(0,130))}${String(r.text||'').length>130?'…':''}</span><small>${esc(stamp(r.ts))}</small></button>`).join('')||'<p class="home-inline-empty">اعلان تازه‌ای ندارید.</p>'}<div class="line home-secondary-actions">${btn('go:alerts','همهٔ اعلان‌ها','bell','line-btn')}</div></div></details>${team}</section>`
}

function paintHomeAgenda(){if(page!=='home'||!me)return;const main=$('#homeAgendaBody');if(!main)return;const c=homeCalendarData(),items=homeDayItems(S.homeDay||today(),c),ready=!!c&&!c.error&&(!c.loading||c.loaded>0);
 const more=!!main.querySelector('.home-agenda-more[open]');keepFocus(main,()=>{main.innerHTML=homeAgendaHTML();if(more&&main.querySelector('.home-agenda-more'))main.querySelector('.home-agenda-more').open=true});
 for(const k of ['meeting','reminder','note']){const el=$('[data-home-count="'+k+'"]');if(el){el.textContent=k==='reminder'||ready?num(items.filter(x=>x.kind===k).length):c?.error?'—':'…';if(k==='note')el.closest('.home-metric').hidden=!c?.notesSupported}}
 for(const el of $$('[data-home-week-day]')){const d=el.dataset.homeWeekDay,events=homeDayItems(d,c),count=events.length,button=el.closest('.day');el.textContent=count?num(count)+' رویداد':'';el.hidden=!count;button?.setAttribute('aria-label',(button.dataset.homeWeekLabel||'')+(count?'، '+num(count)+' رویداد تقویم':'')+(!ready?'، برنامهٔ تقویم هنوز دریافت نشده':'') )}
}
async function loadHomeAgenda(force=false){if(page!=='home'||!me||document.hidden)return;const key=homeCalendarKey(),old=homeCal.key===key?homeCal:null;if(!force&&old&&(old.loading||Date.now()-old.loaded<30000))return;const seq=homeCal.seq+1,[from,to]=homeRange(),scope=homeTeam()?'team':'personal';homeCal={key,seq,loaded:old?.loaded||0,loading:true,error:'',rows:old?.rows||[],notes:old?.notes||[],notesSupported:old?.notesSupported||false,holidays:old?.holidays||[]};paintHomeAgenda();
 try{const r=await api('/calendar-data?'+new URLSearchParams({from,to,scope}));if(!Array.isArray(r.rows))throw Error('پاسخ تقویم معتبر نبود.');if(homeCal.seq!==seq||!me||page!=='home'||homeCalendarKey()!==key)return;
  homeCal.rows=r.rows;homeCal.notes=Array.isArray(r.notes)?r.notes:[];homeCal.notesSupported=Array.isArray(r.notes);homeCal.holidays=Array.isArray(r.config?.holidays)?r.config.holidays:[];
 }catch(e){if(homeCal.seq!==seq||!me||page!=='home'||homeCalendarKey()!==key)return;homeCal.error='دریافت ناموفق';homeCal.rows=[];homeCal.notes=[];homeCal.holidays=[]}
 finally{if(homeCal.seq===seq&&me&&page==='home'&&homeCalendarKey()===key){homeCal.loading=false;homeCal.loaded=Date.now();paintHomeAgenda()}}
}
function homeFocus(selector){const e=$(selector);if(e){e.tabIndex=-1;e.focus({preventScroll:true});e.scrollIntoView({block:'start'})}}

const VIEW={
 reports(){return '<div id="rpt-holder"></div>'},
 disk(){return headerDisk()},
home(){
 const n=today(),selected=S.homeDay||n,all=homeTeam(),scoped=db.tasks.filter(t=>all||String(t.uid)===String(me.id)),dayAll=scoped.filter(t=>t.due===selected),one=selected!==n;
 const relative=homeRelative(selected);
 const rem=[...feed.pending].filter(r=>r.ts>=Date.now()/1000&&tehranDay(r.ts)!==selected).sort((a,b)=>a.ts-b.ts),notes=feed.notes.filter(x=>!x.seen);
 const team=me.role==='guest'?'':`<details class="today-panel uxFold home-secondary-fold home-team-fold" ${S.showCrew?'open':''} data-ux-state="showCrew"><summary><span class="home-secondary-name">${icon('users')} فعالیت تیم</span><small>${num(active().length)} نفر</small>${icon('disclosure')}</summary><div class="home-secondary-body">${active().map(p=>{const a=db.tasks.filter(t=>t.uid===p.id&&t.state!==2),doing=a.filter(t=>t.state===1);return `<div class="member"><div class="row"><span class="line">${avatar(p.name,p.id)}<b>${esc(p.name)}</b></span><small>${a.length?num(a.length)+' کار باز':'بدون کار باز'}</small></div>${doing[0]?`<small>${esc(doing[0].title)}${doing.length>1?' و '+num(doing.length-1)+' کار دیگر':''}</small>`:''}${bars(a,14)}</div>`}).join('')}</div></details>`;
 return `<header class="ux-day home-heading home101-hero${S.showWeek?' home117-compact':''}"><div class="home-heading-text home101-intro"><div class="home101-date">${icon('calendar')}<span>پیشخوان</span>${relative?`<span class="home-relative" data-home-relative>${esc(relative)}</span>`:''}<small class="home-exact" data-home-exact>${esc(homeExact(selected))}</small></div><h1>سلام، ${esc(String(me.name||'').trim().split(/\s+/)[0]||'')}</h1><div class="home101-progress-slot"></div></div></header>
 <div class="ux-scope home101-section-top"><h2>برنامهٔ ${selected===n?'امروز':'روز انتخابی'}</h2><div class="home101-scope-controls">${me.role!=='guest'?seg('دامنه کارها',[['homeall:mine','کارهای من',!all],['homeall:all','همهٔ تیم',all]]):''}<span class="line">${one?btn('uxnow','امروز','','line-btn'):''}${btn('uxweek','هفته','calendar','line-btn','aria-controls="weekRow" aria-expanded="'+!!S.showWeek+'"')}${btn('homeorder113','','more','ic line-btn home113-options-button','aria-label="تنظیم نمایش کارها" title="تنظیم نمایش کارها" aria-haspopup="dialog"')}</span></div></div>
 <div id="weekRow" class="ux-week" ${S.showWeek?'':'hidden'}>${week('homeday',selected)}</div>
 <div class="today-layout home-layout91 home101-daily"><div class="today-main"><section class="home-overview home-work-panel home101-work" aria-label="کارهای روز و کارهای عقب‌افتاده"> <div class="home101-metrics" hidden>${homeSummary(dayAll,'tasks')}</div>${home113Work(scoped,selected,all)}${write?`<button type="button" class="home101-add" data-act="homequick-toggle" aria-controls="homequick" aria-expanded="${!!S.homeQuick101}">${icon('plus')} افزودن کار</button><form class="today-quick home101-quick" id="homequick" ${S.homeQuick101?'':'hidden'}><input name="text" required maxlength="400" autocomplete="off" aria-label="کار جدید" placeholder="کار جدید برای ${esc(selected===n?'امروز':longDay(selected))}…"><button class="primary" type="submit">${icon('plus')} افزودن</button></form>`:''}</section></div>
 <aside class="today-side">${allowed('chat')?`<button type="button" class="home101-assistant" data-act="go:chat"><span class="home101-short-orb" aria-hidden="true"></span><span><b>دستیار</b><small>امروز از کجا شروع کنم؟</small></span>${icon('left')}</button>`:''}<section class="today-panel home-agenda" aria-labelledby="homeAgendaTitle"><div class="row home-agenda-head"><h2 id="homeAgendaTitle">رویدادها</h2>${btn('homeCalendar','تقویم','calendar','line-btn','aria-label="تقویم این روز"')}</div>${homeSummary(dayAll,'calendar')}<div id="homeAgendaBody">${homeAgendaHTML()}</div></section>${homeSecondary(rem,notes,team,selected)}</aside></div>`

},

tasks(){
 const n=today(),ps=taskProjects116(),ms=taskMembers116(),sc=taskScope116(),mine=taskMine116()
 let a=db.tasks.filter(t=>(!ps.length||ps.includes(String(t.project||'-')))&&(!ms.length||ms.includes(t.uid==null||t.uid===''?'-':String(t.uid)))&&(!mine||String(t.uid)===String(me.id))&&(sc==='all'||sc==='late'&&late(t)||sc===t.due)&&dueMatch95(t)&&(!S.owner||ownerOf(t)===S.owner)&&(has(t.title)||has(t.body)||has(ownerOf(t))||has(t.tags)||has(t.steps)))
 taskViewFilter=window.SimbaTaskFilter?.selection(me.id,taskBase95(),rev)||{active:false};if(taskViewFilter.active){const byId=new Map(db.tasks.map(t=>[t.id,t]));a=taskViewFilter.ids.map(id=>byId.get(id)).filter(Boolean)}else if(S.view==='list'||boardOrder==='due')a.sort(byDue);taskViewRows=a


 const count=ps.length+ms.length+(S.owner?1:0)+(sc!=='all'?1:0)+(S.dueFilter?1:0)
 const order=S.view==='board'?'<button type="button" class="ux-order-switch line-btn" role="switch" aria-label="ترتیب دستی کارت‌ها" aria-checked="'+(boardOrder==='manual')+'" data-act="boardorder:'+(boardOrder==='manual'?'due':'manual')+'"><span>ترتیب دستی</span><i aria-hidden="true"></i></button>':''
 const bar=`<div id="uxBasicFilters" class="ux-task-filter-panel task95-toolbar" ${S.uxBaseFilters?'':'hidden'} role="region" aria-label="فیلترهای کارها"><div class="task95-controls">${btn('quick:'+(sc==='late'?'all':'late'),'عقب‌افتاده','clock','line-btn task95-toggle','aria-pressed="'+(sc==='late')+'"')}${me.role!=='guest'?taskChoice116('projects'):''}${me.role!=='guest'?taskChoice116('members'):''}${btn('uxdates',esc(dueLabel95()),'calendar','line-btn task95-due'+(S.dueFilter||/^\d/.test(S.quick)?' is-active':''),'aria-haspopup="dialog" aria-expanded="false"')}${btn('uxtools','فیلتر پیشرفته','filter','line-btn task95-advanced','aria-haspopup="dialog" aria-controls="uxTools" aria-expanded="'+!!S.uxTools+'"')}${order}</div>${uxTaskFilterSummary()}<div id="task-filter-holder"></div></div>`

 const body=S.view==='list'?STATES.map((s,i)=>group(s,a.filter(t=>t.state===i))).join('')||empty('کاری با این شرایط پیدا نشد.'):
 `<div class="lanes">${STATES.map((s,i)=>{const g=a.filter(t=>t.state===i);return `<section class="lane" data-drop="state:${i}" aria-label="${s}"><header><i class="ring s${i}"></i><h2>${s}</h2><small>${num(g.length)}</small>${write?ibtn('new:'+i,'افزودن به '+s,'plus'):''}</header><div class="lane-list" data-state="${i}" role="region" aria-label="کارهای ${esc(s)}" tabindex="0">${g.slice(0,i===2?40:400).map(card).join('')}</div></section>`}).join('')}</div>`
 const toolCount=count+(taskViewFilter.active?1:0)
 const viewLabel=(window.SimbaTaskViews?.viewOptions||[['board','کانبان'],['list','فهرست']]).find(x=>x[0]===S.view)?.[1]||'کانبان';
 const viewMenu='<details class="ux-view-menu"><summary aria-label="نوع نمایش: '+esc(viewLabel)+'" title="نوع نمایش: '+esc(viewLabel)+'">'+icon(task116ViewIcons[S.view]||'board')+icon('disclosure')+'</summary><div class="ux-view-options" role="group" aria-label="نوع نمایش">'+(window.SimbaTaskViews?.viewOptions||[['board','کانبان'],['list','فهرست']]).map(([k,t])=>btn('view:'+k,t,task116ViewIcons[k]||'board','line-btn','aria-pressed="'+(k===S.view)+'"')).join('')+'</div></details>';
 const filterCount=toolCount+(S.q.trim()?1:0),filterBtn='<button type="button" class="line-btn ux-base-filters" data-act="uxbasefilters" aria-label="فیلترهای کارها'+(filterCount?'، '+num(filterCount)+' فعال':'')+'" title="فیلترهای کارها" aria-controls="uxBasicFilters" aria-expanded="'+!!S.uxBaseFilters+'">'+icon('filter')+(filterCount?'<b class="task105-count">'+num(filterCount)+'</b>':'')+'</button>'
 const acts=taskScopeControl116()+'<div class="task105-search">'+search('جست‌وجو در کارها')+'</div>'+viewMenu+'<div class="task105-filter-anchor">'+filterBtn+bar+'</div>'+(write?btn('new','کار جدید','plus','primary task105-create','aria-label="کار جدید" title="کار جدید"'):'')
 const total=taskViewFilter.active?(taskViewFilter.loading?'در حال بررسی فیلترها…':taskViewFilter.error?'خطا در اجرای فیلتر؛ جزئیات در فیلترها':num(a.length)+' از '+num(taskViewFilter.total)+' کار'):num(a.length)+' کار';
 return head(ps.length===1?(S.project==='-'?'بدون پروژه':esc(project(S.project)?.title||'کارها')):'کارها',total,acts)+'<div class="task105-grid"><section id="task-views-holder">'+body+'</section>'+'<dialog class="task95-drawer" id="uxTools" aria-labelledby="task95-drawer-title"><header><h2 id="task95-drawer-title">فیلتر پیشرفته</h2>'+ibtn('uxtools','بستن فیلتر پیشرفته','x')+'</header><div id="task95-drawer-body"></div>'+(write?'<div class="line task-professional-tools">'+btn('tasktemplates','قالب وظیفه','doc','line-btn')+(project(S.project)&&canTaskWorkflow(project(S.project))?btn('taskworkflow:'+S.project,'گردش کار','settings','line-btn'):'')+'</div>':'')+'</dialog></div>'

},
projects(){
 const taskBuckets=new Map();for(const t of db.tasks){const key=String(t.project||'');if(!taskBuckets.has(key))taskBuckets.set(key,[]);taskBuckets.get(key).push(t)}
 const tasksOf=p=>taskBuckets.get(String(p.id||''))||[]
 const mineOf=p=>tasksOf(p).filter(t=>String(t.uid)===String(me.id))
 const direct=p=>String(p.created_by)===String(me.id)||(Array.isArray(p.members)&&p.members.some(uid=>String(uid)===String(me.id)))
 const nameOf=uid=>people.find(u=>String(u.id)===String(uid))
 const query=String(S.project108Query||''),mode=['cards','list','map'].includes(S.project108View)?S.project108View:'map',ps=projects.filter(p=>choiceMatch8(p.title+' '+projectCode(p.id),query))
 const picked=ps.find(p=>String(p.id)===String(S.projectMap))||ps[0];S.projectMap=picked?String(picked.id):''
 const colors=['#7864db','#279b98','#d78b54','#5e83d6','#b66ab1']
 const counts=a=>({open:a.filter(t=>t.state!==2).length,done:a.filter(t=>t.state===2).length,total:a.length})
 const countText=(a,label='')=>`${label?label+'، ':''}${num(a.open)} باز، ${num(a.done)} انجام‌شده، ${num(a.total)} کل`
 const countLine=(a,label,cls='')=>`<div class="project117-countline ${cls}" role="group" aria-label="${esc(countText(a,label))}"><span class="project117-count-label">${esc(label)}</span><span><b data-project-count="open">${num(a.open)}</b> باز</span><span><b data-project-count="done">${num(a.done)}</b> انجام‌شده</span><span><b data-project-count="total">${num(a.total)}</b> کل</span></div>`
 const card=(p,i)=>{const a=counts(tasksOf(p)),mine=counts(mineOf(p));return `<button type="button" class="mvp-project-node n${i} ${picked===p?'chosen':''}" style="--tag:${colors[i%colors.length]}" data-act="projectmap:${esc(p.id)}" aria-pressed="${picked===p}" aria-label="${esc(p.title+'، '+countText(a,'کارهای قابل مشاهده')+'؛ '+countText(mine,'کارهای من'))}"><span class="project117-count-marker" aria-hidden="true"><b>${num(a.open)}</b><small>باز</small></span><b dir="auto">${esc(p.title)} ${codeChip(projectCode(p.id))}</b><small class="project117-node-stat">${num(a.done)} انجام‌شده · ${num(a.total)} کل</small><small class="project117-node-mine">${num(mine.open)} بازِ من</small></button>`}
 const points=[[200,64],[308,246],[92,246]]
 const mapEdges=ps.length<=3?ps.map((p,i)=>direct(p)?`<path d="M200 154 L${points[i][0]} ${points[i][1]}" stroke="var(--mvp-edge)" stroke-width="1.5" stroke-dasharray="3 5" fill="none"/>`:'').join(''):''
 const map=ps.length?`<section class="mvp-project-network ${ps.length<=3?'spatial':'many'} count-${ps.length}" aria-label="نقشه پروژه‌های قابل مشاهده"><svg viewBox="0 0 400 320" preserveAspectRatio="none" aria-hidden="true">${mapEdges}</svg><div class="mvp-project-hub">${icon('users')}<b>پروژه‌های قابل مشاهده</b></div>${ps.map(card).join('')}<small class="mvp-project-key">تعداد کارهای قابل مشاهده · بازِ من: کارهای ارجاع‌شده به من · خط ارتباط: عضویت مستقیم</small></section>`:'<div class="mvp-project-network many">'+empty('هنوز پروژه‌ای برای نمایش نیست.')+'</div>'
 const personChip=u=>`<span class="mvp-project-person">${avatar(u.name||u.username,u.id)}<span dir="auto">${esc(u.name||u.username)}</span></span>`
 const detail=picked?(()=>{const a=mineOf(picked).sort(byDue),all=tasksOf(picked),ids=Array.isArray(picked.members)?[...new Set([picked.created_by,...picked.members].map(String))]:[],members=ids.map(nameOf).filter(Boolean),assigned=[...new Set(all.map(t=>String(t.uid)))].map(nameOf).filter(Boolean)
 return `<section class="mvp-project-detail"><header class="mvp-project-detail-head"><h2 dir="auto">${esc(picked.title)} ${codeChip(projectCode(picked.id))}</h2><div class="line">${btn('scope:'+picked.id,'دیدن پروژه','right','line-btn')}${(manage||del&&picked.created_by===me.id)?ibtn('rules:'+picked.id,'اعضا و قواعد','settings'):''}</div></header><div class="mvp-project-people"><strong>${Array.isArray(picked.members)?'اعضای مستقیم پروژه':'مسئولان کارهای قابل مشاهده'}</strong><div>${(Array.isArray(picked.members)?members:assigned).map(personChip).join('')||'<small>عضو یا مسئول قابل نمایش نیست.</small>'}</div>${!Array.isArray(picked.members)?'<small>عضویت مستقیم در این سطح دسترسی در دسترس نیست.</small>':''}</div><div class="project117-detail-counts">${countLine(counts(all),'کارهای قابل مشاهده')}${countLine(counts(a),'کارهای من')}</div><h3>کارهای من</h3>${group('کارهای باز',a.filter(t=>t.state!==2))||'<p class="muted">'+(a.length?'همهٔ کارهای من در این پروژه انجام شده‌اند.':'کاری به شما ارجاع نشده است.')+'</p>'}${group('انجام‌شده',a.filter(t=>t.state===2))}</section>`})():empty('پروژه‌ای برای انتخاب نیست.')
 const line=p=>{
  const a=tasksOf(p),mine=mineOf(p),myCount=counts(mine),allCount=counts(a),done=allCount.done,l=a.filter(late).length,doing=a.filter(t=>t.state===1).length,todo=a.filter(t=>t.state===0).length,docs=db.docs.filter(x=>String(x.project||'')===String(p.id)).length,sheets=db.sheets.filter(x=>String(x.project||'')===String(p.id)).length
  return `<section class="project-tile"><div class="project-tile-top"><button type="button" class="ttl" data-act="scope:${p.id||'-'}">${p.restricted?icon('lock')+'<span class="sr">خصوصی</span>':''}<span>${esc(p.title)} ${codeChip(projectCode(p.id))}</span></button>${p.id&&(manage||del&&p.created_by===me.id)?ibtn('rules:'+p.id,'قواعد و اعضای '+p.title,'settings'):''}</div>${countLine(myCount,'کارهای من','project108-personal')}<div class="project-tile-status"><b class="project-pct">${num(allCount.open)} <small>باز از ${num(allCount.total)} کار قابل مشاهده</small></b><small>${num(docs)} سند · ${num(sheets)} کاربرگ</small></div><div class="project-tile-counts"><span>برای انجام <b>${num(todo)}</b></span><span>در حال انجام <b>${num(doing)}</b></span><span>انجام شده <b>${num(done)}</b></span></div><div class="project-tile-bottom"><small class="${l?'danger':''}">${l?num(l)+' کار عقب‌افتاده':'بدون عقب‌افتادگی'}</small></div></section>`
 }
 const over=db.tasks.filter(late).sort(byDue),d=window.SimbaProjectCharts?.data(db.tasks,people)||{counts:STATES.map((_,i)=>db.tasks.filter(t=>t.state===i).length),members:[]}
 const legend=`<div class="project-chart-legend">${STATES.map((s,i)=>`<span><i></i>${s} <b>${num(d.counts[i])}</b></span>`).join('')}</div>`
 const table=`<details><summary>مشاهده اعداد تقسیم کار</summary><table><thead><tr><th>مسئول</th>${STATES.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${d.members.map(m=>`<tr><th scope="row">${esc(m.name)}</th>${m.counts.map(n=>`<td>${num(n)}</td>`).join('')}</tr>`).join('')}</tbody></table></details>`
 const analytics=db.tasks.length?`<div class="project-analytics"><section class="project-chart-panel"><h2>وضعیت کارها</h2><div class="project-chart-box"><canvas id="project-status-chart" role="img" aria-label="${esc(STATES.map((s,i)=>s+' '+num(d.counts[i])).join('، '))}"></canvas></div>${legend}</section><section class="project-chart-panel"><h2>تقسیم کار</h2><div class="project-chart-box work" style="--height:${Math.min(560,Math.max(220,d.members.length*38+60))}px"><canvas id="project-work-chart" role="img" aria-label="کارهای هر عضو به تفکیک وضعیت؛ اعداد در جدول زیر"></canvas></div>${legend}${table}</section></div>`:'<div class="empty"><p>هنوز کاری برای نمایش در نمودارها وجود ندارد.</p></div>'
 const controls=`<div class="project108-toolbar"><label class="project108-search">${icon('search')}<input id="project108-search" type="search" value="${esc(query)}" placeholder="جست‌وجوی پروژه" aria-label="جست‌وجوی پروژه" autocomplete="off"></label>${seg('نوع نمایش پروژه‌ها',[['project108view:cards','کارت‌ها',mode==='cards'],['project108view:list','فهرست',mode==='list'],['project108view:map','نقشه',mode==='map']])}<small aria-live="polite">${num(ps.length)} پروژه</small></div>`
 const tiles=ps.length?`<div class="project-cards project108-${mode}">${ps.map(line).join('')}</div>`:empty(query?'پروژه‌ای با این نام پیدا نشد.':'هنوز پروژه‌ای برای نمایش نیست.',query?btn('project108clear','پاک کردن جست‌وجو','','line-btn'):'')
 const portfolio=mode==='map'?(ps.length?`<div class="mvp-project-layout">${map}${detail}</div>`:tiles):tiles
 return head('پروژه‌ها','هر پروژه را برای دیدن اعضا و کارهای خود انتخاب کنید.',btn('report','گزارش سفارشی','','line-btn')+(del?btn('newproject','پروژهٔ جدید','plus','primary'):''))+controls+portfolio+`<details class="mvp-project-all"><summary>گزارش و مدیریت پروژه‌ها</summary>${mode==='map'&&ps.length?'<div class="project-cards">'+ps.map(line).join('')+'</div>':''}${(!query||choiceMatch8('بدون پروژه',query))?'<div class="project-cards">'+line({id:'',title:'بدون پروژه'})+'</div>':''}`+(db.tasks.length?'<details class="project-analytics-fold"><summary>نمودارهای همه پروژه‌ها</summary>'+analytics+'</details>':analytics)+'<details class="mvp-project-late"><summary>کارهای عقب‌افتاده · '+num(over.length)+'</summary>'+(group('مهلت‌های گذشته',over)||'<p class="muted">هیچ کاری عقب نیست.</p>')+'</details></details>'
},
project(){
 const p=project(S.hubId);if(!p||me.role==='guest')return head('پروژه')+empty('این پروژه در دسترس نیست.',btn('go:projects','بازگشت','right','line-btn'))
 const id=String(p.id),all=db.tasks.filter(t=>projectMatch(t,id)),docTree=dkHubTree(id),docs=dkHubDocs(id),sheets=db.sheets.filter(x=>projectMatch(x,id)),mine=all.filter(t=>t.uid===me.id)
 const hubQuery=String(S.hub108Query||''),tasks=(S.hubMine?mine:all).filter(t=>choiceMatch8([t.title,ownerOf(t),String(t.id)].join(' '),hubQuery)).slice().sort((a,b)=>(a.uid===me.id?0:1)-(b.uid===me.id?0:1)||byDue(a,b))
 const hubRow=t=>`<div class="trow ${t.state===2?'done':''}" data-flip="${esc(t.id)}" data-act="task:${esc(t.id)}" ${drag(t)}>${check(t)}<button type="button" class="ttl project108-task-title" data-act="task:${esc(t.id)}"><span dir="auto">${esc(t.title)}</span><small><bdi dir="ltr">${esc(t.id)}</bdi></small></button>${meta(t)}</div>`
 const hubGroup=(name,a,extra='')=>a.length?`<section class="group"><h2>${esc(name)} <small>${num(a.length)}</small>${extra}</h2>${a.map(hubRow).join('')}</section>`:''
 const taskList=STATES.map((name,i)=>{const a=tasks.filter(t=>t.state===i);return hubGroup(name,a.slice(0,20),a.length>20?` <small>از ${num(a.length)}</small>`:'')}).join('')||'<p class="muted">کاری برای نمایش نیست.</p>'
 const status=hubReminderState(id),rem=status?.rows||[],repeat={1:'هر روز',7:'هر هفته'}
 const reminderList=status?.loading&&!rem.length?'<p class="muted" role="status">در حال بارگذاری یادآوری‌های شما…</p>':status?.error?`<div class="row"><small class="danger">${esc(status.error)}</small>${btn('refreshhubreminders','تلاش دوباره','refresh','line-btn')}</div>`:rem.length?rem.map(x=>`<div class="note"><i class="dot"></i><div><p dir="auto">${esc(x.text)}</p><small>${stamp(x.ts)} · ${repeat[x.period]||'یک‌بار'}</small></div><div class="line">${x.task&&task(x.task)?btn('task:'+x.task,'باز کردن کار','','line-btn'):!x.task?btn('projectremindercancel:'+x.id,'لغو','','line-btn'):''}</div></div>`).join(''):'<p class="muted">یادآوری فعالی برای شما در این پروژه نیست.</p>'
 const resources=(items,act,ic)=>items.length?items.slice(0,12).map(x=>btn(act+':'+x.id,esc(x.title)+' '+codeChip(entityCode(act==='hubdoc'?'docs':'sheets',x.id)),ic,'project-hub-resource line-btn','title="'+esc(x.title)+'"')).join('')+(items.length>12?`<small>${num(items.length-12)} مورد دیگر در فهرست کامل</small>`:''):'<p class="muted">هنوز موردی ثبت نشده است.</p>'
 return `<div class="project-hub" data-hub="${S.hubView||'all'}">${head(esc(p.title)+' '+codeChip(projectCode(p.id)),num(all.filter(t=>t.state!==2).length)+' باز · '+num(all.filter(t=>t.state===2).length)+' انجام‌شده · '+num(all.length)+' کل کارهای قابل مشاهده · '+(docTree?.ready?num(docs.length):'…')+' سند · '+num(sheets.length)+' کاربرگ',btn('go:projects','پروژه‌ها','right','line-btn')+(write?btn('new','کار جدید','plus','primary'):''))}
 <nav class="uxNav" aria-label="بخش‌های پروژه">${[['all','نمای کلی'],['tasks','کارها'],['plan','برنامه‌ریزی'],['links','اسناد و کاربرگ‌ها']].map(([key,title])=>btn('uxhub:'+key,title,'','','aria-pressed="'+(key===(S.hubView||'all'))+'"')).join('')}${manage||del&&p.created_by===me.id?btn('rules:'+id,'اعضا و قواعد','settings'):''}${(manage||del&&p.created_by===me.id)&&['owner','admin','manager'].includes(me.role)&&window.SimbaAutomation?btn('uxauto:'+id,'اتوماسیون') :''}</nav>
 <section class="project-hub-section project-hub-tasks" aria-labelledby="hub-task-title"><div class="row project-hub-heading"><h2 id="hub-task-title">کارها <small>${num(all.length)}</small></h2><div class="line">${seg('دامنه کارهای پروژه',[['hubmine:all','همه',!S.hubMine],['hubmine:mine','کارهای من · '+num(mine.length),S.hubMine]])} ${canTaskWorkflow(p)?btn('taskworkflow:'+p.id,'گردش کار','settings','line-btn'):''}${write?btn('tasktemplates','قالب وظیفه','doc','line-btn'):''}${btn('hubtasks','نمای کامل','list','line-btn')}</div></div><label class="project108-search project108-hub-search">${icon('search')}<input id="project108-hub-search" type="search" value="${esc(hubQuery)}" placeholder="عنوان، مسئول یا شناسهٔ کار" aria-label="جست‌وجوی کارهای پروژه" autocomplete="off"></label><div class="project-hub-tasklist">${taskList}</div></section>
 <section class="project-hub-section project-hub-reminders" aria-labelledby="hub-rem-title"><div class="row project-hub-heading"><h2 id="hub-rem-title">یادآوری‌های من <small>${status&&!status.loading?num(rem.length):''}</small></h2><div class="line">${btn('projectreminder','یادآوری جدید','plus','line-btn')}${ibtn('refreshhubreminders','تازه‌سازی یادآوری‌ها','refresh')}</div></div><div class="project-hub-reminder-list" aria-live="polite">${reminderList}</div></section>
 <section id="task-planning-project" class="project-hub-section"></section><div class="project-hub-resources"><section class="project-hub-section project-hub-docs" aria-labelledby="hub-doc-title"><div class="row project-hub-heading"><h2 id="hub-doc-title">اسناد <small>${docTree?.ready?num(docs.length):''}</small></h2><div class="line">${write?btn('docnew','سند جدید','plus','line-btn'):''}${btn('hubdocs','همه','','line-btn')}</div></div><div class="project-hub-resource-list">${docTree?.error&&!docTree.ready?'<p class="danger">'+esc(docTree.error)+'</p>'+btn('hubdocsretry','تلاش دوباره','refresh','line-btn'):!docTree?.ready?'<p class="muted">در حال بارگذاری اسناد پروژه…</p>':resources(docs,'hubdoc','doc')}</div></section>
 <section class="project-hub-section project-hub-sheets" aria-labelledby="hub-sheet-title"><div class="row project-hub-heading"><h2 id="hub-sheet-title">کاربرگ‌ها <small>${num(sheets.length)}</small></h2><div class="line">${write?btn('sheetnew','کاربرگ جدید','plus','line-btn'):''}${btn('hubsheets','همه','','line-btn')}</div></div><div class="project-hub-resource-list">${resources(sheets,'hubsheet','table')}</div></section></div></div>`
},
calendar(){return '<div id="calendar-holder"></div>'},
sheets(){
 wbNormalizeScope()
 const visible=wbVisibleSheets(),selected=visible.find(x=>x.id===S.sheet)||visible[0],all=S.sheetMode==='all'
 S.sheet=selected?.id||'';wbRememberScope()
 const mode=seg('نمای کاربرگ‌ها',[['wbmode:project','براساس پروژه',!all],['wbmode:all','همه کاربرگ‌ها',all]])
 const projectOptions=projects.map(p=>[String(p.id),projectChoice(p)]);projectOptions.push(['-','بدون پروژه'])
 const projectControl=!all?'<label class="ux-wb-control"><span>پروژه</span><select id="sheet-project-filter" aria-label="پروژه کاربرگ‌ها">'+opts(projectOptions,S.sheetProject)+'</select></label>':''
 const sorted=[...visible].sort((a,b)=>wbScopeLabel(wbScopeOf(a)).localeCompare(wbScopeLabel(wbScopeOf(b)),'fa')||String(a.title).localeCompare(String(b.title),'fa'))
 const groups=new Map();for(const x of sorted){const k=wbScopeOf(x);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(x)}
 const entries=[...groups].map(([k,items])=>'<section data-wb-group class="ux-wb-picker-group">'+(all?'<h3>'+esc(wbScopeLabel(k))+'</h3>':'')+items.map(x=>'<div class="ux-wb-sheet-node" data-wb-node><button type="button" class="ux-wb-entry" data-wb-entry data-wb-query="'+esc(x.title+' '+wbScopeLabel(k)+' '+entityCode('sheets',x.id)+' '+projectCode(x.project))+'" data-act="sheet:'+esc(x.id)+'" aria-current="'+(x.id===S.sheet?'true':'false')+'">'+icon('table')+'<span class="wb-sheet-name"><span dir="auto">'+esc(x.title)+'</span>'+codeChip(entityCode('sheets',x.id))+'</span>'+(x.id===S.sheet?icon('check'):'')+'</button>'+(x.id===S.sheet?'<div class="wb-tree-views" data-wb-tree-views></div>':'')+'</div>').join('')+'</section>').join('')
 const selectedProject=selected?wbScopeOf(selected):S.sheetProject,projectName=wbScopeLabel(selectedProject),projectText=selectedProject==='-'?'بدون پروژه':'پروژه: '+projectName
 const projectPart=selectedProject!=='-'&&project(selectedProject)?btn('scope:'+selectedProject,esc(projectText),'','ux-wb-small-project','aria-label="'+esc('باز کردن '+projectText)+'"'):'<small class="ux-wb-small-project">'+esc(projectText)+'</small>'
 const picker='<button type="button" class="ic line-btn wb-tree-toggle" data-act="wbtreetoggle" aria-label="نمایش یا بستن فهرست کاربرگ‌ها" title="فهرست کاربرگ‌ها" aria-controls="wb-tree-holder" aria-expanded="'+String(!!S.wbViewOpen)+'">'+icon('list')+'</button>'
 const tree='<aside id="wb-tree-holder" class="wb-workbook-tree" aria-label="درخت کاربرگ‌ها" '+(S.wbViewOpen?'':'hidden')+'><div class="wb-tree-tools"><div class="wb-tree-heading"><strong>کاربرگ‌ها</strong>'+(write?btn('sheetnew','کاربرگ جدید','plus','line-btn wb-tree-new','aria-label="کاربرگ جدید"'):'')+'</div>'+mode+projectControl+'<label class="wb-tree-find">'+icon('search')+'<input id="sheet-workbook-search" aria-label="جست‌وجوی کاربرگ یا نما" type="search" value="'+esc(S.wbPickerQuery||'')+'" placeholder="نام کاربرگ، پروژه یا نما…" autocomplete="off"></label></div><div id="sheet-workbook-list" class="ux-wb-picker-list wb-tree-list" role="region" aria-label="کاربرگ‌های مجاز">'+entries+'<small data-wb-empty '+(entries?'hidden':'')+'>کاربرگی پیدا نشد.</small></div></aside>'
 const actions='<div class="ux-sheet-actions">'+(write?btn('sheetnew','کاربرگ جدید','plus','line-btn','aria-label="کاربرگ جدید"'):'')+(selected?'<details class="ux-sheet-menu ux-page-menu"><summary aria-label="عملیات کاربرگ" title="عملیات کاربرگ">'+icon('more')+'</summary><div class="ux-page-menu-options">'+(write?btn('sheetedit','تنظیمات کاربرگ','settings','line-btn'):'')+'</div></details>':'')+picker+'</div>'
 const header='<header class="ux-wb-header ux-wb-compact"><div class="ux-wb-heading"><div class="ux-wb-title"><h1 dir="auto">'+esc(selected?.title||'کاربرگ‌ها')+' '+codeChip(entityCode('sheets',selected?.id))+'</h1>'+((selected||!all)?projectPart:'')+'</div>'+actions+'</div></header>'
 return '<section class="wb-workspace">'+header+'<div id="wb-layout" class="wb-layout '+(S.wbViewOpen?'wb-tree-open':'')+'"><div class="wb-main">'+(selected?'<div id="workbook-holder" aria-live="polite"></div>':empty(all?'هنوز کاربرگی ندارید.':'در این پروژه کاربرگی وجود ندارد.'))+'</div>'+tree+'</div></section>'

},

docs(){return dkView()
},
alerts(){
 const p=feed.pending,n=feed.notes.filter(x=>S.note==='all'||!x.seen),unread=feed.notes.filter(x=>!x.seen).length,visit=alertVisitFor103(n)
 const st={queued:'در صف بله',sent:'در بله هم ارسال شد',failed:'ارسال به بله ناموفق بود',sending:'در حال ارسال به بله'}
 const slot=(kind,html)=>`<span class="ux-alert-slot ux-alert-slot-${kind}">${html||'<span class="ux-alert-unavailable" aria-hidden="true">—</span>'}</span>`
 const item=x=>{const release=x.event_type==='release',openTask=x.task&&task(x.task),detail=release&&x.notification_id,canSnooze=!release&&x.snoozable!==false&&(x.task?openTask&&String(openTask.uid)===String(me.id)&&openTask.state!==2:!feed.restricted),retry=!release&&x.status==='failed'&&!x.task&&feed.linked;
 const opener=openTask?ibtn('opennote:'+x.id+':'+x.task,'باز کردن کار','left','ux-alert-icon'):detail?ibtn('notedetail:'+x.notification_id,'جزئیات اعلان','doc','ux-alert-icon'):retry?ibtn('retry:'+x.id,'ارسال دوباره','refresh','ux-alert-icon'):'';
 const snooze=canSnooze?btn('snooze:'+x.id,'','clock','ic ux-alert-icon ux-alert-snooze','aria-label="تنظیم یادآوری دوباره" title="تنظیم یادآوری دوباره" aria-haspopup="dialog"'):'';
 return `<div data-ux-note data-note-id="${esc(x.id)}" class="note ${x.seen?'':'new'} ${visit.fresh.has(String(x.id))?'is-new-visit':''} ${release?'ux-release-note':''}"><i class="dot" aria-hidden="true"></i><div class="ux-alert-copy"><span class="sr">${x.seen?'خوانده‌شده':'خوانده‌نشده'}</span><p ${release?'dir="rtl"':'dir="auto"'}>${release?releasePreview93(x):esc(x.text)}</p><small>${stamp(x.ts)}${st[x.status]?' · '+st[x.status]:''}</small></div><div class="ux-alert-actions" role="group" aria-label="عملیات اعلان">${slot('open',opener)}${slot('snooze',snooze)}${slot('read',x.seen?'':ibtn('seen:'+x.id,'خواندم','check','ux-alert-icon'))}</div></div>` }
 const pendingPanel=p.length?`<details class="ux-reminders-fold group" data-reminders-fold ${S.remindersOpen?'open':''}><summary aria-expanded="${!!S.remindersOpen}"><h2>یادآوری‌های پیش رو <small>${num(p.length)}</small></h2>${window.SimbaIcons?.render('chevron-down',{"className":"ux-alert-chevron"})||`<svg viewBox="0 0 24 24" class="ux-alert-chevron" aria-hidden="true"><path d="m6 9 6 6 6-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`}</summary><div class="ux-reminders-list">${p.map(x=>`<div class="note" data-reminder-id="${esc(x.id)}"><i class="dot"></i><div><p dir="auto">${esc(x.text)}</p><small>${stamp(x.ts)} · ${{1:'هر روز',7:'هر هفته'}[x.period]||'یک‌بار'}</small></div>${x.personal?btn('cancel:'+x.id,'لغو'):''}</div>`).join('')}</div></details>`:''
 const groups=[['خوانده‌نشده',n.filter(x=>!x.seen)],['امروز',n.filter(x=>x.seen&&tehranDay(x.ts)===today())],['پیش‌تر',n.filter(x=>x.seen&&tehranDay(x.ts)!==today())]]
 const content=groups.filter(([,items])=>items.length).map(([caption,items])=>`<section class="uxInbox ux-alert-group" aria-label="${caption}">${S.note==='all'?'<h2>'+caption+'</h2>':''}${items.map(item).join('')}</section>`).join('')||'<div class="empty ux-empty"><span class="ux-empty-symbol" aria-hidden="true">'+icon('bell')+'</span><h2>'+(S.note==='new'?'اعلان خوانده‌نشده‌ای ندارید':'هنوز اعلانی ندارید')+'</h2><p>'+(S.note==='new'?'برای دیدن اعلان‌های قبلی، «همه» را انتخاب کنید.':'ارجاع‌ها و یادآوری‌ها اینجا می‌آیند.')+'</p></div>'
 const tabs=seg('نمایش اعلان‌ها',[['note:new','خوانده‌نشده <span class="ux-alert-count" aria-label="'+num(unread)+' اعلان خوانده‌نشده">'+num(unread)+'</span>',S.note==='new'],['note:all','همه',S.note==='all']])
 const actions=btn('releaseguide','تازه‌های نسخه','doc','line-btn ux-alert-headbtn','aria-label="تازه‌های نسخه" title="تازه‌های نسخه"')+btn('reminder','یادآوری جدید','plus','line-btn ux-alert-headbtn','aria-label="یادآوری جدید" title="یادآوری جدید"')+btn('alertshistory','تاریخچه','clock','line-btn ux-alert-headbtn','aria-label="تاریخچه و تنظیمات اعلان‌ها" title="تاریخچه و تنظیمات اعلان‌ها"')+(unread?btn('read','خواندن همه','check','line-btn ux-alert-headbtn','aria-label="همه اعلان‌ها را خواندم" title="همه اعلان‌ها را خواندم"'):'')
 return `<div class="narrow ux-alert-shell"><header class="ux-alert-header"><h1>اعلان‌ها</h1><div class="ux-alert-filters">${tabs}</div><div class="ux-alert-head-actions">${actions}</div></header><div class="ux-alert-list">${n.length?'<div class="ux-alert-colheads" aria-hidden="true"><span>متن اعلان</span><div class="ux-alert-actions"><span>بازکردن</span><span>یادآوری</span><span>خواندم</span></div></div>':''}${content}</div>${pendingPanel}</div>`
},
 chat(){
  const own=me.role==='owner'?btn('bot','ربات تیم'):''
  const controls=btn('assistant-guide','راهنما','doc','line-btn')+(feed.restricted?'':'<button class="line-btn ai-proposals-open" type="button">پیشنهادها</button>'+own+(feed.linked?btn('unlink','قطع اتصال بله'):feed.bot?btn('pair','اتصال به بله','','line-btn'):'') )
  const compact=controls?'<details class="chat-top-menu"><summary aria-label="تنظیمات دستیار" title="تنظیمات دستیار">'+icon('more')+'</summary><div class="chat-top-panel">'+controls+'</div></details>':''
  const empty=!feed.chat.length&&!chatPages.more&&!window.SimbaWebVoice?.pendingFor?.(me?.id)?.length,hero=`<div class="chat101-hero"><div class="chat101-orb-slot" aria-hidden="true"></div><div class="chat104-identity-text"><h1>فردوسی</h1><small>${feed.restricted?'حالت خواندنی · فقط داده‌های مجاز':feed.linked?'همگام با ربات بله':'مدیریت کارها و یادآوری‌ها'}</small><small class="chat109-state" role="status" hidden></small></div></div>`
  return `<div class="narrow chat-screen chat101 ${S.chatQuick?'chat-quick-open':''} ${empty?'chat101-empty':''}"><header class="mvp101-bar chat107-header"><div class="chat104-identity-slot">${empty?'':hero}</div><div class="mvp101-tools">${compact}</div></header><section class="chat101-stage" aria-label="دستیار فردوسی">${empty?hero:''}<div class="chat" id="history" role="log" tabindex="0" aria-label="گفت‌وگو"></div><div class="hints" id="chat-hints" tabindex="0" role="group" aria-label="دستورات سریع">${chatHints()}</div><form id="message" novalidate>${feed.restricted?'':ibtn('webvoice','ارسال پیام صوتی','mic','voice-open')+'<button type="button" class="ic" data-act="imageocr" title="استخراج متن تصویر" aria-label="استخراج متن تصویر">'+(window.SimbaIcons?.render('scan-text')||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="9" r="2"/><path d="m3 17 5-5 4 4 4-5 5 6"/></svg>')+'</button>'}<button type="button" class="chat-quick-toggle" data-act="chat-quick" aria-label="گزینه‌های سریع" aria-controls="chat-hints" aria-expanded="${!!S.chatQuick}">${window.SimbaIcons?.render('grid-2x2')||`<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><rect x="6.5" y="6.5" width="4.3" height="4.3" rx="1"/><rect x="13.2" y="6.5" width="4.3" height="4.3" rx="1"/><rect x="6.5" y="13.2" width="4.3" height="4.3" rx="1"/><rect x="13.2" y="13.2" width="4.3" height="4.3" rx="1"/></svg>`}</button><textarea name="text" dir="auto" rows="1" maxlength="1500" aria-label="پیام" placeholder="پیام به فردوسی"></textarea><button class="primary ic" type="submit" aria-label="ارسال" aria-disabled="true" disabled>${icon('send')}</button></form></section></div>`
 },
team(){
 const f=S.teamFilters||{},counts=new Map()
 for(const t of db.tasks)if(t.state!==2&&t.uid)counts.set(t.uid,(counts.get(t.uid)||0)+1)
 const proj=projects.find(p=>String(p.id)===f.project)
 const a=people.filter(p=>(has(p.name)||has(p.username)||has(ROLES[p.role]))&&(!f.role||p.role===f.role)&&(!manage||!f.status||uxStatus(p)===f.status)&&(!proj||proj.members?.some(u=>String(u)===String(p.id))||String(proj.created_by)===String(p.id))&&(!f.group||me.role!=='owner'||uxGroups?.find(g=>g.id===f.group)?.members.has(String(p.id))))
 if(f.sort)a.sort((x,y)=>(f.sort==='load'?(counts.get(y.id)||0)-(counts.get(x.id)||0):0)||x.name.localeCompare(y.name,'fa'))
 const choice=(k,label,options)=>`<select data-user-filter="${k}" aria-label="${label}">${opts([['',label],...options],f[k]||'')}</select>`
 const filters=choice('role','همهٔ نقش‌ها',Object.entries(ROLES))+(manage?choice('status','همهٔ وضعیت‌ها',[['on','فعال'],['off','غیرفعال'],['wait','منتظر پذیرش'],['past','دعوت منقضی']]):'')+(projects.some(p=>Array.isArray(p.members))?choice('project','عضویت مستقیم',projects.filter(p=>Array.isArray(p.members)).map(p=>[p.id,p.title])):'')+(me.role==='owner'?choice('group','همهٔ گروه‌ها',(uxGroups||[]).map(g=>[g.id,g.name])):'')+choice('sort','ترتیب پیش‌فرض',[['name','نام عضو'],['load','بیشترین کار باز']])

 const st=p=>!p.active?'غیرفعال':!p.pending?'فعال':p.expires>Date.now()/1000?'منتظر پذیرش دعوت':'دعوت منقضی شده'
 return head('تیم',num(active().length)+' حساب فعال/دعوت‌شده',manage?'<details class="ux-page-menu"><summary aria-label="عملیات تیم">'+icon('more')+'</summary><div class="ux-page-menu-options">'+(me.role==='owner'?btn('usractivity','گزارش فعالیت','','line-btn')+btn('usraccessadmin','نقش‌ها و گروه‌ها','','line-btn'):'')+(SimbaDelegation.canStart()?btn('delegateAudit','سوابق ورود نیابتی','','line-btn'):'')+btn('usrassignment','مجوز ارجاع','','line-btn')+'</div></details>'+btn('person','دعوت عضو','plus','primary'):'')+`<div class="bar uxPeople">${search('جست‌وجوی عضو')}<details class="uxFold" ${S.peopleOpen?'open':''} data-ux-state="people"><summary>فیلتر و مرتب‌سازی${Object.values(f).filter(Boolean).length?' · '+num(Object.values(f).filter(Boolean).length):''} <small>${num(a.length)} عضو</small></summary><div class="line">${filters}${btn('uxreset','پاک کردن فیلترها')}</div></details></div>${a.length?'':empty('عضوی با این مشخصات پیدا نشد.')}<table class="people"><thead><tr><th>عضو</th><th>نقش</th><th>کارهای باز</th>${manage?'<th>وضعیت</th><th>آخرین ورود</th><th></th>':''}</tr></thead><tbody>${a.map(p=>{const w=db.tasks.filter(t=>t.uid===p.id&&t.state!==2),can=manage&&p.id!==me.id&&p.role!=='owner'&&!(me.role==='admin'&&p.role==='admin')
 return `<tr><td><span class="line">${avatar(p.name,p.id)}${btn('uxmember:'+p.id,esc(p.name),'','uxMemberName')}${p.username?`<small dir="ltr">${esc(p.username)}</small>`:''}</span></td><td>${ROLES[p.role]}</td><td><span class="line">${num(w.length)} کار</span>${w.some(late)?'<small class="ux-team-late">'+num(w.filter(late).length)+' عقب‌افتاده</small>':''}</td>${manage?`<td>${st(p)}</td><td><small>${p.last?stamp(p.last):'—'}</small></td><td>${can?'<div class="line">'+btn('person:'+p.id,'مدیریت','more','line-btn ux-team-manage','aria-label="'+esc('مدیریت '+p.name)+'" title="'+esc('مدیریت '+p.name)+'"')+(!p.active?btn('usrtransfer:'+p.id,'انتقال کارها','','line-btn'):'')+(SimbaDelegation.canStart()&&p.active&&!p.pending&&p.role!=='owner'?btn('delegateStart:'+p.id,'ورود به حساب','','line-btn simba-delegate-entry'):'')+'</div>':''}</td>`:''}</tr>`}).join('')}</tbody></table>${roles9()}`
},
prefs(){
 const colors=[['iris','بنفش','#5b3fa8'],['teal','فیروزه‌ای','#00727f'],['amber','زعفرانی','#a14a00'],['sea','یشمی','#0f5c53'],['blue','لاجوردی','#2b4c9b'],['rose','ارغوانی','#9b2c5e']]
 const look=()=>setting('حالت نمایش','',seg('حالت نمایش',[['light','روشن'],['dark','تاریک'],['system','مثل دستگاه']].map(([v,t])=>['pref:theme:'+v,t,me.theme===v])))+setting('رنگ اصلی','',`<div class="line pref-accent-swatches">${colors.map(([v,t,c])=>`<button type="button" class="sw" style="--c:${c}" data-act="pref:accent:${v}" aria-pressed="${me.accent===v}" aria-label="${t}" title="${t}">${icon('check')}</button>`).join('')}</div>`) +typographyPanel()+setting('اندازهٔ متن',num(me.size)+' پیکسل',`<span class="line">${btn('pref:size:'+Math.max(13,me.size-1),'کوچک‌تر','','line-btn')}${btn('pref:size:'+Math.min(21,me.size+1),'بزرگ‌تر','','line-btn')}</span>`)
 const decor=()=>setting('نمای تصویرسازی',window.SimbaDecor3D?.enabled()&&!window.SimbaDecor3D?.available()?'سه‌بعدی انتخاب شده؛ تصویر ثابت در این دستگاه نمایش داده می‌شود.':'فقط ظاهر؛ انتخاب این دستگاه',seg('نمای تصویرسازی',[['decor-mode:off','دوبعدی',!window.SimbaDecor3D?.enabled()],['decor-mode:on','سه‌بعدی',!!window.SimbaDecor3D?.enabled()]]))
 const profile=()=>`<div class="profile-picture-row">${avatar(me.name,me.id)}<div class="profile-picture-actions"><b>عکس پروفایل</b><div class="line">${btn('avatarpick',me.avatar?'تغییر عکس':'انتخاب عکس','pencil','line-btn')}${me.avatar?btn('avatarremove','حذف عکس','trash','danger'):''}</div><small>عکس برای اعضای مجاز تیم نمایش داده می‌شود.</small></div></div><form id="profile" class="stack" style="max-width:420px;padding-top:1rem">${field('نام نمایشی','name',me.name,'required maxlength="60"')}<details><summary>تغییر رمز عبور</summary><div class="stack" style="padding-top:.8rem">${field('رمز فعلی','old','','type="password" dir="ltr" autocomplete="current-password"')}${field('رمز جدید (دست‌کم ۱۲ کاراکتر)','password','','type="password" dir="ltr" minlength="12" maxlength="128" autocomplete="new-password"')}</div></details><div class="line"><button class="primary">ذخیرهٔ حساب</button>${btn('logout','خروج از حساب','exit','danger')}</div></form>`+setting('نشست‌ها و دستگاه‌ها','مشاهده دستگاه‌های واردشده و پایان نشست سایر دستگاه‌ها',btn('usrsessions','مدیریت نشست‌ها','','line-btn'))
 const links=()=>setting('پیام‌رسان بله',feed.linked?'حساب شما متصل است.':'یادآوری‌ها را در بله هم بگیرید.',btn('go:chat','مدیریت','','line-btn'))+setting('بازیابی عمومی محدود','اختیاری؛ دانشنامه و نمایه محدود وب، بدون ارسال داده سامانه.',btn('publicweb','تنظیمات','','line-btn'))+setting('حافظهٔ دستیار','تعداد پیام‌های قبلی و زمان استفاده از آن‌ها',btn('memory','مدیریت حافظه','','line-btn'))
 return `<div class="narrow">${head('تنظیمات','',me.role==='owner'?btn('go:disk','فضای ذخیره‌سازی','disk','line-btn'):'')}<div class="tabs" role="tablist" aria-label="بخش‌های تنظیمات">${[['look','ظاهر'],['profile','حساب'],['device','این دستگاه'],['links','اتصال‌ها']].map(([k,t])=>tab8('tab:'+k,t,S.tab===k,'prefs-tab-'+k,'prefs-panel')).join('')}</div><section id="prefs-panel" role="tabpanel" aria-labelledby="prefs-tab-${esc(S.tab)}">${({look:()=>`<div class="uxSample"><b>پیش‌نمایش ظاهر</b><span>جلسهٔ تیم محصول · ${longDay(today())}</span><small dir="ltr">Simba › Project 24</small></div>`+look()+decor(),profile,device:deviceSettingsForPlatform,links})[S.tab]()}</section></div>`
}}
const linked=(k,id)=>{const a=db.tasks.filter(t=>t[k]===id);return a.length?`<div style="margin-top:2rem">${group('کارهای مرتبط',a)}</div>`:''}
function prose(src){
 const inline=s=>esc(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/https?:\/\/[^\s<]+/g,u=>`<a href="${u}" target="_blank" rel="noopener noreferrer" dir="ltr">${u}</a>`)
 let code=null,out=''
 src.split('\n').forEach((l,i)=>{
  if(l.startsWith('```')){if(code===null)code=[];else{out+=`<pre>${esc(code.join('\n'))}</pre>`;code=null}return}
  if(code){code.push(l);return}
  let m
  if(m=l.match(/^- \[( |x)\] (.*)/))out+=`<label class="todo ${m[1]==='x'?'on':''}"><input type="checkbox" data-line="${i}" ${m[1]==='x'?'checked':''} ${write?'':'disabled'}><span>${inline(m[2])}</span></label>`
  else if(l.startsWith('- '))out+=`<p class="li" dir="auto">${inline(l.slice(2))}</p>`
  else if(l.startsWith('> '))out+=`<blockquote dir="auto">${inline(l.slice(2))}</blockquote>`
  else if(m=l.match(/^(#{1,3}) (.*)/))out+=m[1].length<3?`<h2 dir="auto">${inline(m[2])}</h2>`:`<h3 dir="auto">${inline(m[2])}</h3>`
  else out+=`<p dir="auto">${inline(l)}</p>`
 })
 return out+(code?`<pre>${esc(code.join('\n'))}</pre>`:'')||'<p class="muted">این سند هنوز متنی ندارد.</p>'
}

/* گفت‌وگو: پیشنهادهای نیازمند تأیید به کارت تبدیل می‌شوند */
let chat109Owner=null,chat109Send=0,chat109Voice='',chat109Prev='idle',chat109LastBot=0,chat109Pulse='',chat109Timer=0;
function chat109Update(){
 const uid=me?.id;
 if(chat109Owner!==uid){chat109Owner=uid;chat109Send=0;chat109Voice='';chat109Prev='idle';chat109LastBot=0;chat109Pulse='';clearTimeout(chat109Timer)}
 if(chat109Voice&&!document.querySelector('#view[data-page=chat] #message.voice-recording'))chat109Voice='';
 const work=feed.restricted?'idle':feed.assistant_work||'idle';
 const bot=Math.max(0,...(feed.chat||[]).filter(x=>x.side==='bot'&&!x.ntf_id).map(x=>Number(x.id)||0));
 if(['pending','running'].includes(chat109Prev)&&work==='idle'&&bot>chat109LastBot){chat109Pulse='response';clearTimeout(chat109Timer);chat109Timer=setTimeout(()=>{chat109Pulse='';chat109Update()},2200)}
 chat109LastBot=bot;
 const mode=chat109Voice||window.SimbaWebVoice?.pendingMode?.(uid)|| (chat109Send?'sending':work==='running'?'working':work==='pending'?'queued':chat109Pulse||'idle');
 chat109Prev=work;
 window.SimbaDecor3D?.chatState(mode);
 const label=$('#view[data-page=chat] .chat109-state');
 if(label){const values={recording:'در حال ضبط صدا',sending:'در حال ارسال',working:'در حال بررسی',queued:'در صف بررسی',response:'پاسخ دریافت شد',error:'ارسال ناموفق بود'};const text=values[mode]||'';if(label.textContent!==text)label.textContent=text;label.hidden=!text}
}
function chat109Flash(mode){chat109Pulse=mode;clearTimeout(chat109Timer);chat109Timer=setTimeout(()=>{chat109Pulse='';chat109Update()},2200);chat109Update()}
window.addEventListener('simba:assistant-voice-state',e=>{if(page!=='chat'||!me)return;chat109Update();chat109Voice=['recording','sending'].includes(e.detail)?e.detail:'';if(e.detail==='error')chat109Flash('error');else chat109Update()});
let chat115HeaderObserver=null,chat115HeaderNode=null;
function chat115FitHeader(panel){const head=panel?.querySelector('.chat107-header');if(!head)return;if(chat115HeaderNode!==head){chat115HeaderObserver?.disconnect();chat115HeaderNode=head;if(typeof ResizeObserver!=='undefined'){chat115HeaderObserver=new ResizeObserver(()=>chat115FitHeader(panel));chat115HeaderObserver.observe(head)}}
 if(!panel.isConnected||panel.classList.contains('chat101-empty'))return;
 const h=panel.querySelector('#history'),next=Math.max(52,Math.ceil(head.getBoundingClientRect().bottom-panel.getBoundingClientRect().top+9));if(!h||panel.style.getPropertyValue('--chat115-safe-top')===next+'px')return;
 const anchor=chatAnchor(h);panel.style.setProperty('--chat115-safe-top',next+'px');restoreChat(h,anchor)
}
function live(force){
 const h=$('#history');if(!h)return
 chat109Update();
 if(!h._olderBound){h._olderBound=true;h.addEventListener('scroll',()=>{if(h.scrollTop<25&&h.scrollHeight>h.clientHeight+30&&!chatPages.error)loadOlderChat()},{passive:true})}
 const layoutAnchor=h._s?chatAnchor(h):{stick:true};
 const panel=$('.chat-screen'),empty=!feed.chat.length&&!chatPages.more&&!window.SimbaWebVoice?.pendingFor?.(me?.id)?.length;
 if(panel){const hero=$('.chat101-hero',panel),target=$(empty?'.chat101-stage':'.chat104-identity-slot',panel);if(hero&&target&&hero.parentElement!==target)target.prepend(hero);panel.classList.toggle('chat101-empty',empty);chat115FitHeader(panel)}
 const snap=JSON.stringify([feed.chat,chatPages.more,chatPages.loading,chatPages.error]);if(!force&&h._s===snap){window.SimbaWebVoice?.renderPending?.(h,me?.id,feed.chat);chat109Update();return}
 const playing=new Map($$('audio[data-voice-id]',h).map(a=>[a.dataset.voiceId,{time:a.currentTime,playing:!a.paused&&!a.ended}]));
 const anchor=layoutAnchor,focusSnap=chat115FocusSnapshot(h);h._s=snap
 const older=chatPages.more?`<div class="chat-older-row">${chatPages.loading?'<small role="status">در حال بارگیری پیام‌ها…</small>':btn('chat-older',chatPages.error?'تلاش دوباره':'پیام‌های قبلی','','line-btn')}</div>`:'';
 h.innerHTML=older+(feed.chat.map((x,i)=>{
  const m=x.side==='bot'&&/^(🤖 پاسخ دستیار\n📋 پیش‌نمایش عملیات|ایجاد برای خودم|اتمام •|شروع •|پیشنهاد یادآوری •)/.test(x.text)&&x.text.match(/تا ۱۰ دقیقه بفرستید «تأیید (\d{6})» یا «انصراف»\.$/),open=m&&Date.now()/1000-x.ts<600&&!feed.chat.slice(i+1).some(y=>y.side!=='bot'&&/^(انصراف|تأیید|تایید)/.test(y.text))
  const isNotice=x.side==='bot'&&!x.voice_id&&!m&&(x.ntf_id!=null||feed.notes.some(note=>note.id!=null&&String(note.id)===String(x.id)));const text=m?x.text.replace(/\nتا ۱۰ دقیقه بفرستید «تأیید [0-9]{6}» یا «انصراف»\.$/,''):x.text
  return `<div class="msg ${x.side==='bot'?'':'mine'} ${open?'offer':''}" tabindex="0" ${x.id?'data-msg-id="'+esc(String(x.id))+'" aria-describedby="chat111-meta-'+esc(String(x.id))+'"':''}>${isNotice?`<details><summary class="ux-chat-notice-summary">اعلان سیمبا · ${esc(x.text.replace(/^🔔\s*/,'').slice(0,32))}</summary><span dir="auto">${esc(x.text)}</span></details>`:x.voice_id?window.SimbaWebVoice.player(x):`<span dir="auto">${esc(text)}</span>`}${open?`<span class="line">${btn('say:تأیید '+m[1],'تأیید و ثبت','check','primary')}${btn('say:انصراف '+m[1],'انصراف','','line-btn')}</span>`:''}<small class="chat111-meta" ${x.id?'id="chat111-meta-'+esc(String(x.id))+'"':''}>${{bot:x.text.startsWith('پاسخ فردوسی:')?'فردوسی':'سیمبا',web:'شما',bale:'شما در بله'}[x.side]||''} · ${stamp(x.ts)}</small></div>`
 }).join('')||'<div class="chat101-welcome"><h2>از کجا شروع کنیم؟</h2></div>')
 window.SimbaWebVoice?.wire(h);
 window.SimbaWebVoice?.renderPending?.(h,me?.id,feed.chat);chat109Update();
 if(!h._metaBound){h._metaBound=true;h.addEventListener('focusin',e=>{const el=e.target;if(el===h||!el.closest('.msg'))return;chat115AlignFocus(h,el);requestAnimationFrame(()=>chat115AlignFocus(h,el))});h.addEventListener('click',e=>{if(e.target.closest('button,a,audio,details,input,[role=button]'))return;const el=e.target.closest('.msg[data-msg-id]');if(!el)return;const open=el.classList.contains('chat111-meta-open');h.querySelectorAll('.chat111-meta-open').forEach(x=>x.classList.remove('chat111-meta-open'));if(!open)el.classList.add('chat111-meta-open')})}
 for(const a of $$('audio[data-voice-id]',h)){const prev=playing.get(a.dataset.voiceId);if(!prev||!prev.time&&!prev.playing)continue;const restore=()=>{try{a.currentTime=prev.time;if(prev.playing)a.play().catch(()=>{})}catch{}};if(a.readyState)restore();else{a.addEventListener('loadedmetadata',restore,{once:true});a.load()}}
 restoreChat(h,anchor);chat115RestoreFocus(h,focusSnap)
}
/* v107 — role-scoped visual product guide; data is the versioned server catalogue. */
const GUIDE107_ICON={home:'sun',tasks:'check',projects:'folder',calendar:'calendar',meetings:'users',calendar_notes:'doc',reminders:'bell',notifications:'bell',docs:'doc',workbooks:'table',relations:'disclosure',reports:'board',automation:'filter',team:'users',access:'lock',profile:'settings',assistant:'chat',storage:'disk'};
const GUIDE107_LABEL={'task.search':'جست‌وجوی کار','task.detail':'جزئیات کار','project.list':'فهرست پروژه‌های مجاز','member.list':'مسئولان مجاز','sheet.list':'فهرست کاربرگ','sheet.schema':'ستون‌های مجاز','record.search':'جست‌وجوی رکورد','record.detail':'جزئیات رکورد','doc.search':'جست‌وجوی سند','doc.section':'خواندن بخش سند','relation.search':'جست‌وجوی رابطه','reminder.list':'یادآوری‌های شخصی','report.overdue':'کارهای عقب‌افتاده','report.project_delay':'تأخیر پروژه','report.workload':'حجم کار اعضا','report.requirement_gaps':'نیازمندی فاقد ارتباط','report.bug_links':'رابطه رفع باگ','task.create':'پیشنهاد ایجاد کار','task.patch':'پیشنهاد ویرایش یا ارجاع کار','task.status':'پیشنهاد تغییر وضعیت','task.delete':'پیشنهاد حذف کار','task.comment':'پیشنهاد نظر روی کار','reminder.create':'پیشنهاد ثبت یادآوری','reminder.cancel':'پیشنهاد لغو یادآوری','record.create':'پیشنهاد ایجاد رکورد','cell.update':'پیشنهاد ویرایش سلول','column.create':'پیشنهاد افزودن ستون','relation.create':'پیشنهاد ایجاد رابطه','doc.draft':'پیشنهاد پیش‌نویس سند','doc.edit_block':'پیشنهاد ویرایش پاراگراف'};
const guide107={dialog:null,data:null,query:'',category:'',selected:'',uid:null,epoch:0,origin:null,scroll:0};
const guide107Norm=v=>String(v||'').normalize('NFKC').replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[\u064b-\u065f]/g,'').replace(/\u200c/g,' ').replace(/[۰-۹]/g,c=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(c))).replace(/\s+/g,' ').trim().toLowerCase();
const guide107Icon=n=>'<span class="guide107-icon" aria-hidden="true">'+(icon(GUIDE107_ICON[n]||'doc')||icon('doc'))+'</span>';
const guide107Btn=(act,title,ico='')=>'<button type="button" class="guide107-action" data-guide="'+esc(act)+'">'+(ico?icon(ico):'')+'<span>'+esc(title)+'</span></button>';
function guide107Close(focus=true){const d=guide107.dialog;guide107.epoch++;guide107.data=null;guide107.uid=null;if(!focus)guide107.origin=null;if(d?.open)d.close();if(focus)guide107.origin?.focus?.({preventScroll:true})}
function guide107Init(){if(guide107.dialog?.isConnected)return guide107.dialog;const d=document.createElement('dialog');d.className='guide107-dialog';d.dir='rtl';d.lang='fa';d.setAttribute('aria-labelledby','guide107-title');document.body.appendChild(d);d.addEventListener('cancel',e=>{e.preventDefault();guide107Close()});d.addEventListener('close',()=>{guide107.epoch++;guide107.data=null;guide107.uid=null;guide107.origin?.focus?.({preventScroll:true})});d.addEventListener('click',guide107Click);d.addEventListener('input',e=>{if(e.target.id==='guide107-search'){guide107.query=e.target.value;guide107.category='';guide107List(true)}});guide107.dialog=d;return d}
function guide107Frame(title,sub){return '<header class="guide107-head"><div><h2 id="guide107-title">'+esc(title)+'</h2><p id="guide107-sub">'+esc(sub)+'</p></div><button type="button" class="ic guide107-close" data-guide="close" aria-label="بستن راهنما" title="بستن">'+icon('x')+'</button></header><div class="guide107-body" id="guide107-body"></div>'}
async function guide107Open(){const d=guide107Init();guide107.origin=document.querySelector('.chat-top-menu summary')||document.activeElement;guide107.uid=me?.id;guide107.query='';guide107.category='';guide107.selected='';guide107.scroll=0;d.innerHTML=guide107Frame('راهنمای سیمبا','در حال دریافت راهنمای همین نسخه');if(!d.open)d.showModal();await guide107Load()}
async function guide107Load(){const d=guide107.dialog,uid=guide107.uid,tag=++guide107.epoch,body=d.querySelector('#guide107-body');body.innerHTML='<div class="guide107-state" role="status">'+icon('clock')+'<b>در حال دریافت راهنما…</b><span>فقط اطلاعات قابل توضیح برای حساب شما.</span></div>';try{const data=await api('/product-help');if(tag!==guide107.epoch||!d.open||uid!==me?.id)return;if(!Array.isArray(data.features)||!Number.isInteger(data.release))throw Error('catalog');guide107.data=data;d.querySelector('#guide107-sub').textContent='نسخه '+String(data.release).replace(/\d/g,n=>'۰۱۲۳۴۵۶۷۸۹'[+n])+(window.SimbaDelegation?.active?.()?' · متناسب با حساب انتخاب‌شده':' · متناسب با سطح دسترسی شما');guide107List(false)}catch(e){if(tag!==guide107.epoch||!d.open)return;if(uid!==me?.id||e.status===401){guide107Close(false);return}body.innerHTML='<div class="guide107-state" role="alert">'+icon('doc')+'<b>راهنما اکنون در دسترس نیست.</b><span>کمی بعد دوباره تلاش کنید.</span>'+guide107Btn('retry','تلاش دوباره','undo')+'</div>'}}
function guide107Start(data){const write=data.features.some(f=>f.proposal_tools.length);return '<section class="guide107-start" aria-label="شروع سریع"><div class="guide107-start-title"><b>از کجا شروع کنم؟</b><span>سه قدم برای کار با دستیار</span></div><div class="guide107-flow"><div>'+icon('chat')+'<span><b>۱. درخواست را بنویسید</b><small>یا از ویس استفاده کنید، اگر فعال است.</small></span></div><div>'+icon('search')+'<span><b>۲. پاسخ را بررسی کنید</b><small>فقط در محدوده مجاز حساب.</small></span></div><div>'+icon(write?'check':'lock')+'<span><b>۳. '+(write?'پیشنهاد را تأیید کنید':'در محدوده مجاز بمانید')+'</b><small>'+(write?'پیش از تغییر داده، تأیید لازم است.':'این راهنما به شما مجوز تازه نمی‌دهد.')+'</small></span></div></div></section>'}
function guide107List(keep=false){const data=guide107.data,d=guide107.dialog;if(!data||!d?.open)return;guide107.selected='';const body=d.querySelector('#guide107-body');if(!keep||!body.querySelector('#guide107-search')){body.innerHTML='<div class="guide107-searchrow"><label for="guide107-search" class="sr-only">جستجو در راهنما</label><div class="guide107-searchbox">'+icon('search')+'<input id="guide107-search" type="search" placeholder="جست‌وجو در امکانات، مثال‌ها…" autocomplete="off" value="'+esc(guide107.query)+'"></div></div><div id="guide107-cats" class="guide107-cats" role="group" aria-label="دسته‌های راهنما"></div><div class="guide107-scroll" id="guide107-scroll"><div id="guide107-results"></div></div>'}
 const cats=[...new Set(data.features.map(f=>f.category))],q=guide107Norm(guide107.query),row=data.features.filter(f=>(!guide107.category||f.category===guide107.category)&&(!q||guide107Norm([f.title,...f.keywords,f.description,...f.steps,...f.examples.map(x=>x.text),...f.read_tools.map(x=>x.description),...f.proposal_tools.map(x=>x.description)].join(' ')).includes(q)));d.querySelector('#guide107-cats').innerHTML=['',...cats].map(c=>'<button type="button" data-guide="cat:'+esc(c)+'" aria-pressed="'+String(guide107.category===c)+'">'+esc(c||'همه امکانات')+'</button>').join('');const groups=[...new Set(row.map(f=>f.category))];const result=d.querySelector('#guide107-results');result.innerHTML=(!q&&!guide107.category?guide107Start(data):'')+'<div class="guide107-result-meta" role="status">'+row.length.toLocaleString('fa-IR')+' بخش در محدوده دسترسی شما</div>'+(!row.length?'<div class="guide107-state"><b>موردی پیدا نشد.</b><span>کلمه دیگری مانند «کار» یا «تقویم» را امتحان کنید.</span>'+guide107Btn('clear','پاک کردن جست‌وجو','x')+'</div>':groups.map(c=>'<section class="guide107-group"><h3>'+esc(c)+'</h3><div class="guide107-grid">'+row.filter(f=>f.category===c).map(f=>'<button type="button" class="guide107-card" data-guide="detail:'+esc(f.id)+'">'+guide107Icon(f.id)+'<span class="guide107-card-text"><b>'+esc(f.title)+'</b><small>'+esc(f.description)+'</small><span class="guide107-tags">'+(f.read_tools.length?'<span>خواندنی</span>':'')+(f.proposal_tools.length?'<span class="guide107-warning">با تأیید</span>':'')+(!f.read_tools.length&&!f.proposal_tools.length?'<span>راهنمای رابط</span>':'')+'</span></span>'+icon('left')+'</button>').join('')+'</div></section>').join(''));if(!keep)d.querySelector('#guide107-scroll').scrollTop=guide107.scroll||0}
function guide107Detail(id){const data=guide107.data,d=guide107.dialog,f=data?.features.find(x=>x.id===id);if(!f||!d.open)return;guide107.scroll=d.querySelector('#guide107-scroll')?.scrollTop||guide107.scroll;guide107.selected=id;const label=x=>GUIDE107_LABEL[x.command]||'ابزار ثبت‌شده';const group=(title,rows,kind)=>rows.length?'<div class="guide107-toolgroup '+kind+'"><h4>'+esc(title)+'</h4><ul>'+rows.map(x=>'<li><b>'+esc(label(x))+'</b><small>'+esc(x.description)+'</small></li>').join('')+'</ul></div>':'';const pages=f.pages.filter(k=>k!=='chat'&&PAGES[k]&&allowed(k));
 d.querySelector('#guide107-body').innerHTML='<div class="guide107-detailbar">'+guide107Btn('back','بازگشت به فهرست','right')+'</div><div class="guide107-scroll guide107-detail"><div class="guide107-feature-head">'+guide107Icon(f.id)+'<div><h3>'+esc(f.title)+'</h3><span>'+esc(f.category)+'</span></div></div><p class="guide107-description">'+esc(f.description)+'</p><section class="guide107-detail-section"><h4>روش استفاده در سامانه</h4><ol class="guide107-steps">'+f.steps.map((x,i)=>'<li><span>'+String(i+1).replace(/\d/g,n=>'۰۱۲۳۴۵۶۷۸۹'[+n])+'</span><p>'+esc(x)+'</p></li>').join('')+'</ol>'+(pages.length?guide107Btn('page:'+pages[0],'باز کردن '+PAGES[pages[0]][0],'left'):'')+'</section>'+(f.examples.length?'<section class="guide107-detail-section"><h4>نمونه درخواست‌های فارسی</h4><p class="muted guide107-hint">با انتخاب نمونه، متن به کادر پیام اضافه می‌شود؛ خودکار ارسال نمی‌شود.</p><div class="guide107-examples">'+f.examples.map((e,i)=>'<button type="button" data-guide="example:'+i+'" title="افزودن به کادر پیام"><span><b>'+esc(e.text)+'</b><small>'+({read:'خواندنی',propose:'پیشنهاد با تأیید',learn:'پرسش راهنمایی'}[e.kind]||'پرسش')+'</small></span>'+icon('pencil')+'</button>').join('')+'</div></section>':'')+'<section class="guide107-detail-section"><h4>دستیار در این بخش</h4>'+(group('خواندن اطلاعات مجاز',f.read_tools,'read')+group('پیشنهاد تغییر، فقط پس از تأیید',f.proposal_tools,'propose')||'<p class="guide107-hint">راهنمایی و توضیح در محدوده مجاز؛ ابزار مستقیم تغییر این بخش ارائه نمی‌شود.</p>')+'</section><section class="guide107-limit"><h4>'+icon('lock')+' محدودیت و مجوز</h4><p>'+esc(f.limitations)+'</p><small>هر داده، پروژه و عملیات جداگانه با مجوز حساب بررسی می‌شود.</small></section></div>';d.querySelector('[data-guide="back"]')?.focus({preventScroll:true})}
function guide107Click(e){const d=guide107.dialog;if(e.target===d){guide107Close();return}const button=e.target.closest('[data-guide]');if(!button)return;const act=button.dataset.guide,parts=act.split(':'),a=parts[0],v=parts.slice(1).join(':');if(a==='close'){guide107Close();return}if(a==='retry'){guide107Load();return}if(!guide107.data||!d.open||guide107.uid!==me?.id)return;if(a==='cat'){guide107.category=v;guide107.scroll=0;guide107List(true);[...d.querySelectorAll('[data-guide^="cat:"]')].find(x=>x.dataset.guide===act)?.focus();return}if(a==='clear'){guide107.query='';guide107.category='';d.querySelector('#guide107-search').value='';guide107List(true);d.querySelector('#guide107-search').focus();return}if(a==='detail'){guide107Detail(v);return}if(a==='back'){const id=guide107.selected;guide107List(false);[...d.querySelectorAll('[data-guide^="detail:"]')].find(x=>x.dataset.guide==='detail:'+id)?.focus({preventScroll:true});return}const f=guide107.data.features.find(x=>x.id===guide107.selected);if(!f)return;if(a==='page'&&f.pages.includes(v)&&PAGES[v]&&allowed(v)){guide107Close(false);go(v);return}if(a==='example'){const example=f.examples[Number(v)],input=document.querySelector('#message textarea[name=text]');if(!example||!input)return;const draft=input.value?input.value+'\n'+example.text:example.text;if(draft.length>input.maxLength&&input.maxLength>0){toast('نمونه در متن فعلی جا نمی‌شود؛ ابتدا کادر پیام را کوتاه کنید.');return}guide107Close(false);input.value=draft;input.dispatchEvent(new Event('input',{bubbles:true}));input.focus();input.setSelectionRange(draft.length,draft.length)}}
addEventListener('hashchange',()=>{if(guide107.dialog?.open&&location.hash!=='#chat')guide107Close(false)});

function chatQuick(open){
 const panel=$('.chat-screen'),h=$('#history'),button=$('.chat-quick-toggle');if(!panel||!button)return
 const anchor=chatAnchor(h);S.chatQuick=!!open;panel.classList.toggle('chat-quick-open',S.chatQuick);button.setAttribute('aria-expanded',String(S.chatQuick));restoreChat(h,anchor)
}
let chatViewportFrame=0
function fitChatViewport(){
 cancelAnimationFrame(chatViewportFrame);chatViewportFrame=requestAnimationFrame(()=>{
  const h=$('#history'),anchor=chatAnchor(h),height=window.visualViewport?.height||window.innerHeight
  document.documentElement.style.setProperty('--simba-chat-height',Math.max(1,Math.floor(height))+'px')
  if(h)restoreChat(h,anchor)
 })
}
window.visualViewport?.addEventListener('resize',fitChatViewport,{passive:true})
window.addEventListener('resize',fitChatViewport,{passive:true})
fitChatViewport()
async function say(text){
 if(S.chatQuick)chatQuick(false)
 feed.chat.push({side:'web',text,ts:Date.now()/1000});live();const h=$('#history');if(h)h.scrollTop=h.scrollHeight
 const uid=me?.id;chat109Update();chat109Send++;chat109Update();
 const lastBot=Math.max(0,...(feed.chat||[]).filter(x=>x.side==='bot'&&!x.ntf_id).map(x=>Number(x.id)||0));
 try{await api('/message',{text});await poll();if(me?.id===uid&&!['pending','running'].includes(feed.assistant_work)&&(feed.chat||[]).some(x=>x.side==='bot'&&!x.ntf_id&&Number(x.id)>lastBot))chat109Flash('response');if(/^(تأیید|تایید) /.test(text)&&await pull())render()}
 catch(e){if(me?.id===uid)chat109Flash('error');throw e}
 finally{if(me?.id===uid){chat109Send=Math.max(0,chat109Send-1);chat109Update()}}
 for(const s of [2500,6000])setTimeout(()=>poll().catch(()=>{}),s)
}

/* ========== کاربرگ ========== */
const sheet=()=>{const s=find(db,'sheets',S.sheet)||db.sheets[0];S.sheet=s?.id||'';return s}
// قالب عدد و پیوند از سرور می‌آید؛ تاریخ، عضو، درصد و گزینه از روی خود داده تشخیص داده می‌شود
let kinds=[]
function infer(s,c){
 const f=s.formats?.[c];if(f==='number'||f==='url')return f
 const v=s.rows.map(r=>r[c]).filter(Boolean),all=t=>v.length&&v.every(t),names=new Set(people.map(p=>p.name))
 if(all(x=>/^\d{4}-\d\d-\d\d$/.test(x)))return 'date'
 if(all(x=>names.has(x)))return 'person'
 if(all(x=>/^[\d۰-۹.]{1,5}[%٪]$/.test(x)))return 'progress'
 const u=new Set(v).size;return v.length>3&&u<=7&&u<=v.length/2&&all(x=>x.length<25)?'select':'text'
}
const typeOf=(s,c)=>kinds[c]||'text'
const badCell=(s,c,v)=>v&&(s.formats?.[c]==='number'&&!/^[+-]?\d+(\.\d+)?$/.test(v)?'در این ستون فقط عدد بنویسید.':s.formats?.[c]==='url'&&!/^https?:\/\/\S+$/.test(v)?'پیوند باید با http:// یا https:// شروع شود.':'')
function cellHTML(v,type){
 if(!v)return ''
 if(type==='select')return `<span class="pill" style="--h:${hue(v)}">${esc(v)}</span>`
 if(type==='person')return `<span class="line" style="flex-wrap:nowrap">${avatar(v)}${esc(v)}</span>`
 if(type==='date')return /^\d{4}-\d\d-\d\d$/.test(v)?fa(v,{dateStyle:'medium'}):esc(v)
 if(type==='progress'){const n=Math.max(0,Math.min(100,parseFloat(latin(v))||0));return `<span class="meter"><i style="--v:${n}%"></i>${num(n)}٪</span>`}
 if(type==='url'&&/^https?:\/\//.test(v))return `<a href="${esc(v)}" target="_blank" rel="noopener noreferrer" dir="ltr">${esc(v)}</a>`
 return type==='number'?digits(esc(v)):`<bdi>${esc(v)}</bdi>`
}
function order(s){
 const q=window.SimbaSearch?window.SimbaSearch.norm(S.cq):S.cq.trim().toLowerCase(),o=S.sort[s.id];let a=s.rows.map((_,i)=>i)
 if(q)a=a.filter(i=>s.rows[i].some(v=>window.SimbaSearch?window.SimbaSearch.matches(v,q):v.toLowerCase().includes(q)))
 if(o&&o.c<s.cols.length)a.sort((x,y)=>s.rows[x][o.c].localeCompare(s.rows[y][o.c],'fa',{numeric:true})*o.d)
 return a
}
function gridHTML(s){
 kinds=s.cols.map((_,c)=>infer(s,c))
 const a=order(s),o=S.sort[s.id];S.order=a;const [cr,cc]=S.cell||[a[0],0]
 setTimeout(()=>{const e=$('#rowcount');if(e)e.textContent=num(a.length)+' ردیف'})
 return `<div class="grid"><table aria-label="${esc(s.title)}"><thead><tr><th scope="col">#</th>${s.cols.map((c,i)=>`<th scope="col" ${o?.c===i?`aria-sort="${o.d>0?'ascending':'descending'}"`:''}><button type="button" data-act="col:${i}" title="تنظیم و مرتب‌سازی ستون">${esc(c)}${o?.c===i?icon(o.d>0?'up':'down'):''}</button></th>`).join('')}</tr></thead><tbody>${a.slice(0,S.rows).map((r,n)=>`<tr><th scope="row">${del?`<button type="button" data-act="rowmenu:${r}" aria-label="حذف ردیف ${num(n+1)}" title="حذف ردیف">${num(n+1)}</button>`:num(n+1)}</th>${s.rows[r].map((v,c)=>`<td data-r="${r}" data-c="${c}" tabindex="${r===cr&&c===cc?0:-1}" aria-selected="${!!S.cell&&r===cr&&c===cc}">${cellHTML(v,typeOf(s,c))}</td>`).join('')}</tr>`).join('')}</tbody></table>${a.length>S.rows?btn('morerows','نمایش ردیف‌های بیشتر'):''}${a.length?'':empty(S.cq?'ردیفی پیدا نشد.':'این کاربرگ هنوز ردیفی ندارد.')}</div>`
}
function selectCell(r,c){
 $$('.grid td[tabindex="0"]').forEach(t=>{t.tabIndex=-1;t.setAttribute('aria-selected','false')})
 const td=$(`.grid td[data-r="${r}"][data-c="${c}"]`);S.cell=td?[r,c]:null
 if(td){td.tabIndex=0;td.setAttribute('aria-selected','true');td.focus();td.scrollIntoView({block:'nearest',inline:'nearest'})}
}
// ردیف با محتوایش پیدا می‌شود تا تغییر هم‌زمان هم‌تیمی‌ها ردیف اشتباه را عوض نکند
function rowEdit(r,fn,msg,undo){
 const id=S.sheet,rid=sheet().rowIds[r],key=JSON.stringify(sheet().rows[r]),cols=JSON.stringify(sheet().colIds)
 commit(d=>{
  const s=find(d,'sheets',id),i=s?.rowIds.indexOf(rid)
  if(!s||i<0||JSON.stringify(s.rows[i])!==key||JSON.stringify(s.colIds)!==cols){toast('ردیف یا ستون تغییر کرده است. دوباره بررسی کنید.',null,true);return false}
  fn(s,i)
 },msg,undo)
}
const setCell=(r,c,v)=>{if(write&&sheet().rows[r][c]!==v)rowEdit(r,(s,i)=>{s.rows[i][c]=v})}
function editCell(td,start){
 if(!write||!td)return
 const s=sheet(),r=+td.dataset.r,c=+td.dataset.c,type=typeOf(s,c),old=s.rows[r][c]
 if(type==='date')return pickDate(td,/^\d{4}-/.test(old)?old:'',v=>{setCell(r,c,v);selectCell(r,c)})
 const list=type==='person'?active().map(p=>p.name):type==='select'?[...new Set(s.rows.map(x=>x[c]).filter(Boolean))]:[]
 td.classList.add('edit');td.innerHTML=`<input dir="auto" aria-label="${esc(s.cols[c])}" ${list.length?'list="celllist"':''} ${type==='number'||type==='progress'?'inputmode="decimal"':''}>${list.length?`<datalist id="celllist">${list.map(x=>`<option value="${esc(x)}">`).join('')}</datalist>`:''}`
 const inp=$('input',td);inp.value=start??old;inp.focus({preventScroll:true});if(start===undefined)inp.select();else try{inp.setSelectionRange(inp.value.length,inp.value.length)}catch{}
 let over=false
 const finish=(save,dr=0,dc=0)=>{
  if(over)return;over=true
  let v=inp.value;if(type==='number')v=latin(v).trim().replace('٫','.')
  const bad=save&&badCell(s,c,v);if(bad){toast(bad,null,true);save=false;dr=dc=0}
  td.classList.remove('edit');td.innerHTML=cellHTML(save?v:old,type)
  if(save)setCell(r,c,v)
  if(dr||dc||!save){const i=S.order.indexOf(r);selectCell(S.order[Math.max(0,Math.min(S.order.length-1,i+dr))]??r,Math.max(0,Math.min(s.cols.length-1,c+dc)))}
 }
 inp.onblur=()=>finish(true)
 inp.onkeydown=e=>{e.stopPropagation();if(e.isComposing)return;if(e.key==='Enter'){e.preventDefault();finish(true,e.shiftKey?-1:1)}else if(e.key==='Tab'){e.preventDefault();finish(true,0,e.shiftKey?-1:1)}else if(e.key==='Escape')finish(false)}
}
document.addEventListener('dblclick',e=>{const td=e.target.closest('.grid td:not(.edit)');if(td)editCell(td)})
document.addEventListener('paste',e=>{
 const td=document.activeElement;if(!write||!td?.matches?.('.grid td'))return
 e.preventDefault();const block=e.clipboardData.getData('text/plain').replace(/\r?\n$/,'').split(/\r?\n/).map(l=>l.split('\t')),id=S.sheet,c0=+td.dataset.c,from=S.order.slice(S.order.indexOf(+td.dataset.r))
 const s0=sheet()
 if(block.some(l=>l.length+c0>s0.cols.length)){
   toast('ستون کافی نیست. '+num(block.reduce((m,l)=>Math.max(m,l.length),0)+c0-s0.cols.length)+' ستون اضافه کنید و دوباره بچسبانید. هیچ داده‌ای تغییر نکرد.',null,true);return
 }
 const snapshot=JSON.stringify(s0),added=new Map()
 for(const l of block)for(let j=0;j<l.length&&c0+j<s0.cols.length;j++){if(s0.formats?.[c0+j]==='number')l[j]=latin(l[j]).trim().replace(/[,٬]/g,'').replace('٫','.');const bad=badCell(s0,c0+j,l[j]);if(bad)return toast('چسبانده نشد. '+bad,null,true)}
 commit(d=>{const s=find(d,'sheets',id);if(!s)return false;if(JSON.stringify(s)!==snapshot){toast("کاربرگ تغییر کرد. داده را دوباره بچسبانید.",null,true);return false}block.forEach((l,i)=>{let r=from[i];if(r===undefined||!s.rows[r]){if(!added.has(i))added.set(i,crypto.randomUUID());s.rowIds.push(added.get(i));r=s.rows.push(s.cols.map(()=>''))-1}l.forEach((v,j)=>{if(c0+j<s.cols.length)s.rows[r][c0+j]=v})})},num(block.length)+' ردیف چسبانده شد')
})
document.addEventListener('copy',e=>{const td=document.activeElement;if(td?.matches?.('.grid td')&&!String(getSelection())){e.clipboardData.setData('text/plain',sheet().rows[td.dataset.r][td.dataset.c]);e.preventDefault()}})
function gridKeys(e,td){
 if(e.ctrlKey||e.metaKey||e.altKey)return
 const i=S.order.indexOf(+td.dataset.r),c=+td.dataset.c,mv={ArrowUp:[-1,0],ArrowDown:[1,0],ArrowLeft:[0,1],ArrowRight:[0,-1]}[e.key]
 if(mv){e.preventDefault();const r=S.order[i+mv[0]];if(r!==undefined)selectCell(r,Math.max(0,Math.min(sheet().cols.length-1,c+mv[1])))}
 else if(e.key==='Enter'||e.key==='F2'){e.preventDefault();editCell(td)}
 else if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();setCell(+td.dataset.r,c,'');selectCell(+td.dataset.r,c)}
 else if(e.key.length===1){e.preventDefault();e.key===' '?editCell(td):editCell(td,e.key)}
}

/* ========== پنل وظیفه ========== */
let peekOpener=null,peekBase='',peekPage='',peekMode='',peekClosePending=null
const uxPeekMobile=matchMedia('(max-width:820px)')
const uxPeekWide=matchMedia('(min-width:1280px)')
const peekDockPages=new Set(['home','tasks','calendar','project'])
function peekIsModal(){return !!S.peek&&(peekMode==='modal'||!peekDockPages.has(page)||!uxPeekWide.matches)}
function syncPeekModal(){
 const p=$('#peek'),app=$('.app'),back=$('#peek-backdrop'),open=!!S.peek,show=peekIsModal();
 document.documentElement.classList.toggle('ux-peek-modal',show);
 if(!p)return;
 app?.classList.toggle('ux-peek-docked',open&&!show);
 for(const el of [app,$('.dock')])if(el)el.inert=show;
 if(back)back.hidden=!show||uxPeekMobile.matches;
 if(open){
  p.dataset.mode=show?'modal':'dock';
  p.setAttribute('role',show?'dialog':'complementary');
  if(show)p.setAttribute('aria-modal','true');else p.removeAttribute('aria-modal');
 }else{delete p.dataset.mode;p.removeAttribute('role');p.removeAttribute('aria-modal')}
}
uxPeekMobile.addEventListener('change',syncPeekModal)
uxPeekWide.addEventListener('change',syncPeekModal)
function peekOrigin(){
 const el=document.activeElement;
 if(!el||$('#peek')?.contains(el))return null;
 const attr=['data-act','data-cal','data-notification','data-task-id','id'].find(a=>el.hasAttribute(a));
 return {el,attr,value:attr?el.getAttribute(attr):''};
}
function restorePeekFocus(){
 const o=peekOpener;peekOpener=null;
 let target=o?.el;
 if(!target?.isConnected||!target.getClientRects().length){
  target=o?.attr?Array.from(document.querySelectorAll('['+o.attr+'="'+CSS.escape(o.value)+'"]')).find(el=>!$('#peek')?.contains(el)&&el.getClientRects().length&&el.tabIndex>=0):null;
 }
 (target?.tabIndex>=0?target:$('#ux-main'))?.focus({preventScroll:true});
}
function restorePeekHistory(){
 const marker=history.state?.simbaPeek;
 if(peekClosePending){const pending=peekClosePending;peekClosePending=null;if(!marker&&location.hash===pending.hash&&page===pending.page)return true}
 if(S.peek&&location.hash===peekBase&&page===peekPage&&!marker){closePeek({history:false});return true}
 if(marker&&marker.hash===location.hash&&marker.page===page&&task(marker.id)){openPeek(marker.id,{mode:marker.mode,history:false});return true}
 return false
}
const taskStatusCache=new Map();
async function taskStatusHeader(t,host){
 if(!host||me.role==='guest')return;
 const key=[me.id,t.id,rev].join(':');
 let pending=taskStatusCache.get(key);
 if(!pending){
  pending=api('/task-core?id='+encodeURIComponent(t.id)).catch(()=>null);
  taskStatusCache.set(key,pending);
  if(taskStatusCache.size>30)taskStatusCache.delete(taskStatusCache.keys().next().value);
 }
 const d=await pending;if(!d||!host.isConnected||S.peek!==t.id)return;
 const item=d.tasks?.find(x=>x.id===t.id),wf=d.workflows?.find(x=>String(x.project||'')===String(t.project||''));
 if(!item||!wf||!wf.rev)return;
 const label=document.createElement('span');label.className='muted';label.textContent='وضعیت';
 const sel=document.createElement('select');sel.setAttribute('aria-label','وضعیت سفارشی');sel.className='task-status-select';sel.disabled=!write||!item.editable||!!project(t.project)?.archived;
 for(const st of wf.statuses){const option=document.createElement('option');option.value=st.id;option.textContent=st.name;sel.append(option)}
 sel.value=item.workflow_status;host.replaceChildren(label,sel);
 sel.addEventListener('change',async()=>{const next=sel.value;sel.disabled=true;try{const result=await api('/task-core-action',{op:'status_set',id:t.id,status:next,rev:d.rev});await pull();render(true);toast(result.warnings?.length?'وضعیت با هشدار ذخیره شد.':'وضعیت ذخیره شد.')}catch(err){sel.value=item.workflow_status;sel.disabled=!write;toast(err.message||'تغییر وضعیت مجاز نیست.',null,true);await pull().catch(()=>{});render(true)}})
}
function canTaskWorkflow(p){return !!p&&(me.role==='owner'||me.role==='admin'||me.role==='manager'&&+p.created_by===+me.id)&&!p.archived}
function openPeek(id,options={}){
 const t=task(id);if(!t)return toast('این کار دیگر وجود ندارد.');
 if(!S.peek){peekOpener=peekOrigin();peekBase=location.hash;peekPage=page;peekMode=options?.mode==='modal'?'modal':''}
 else if(options?.mode==='modal')peekMode='modal';
 const marker={id:String(id),mode:peekMode,hash:peekBase,page:peekPage};
 if(options?.history!==false)try{
  history[history.state?.simbaPeek?'replaceState':'pushState']({simbaPeek:marker},'',location.href);
 }catch{}
 S.peek=id;drawPeek(true);syncPeekModal();$('#peek').focus({preventScroll:true});
}
function closePeek(options={}){
 const p=$('#peek');if(!p||!S.peek)return;
 const marker=history.state?.simbaPeek;
 if(p.contains(document.activeElement))document.activeElement.blur();
 S.peek='';window.SimbaTaskDetail?.unmount();p.innerHTML='';syncPeekModal();
 if(options?.focus!==false)restorePeekFocus();else peekOpener=null;
 if(options?.history!==false&&marker&&marker.hash===location.hash){
  peekClosePending={hash:location.hash,page};history.back();
 }
 peekMode='';peekBase='';peekPage='';
}
document.addEventListener('click',e=>{if(e.target.id==='peek-backdrop')closePeek()})
// Task detail presentation: real controls remain bound to the existing actions.
function taskPeekLayout(p,t,checks){
 const oldHead=p.firstElementChild, title=p.querySelector('textarea.title'),id=p.querySelector('.project108-peek-id'),status=oldHead.querySelector('[data-task-status-header]'),actions=oldHead.lastElementChild,detail=p.querySelector('[data-tsk-detail]');
 if(!title||!id||!status||!actions||!detail)return;
 const header=document.createElement('header');header.className='task-peek-header';
 const utility=document.createElement('div');utility.className='row task-peek-utility';
 id.classList.add('task-peek-identifier');const copy=document.createElement('button');copy.type='button';copy.className='task-peek-copy';copy.setAttribute('aria-label','کپی شناسه کار');copy.title='کپی شناسه کار';copy.innerHTML=icon('clipboard-list');copy.onclick=async()=>{try{await navigator.clipboard.writeText(String(t.id));toast('شناسهٔ کار کپی شد.')}catch{toast('امکان کپی خودکار نیست؛ شناسه را انتخاب کنید.',null,true)}};id.append(copy);
 const visible=[...new Set(Array.from(document.querySelectorAll('#view [data-act^="task:"]')).map(e=>e.dataset.act.slice(5)).filter(x=>task(x)))],at=visible.indexOf(String(t.id));
 const nav=document.createElement('span');nav.className='line task-peek-nav';function move(target,label,i){const b=document.createElement('button');b.type='button';b.className='icon-btn';b.setAttribute('aria-label',label);b.title=label;b.innerHTML=icon(i);b.disabled=!target;b.onclick=()=>openPeek(target);return b}
 if(at>=0)nav.append(move(visible[at-1],'کار قبلی','chevron-right'),move(visible[at+1],'کار بعدی','chevron-left'));
 const expand=document.createElement('button');expand.type='button';expand.className='icon-btn task-peek-expand';expand.title=peekMode==='modal'?'بازگشت به نمای پنل':'بزرگ‌نمایی پنل';expand.setAttribute('aria-label',expand.title);expand.innerHTML=icon(peekMode==='modal'?'panel-left-close':'maximize-2');expand.onclick=()=>{peekMode=peekMode==='modal'?'':'modal';const marker=history.state?.simbaPeek;if(marker)try{history.replaceState({simbaPeek:{...marker,mode:peekMode}},'',location.href)}catch{}drawPeek(true);syncPeekModal()};actions.prepend(expand);
 utility.append(id,nav,actions);const titleRow=document.createElement('div');titleRow.className='task-peek-title-row';titleRow.append(title);
 if(write&&!project(t.project)?.archived){const finish=document.createElement('button');finish.type='button';finish.className='task-peek-finish';finish.dataset.act='set:state:'+(t.state===2?0:2);finish.innerHTML=icon(t.state===2?'undo':'check')+'<span>'+(t.state===2?'بازگشایی':'اتمام کار')+'</span>';titleRow.append(finish)}
 const navHost=document.createElement('div');navHost.className='task-peek-tabs';navHost.dataset.taskPeekTabs='';header.append(utility,titleRow,navHost);
 const main=document.createElement('section');main.className='task-peek-main';main.id='simba-task-panel-details';main.setAttribute('role','tabpanel');if(me.role==='guest'){main.setAttribute('role','region');main.setAttribute('aria-label','جزئیات کار');navHost.hidden=true}else main.setAttribute('aria-labelledby','simba-task-tab-details');
 const st=document.createElement('div');st.className='prop task-peek-status';st.append(status);main.append(st);
 const nodes=Array.from(p.children).filter(e=>e!==oldHead&&e!==detail&&e!==title&&e!==id);
 for(const e of nodes)main.append(e);
 oldHead.remove();
 const description=main.querySelector('[data-f=body]'),desTitle=description?.previousElementSibling,checkTitle=Array.from(main.querySelectorAll('h3')).find(e=>e.textContent.startsWith('چک‌لیست'));
 if(description&&desTitle&&checkTitle){const block=document.createElement('section');block.className='task-peek-block task-peek-description';block.append(desTitle,description);main.insertBefore(block,checkTitle);if(checks.length){const done=checks.filter(c=>c.d).length,progress=document.createElement('progress');progress.className='task-peek-progress';progress.max=checks.length;progress.value=done;progress.setAttribute('aria-label','پیشرفت چک‌لیست');checkTitle.after(progress)}}
 const links=main.querySelector('[data-ux-fold=links]');if(links&&me.role!=='guest'){const pr=links.querySelector('[data-f=project]')?.closest('.prop'),tag=links.querySelector('[data-f=tags]')?.closest('.prop');if(pr)main.insertBefore(pr,main.querySelector('[data-ux-fold=reminder]'));if(tag)main.insertBefore(tag,links);links.querySelector('summary').textContent='سند و کاربرگ مرتبط'}
 const labels={uid:'users',due:'calendar',level:'flag',project:'folder',tags:'layers'};
 for(const field of main.querySelectorAll('.prop')){const k=field.querySelector('[data-f]')?.dataset.f|| (field.querySelector('[data-act^="due:"]')?'due':field.querySelector('[data-act^="set:level:"]')?'level':'');const lbl=field.firstElementChild;if(lbl&&labels[k]&&lbl.tagName==='SPAN'){const pic=document.createElement('span');pic.className='task-peek-prop-icon';pic.innerHTML=icon(labels[k]);lbl.prepend(pic)}}
 if(me.role!=='guest'){const shortcut=document.createElement('div');shortcut.className='task-peek-shortcuts';for(const [key,label,i] of [['discussion','گفت‌وگو','chat'],['attachments','پیوست‌ها','paperclip']]){const b=document.createElement('button');b.type='button';b.className='line-btn';b.innerHTML=icon(i)+'<span>'+label+'</span>';b.onclick=()=>window.SimbaTaskDetail?.select?.(key,key==='discussion');shortcut.append(b)}main.append(shortcut)}
 p.replaceChildren(header,main,detail);
}
function drawPeek(force){
 const p=$('#peek');if(!p)return
 const t=S.peek&&task(S.peek),planHost=p.querySelector('[data-tsk-planning]'),planOpen=planHost?.dataset.taskId===String(S.peek)&&!!planHost.querySelector('details')?.open;if(!t){if(S.peek)closePeek();else{window.SimbaTaskDetail?.unmount();p.innerHTML='';syncPeekModal()}return}
 if(!force&&typing(p))return
 const ppl=active().map(x=>[x.id,x.name]),validOwner=!!t.uid&&ppl.some(x=>x[0]===t.uid),canRemind=validOwner&&!!t.due&&t.state!==2;if(t.uid&&!ppl.some(x=>x[0]===t.uid))ppl.push([t.uid,ownerOf(t)])
 const link=(k,l,a,i)=>`<div class="prop"><span>${l}</span><span class="line" style="flex-wrap:nowrap"><select data-f="${k}" aria-label="${l}">${opts([['','بدون '+l],...a.map(x=>[x.id,x.title])],t[k])}</select>${t[k]?ibtn('goto:'+k+':'+t[k],'باز کردن '+l,i):''}</span></div>`,checks=steps(t)
 const top=p.scrollTop
 const preserved=k=>p.dataset.uxTask===String(t.id)&&p.querySelector('[data-ux-fold="'+k+'"]')?.open?'open':''
 keepFocus(p,()=>{p.innerHTML=`<div class="row"><span class="line" data-task-status-header>${seg('وضعیت',STATES.map((s,i)=>['set:state:'+i,s,t.state===i]))}</span><span class="line">${del?`<details class="uxDanger"><summary aria-label="گزینه‌های بیشتر" title="گزینه‌های بیشتر">${icon('more')}</summary>${btn('del:tasks:'+t.id,'حذف کار','trash','danger')}</details>`:''}${ibtn('closepeek','بستن','x')}</span></div>
 <textarea class="title" data-f="title" rows="1" maxlength="300" aria-label="عنوان" dir="auto">${esc(t.title)}</textarea><div class="project108-peek-id"><small>شناسهٔ کار</small><bdi dir="ltr">${esc(t.id)}</bdi></div>
 <div class="prop"><span>مسئول</span><select data-f="uid" aria-label="مسئول">${opts([['',t.uid||!t.owner?'بدون مسئول':t.owner+' (قبلی)'],...ppl],t.uid)}</select></div>
 <div class="prop"><span>مهلت</span>${btn('due:'+t.id,t.due?longDay(t.due)+(late(t)?' — عقب‌افتاده':''):'انتخاب تاریخ','calendar',late(t)?'danger':'')}</div>
 <div class="prop"><span>اولویت</span><div>${seg('اولویت',LEVELS.map((s,i)=>['set:level:'+i,s,t.level===i]))}</div></div>
 <details class="uxFold" data-ux-fold="reminder" ${preserved('reminder')}><summary>یادآوری <small>${canRemind?(t.remind?'<bdi>'+esc(t.remind)+'</bdi>':'تنظیم ساعت'):'شرایط یادآوری'}</small></summary>
 <div class="prop"><span>یادآوری</span><span>${clockField('remind',t.remind,!canRemind)}${canRemind?'':!validOwner?'<small>نام قبلی، مسئول فعال نیست.</small><button type="button" data-act="remind-owner" class="line-btn">انتخاب مسئول فعال</button>':!t.due?btn('due:'+t.id,'تعیین مهلت','calendar','line-btn'):'<small>کار انجام شده است.</small>'}</span></div>
 ${canRemind&&write?`<div class="prop"><span>هشدار زودتر</span><details><summary>${num((t.notifyBefore||[]).length)} زمان · پیش از ${esc(t.remind||'09:00')} روز مهلت</summary>${[[15,'۱۵ دقیقه'],[60,'یک ساعت'],[1440,'یک روز'],[2880,'دو روز'],[10080,'یک هفته']].map(([m,l])=>`<label class="todo"><input type="checkbox" data-early="${m}" ${(t.notifyBefore||[]).includes(m)?'checked':''}>${l} زودتر</label>`).join('')}<small>فقط زمان‌های آینده ارسال می‌شوند.</small></details></div>`:''}
 </details>
 <details class="uxFold" data-ux-fold="links" ${preserved('links')}><summary>${me.role==='guest'?'برچسب‌ها':'پروژه، برچسب و پیوندها'} <small>${esc(project(t.project)?.title||t.tags||'')}</small></summary>
 ${me.role==='guest'?'':`<div class="prop"><span>پروژه</span><select data-f="project" aria-label="پروژه">${opts(projectList(),t.project)}</select></div>`}<div class="prop"><span>برچسب‌ها</span><input data-f="tags" maxlength="200" dir="auto" aria-label="برچسب‌ها" placeholder="با ویرگول جدا کنید" value="${esc(t.tags||'')}"></div>
 ${me.role==='guest'?'':link('doc','سند',db.docs,'doc')+link('sheet','کاربرگ',db.sheets,'table')}
 </details>
 <h3>چک‌لیست ${checks.length?`<small>${num(checks.filter(c=>c.d).length)} از ${num(checks.length)}</small>`:''}</h3>${checks.map((c,i)=>`<div class="todo ${c.d?'on':''}"><input type="checkbox" data-check="${i}" aria-label="${esc(c.t)}" ${c.d?'checked':''}><span dir="auto">${esc(c.t)}</span>${write?ibtn('uncheck:'+i,'حذف مورد','x'):''}</div>`).join('')}${write?'<form id="addcheck"><input name="t" maxlength="300" placeholder="مورد جدید چک‌لیست" aria-label="مورد جدید چک‌لیست" required autocomplete="off"><button type="submit" class="line-btn" aria-label="افزودن مورد چک‌لیست">افزودن</button></form>':''}
 <h3>توضیحات</h3><textarea data-f="body" rows="3" dir="auto" aria-label="توضیحات" placeholder="جزئیات، لینک یا معیار پایان کار">${esc(t.body)}</textarea><section data-tsk-detail></section><section data-tsk-planning></section>`;taskPeekLayout(p,t,checks)})
 p.dataset.uxTask=String(t.id)
 p.scrollTop=top;if(!write)$$('input,select,textarea,.seg button,.prop>button',p).forEach(e=>e.disabled=true)
 enhanceChoice8(p,'.prop select');applyAssignmentPicker(p.querySelector('select[data-f=uid]'),t.project);time9(p);window.SimbaTaskViews?.compactPeek(p);taskStatusHeader(t,p.querySelector('[data-task-status-header]'));if(me.role!=='guest')window.SimbaTaskDetail?.mount(p.querySelector('[data-tsk-detail]'),{task:t.id,project:t.project,due:t.due,user:me,api,pickDate,openTask:openPeek,navHost:p.querySelector('[data-task-peek-tabs]'),main:p.querySelector('.task-peek-main'),icon,onChange:async()=>{await pull();render(true)}});if(me.role!=='guest'){const host=p.querySelector('[data-tsk-planning]');if(host){host.dataset.taskId=t.id;window.SimbaTaskPlanning?.mountTask(host,{task:t,me,people,pickDate,onChange:async()=>{await pull();render(true)}});if(planOpen&&host.querySelector('details'))host.querySelector('details').open=true}}
 const rh=document.createElement('section');(p.querySelector('.task-peek-main')||p).append(rh);window.SimbaRelations?.mount(rh,{ref:{kind:'task',id:String(t.id)},user:me,api});
 if(window.SimbaNotifications&&(write||String(t.uid)===String(me.id))){const nh=document.createElement('section');(p.querySelector('.task-peek-main')||p).append(nh);window.SimbaNotifications.mountTask(nh,String(t.id))}
}

/* ========== پنجره‌ها ========== */
function pop(title,html){modal.className='';modal.removeAttribute('aria-label');modal.setAttribute('aria-labelledby','ux-dialog-title');modal.innerHTML=`<div class="dhead"><h2 id="ux-dialog-title">${title}</h2>${ibtn('close','بستن','x')}</div>${html}<p class="error" role="alert"></p>`;if(!modal.open)modal.showModal();time9(modal);enhanceChoice8(modal,'select[name=project],select[name=person],select[name=owner],select[name=taskuid],select[name=taskproject]');$('[autofocus]',modal)?.focus()}
const form=(id,body,ok)=>`<form id="${id}" class="stack">${body}<button class="primary">${ok}</button></form>`
const picks=(k,l,o,v)=>`<label>${l}<select name="${k}">${opts(o,v)}</select></label>`
const memberPicks=l=>`<details><summary>${l}</summary><p class="muted">مالک، مدیران و سازندهٔ پروژه همیشه دسترسی دارند.</p>${active().filter(p=>!['owner','admin','guest'].includes(p.role)&&p.id!==me.id).map(p=>`<label class="todo"><input type="checkbox" name="pm_${p.id}"><span>${esc(p.name)}</span></label>`).join('')}</details>`
function ask(q,yes,danger=true){return new Promise(done=>{
 const d=document.createElement('dialog');d.className='ux-confirm';d.setAttribute('aria-label','تأیید عملیات');d.innerHTML=`<div class="stack"><p>${esc(q)}</p><div class="line"><button type="button" class="${danger?'danger ':''}line-btn" value="1">${yes}</button><button type="button" autofocus>انصراف</button></div></div>`
 document.body.append(d);d.onclick=e=>{const b=e.target.closest('button');if(b){d.returnValue=b.value;d.close(b.value)}};d.onclose=()=>{d.remove();done(d.returnValue==='1')};d.showModal()
})}
const MONTHS=['فروردین','اردیبهشت','خرداد','تیر','مرداد','شهریور','مهر','آبان','آذر','دی','بهمن','اسفند']
// «بررسی گزارش فردا @علی فوری» → عنوان، مهلت، مسئول و اولویت
function parseQuick(raw){
 let s=' '+raw.trim().replace(/\s+/g,' ')+' ';const o={},warnings=[],assignees=new Set(),projectIds=new Set()
 const take=(re,fn)=>{s=s.replace(re,(...m)=>fn(m)===false?m[0]:' ')}
 const normName=v=>String(v||'').replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[٠-٩]/g,d=>String(d.charCodeAt(0)-1632)).trim()
 const quote=v=>v.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')
 s=normName(s);s=' '+s+' '
 const peopleNames=active().flatMap(p=>[...new Set([normName(p.name),normName(p.name).split(' ')[0]])].map(n=>({n,id:p.id}))).filter(x=>x.n)
 const uniquePeople=peopleNames.filter(x=>new Set(peopleNames.filter(y=>y.n===x.n).map(y=>y.id)).size===1).sort((a,b)=>b.n.length-a.n.length)
 for(const x of uniquePeople){const n=quote(x.n);take(new RegExp('\\s@'+n+'(?=\\s|[،؛.]|$)'),()=>{assignees.add(x.id);o.uid=x.id})}
 for(const x of uniquePeople){const n=quote(x.n);take(new RegExp('\\s(?:مسئولش|مسئول کار|مسئولیت با|مسئول|ارجاع به|به عهدهٔ?|بسپار به|بده به|واگذار کن به|برای)\\s+'+n+'(?=\\s|[،؛.]|$)'),()=>{assignees.add(x.id);o.uid=x.id});take(new RegExp('\\sبه\\s+'+n+'\\s+(?:بسپار(?:ید)?|بده(?:ید)?|ارجاع بده)(?=\\s|[،؛.]|$)'),()=>{assignees.add(x.id);o.uid=x.id})}
 const pn=projects.flatMap(p=>[...new Set([normName(p.title),normName(p.title).replace(/^پروژه\s+/,'')])].map(n=>({n,id:p.id}))).filter(x=>x.n)
 for(const x of pn.filter(x=>new Set(pn.filter(y=>y.n===x.n).map(y=>y.id)).size===1).sort((a,b)=>b.n.length-a.n.length)){const n=quote(x.n);take(new RegExp('\\s(?:در پروژه|برای پروژه|پروژه مقصد|پروژه:)\\s*'+n+'(?=\\s|[،؛.]|$)'),()=>{projectIds.add(String(x.id));o.project=String(x.id)})}
 take(/\s(?:فوری|!!)(?=\s)/,()=>{o.level=2});if(!o.level)take(/\s(?:مهم|!)(?=\s)/,()=>{o.level=1})
 if(!o.due)take(/\s(?:تا |برای )?([۰-۹0-9]{1,2}|یک|دو|سه|چهار|پنج|شش|هفت)\s+روز\s+(?:دیگر|بعد|آینده)(?=\s|$)/,m=>{const nums={'یک':1,'دو':2,'سه':3,'چهار':4,'پنج':5,'شش':6,'هفت':7};const n=nums[m[1]]??+latin(m[1]);if(n<1||n>365)return false;o.due=shift(today(),n)})
 take(/\s(?:تا |برای )?(پس[\u200c ]?فردا|فردا|امروز)(?=\s)/,m=>{o.due=shift(today(),m[1]==='امروز'?0:m[1]==='فردا'?1:2)})
 if(!o.due)take(/\s(?:تا |برای )?(یک[\u200c ]?شنبه|دو[\u200c ]?شنبه|سه[\u200c ]?شنبه|چهار[\u200c ]?شنبه|پنج[\u200c ]?شنبه|شنبه|جمعه)(?=\s)/,m=>{const k=x=>x.replace(/[\u200c ]/g,''),i=WD.findIndex(x=>k(x)===k(m[1]));o.due=shift(today(),(i-wk(today())+6)%7+1)})
 if(!o.due)take(new RegExp('\\s(?:تا |برای )?([0-9۰-۹]{1,2}) ('+MONTHS.join('|')+')(?=\\s)'),m=>{for(let i=0;i<366;i++){const d=shift(today(),i);if(jd(d)===+latin(m[1])&&fa(d,{month:'long'})===m[2]){o.due=d;return}}return false})
 // Recognize explicit spoken hour only as a task reminder, not a due-time.
 const spoken={'یک':1,'دو':2,'سه':3,'چهار':4,'پنج':5,'شش':6,'هفت':7,'هشت':8,'نه':9,'ده':10,'یازده':11,'دوازده':12,'سیزده':13,'چهارده':14,'پانزده':15,'شانزده':16,'هفده':17,'هجده':18,'نوزده':19,'بیست':20}
 take(/\sساعت\s+([۰-۹0-9]{1,2}|دوازده|یازده|سیزده|چهارده|پانزده|شانزده|هفده|هجده|نوزده|بیست|چهار|پنج|یک|دو|سه|شش|هفت|هشت|نه|ده)(?::([۰-۹0-9]{2}))?(?:\s*(صبح|بعدازظهر|بعد از ظهر|عصر|شب))?(?=\s|$)/,m=>{let h=spoken[m[1]]??+latin(m[1]),min=m[2]?+latin(m[2]):0;if(m[3]&&m[3]!=='صبح'&&h<12)h+=12;if(m[3]==='صبح'&&h===12)h=0;if(!Number.isInteger(h)||h<0||h>23||min>59)return false;o.remind=String(h).padStart(2,'0')+':'+String(min).padStart(2,'0')})

 const marker=s.match(/(?:با عنوان|عنوان(?:ش| کار)?|اسم(?:ش| کار)?)(?:\s*(?:را|رو))?\s*(?:هم\s*)?(?:بذار(?:ی|ید)?|بگذار(?:ی|ید)?|باشه|باشد|بنام|به نام)?\s*[:،]?\s*(.+)$/)
 if(marker&&marker[1].trim())s=marker[1]
 else s=s.replace(/^\s*(?:سلام[، ]*)?(?:لطفا[ً، ]*)?(?:می\s?خوام\s*)?(?:که\s*)?(?:یه|یک)\s*(?:دونه\s*)?(?:کار|وظیفه)\s*(?:برام\s*)?(?:تعریف کن(?:ی)?|بساز(?:ی)?|ثبت کن(?:ی)?|ایجاد کن(?:ی)?)?\s*[،:]?\s*/,'')
 if(assignees.size>1){o.uid=null;warnings.push('چند مسئول تشخیص داده شد؛ مسئول را انتخاب کنید.')}
 if(projectIds.size>1){o.project='';warnings.push('چند پروژه تشخیص داده شد؛ پروژه را انتخاب کنید.')}
 if(o.remind&&!o.due)warnings.push('ساعت تشخیص داده شد؛ تاریخ یادآوری را هم انتخاب کنید.')
 Object.defineProperty(o,'warnings',{value:warnings,enumerable:false});
 o.title=s.trim().replace(/^[،؛:\s]+|[،؛:\s]+$/g,'').slice(0,300);return o
}

const assignmentFetch=new Map()
async function applyAssignmentPicker(select,project,creating=false){
 if(!select||!write)return
 const key=String(me.id)+":"+String(project||"")+":"+Number(creating), now=Date.now();
 const request=Symbol();select.assignmentRequest=request;
 let cached=assignmentFetch.get(key);
 if(!cached||now-cached.at>5000){cached={at:now,p:api('/assignment-targets?project='+encodeURIComponent(project||'')+'&create='+Number(creating))};assignmentFetch.set(key,cached)}
 select.disabled=true;const submit=creating&&select.closest('form')?.querySelector('button.primary');if(submit)submit.disabled=true;const b=select.nextElementSibling;if(b?.classList.contains('choose8'))choiceButton8(b,select)
 let note=select.parentElement.querySelector('[data-assignment-note]');
 if(!note){note=document.createElement('small');note.dataset.assignmentNote='';note.setAttribute('role','status');select.parentElement.append(note)}
 try{
  const result=await cached.p;if(!select.isConnected||select.assignmentRequest!==request)return
  const allowed=new Set(result.targets.map(x=>String(x.id)));
  for(const opt of select.options)opt.disabled=opt.value? !allowed.has(opt.value):!result.can_unassign;
  const any=Array.from(select.options).some(o=>!o.disabled);
  select.disabled=!any||(creating?!result.can_create:!result.can_assign)
  note.textContent=result.mode==='all'?'همه اعضای واجد شرایط': 'محدوده ارجاع سفارشی';
  if(select.selectedOptions[0]?.disabled&&creating){note.textContent+=' · مسئول فعلی را دوباره انتخاب کنید.'}
  if(submit)submit.disabled=!result.can_create||select.disabled||!!select.selectedOptions[0]?.disabled
 }catch{if(select.isConnected&&select.assignmentRequest===request)note.textContent='فهرست مسئولان در دسترس نیست؛ دوباره تلاش کنید.';assignmentFetch.delete(key)}
 finally{if(select.isConnected&&select.assignmentRequest===request&&b?.classList.contains('choose8'))choiceButton8(b,select)}
}
function newTask(state=0,due=''){
 S.ctx={state:+state||0,project:preferredProject('tasks'),due:due||(page==='calendar'?S.day:/^\d/.test(S.quick)&&page==='tasks'?S.quick:'')}
 S.quickOverrides={}
 pop('کار جدید',form('quick',`<div class="parsed"></div><details class="quick-raw"><summary>ورود سریع با متن یا صدا</summary><label>درخواستت را بگو یا بنویس<textarea name="text" rows="2" maxlength="800" aria-label="درخواست کار" placeholder="مثلاً: بررسی گزارش خطاها فردا @${esc(me.name.split(' ')[0])} فوری"></textarea></label><div class="quick-voice-row"><small>عنوان و جزئیات به‌صورت پیشنهادی استخراج می‌شوند.</small></div><p class="quick-confidence" role="status"></p></details>`,'ثبت کار'))

 modal.classList.add('quick-task');showParsed();$('#quick [name=tasktitle]')?.focus({preventScroll:true})
}
function quickVoice(file){
 if(!window.SimbaWebVoice)throw Error('ابزار ضبط بارگذاری نشد.');
 const form=$('#quick'),t=form?.querySelector('textarea[name=text]');if(!form||!t)return;
 window.SimbaWebVoice.quickCapture(form,result=>{
  if(!form.isConnected||!modal.open||$('#quick')!==form)return;
  const text=String(result.text||'').trim();if(!text)return;
  const previous=t.value;
  const combined=[previous.trimEnd(),text].filter(Boolean).join(' ');
  if(combined.length>t.maxLength){return 'متن ویس طولانی است؛ برای حفظ پیش‌نویس ابتدا بخشی از متن را کوتاه کنید.'}
  t.value=combined;showParsed();const raw=form.querySelector('.quick-raw');if(raw)raw.open=true;
  const e=form.querySelector('.quick-confidence');if(e)e.textContent=typeof result.confidence==='number'&&result.confidence<.75?'متن را با دقت بررسی کنید؛ بخشی از گفتار نامطمئن بود.':'متن ویس تبدیل شد. پیش‌نمایش را بررسی کنید.';t.focus();
 },file)
}
function quickDraft(){const parsed=parseQuick($('[name=text]',modal)?.value||'');return {uid:me.id,level:0,state:0,project:'',due:'',remind:'',...S.ctx,...parsed,warnings:parsed.warnings||[],...S.quickOverrides}}
function showParsed(){
 const e=$('.parsed',modal);if(!e)return;const o=quickDraft(),extraOpen=!!e.querySelector('details.quick-extra[open]')
 const field=(label,ic,control,full=false)=>`<label class="quick-field ${full?'quick-full':''}"><span class="quick-label">${icon(ic)}${label}</span>${control}</label>`
 e.innerHTML=`<div class="quick-title-row quick-full"><label class="quick-field"><span class="quick-label">عنوان کار</span><input name="tasktitle" required maxlength="300" value="${esc(o.title)}" placeholder="عنوان کار…"></label>${ibtn('quickvoice','شروع ضبط ویس','mic','line-btn')}<span class="quick-voice-status" role="status" aria-live="polite" hidden></span></div>`
 +field('مسئول','users',`<select name="taskuid">${opts([['','بدون مسئول'],...active().map(p=>[p.id,p.name])],o.uid??'')}</select>`)
 +field('پروژه','folder',`<select name="taskproject">${opts(projectList(),o.project)}</select>`)
 +field('مهلت','calendar',`<input type="hidden" name="taskdue" value="${esc(o.due||'')}">${btn('quickdue',o.due?longDay(o.due):'بدون مهلت','calendar','line-btn')}`)
 +field('اولویت','up',`<select name="tasklevel">${opts(LEVELS.map((x,i)=>[i,x]),o.level)}</select>`)
 +`<details class="quick-extra quick-full" ${extraOpen||o.remind||o.state!==0?'open':''}><summary>گزینه‌های بیشتر${o.remind?' · یادآوری '+digits(o.remind):o.state!==0?' · '+STATES[o.state]:''}</summary><div class="quick-extra-fields">${field('وضعیت','check',`<select name="taskstate">${opts(STATES.map((x,i)=>[i,x]),o.state)}</select>`)}${field('ساعت یادآوری (اختیاری)','clock',clockField('taskremind',o.remind))}<label class="quick-voice-file quick-full"><span>انتخاب فایل صوتی (اختیاری)</span><input type="file" accept="audio/*,.ogg,.webm,.m4a,.mp3,.wav,.flac,.amr" aria-label="انتخاب فایل صوتی"></label></div></details>`+o.warnings.map(x=>`<small class="quick-full quick-confidence">${esc(x)}</small>`).join('');enhanceChoice8(e,'select[name=taskuid],select[name=taskproject]');applyAssignmentPicker(e.querySelector('select[name=taskuid]'),o.project,true);window.SimbaWebVoice?.syncQuick($('#quick'));const file=e.querySelector('.quick-voice-file input');if(file)file.onchange=()=>{const f=file.files[0];file.value='';if(f)quickVoice(f)}
}

function palette(){
 if(!me)return;
 pop('','');modal.className='palette ux-command';modal.removeAttribute('aria-labelledby');modal.setAttribute('aria-label','جستجو و فرمان‌های سیمبا');
 modal.innerHTML=`<header class="ux-command-head"><span class="ux-command-symbol">${icon('search')}</span><input type="search" id="pq" role="combobox" aria-expanded="true" aria-controls="hits" aria-autocomplete="list" aria-label="جستجو در سیمبا" placeholder="نام کار، پروژه یا فرمان را بنویسید…" autocomplete="off">${btn('close','بستن','','ux-command-close','aria-label="بستن جستجو"')}</header><div class="hits ux-command-list" id="hits" role="listbox" aria-label="نتایج جستجو"></div><footer class="ux-command-foot"><span id="uxCommandStatus" role="status" aria-live="polite"></span><span class="ux-command-keys"><kbd dir="ltr">↑ ↓</kbd> انتخاب <kbd dir="ltr">Enter</kbd> اجرا <kbd dir="ltr">Esc</kbd> بستن</span></footer>`;
 if(window.SimbaRelations&&allowed('projects')){const b=document.createElement('button');b.type='button';b.className='ux-command-relation';b.textContent='جستجوی پیشرفتهٔ محتوا و روابط';b.addEventListener('click',()=>{modal.close();window.SimbaRelations.searchDialog({api,user:me})});$('.ux-command-foot').prepend(b)}
 $('#pq').focus();hits()
}
let searchTimer,uxCommandSeq=0
function uxCommandSelect(index,scroll=false){
 const input=$('#pq'),a=$$('#hits [role=option]');
 if(!input)return;const i=index>=0&&index<a.length?index:-1;
 a.forEach((b,n)=>b.setAttribute('aria-selected',String(n===i)));
 if(i>=0){input.setAttribute('aria-activedescendant',a[i].id);if(scroll)a[i].scrollIntoView({block:'nearest'})}else input.removeAttribute('aria-activedescendant');
}
function uxCommandHtml(x,n){
 return '<button type="button" class="ux-command-option" id="ux-command-'+n+'" role="option" aria-selected="false" tabindex="-1" data-act="'+esc(x.act)+'"><span class="ux-command-icon">'+icon(x.icon)+'</span><span class="ux-command-label"><bdi dir="auto">'+esc(x.title)+'</bdi>'+(x.meta?'<small><bdi dir="auto">'+esc(x.meta)+'</bdi></small>':'')+'</span>'+(x.hint?'<small class="ux-command-hint">'+esc(x.hint)+'</small>':'')+'</button>';
}
function hits(){
 clearTimeout(searchTimer);const seq=++uxCommandSeq,input=$('#pq'),box=$('#hits');if(!input||!box)return;
 const q=input.value.trim(),m=s=>window.SimbaSearch?window.SimbaSearch.matches(s,q):!q||String(s).toLowerCase().includes(q.toLowerCase()),a=[];
 const add=(act,title,i,meta,section,hint='')=>{if(!a.some(x=>x.act===act))a.push({act,title,icon:i,meta,section,hint})};
 const current=uxProject(),scope=current?current.title:'';
 const actions=[...(write?[['new','کار جدید','plus','ایجاد پیش‌نویس کار جدید','ساخت وظیفه تسک','C']]:[]),[page==='project'&&current?'projectreminder':'reminder','یادآوری جدید','clock','تنظیم زمان یادآوری شخصی','ثبت یادآوری هشدار','']];
 if(write&&allowed('docs'))actions.push(['docnew','سند جدید','doc','ایجاد سند','مستند صفحه دانش','']);
 if(write&&allowed('sheets'))actions.push(['sheetnew','کاربرگ جدید','table','ایجاد کاربرگ','جدول شیت','']);
 for(const [act,title,i,desc,aliases,key] of actions)if(!q||m(title+' '+aliases))add(act,title,i,desc,'اقدام سریع',key);
 if(current&&!q)add('scope:'+current.id,current.title,'folder','باز کردن پروژهٔ جاری','پروژهٔ جاری');
 for(const [section,keys] of UX_NAV_SECTIONS)for(const k of keys)if(allowed(k)&&m(PAGES[k][0]+' '+uxNavLabel[k]+' '+(uxNavAliases[k]||'')))add('go:'+k,PAGES[k][0],PAGES[k][1],uxNavLabel[k],q?'رفتن به بخش':'رفتن به بخش');
 if(q){
  const rank=(rows,n)=>window.SimbaSearch?window.SimbaSearch.rank(rows,q,n):rows.filter(x=>m(x.title)||m(x.body)||m(x.extra)).slice(0,n);
  for(const t of rank(db.tasks.map(t=>({...t,extra:[ownerOf(t),t.tags,project(t.project)?.title,t.steps].filter(Boolean).join(' ')})),8))add('jump:'+t.id,t.title,'check',[STATES[t.state],project(t.project)?.title,ownerOf(t)].filter(Boolean).join(' · '),'کارها');
  if(allowed('docs'))for(const d of rank(db.docs,5))add('goto:doc:'+d.id,d.title,'doc',project(d.project)?.title||'سند','اسناد');
  if(allowed('sheets'))for(const s of rank(db.sheets.map(s=>({...s,extra:[...(s.cols||[]),...(s.rows||[]).map(r=>r.join(' '))].join(' ')})),5))add('goto:sheet:'+s.id,s.title,'table',project(s.project)?.title||'کاربرگ','کاربرگ‌ها');
  if(allowed('projects'))for(const p of rank(projects,5))add('scope:'+p.id,p.title,'folder',p.restricted?'پروژه خصوصی':'پروژه','پروژه‌ها');
  if(m('تغییر پوسته روشن تیره حالت نمایش'))add('pref:theme:'+(document.documentElement.classList.contains('dark')?'light':'dark'),'تغییر پوستهٔ روشن / تیره','sun','تنظیمات ظاهر','اقدام سریع');
  if(write)add('create','ساخت کار با عبارت: '+q,'plus','این گزینه فوراً یک کار می‌سازد','ساخت از عبارت');
 }
 if(q){const priority=['کارها','پروژه‌ها','اسناد','کاربرگ‌ها','رفتن به بخش','اقدام سریع','ساخت از عبارت'];a.sort((x,y)=>priority.indexOf(x.section)-priority.indexOf(y.section))}
 let n=0;const groups=new Map();for(const x of a){if(!groups.has(x.section))groups.set(x.section,[]);groups.get(x.section).push(x)}
 box.innerHTML=[...groups].map(([label,items])=>'<div class="ux-command-group" role="group" aria-label="'+esc(label)+'"><p class="ux-command-heading" aria-hidden="true">'+esc(label)+'</p>'+items.map(x=>uxCommandHtml(x,n++)).join('')+'</div>').join('')||'<div class="ux-command-empty"><strong>نتیجه‌ای پیدا نشد</strong><p>عبارت کوتاه‌تر یا نام دقیق‌تری امتحان کنید.</p></div>';
 if(q&&a.length&&a.every(x=>x.act==='create'))box.insertAdjacentHTML('afterbegin','<div class="ux-command-empty"><strong>کار یا بخشی پیدا نشد</strong><p>عبارت دیگری امتحان کنید یا آگاهانه کار جدید بسازید.</p></div>');
 const start=a.findIndex(x=>x.act!=='create');uxCommandSelect(start);
 $('#uxCommandStatus').textContent=q?num(a.filter(x=>x.act!=='create').length)+' نتیجه':'فرمان یا نام کار را جستجو کنید';
 if(q&&allowed('docs')&&q.length<=120)searchTimer=setTimeout(async()=>{
  try{
   const r=await api('/doc-find',{q});if(seq!==uxCommandSeq||!modal.open||$('#pq')?.value.trim()!==q)return;
   const dest=$('#hits');const extra=[];for(const id of (r.ids||[])){const x=find(db,'docs',id);if(x&&!a.some(z=>z.act==='goto:doc:'+id))extra.push({act:'goto:doc:'+id,title:x.title,icon:'doc',meta:'یافته‌شده در متن سند',section:'متن اسناد'})}
   if(!extra.length)return;
   $('.ux-command-empty',dest)?.remove();dest.insertAdjacentHTML('beforeend','<div class="ux-command-group" role="group" aria-label="متن اسناد"><p class="ux-command-heading" aria-hidden="true">متن اسناد</p>'+extra.map(x=>uxCommandHtml(x,n++)).join('')+'</div>');
   $('#uxCommandStatus').textContent=num(a.filter(x=>x.act!=='create').length+extra.length)+' نتیجه';if(!$('#pq').hasAttribute('aria-activedescendant'))uxCommandSelect($('#hits [role=option]').findIndex(b=>b.dataset.act.startsWith('goto:doc:')))
  }catch{if(seq===uxCommandSeq&&modal.open&&$('#uxCommandStatus'))$('#uxCommandStatus').textContent='جستجوی متن اسناد در دسترس نبود؛ نتایج دیگر معتبرند.';}
 },320)
}
let prefTimer
function pref(k,v){me[k]=k==='size'?+v:v;theme();render(true);clearTimeout(prefTimer);const {theme:t,size,accent}=me;const uid=me.id;prefTimer=setTimeout(()=>me?.id===uid&&api('/prefs',{theme:t,size,accent}).catch(fail),500)}
async function team(d){const r=await api('/team',d);modal.close();await load();r.key?pop('لینک دعوت',`<div class="stack"><p>این لینک یک‌بارمصرف است و ۲۴ ساعت اعتبار دارد. فقط برای خود عضو بفرستید.</p><input readonly dir="ltr" id="link" value="${esc('https://simba.example.invalid/#join='+r.key)}">${btn('copy','کپی لینک','','primary')}</div>`):toast('تغییرات ذخیره شد')}
const copyField=(l,v)=>`<label>${l}<input readonly dir="ltr" value="${esc(v)}"></label>`

/* ========== دستورها ========== */

const A={
 usrsessions(){return window.SimbaUsers?.openSessions()},
 usrtransfer(id){if(manage)return window.SimbaUsers?.openTransfer(id,{onSaved:async()=>{await load()}})},
 usrassignment(){if(manage)return window.SimbaUsers?.openAssignment()},
 usraccessadmin(){if(me.role==='owner')return window.SimbaUsers?.openAccessAdmin()},
 usractivity(){if(me.role==='owner')return window.SimbaUsers?.openActivity({people})},
 dkmode(mode){return dkSwitchScope(mode)},
 dktab(k){if(!(k in docTabs))return;DK.tab=k;DK.category='';DK.search='';DK.results=[];DK.searching=false;DK.searchError='';DK.seq++;refreshDocChrome()},
 'dktree-toggle'(){DK.mobileTree=!DK.mobileTree;refreshDocChrome();const target=[...document.querySelectorAll('.dk-workspace [data-act=dktree-toggle]')].find(x=>x.getClientRects().length);target?.focus({preventScroll:true});if(DK.mobileTree&&matchMedia('(max-width:760px)').matches)target?.scrollIntoView({block:'nearest'})},
 dkretry(){return loadDocTree(true)},
 dkexpand(id){DK.expanded.has(id)?DK.expanded.delete(id):DK.expanded.add(id);refreshDocChrome()},
 dknode(id){return dkOpenNode(id)},
 dkhit(i){const r=DK.results[Number(i)];if(!r||!docSafeId(r.doc))return;DK.search='';DK.results=[];DK.seq++;return dkOpenNode(String(r.doc),String(r.block||''))},
 dkmenu:dkNodeMenu,
 dknewfolder:dkFolderForm,dkappearance:dkAppearanceForm,dknewsubpage:dkNewSubpage,
 dkrename:dkRenameForm,
 dkcategory:dkCategoryForm,
 dkmove:dkMoveForm,
 dktransfer:dkTransferForm,
 dkreorder:dkReorder,
 async dkfavorite(id){const n=dkNode(id);if(!n)return;await dkAction('favorite',{id,enabled:!n.favorite});await dkAfterMutation({close:true})},
 dkarchive(id){return dkStatus(id,'archive')},dktrash(id){return dkStatus(id,'trash')},dkrestore(id){return dkStatus(id,'restore')},
 dktemplates:dkTemplates,dktemplate:dkTemplatePreview,dksavetemplate:dkSaveTemplate,
 async dktemplatedelete(id){if(!await ask('الگوی انتخابی حذف شود؟','حذف الگو'))return;await dkAction('template_delete',{id});await loadDocTree(true,false);dkTemplates()},
 dkpanel(kind){if(modal.open)modal.close();dkOpenPanel(kind)},dkpanelclose(){DK.panel='';DK.panelState=null;refreshDocChrome()},dkpanelrefresh(){return dkLoadPanel(DK.panel,true)},async dkcommentsrefresh(){const id=S.doc,uid=me?.id,b=$('#dk-comments>header [data-act=dkcommentsrefresh]');if(!b||b.disabled)return;b.disabled=true;b.setAttribute('aria-busy','true');try{await dkLoadComments(true);if(me?.id===uid&&S.doc===id&&page==='docs'){const state=dkCurrentComments();toast(state.error?'تازه‌سازی نظرات ناموفق بود.':'نظرات به‌روز شدند.',null,!!state.error)}}finally{if(b.isConnected){b.disabled=false;b.removeAttribute('aria-busy')}}},
 dkanchor(mode){dkAnchor=mode==='selection'?(DK.capturedAnchor||dkReadAnchor()):{type:'document'};DK.capturedAnchor=null;dkRefreshComments(true)},
 dkfocusblock(id){return dkFocusBlock(S.doc,id)},
 dkmention:dkPickMention,dkreply:dkReplyForm,dkthread:dkThreadState,
 dkversionview:dkVersionView,dkversionname:dkVersionName,dkversionrestore:dkRestoreVersion,
 dkdocactions:dkDocumentActions,dkrelated(){if(!dkCurrent())return;if(modal.open)modal.close();window.SimbaRelations?.open({kind:'document',id:String(S.doc)},{user:me,api})},dkexport:dkExportForm,
 dkimportnew(){return dkImportForm(false)},dkimportreplace(){return dkImportForm(true)},
 async dkcopylink(){if(!dkCurrent())return;const href=location.origin+'/#document='+encodeURIComponent(S.doc);try{await navigator.clipboard.writeText(href);modal.close();toast('پیوند سند کپی شد')}catch{pop('پیوند سند','<input id="link" readonly dir="ltr" value="'+esc(href)+'">'+btn('copy','کپی','','primary'))}},

 taskfilters(){const names=[...new Set(db.tasks.map(ownerOf).filter(Boolean))],scopes=[['all','همه'],['mine','کارهای من'],['late','عقب‌افتاده']];if(/^\d/.test(S.quick))scopes.push([S.quick,'مهلت '+longDay(S.quick)]);pop('فیلتر کارها',form('taskfilters',picks('scope','محدوده',scopes,S.quick)+picks('project','پروژه',[['','همهٔ پروژه‌ها'],['-','بدون پروژه'],...projects.map(p=>[p.id,projectChoice(p)])],S.project)+picks('owner','مسئول',[['','همهٔ اعضا'],...names.map(x=>[x,x])],S.owner)+picks('view','نما',window.SimbaTaskViews?.viewOptions||[['board','کانبان'],['list','فهرست']],S.view)+picks('boardorder','ترتیب کارت‌ها',[['due','موعد'],['manual','دستی']],boardOrder)+btn('reset-task-filters','پاک کردن فیلترها','','line-btn'),'اعمال فیلترها'));enhanceChoice8($('#taskfilters'),'select')},
 'reset-task-filters'(){taskFilterReset116();modal.close();render(true)},

 invite9(k){A.person();const role=modal.querySelector('[name=role]');role.value=k;role.dispatchEvent(new Event('change',{bubbles:true}))},
 go,new:newTask,palette,close:()=>modal.close(),
 taskworkflow(pid){const p=project(pid);if(canTaskWorkflow(p))window.SimbaTaskWorkflow?.open(String(pid),p.title,{onSaved:async()=>{await pull();render(true)}})},tasktemplates(){const p=project(S.project||S.hubId);window.SimbaTaskPlanning?.openTemplates({project:p||null,me,people,tasks:db.tasks,docs:db.docs,sheets:db.sheets,pickDate,onChange:async()=>{await pull();render(true)}})},boardorder(v){if(['due','manual'].includes(v)){boardOrder=v;render(true)}},closepeek:closePeek,task(id){if(modal.open)modal.close();openPeek(id)},
 projectmap(id){if(project(id)){S.projectMap=String(id);render(true)}},
 project108view(v){if(['cards','list','map'].includes(v)){S.project108View=v;render(true)}},
 project108clear(){S.project108Query='';render(true);$('#project108-search')?.focus()},
 scope(id){if(id==='-'){taskFilterReset116();taskProjectSet116(['-']);go('tasks');return}openProject(id)},
 hubmine(v){S.hubMine=v==='mine';render(true)},
 hubtasks(){if(!project(S.hubId))return;taskFilterReset116();taskProjectSet116([S.hubId]);S.taskMine=!!S.hubMine;go('tasks')},
 hubdocsretry(){return loadHubDocTree(S.hubId,true)},
 hubdocs(){if(!project(S.hubId))return;DK.mode='project';DK.lastProject=S.hubId;S.docProject=S.hubId;S.doc='';DK.folder='';DK.tab='all';DK.search='';DK.panel='';DK.panelState=null;go('docs')},
 hubsheets(){if(!project(S.hubId))return;wbRestoreScope();wbSelectScope(S.hubId);go('sheets')},
 hubdoc(id){const x=dkHubDocs(S.hubId).find(x=>x.id===id);if(!project(S.hubId)||!x)return;DK.mode='project';DK.lastProject=S.hubId;S.docProject=S.hubId;DK.folder='';DK.tab='all';DK.search='';DK.panel='';DK.panelState=null;return dkOpenNode(id)},
 hubsheet(id){const x=find(db,'sheets',id);if(!project(S.hubId)||!x||!projectMatch(x,S.hubId))return;wbRestoreScope();wbSelectScope(S.hubId,id);go('sheets')},
 refreshhubreminders(){return loadProjectReminders(S.hubId,true)},
 projectreminder(){const p=project(S.hubId);if(!p||me.role==='guest')return;S.rday=shift(today(),1);pop('یادآوری شخصی در '+esc(p.title),form('projectreminder',`<input type="hidden" name="project" value="${esc(p.id)}">${field('عنوان یادآوری','title','','required maxlength="500" autofocus')}<div class="two"><label>روز${btn('rday',longDay(S.rday),'calendar','line-btn ux-picker-trigger','aria-haspopup="dialog"')}</label><label>ساعت به وقت تهران${clockField('time','09:00')}</label></div><label>تکرار<select name="period">${opts([[0,'یک‌بار'],[1,'هر روز'],[7,'هر هفته']],0)}</select></label><small>این یادآوری فقط برای حساب شما و همین پروژه ثبت می‌شود.</small>`,'ثبت یادآوری'))},
 async projectremindercancel(id){const pid=S.hubId,r=hubReminderState(pid)?.rows.find(x=>String(x.id)===String(id));if(!project(pid)||!r||r.task)return;if(!await ask('این یادآوری شخصی لغو شود؟','لغو یادآوری'))return;const result=await api('/project-reminders',{project:pid,action:'cancel',id:r.id});if(result.error)throw Error(result.error);await loadProjectReminders(pid,true);toast('یادآوری لغو شد')},
 newproject(){if(!del)return;const candidates=active().filter(p=>!['owner','admin','guest'].includes(p.role)&&p.id!==me.id),memberRows=candidates.map(p=>`<label class="project108-member"><input type="checkbox" name="pm_${p.id}" disabled>${avatar(p.name,p.id)}<span dir="auto">${esc(p.name)}</span></label>`).join('')
  pop('پروژهٔ جدید',form('projectform',field('نام پروژه','title','','required maxlength="100" autofocus')+`<fieldset class="project108-privacy"><legend>دسترسی پروژه</legend><label><input type="radio" name="privacy" value="shared" checked>${icon('users')}<span>همهٔ اعضای داخلی<small>پروژه در دسترس اعضای داخلی است.</small></span></label><label><input type="radio" name="privacy" value="private">${icon('lock')}<span>فقط اعضای منتخب و مدیران<small>عضوها را مشخص کنید.</small></span></label></fieldset><section class="project108-members" hidden><h3>اعضای پروژهٔ خصوصی</h3><p class="muted">مالک، مدیران و سازندهٔ پروژه همیشه دسترسی دارند.</p>${candidates.length>5?`<label class="project108-search">${icon('search')}<input type="search" id="project108-member-search" aria-label="جست‌وجوی اعضا" placeholder="جست‌وجوی عضو"></label>`:''}<div class="project108-member-list">${memberRows||'<p class="muted">عضو دیگری برای انتخاب وجود ندارد.</p>'}</div></section><details class="project108-advanced"><summary>قواعد خودکار <small>اختیاری</small></summary>`+picks('notify','وقتی کاری تمام شد',[['no','اعلان معمول'],['yes','به من هم خبر بده']],'no')+picks('promote','وقتی کار عادی شروع شد',[['no','اولویت را عوض نکن'],['yes','اولویت را «مهم» کن']],'no')+'</details>','ساخت پروژه'))
  modal.classList.add('project108-form-modal');const f=$('#projectform',modal),members=$('.project108-members',f);f.addEventListener('change',e=>{if(e.target.name!=='privacy')return;const privateOnly=f.elements.privacy.value==='private';members.hidden=!privateOnly;$$('input[type=checkbox]',members).forEach(x=>x.disabled=!privateOnly)});$('#project108-member-search',f)?.addEventListener('input',e=>{$$('.project108-member',members).forEach(x=>x.hidden=!choiceMatch8(x.textContent,e.target.value))})
 },
 async removepm(pair){
  const [project,uid]=pair.split('_')
  if(!await ask('دسترسی این عضو به پروژه قطع شود؟','قطع دسترسی'))return
  try{await api('/remove-member',{project,uid});modal.close();await load();toast('عضویت لغو شد')}
  catch(e){if(e.status===409)toast('ابتدا مسئول کارهای این عضو را تغییر دهید.',null,true);else fail(e)}
 },
 rules(id){const p=project(id);if(!p||!(manage||del&&p.created_by===me.id))return;pop(esc(p.title),form('rulesform',`<input type="hidden" name="pid" value="${p.id}">`+'<section class="project108-rules-section"><h3>قواعد خودکار</h3>'+picks('notify','وقتی کاری تمام شد',[['no','اعلان معمول'],['yes','به سازندهٔ پروژه خبر بده']],p.notify_done?'yes':'no')+picks('promote','وقتی کار عادی شروع شد',[['no','اولویت را عوض نکن'],['yes','اولویت را «مهم» کن']],p.promote?'yes':'no')+'</section><section class="project108-rules-section"><h3>اعضا و دسترسی</h3>'+(p.members||[]).filter(uid=>uid!=p.created_by&&!['owner','admin'].includes(people.find(x=>x.id==uid)?.role)).map(uid=>btn('removepm:'+p.id+'_'+uid,'قطع عضویت '+esc(people.find(x=>x.id==uid)?.name||uid),'','line-btn')).join('')+(p.restricted?memberPicks('افزودن عضو به پروژه'):'<p class="muted">پروژه برای همهٔ اعضای داخلی در دسترس است.</p>')+'</section>','ذخیرهٔ قواعد')+'<details id="rule-runs"><summary>تاریخچهٔ قواعد · ۳۰ رویداد اخیر</summary><div>در حال دریافت…</div></details>')
 if(['owner','admin','manager'].includes(me.role)&&window.SimbaAutomation){const aut=document.createElement('button');aut.type='button';aut.className='line-btn';aut.textContent='موتور اتوماسیون';aut.onclick=()=>{modal.close();window.SimbaAutomation.open(p.id,db.tasks.filter(x=>String(x.project)===String(p.id)),people.filter(x=>x.active),db.sheets.filter(x=>String(x.project)===String(p.id)),db.docs.filter(x=>String(x.project)===String(p.id)),me.id)};$('#rule-runs').before(aut)}
 const box=$('#rule-runs div')
 api('/rule-history',{pid:p.id}).then(({runs})=>{
  if(!box.isConnected)return
  box.innerHTML=runs.map(r=>{
   const t=r.task&&task(r.task),who=people.find(u=>u.id===r.actor)
   return `<p><b>${esc(r.detail)}</b>${t&&String(t.project)===String(p.id)?'<br>'+esc(t.title):''}<br><small>${stamp(r.ts)} · ${esc(who?.name||'کاربر پیشین')}</small></p>`
  }).join('')||'<p>هنوز رویدادی برای این پروژه ثبت نشده است.</p>'
 }).catch(()=>{box.textContent='تاریخچه دریافت نشد.'})
},
 report(){pop('گزارش سفارشی',form('reportform',`<div class="two">${picks('project','پروژه',[['*','همه'],...projectList()],'*')}${picks('person','مسئول',[['','همه'],['none','بدون مسئول'],...people.map(p=>[p.id,p.name])],'')}${picks('status','وضعیت',[['','همه'],...STATES.map((s,i)=>[i,s])],'')}${picks('level','اولویت',[['','همه'],...LEVELS.map((s,i)=>[i,s])],'')}${picks('period','مهلت',[['','همه'],['late','گذشته و باز'],['soon','هفت روز آینده'],['empty','بدون مهلت']],'')}</div>`,'مشاهدهٔ گزارش'));if(S.report?.uid===me.id)for(const [k,v] of Object.entries(S.report.filters)){const el=$('#reportform').elements.namedItem(k);if(el&&Array.from(el.options).some(o=>o.value===v))el.value=v}},
 resetreport(){delete S.report;A.report()},
 uxside(){uxSidebarMode=!(uxSidebarMode===null?uxMedium.matches:uxSidebarMode);uxSidebarApply()},
 more(){uxMore()},

 async delegateStart(id){const p=people.find(x=>String(x.id)===String(id));if(!SimbaDelegation.canStart()||!p||!p.active||p.pending||p.role==='owner')return;const offline=await SimbaOffline.load().catch(()=>null);let queued=false;for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k?.startsWith('simba-queue-')&&(readLocal(k)||[]).length)queued=true}if(pending.length||offline?.queue.length||queued)throw Error('ابتدا تغییرهای ارسال‌نشده را همگام کنید.');if(!await ask('برای ۲۰ دقیقه به‌صورت نیابتی وارد حساب «'+p.name+'» می‌شوید. عملیات با مجوز این حساب، همراه با هویت واقعی مالک ثبت می‌شود.','ورود به حساب'))return;await clearDevice();if(await SimbaOffline.load())throw Error('پاک‌سازی امن کش آفلاین ممکن نبود.');androidNativeCommand('session_closed');await SimbaDelegation.start(Number(p.id))},
 async delegateReturn(){if(!SimbaDelegation.active())return;if(pending.length)throw Error('ابتدا تغییرهای در انتظار را همگام کنید.');await SimbaDelegation.stop()},
 async delegateAudit(){if(!SimbaDelegation.canStart())return;const r=await api('/impersonation/audit');pop('سوابق ورود نیابتی',`<div class="stack"><p class="muted">هویت واقعی مالک و حساب مؤثر، مسیر و نتیجه ثبت می‌شود؛ هیچ رمز یا محتوای پیام ذخیره نمی‌شود.</p>${r.rows.length?r.rows.map(x=>`<div class="line"><small>${esc(stamp(x.ts))}</small><bdi>${esc(String(x.action))}</bdi><span>${esc(people.find(p=>p.id===x.target)?.name||'—')}</span><small dir="ltr">${esc(x.path||'')} · ${esc(String(x.status||''))}</small></div>`).join(''):'<p>سابقه‌ای ثبت نشده است.</p>'}</div>`)},
 account(){if(SimbaDelegation.active())return;S.tab='profile';go('prefs')},
 quickdue(){const o=quickDraft();pickDate(this,o.due||today(),v=>{S.quickOverrides.due=v||'';showParsed()})},
 quickvoice(){quickVoice()}, 
 'assistant-guide'(){document.querySelector('.chat-top-menu[open]')?.removeAttribute('open');guide107Open()},
 'chat-quick'(){chatQuick(!S.chatQuick)},
 'chat-older'(){return loadOlderChat()},
 'decor-toggle'(){window.SimbaDecor3D?.toggle();render(true)},
 'decor-mode'(v){if(!['on','off'].includes(v))return;window.SimbaDecor3D?.setEnabled(v==='on');render(true)},
 'remind-owner'(){const input=$('#peek select[data-f=uid]');if(!input)return;if(input.nextElementSibling?.classList.contains('choose8')){input.nextElementSibling.click();return}input.focus();try{input.showPicker?.()}catch{}},
 imageocr(){
  const uid=me.id;if(chat115ImageUid===uid)return;chat115ImageUid=uid;const done=()=>{if(chat115ImageUid===uid)chat115ImageUid=null};const input=document.createElement('input');input.type='file';input.accept='image/jpeg,image/png,image/webp';input.hidden=true;document.body.append(input)
  input.addEventListener('cancel',()=>{input.remove();done()},{once:true})
  input.addEventListener('change',async()=>{const f=input.files[0];input.remove();if(!f){done();return}if(f.size>2500000||!['image/jpeg','image/png','image/webp'].includes(f.type)){done();toast('تصویر ثابت PNG، JPEG یا WebP تا ۲٫۵ مگابایت انتخاب کنید.');return}
   toast('در حال استخراج متن تصویر…')
   try{const data=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(String(r.result).split(',')[1]);r.onerror=no;r.readAsDataURL(f)})
    const resp=await fetch('/web-image-ocr',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image:data,mime:f.type})}),answer=await resp.json()
    if(me?.id!==uid||page!=='chat')return
    if(!resp.ok){toast(answer.error||'استخراج متن ناموفق بود.');return}
    if(answer.status!=='ok'){toast('متن خوانایی در تصویر شناسایی نشد.');return}
    pop('متن استخراج‌شده از تصویر','<p>OCR فقط متن را تشخیص می‌دهد؛ متن را بررسی و اصلاح کنید. هیچ تغییری خودکار انجام نمی‌شود.</p><textarea id="ocr-review" rows="8" dir="auto" style="width:100%;resize:vertical" aria-label="متن تصویر"></textarea><p id="ocr-note"></p><button class="primary" type="button" id="ocr-use">انتقال متن به پیام</button>')
    $('#ocr-review').value=answer.text
    $('#ocr-note').textContent=(answer.truncated?'بخشی از متن کوتاه شده است. ':'')+(answer.mean_confidence<80?'دقت استخراج پایین است؛ متن را با تصویر تطبیق دهید.':'پیش از ارسال متن را بازبینی کنید.')
    $('#ocr-use').onclick=()=>{const field=$('#message textarea');if(me?.id!==uid||!field)return modal.close();let text='متن استخراج‌شده از تصویر (داده):\n'+$('#ocr-review').value.trim();if(field.value.trim()&&!confirm('متن پیام فعلی جایگزین شود؟'))return;if(text.length>1500){toast('برای انتقال، متن را به کمتر از ۱۵۰۰ نویسه کاهش دهید.');return}field.value=text;field.dispatchEvent(new Event('input',{bubbles:true}));modal.close();field.focus()}
   }catch{toast('استخراج تصویر ناموفق بود؛ دوباره امتحان کنید.')}finally{done()}
  },{once:true});try{input.click()}catch{input.remove();done()}
 },
 webvoice(){if(!window.SimbaWebVoice)throw Error('ابزار ضبط بارگذاری نشد؛ صفحه را تازه‌سازی کنید.');const uid=me?.id;window.SimbaWebVoice.recordInline($('#message'),async()=>{if(me?.id!==uid)return;await poll();live(true);for(const s of [2500,6000])setTimeout(()=>{if(me?.id===uid)poll().catch(()=>{})},s)},{uid,valid:()=>me?.id===uid&&!feed.restricted&&!window.SimbaDelegation?.active(),onChange:()=>{if(me?.id===uid&&page==='chat')live(true)}})},
 avatarpick(){if(!window.SimbaAvatarCrop)throw Error('ابزار برش عکس بارگذاری نشد؛ صفحه را تازه‌سازی کنید.');window.SimbaAvatarCrop.choose(async jpeg=>{await api('/avatar',{jpeg});await load();toast('عکس پروفایل ذخیره شد')},e=>fail(Error(e)))},
 async avatarremove(){if(!await ask('عکس پروفایل حذف شود؟','حذف عکس'))return;await api('/avatar',{remove:true});await load();toast('عکس پروفایل حذف شد')},

 jump(id){modal.close();openPeek(id)},
 create(){const o=parseQuick($('#pq').value);modal.close();if(o.title)create({uid:me.id,...o})},
 done(id){const t=task(id);if(!t||!write||Number(this.dataset.currentState)!==t.state||cycleRecent.has(id)||pending.some(op=>op.cycleId===id))return;cycleRecent.add(id);setTimeout(()=>cycleRecent.delete(id),350);const state=cycleNext(t);if(state===2)S.just=id;patch(id,{state},'وضعیت: '+STATES[state],true)},
 set(k,v){const s={state:STATES,level:LEVELS}[k][v];patch(S.peek,{[k]:+v},(k==='state'?'وضعیت: ':'اولویت: ')+s)},
 due(id){pickDate(this,task(id).due,v=>patch(id,{due:v},v?'مهلت: '+near(v):'مهلت برداشته شد'))},
 uncheck(i){patch(S.peek,{steps:packSteps(steps(task(S.peek)).filter((_,n)=>n!=i))},'مورد حذف شد')},
 async del(k,id){const n=find(db,k,id)?.title,kind={tasks:'task',docs:'document',sheets:'sheet'}[k];if(!n)return;const ok=kind&&window.SimbaRelations?.confirmRemoval?await SimbaRelations.confirmRemoval({kind,id},n,'حذف'):await ask('«'+n+'» حذف شود؟','حذف');if(ok&&find(db,k,id)){if(modal.open)modal.close();remove(k,id)}},
 goto(k,id){const kind=k==='doc'?'docs':'sheets',x=find(db,kind,id);if(!x)return;if(k==='doc'){if(modal.classList.contains('palette'))modal.close();DK.search='';DK.tab='all';return dkOpenNode(id)}if(!wbCanNavigate())return;wbRestoreScope();wbOpenSelection(x);go(kind)},
 week(n){S.week=shift(S.week,+n);if(page==='home')S.homeDay=shift(S.homeDay||today(),+n);render(true)},
 'homequick-toggle'(){S.homeQuick101=!S.homeQuick101;render(true);if(S.homeQuick101)$('#homequick input')?.focus({preventScroll:true})},
 homeday(d){S.homeDay=S.week=d;render(true)},
 homeall(v){S.homeAll=v==='all';render(true)},
 homeAgendaRetry(){return loadHomeAgenda(true)},
 homeCalendar(){const d=S.homeDay||today(),scope=homeTeam()?'team':'personal';S.day=d;go('calendar');window.SimbaCalendar?.navigate?.(d,scope)},
 async homeMeeting(id,anchor){if(!/^[a-f0-9]{32}$/.test(id)||!/^\d{4}-\d{2}-\d{2}$/.test(anchor))return;const d=S.homeDay||today();S.day=d;go('calendar');return window.SimbaCalendar?.open(id+':'+anchor)},
 async homeNote(id){const d=S.homeDay||today(),scope=homeTeam()?'team':'personal';S.day=d;go('calendar');if(window.SimbaCalendar?.navigate)await window.SimbaCalendar.navigate(d,scope);return window.SimbaCalendar?.openNote?.(id)},
 homeReminder(id){if(!(feed.pending||[]).some(r=>String(r.id)===id))return;S.remindersOpen=true;go('alerts');homeFocus('[data-reminder-id="'+CSS.escape(id)+'"]')},
 homeNews(id){if(!(feed.notes||[]).some(r=>String(r.id)===id))return;go('alerts');homeFocus('[data-note-id="'+CSS.escape(id)+'"]')},
 pick(d){if(page==='home'){S.quick=d;S.dueFilter=null;go('tasks')}else{S.quick=S.quick===d?'all':d;S.uxDates=false;render(true)}},
 uxreset(){S.teamFilters={};S.q='';render(true)},
 async uxmember(id){
  const u=people.find(p=>String(p.id)===id);if(!u)return
  const w=db.tasks.filter(t=>t.uid===u.id&&t.state!==2)
  pop('جزئیات عضو',`<div class="uxProfile"><div class="line">${avatar(u.name,u.id)}<b>${esc(u.name)}</b><small>${esc(ROLES[u.role])}</small></div><div id="uxEffective"></div><h3>کارهای باز قابل مشاهده · ${num(w.length)}</h3>${w.map(t=>btn('uxgoto:'+t.id,esc(t.title),'','line-btn')).join('')}</div>`)
  const el=$('#uxEffective');if(!el||me.role!=='owner')return
  el.textContent='در حال دریافت مجوزهای مؤثر…'
  try{const d=await api('/access-effective?uid='+encodeURIComponent(id));if(!el.isConnected)return
   const labels={view:'مشاهده',create:'ایجاد',edit:'ویرایش',delete:'حذف',restore:'بازیابی',assign:'ارجاع',status:'تغییر وضعیت',comment:'نظر',upload:'بارگذاری',download:'دانلود',export:'خروجی',share:'اشتراک',manage_permissions:'مدیریت مجوزها',execute:'اجرا'}
   const reasons={native_denied:'محدودیت اصلی',inactive:'حساب غیرفعال',role_ceiling:'سقف نقش پایه',owner:'مالک فضای کار',custom_role:'محدودیت نقش سفارشی',explicit_deny:'منع صریح',restricted:'نیاز به مجوز اختصاصی',native_and_policy:'در محدودهٔ نقش و قواعد'}
   el.innerHTML=(d.custom_role?'<p>نقش سفارشی · '+esc(d.custom_role.name)+'</p>':'')+'<p>گروه‌ها · '+esc(d.groups.map(x=>x.name).join('، ')||'بدون گروه')+'</p><details class="uxFold"><summary>مجوز مؤثر فضای کار</summary><p>هر پروژه و رکورد می‌تواند محدودیت جداگانه داشته باشد.</p>'+Object.entries(d.workspace).map(([k,v])=>`<div class="row"><span>${esc(labels[k]||k)} <small>· ${esc(reasons[v.reason]||'قواعد فضای کار')}</small></span><b>${v.allowed?'مجاز':'غیرمجاز'}</b></div>`).join('')+'</details>'
  }catch{el.textContent='مجوزهای مؤثر در دسترس نیستند.'}
 },
 uxgoto(id){modal.close();openPeek(id)},
 uxhub(k){S.hubView=k;render(true)},
 uxauto(id){const p=project(id);if(p&&(manage||del&&p.created_by===me.id)&&['owner','admin','manager'].includes(me.role))window.SimbaAutomation?.open(p.id,db.tasks.filter(x=>String(x.project)===String(p.id)),people.filter(x=>x.active),db.sheets.filter(x=>String(x.project)===String(p.id)),db.docs.filter(x=>String(x.project)===String(p.id)),me.id)},
 uxjump(k){if(k!=='late')S.homeDay=S.week=today();const key=k==='late'?'late':k==='ahead'?'ahead':'today';render(true);homeFocus('[data-home113-group="'+key+'"] .ttl')},
 homeorder113(){home113Draft={...home113Read(),uid:String(me.id)};pop('تنظیم نمایش کارها','<div id="home113Options" class="home113-options"></div>');home113OrderPaint();$('#home113Options button:not([disabled])')?.focus()},
 homeorder113move(k,dir){home113ReadDraft();const d=home113Draft;if(!d||d.uid!==String(me.id))return;const i=d.order.indexOf(k),j=i+(dir==='up'?-1:1);if(i<0||j<0||j>=d.order.length)return;[d.order[i],d.order[j]]=[d.order[j],d.order[i]];home113OrderPaint('homeorder113move:'+k+':'+dir)},
 homeorder113reset(){if(!home113Draft||home113Draft.uid!==String(me.id))return;home113Draft={...home113Prefs(null),uid:String(me.id)};home113OrderPaint();$('[data-act=homeorder113reset]')?.focus()},
 homeorder113save(){home113ReadDraft();if(!home113Draft||home113Draft.uid!==String(me.id))return;try{localStorage.setItem(home113Key(),JSON.stringify(home113Prefs(home113Draft)))}catch{throw Error('ذخیره تنظیم نمایش در این مرورگر ممکن نیست.')};home113Draft=null;modal.close();render(true);$('[data-act=homeorder113]')?.focus({preventScroll:true})},
 uxnow(){S.homeDay=S.week=today();render(true)},
 uxweek(){S.showWeek=!S.showWeek;if(S.showWeek)S.week=S.homeDay||today();render(true)},
 uxdates(){pickTaskDue95(this)},
 uxbasefilters(){task105Panel(!S.uxBaseFilters,!S.uxBaseFilters)},
 uxsearchtasks(){task105Panel(false);$('#view #search')?.focus()},
 uxtools(){const next=!S.uxTools;if(next){task105Panel(false);closePeek()}S.uxTools=next;render(true);(next?$('#uxTools header button'):$('#view .ux-base-filters'))?.focus({preventScroll:true})},
 task116mine(k){if(page!=='tasks'||!['mine','all'].includes(k))return;S.taskMine=k==='mine';if(S.quick==='mine')S.quick='all';render(true)},
 task116apply(k){if(page!=='tasks'||!['projects','members'].includes(k)||me.role==='guest')return;const el=$('.task116-multi[data-task116-kind="'+k+'"]');if(!el)return;const allowed=new Set((k==='projects'?taskProjectOptions116():taskMemberOptions116()).map(x=>x[0])),ids=[...el.querySelectorAll('input[type=checkbox]:checked')].map(x=>x.value).filter(x=>allowed.has(x));if(k==='projects')taskProjectSet116(ids);else taskMemberSet116(ids);render(true);requestAnimationFrame(()=>$('.task116-multi[data-task116-kind="'+k+'"] summary')?.focus({preventScroll:true}))},
 task116clear(k){if(page!=='tasks'||!['projects','members'].includes(k))return;if(k==='projects')taskProjectSet116([]);else taskMemberSet116([]);render(true)},
 uxfilterclear(k){if(page!=='tasks')return;if(k==='all'||k==='q')S.q='';if(k==='all'){taskProjectSet116([]);taskMemberSet116([]);S.quick=S.quick==='mine'?'mine':'all';S.dueFilter=null}if(k==='project')taskProjectSet116([]);if(k.startsWith('project@'))taskProjectSet116(taskProjects116().filter(x=>x!==k.slice(8)));if(k==='owner')taskMemberSet116([]);if(k.startsWith('owner@'))taskMemberSet116(taskMembers116().filter(x=>x!==k.slice(6)));if(k==='quick')S.quick='all';if(k==='due')S.dueFilter=null;if(k==='all'||k==='advanced')window.SimbaTaskFilter?.clear(me.id);render(true)},
 quick(k){if(k==='mine'){S.taskMine=true;S.quick='all'}else{if(S.quick==='mine')S.taskMine=true;S.quick=k}render(true)},view(k){if(window.SimbaTaskViews?.isView(k)||['board','list'].includes(k)){S.view=k;render(true)}},day(d){S.day=d;render(true)},note(k){S.note=k;render(true)},tab(k){S.tab=k;render(true)},
 pref(k,v){if(modal.open)modal.close();pref(k,v)},
 fontreset(){fontDraft={uid:me.id,font:'vazir',font_heading:'',font_controls:''};render(true)},fontcancel(){fontDraft={uid:me.id,...fontSaved()};render(true)},fontapply:applyTypography,
 dochistory(id){if(manage&&S.doc===id)dkOpenPanel('versions')},
 doc(id){return dkOpenNode(id)},
 async docedit(){if(!dkCanEdit(dkCurrent()))return;if(S.edit&&!await window.SimbaNativeDocs.finish())return;S.edit=!S.edit;render(true);dkPresence(true)},
 docnew(){if(modal.classList.contains('palette'))modal.close();return dkNewDocument()},

 wbtreetoggle(){if(!wbCanNavigate())return;wbSetPicker(!S.wbViewOpen,true)},
 wbmode(mode){if(!['project','all'].includes(mode)||!wbCanNavigate()||S.sheetMode===mode)return;const x=find(db,'sheets',S.sheet);if(mode==='project'){if(x&&wbScopeKnown(wbScopeOf(x)))wbSelectScope(wbScopeOf(x),x.id);else{S.sheetMode='project';wbNormalizeScope()}}else S.sheetMode='all';wbReleaseDeepLink();S.wbViewOpen=true;S.wbPickerQuery='';render(true)},
 sheet(id){const x=find(db,'sheets',id);if(!x||!wbCanNavigate()||!wbVisibleSheets().some(v=>v.id===x.id))return;S.sheet=id;S.record=null;S.cell=null;S.cq='';S.rows=200;wbReleaseDeepLink();S.wbPickerQuery='';render(true);document.querySelector('[data-wb-entry][aria-current=true]')?.focus({preventScroll:true})},morerows(){S.rows+=300;render(true)},
 sheetnew(){pop('کاربرگ جدید',form('sheetform',field('نام کاربرگ','title','','required maxlength="300" autofocus placeholder="مثلاً: بانک باگ‌ها"')+`<label>پروژه<select name="project">${opts(projectList(),page==='sheets'&&S.sheetMode==='all'?'':preferredProject('sheets'))}</select></label>`,'ساخت کاربرگ'))},
 sheetedit(){const s=sheet();pop('تنظیمات کاربرگ',form('sheetform',`<input type="hidden" name="id" value="${s.id}">`+field('نام کاربرگ','title',s.title,'required maxlength="300"')+`<label>پروژه<select name="project">${opts(projectList(),s.project)}</select></label>`,'ذخیره')+(del?btn('del:sheets:'+s.id,'حذف کاربرگ','trash','danger'):''))},
 addrow(){const id=S.sheet,rid=crypto.randomUUID();S.cq='';commit(d=>{const s=find(d,'sheets',id);if(!s)return false;s.rowIds.push(rid);s.rows.push(s.cols.map(()=>''))});S.rows=Math.max(S.rows,sheet().rows.length);render(true);selectCell(sheet().rows.length-1,0)},
 async rowmenu(r){const row=[...sheet().rows[r]],id=S.sheet,rid=sheet().rowIds[r],cols=JSON.stringify(sheet().colIds),snapshot=JSON.stringify(sheet());if((window.SimbaRelations?.confirmRemoval?await SimbaRelations.confirmRemoval({kind:'record',scope:id,id:rid},'ردیف کاربرگ','حذف ردیف'):await ask('این ردیف حذف شود؟','حذف ردیف'))&&id===S.sheet&&snapshot===JSON.stringify(sheet()))rowEdit(+r,(s,i)=>{s.rowIds.splice(i,1);s.rows.splice(i,1)},'ردیف حذف شد',()=>commit(d=>{const s=find(d,'sheets',id);if(!s||cols!==JSON.stringify(s.colIds)||s.rowIds.includes(rid))return false;s.rowIds.splice(r,0,rid);s.rows.splice(r,0,[...row])},'برگردانده شد'))},
 col(i){const s=sheet(),old=i!==undefined;if(old&&!write)return A.sort(i,1);pop(old?'ستون «'+esc(s.cols[i])+'»':'ستون جدید',(old?`<div class="line" style="margin-bottom:1rem">${btn('sort:'+i+':1','صعودی','up','line-btn')}${btn('sort:'+i+':-1','نزولی','down','line-btn')}${S.sort[s.id]?btn('sort','بدون ترتیب'):''}</div>`:'')+form('colform',`<input type="hidden" name="i" value="${i??''}">${field('نام ستون','name',old?s.cols[i]:'','required maxlength="120"')}<label>نوع ستون<select name="type">${opts(Object.entries(TYPES),old?s.formats?.[i]||'text':'text')}</select></label>`,old?'ذخیرهٔ ستون':'افزودن ستون')+(old&&del&&s.cols.length>1?btn('dropcol:'+i,'حذف ستون','trash','danger'):''))},
 sort(c,d){if(modal.open)modal.close();c===undefined?delete S.sort[S.sheet]:S.sort[S.sheet]={c:+c,d:+d};render(true)},
 async dropcol(i){const id=S.sheet,name=sheet().cols[i],cid=sheet().colIds[i];if(!await ask('ستون «'+name+'» و همهٔ داده‌هایش حذف شود؟','حذف ستون'))return;modal.close();delete S.sort[id];S.cell=null;commit(d=>{const s=find(d,'sheets',id);if(!s||s.colIds[i]!==cid||s.cols[i]!==name||s.cols.length<2)return false;s.colIds.splice(i,1);s.cols.splice(i,1);s.formats?.splice(i,1);s.rows.forEach(r=>r.splice(i,1))},'ستون حذف شد')},
 say,async seen(id){const n=feed.notes.find(x=>x.id==id);if(n?.notification_id)await api('/notification-read',{id:+n.notification_id});else await api('/seen',{id:+id});await poll();render()},async read(){if(feed.restricted){for(const n of feed.notes.filter(x=>!x.seen&&x.notification_id))await api('/notification-read',{id:+n.notification_id})}else await api('/read',{});await poll();render()},async retry(id){await api('/retry',{id:+id});await poll();render()},async cancel(id){await api('/cancel',{id:+id});await poll();render();toast('یادآوری لغو شد')},
 async opennote(id,t){if(!task(t))return toast('این کار دیگر در دسترس نیست.');openPeek(t,{mode:'modal'})},
 notedetail(id){return window.SimbaNotifications?.openEvent(id)},
 alertshistory(){return window.SimbaNotifications?.open('history')},
 releaseguide(){return window.SimbaReleaseGuide?.openArchive()},
 snooze(id){const n=feed.notes.find(x=>x.id==id);if(!n||n.event_type==='release'||n.snoozable===false)return;const b=this instanceof HTMLButtonElement?this:null;if(!b)return;if(n.task){const t=task(n.task);if(!t||String(t.uid)!==String(me.id)||t.state===2)return toast('یادآوری برای این کار در دسترس نیست.',null,true)}else if(feed.restricted)return toast('این یادآوری در دسترس نیست.',null,true);return window.SimbaNotifications?.openSnooze(b,async(choice,custom)=>{const d=n.notification_id?{id:+n.notification_id,choice}:{legacy:+n.id,choice};if(custom!=null)d.custom=custom;return await api('/notification-snooze',d)})},
 reminder(d){S.rday=d&&d>=today()?d:shift(today(),1);pop('یادآوری جدید',form('reminder',`${field('چه چیزی را یادآوری کنم؟','text','','required maxlength="500" autofocus')}<div class="two"><label>روز${btn('rday',longDay(S.rday),'calendar','line-btn ux-picker-trigger','aria-haspopup="dialog"')}</label><label>ساعت به وقت تهران${clockField('time','09:00')}</label></div><label>تکرار<select name="period">${opts([[0,'یک‌بار'],[1,'هر روز'],[7,'هر هفته']],0)}</select></label>`,'ثبت یادآوری'))},
 rday(){pickDate(this,S.rday,v=>{S.rday=v;$('[data-act=rday] span',modal).textContent=longDay(v)},false)},
 person(id){const p=people.find(x=>x.id==id),r=Object.entries(ROLES).filter(([k])=>k!=='owner'&&(k!=='admin'||me.role==='owner'));pop(p?'مدیریت '+esc(p.name):'دعوت عضو',form('personform',`<input type="hidden" name="id" value="${id||''}">${field('نام نمایشی','name',p?.name,'required maxlength="60"')}${field('نام کاربری (انگلیسی، دست‌کم ۳ کاراکتر)','username',p?.username,'required dir="ltr" autocapitalize="none" pattern="[a-zA-Z0-9][a-zA-Z0-9._\\-]{2,31}" '+(p?'readonly':''))}<label>نقش<select name="role">${opts(r,p?.role||'member')}</select></label><small id="rights">${RIGHTS[p?.role||'member']}</small>`,p?'ذخیرهٔ تغییرات':'ساخت لینک دعوت')+(p?`<div class="line" style="margin-top:1rem">${p.active?btn('op:invite:'+id,p.pending?'دعوت دوباره':'لینک تغییر رمز','','line-btn')+btn('op:signout:'+id,'خروج از دستگاه‌ها'):''}${p.expires>Date.now()/1000?btn('op:revoke:'+id,'لغو لینک'):''}${p.active?btn('op:disable:'+id,'غیرفعال کردن','','danger'):btn('op:enable:'+id,'فعال کردن')}</div>`:''))},
 async op(op,id){const q={invite:['لینک قبلی باطل و لینک تازه ساخته شود؟','ساخت لینک'],signout:['همهٔ نشست‌ها و مجوزهای این عضو لغو شوند؟','خروج از دستگاه‌ها'],disable:['دسترسی این عضو قطع شود؟','غیرفعال کردن'],enable:['این عضو دوباره فعال شود؟','فعال کردن'],revoke:['لینک فعلی باطل شود؟','لغو لینک']}[op];if(await ask(...q))await team({op,id:+id})},
 async copy(){const v=$('#link').value;try{await navigator.clipboard.writeText(v)}catch{$('#link').select();document.execCommand('copy')}toast('کپی شد')},
 async install(){if(installPrompt){await installPrompt.prompt();installPrompt=null}else pop('نصب سیمبا','<div class="stack"><p><b>آیفون:</b> در Safari از منوی اشتراک‌گذاری، Add to Home Screen را بزنید.</p><p><b>اندروید و دسکتاپ:</b> در منوی Chrome گزینهٔ Install app را بزنید.</p></div>')},
 async pushdevices(){
  const {rows}=await api('/push-devices')
  const reg=await navigator.serviceWorker?.getRegistration(),sub=await reg?.pushManager?.getSubscription()
  pop('دستگاه‌های اعلان','<p>مجوز مرورگر: '+esc(window.Notification?.permission||'پشتیبانی نمی‌شود')+'</p>'+rows.map(r=>'<div class="setting"><div><b>'+esc(r.label||'دستگاه قبلی')+'</b><small>'+esc(({active:'فعال',revoked:'لغو شده',expired:'منقضی'})[r.status])+' · '+esc(r.channel==='desktop'?'دسکتاپ':'PWA')+'</small></div>'+(r.status==='active'?btn('pushprivacy:'+r.id+'_'+(r.details?'off':'on'),r.details?'نمایش عمومی':'نمایش جزئیات','eye','line-btn')+btn('pushrevoke:'+r.id,'لغو','close','line-btn'):'')+'</div>').join('')+(sub?btn('pushtest','آزمایش این دستگاه','bell','line-btn'):''))
 },
 async pushprivacy(arg){const [id,v]=arg.split('_');if(v==='on'&&!await ask('جزئیات اعلان ممکن است روی صفحه قفل دستگاه دیده شود. فعال شود؟','نمایش جزئیات'))return;await api('/push-options',{id,details:v==='on'});document.querySelector('dialog[open]')?.close();render(true)},
 async pushrevoke(id){if(await ask('اعلان این دستگاه لغو شود؟','لغو دستگاه')){await api('/push-disable',{id});document.querySelector('dialog[open]')?.close();render(true)}},
 async pushtest(){const sub=await (await navigator.serviceWorker.getRegistration())?.pushManager?.getSubscription();if(!sub)return;await api('/push-test',{endpoint:sub.endpoint});toast('اعلان آزمایشی در صف است')},
 async push(v){await changePush(v==='on');render(true);toast(v==='on'?'اعلان این دستگاه روشن شد':'اعلان این دستگاه خاموش شد')},
 async offline(){if(enabled()){if(((await SimbaOffline.load().catch(()=>null))?.queue.length||(readLocal(queueKey(me.id))||[]).length)&&!await ask('پیش‌نویس‌های ارسال‌نشده پاک شوند؟','پاک کردن'))return;dropLocal(queueKey(me.id));const keep=readLocal('simba-push')===me.id;await clearDevice();if(keep)await SimbaOffline.pushOwner(me.id).catch(()=>{})}else{localStorage.setItem('simba-allow',JSON.stringify(me.id));remember()}render(true)},
 async logout(){if(SimbaDelegation.active()){await api('/logout',{});androidNativeCommand('session_closed');SimbaDelegation.logout();markSession(false);history.replaceState(null,'','/');location.reload();return}if((pending.length||(await SimbaOffline.load().catch(()=>null))?.queue.length)&&!await ask('تغییرهای ذخیره‌نشده از بین می‌روند. خارج می‌شوید؟','خروج'))return;pending=[];if(readLocal('simba-push')===me.id)try{await changePush(false)}catch{dropLocal('simba-push')}window.SimbaTaskFilter?.clear(me.id);await clearDevice();dropLocal(queueKey(me.id));await api('/logout',{});androidNativeCommand('session_closed');markSession(false);location.replace('/')},
 async publicweb(){
  const cfg=await api('/public-web-settings');
  const status=cfg.available?'آماده به انتخاب کاربر':'در سطح سرور غیرفعال';
  pop('بازیابی عمومی محدود','<p>'+esc(status)+'</p><p>فقط موضوع‌های عمومی بازبینی‌شده به سرویس بیرونی فرستاده می‌شوند؛ داده، نام، شناسه و حافظه شما ارسال نمی‌شود. نتیجه ممکن است ناقص یا قدیمی باشد؛ جایگزین جست‌وجوی کامل نیست.</p><p>برای فعال شدن، تنظیم فضای کاری و شخصی هر دو لازم‌اند.</p>'+form('publicwebform',cfg.owner?picks('workspace','فضای کاری',[['yes','فعال'],['no','خاموش']],cfg.workspace?'yes':'no')+picks('user','حساب من',[['yes','فعال'],['no','خاموش']],cfg.user?'yes':'no'):picks('user','حساب من',[['yes','فعال'],['no','خاموش']],cfg.user?'yes':'no')+'<small>نمونه موضوع: '+esc(cfg.topics.slice(0,8).join('، '))+'</small>',
   'ذخیره'))
 },
 async memory(){
  const cfg=await api('/assistant-memory')
  const times=[...new Set([1800,7200,21600,86400,cfg.seconds])].sort((a,b)=>a-b).map(n=>[n,num(n/60)+' دقیقه'])
  pop('حافظهٔ دستیار',form('memoryform',picks('depth','تعداد گفت‌وگوهای اخیر',Array.from({length:17},(_,i)=>[i,i?num(i):'خاموش']),cfg.depth)+picks('seconds','بازهٔ زمانی',times,cfg.seconds)+'<p>فقط پیام‌های همین حساب برای پردازش محلی در اختیار دستیار قرار می‌گیرند.</p><label><input type="checkbox" name="reset" value="yes"> حافظه از همین لحظه شروع شود</label><small>شروع دوباره یا خاموش کردن حافظه، استفاده از پیام‌های قبلی را متوقف می‌کند. تاریخچهٔ گفت‌وگو باقی می‌ماند.</small>','ذخیره'))
 },
 bot(){pop('ربات بلهٔ تیم',form('bot',field('توکن ربات','token','','required type="password" dir="ltr" autocomplete="off"')+'<small>فقط توکن همین ربات قابل جایگزینی است.</small>','بررسی و ذخیره'))},
 async pair(){const w=window.open('about:blank','_blank');if(w)w.opener=null;let r;try{r=await api('/pair',{})}catch(e){w?.close();throw e}const url='https://ble.ir/'+encodeURIComponent(feed.bot)+'?start='+r.code;if(w)w.location.replace(url);pop('اتصال به بله',`<div class="stack"><a id="baleLink" href="${url}" target="_blank" rel="noopener noreferrer">باز کردن ربات در بله</a><p>در بله «شروع» را بزنید. اگر متصل نشد، تا ۱۰ دقیقه این دستور را در گفت‌وگوی خصوصی ربات بفرستید و به کسی ندهید.</p><input readonly dir="ltr" id="link" value="/start ${r.code}">${btn('copy','کپی دستور','','primary')}</div>`)},
 async unlink(){if(await ask('همگام‌سازی با بله قطع شود؟','قطع اتصال')){await api('/unlink',{});await load()}}
}

const F={
 async dkappearance(d){const n=dkCurrent();if(!dkCanEdit(n)||d.id!==String(n.id))throw Error('مجوز ویرایش ندارید.');await dkAction('appearance',{id:n.id,cover:d.cover,glyph:d.glyph});await dkAfterMutation({close:true});toast('ظاهر سند ذخیره شد')},
 async dknewsubpage(d){const n=dkCurrent();if(!dkCanEdit(n)||d.parent!==String(n.id))throw Error('سند والد قابل ویرایش نیست.');modal.close();return dkCreateDocument(d.title.trim(),'',{project:String(n.project||''),parent:n.id})},
 async dknewdoc(d){const pid=d.project;if(pid!=='-'&&!project(pid))throw Error('پروژه را انتخاب کنید.');modal.close();return dkCreateDocument(d.title.trim(),'',{project:pid==='-'?'':pid,parent:null})},
 async dkfolder(d){if(!write||!await dkFinishCurrent())return;const title=d.title.trim();if(!title)throw Error('نام پوشه لازم است.');const r=await dkAction('folder_create',{title,project:d.project==='-'?'':d.project||'',parent:d.parent||null});if(!docSafeId(r.id))throw Error('شناسه پوشه معتبر نیست.');S.doc='';S.edit=false;DK.folder=String(r.id);DK.expanded.add(DK.folder);DK.tab='all';DK.search='';DK.panel='';if(DK.mode==='project'&&!projectMatch({project:d.project==='-'?'':d.project},S.docProject))S.docProject=d.project||'-';await dkAfterMutation({close:true,finish:true});toast('پوشه ساخته شد')},
 async dkrename(d){const n=dkNode(d.id);if(!dkCanEdit(n))throw Error('اجازه تغییر نام ندارید.');const current=S.doc===n.id;if(current&&!await dkFinishCurrent())return;await dkAction('rename',{id:n.id,title:d.title.trim()});if(current){S.edit=false;window.SimbaNativeDocs?.detach()}await dkAfterMutation({close:true,finish:current})},
 async dkcategory(d){const n=dkNode(d.id);if(!dkCanEdit(n))return;await dkAction('category',{id:n.id,category:d.category.trim()});await dkAfterMutation({close:true})},
 async dktransferProject(d){const x=dkTransferChoices;if(!manage||!x||x.id!==d.id)return;const p=x.projects.find(p=>p.id===d.project);if(!p)throw Error('پروژه مقصد در دسترس نیست.');pop('پوشه مقصد',form('dktransferConfirm','<input type="hidden" name="id" value="'+esc(d.id)+'"><input type="hidden" name="project" value="'+esc(p.id)+'"><p class="muted">'+esc(projectChoice(project(p.id)))+'</p>'+picks('parent','محل سند',[['','ریشه پروژه'],...p.folders.map(f=>[f.id,f.title])],''),'بررسی انتقال'));enhanceChoice8(modal,'select[name=parent]')},
 async dktransferConfirm(d){if(!manage||dkTransferChoices?.id!==d.id)return;if(!await dkFinishCurrent())return;const payload={id:d.id,project:d.project,parent:d.parent||null},r=await dkAction('transfer_preview',payload);const confirmText=Number(r.documents).toLocaleString('fa-IR')+' سند و '+Number(r.folders).toLocaleString('fa-IR')+' پوشه به '+projectChoice(project(d.project))+' منتقل شوند؟ شناسه داخلی، تاریخچه، نظرات و پیوست‌ها حفظ می‌شوند. کد نمایشی به پروژه مقصد تغییر می‌کند. '+r.visibility;if(!await ask(confirmText,'تأیید انتقال',true))return;await dkAction('transfer_commit',{...payload,token:r.token,confirm:true});dkTransferChoices=null;window.SimbaNativeDocs?.detach();S.edit=false;S.doc=d.id;DK.mode='project';S.docProject=d.project;DK.lastProject=d.project;DK.folder='';DK.panel='';DK.panelState=null;DK.tab='all';DK.search='';if(d.parent)DK.expanded.add(d.parent);if(page!=='docs')go('docs',false);await dkAfterMutation({close:true,finish:true});dkPushDocument(d.id);toast('سند به پروژه مقصد منتقل شد')},
 async dkmove(d){const n=dkNode(d.id);if(!dkCanEdit(n))return;await dkAction('move',{id:n.id,parent:d.parent||null});if(d.parent)DK.expanded.add(d.parent);await dkAfterMutation({close:true})},
 async dktemplatecreate(d){const ctx=dkContext();if(d.project!==undefined){if(d.project!=='-'&&!project(d.project))throw Error('پروژه را انتخاب کنید.');ctx.project=d.project==='-'?'':d.project;ctx.parent=null}modal.close();await dkCreateDocument(d.title.trim(),d.template,ctx)},
 async dksavetemplate(d){if(!dkTemplateDraft||dkTemplateDraft.doc!==S.doc)throw Error('سند تغییر کرده است.');const x=dkTemplateDraft,shared=d.shared==='yes';await dkAction('template_save',{title:d.title.trim(),description:d.description||'',format:'editorjs',version:1,blocks:x.blocks,shared,project:shared?x.project:''});dkTemplateDraft=null;modal.close();await loadDocTree(true,false);refreshDocChrome();toast('الگو ذخیره شد')},
 'dk-comment-form'(d,f){return dkSubmitComment(f,'create')},
 dkreply(d,f){return dkSubmitComment(f,'reply',d.thread)},
 async dkversionname(d){if(!manage)return;const r=await api('/doc-version-action',{doc:S.doc,op:'name',version_id:d.version_id,name:d.name.trim()});if(r.error)throw Error(r.error);modal.close();await dkLoadPanel('versions',true)},
 dkcompare(d){return dkCompare(d.left_id,d.right_id)},
 dkexport(d){return dkExport(d)},
 dkimport(d,f){return dkImport(d,f)},

 async projectreminder(d){const title=String(d.title||'').trim(),ts=Date.parse(S.rday+'T'+d.time+':00+03:30')/1000,period=Number(d.period);if(me.role==='guest'||!project(d.project)||!title||title.length>500||!Number.isFinite(ts)||ts<=Date.now()/1000||![0,1,7].includes(period))throw Error('عنوان، پروژه و زمان آینده معتبر را انتخاب کنید.');const result=await api('/project-reminders',{project:d.project,action:'create',title,ts,period});if(result.error)throw Error(result.error);modal.close();await loadProjectReminders(d.project,true);toast('یادآوری شخصی ثبت شد')},

 taskfilters(d){const scopes=['all','mine','late',S.quick];if(!scopes.includes(d.scope)||!(window.SimbaTaskViews?.isView(d.view)||['board','list'].includes(d.view))||!['due','manual'].includes(d.boardorder))throw Error('مقدار فیلتر معتبر نیست.');taskFilterReset116();S.taskMine=d.scope==='mine';S.quick=d.scope==='mine'?'all':d.scope;taskProjectSet116(d.project==='-'||project(d.project)?[d.project]:[]);S.owner=db.tasks.some(t=>ownerOf(t)===d.owner)?d.owner:'';S.view=d.view;boardOrder=d.boardorder;modal.close();render(true)},

 homequick(d,f){if(!write)return;const o=parseQuick(d.text);if(!o.title)throw Error('عنوان کار را وارد کنید.');f.reset();S.homeFoldOpen={...(S.homeFoldOpen||{}),['home101:day:'+(S.homeDay||today())]:true};create({uid:me.id,...o,due:o.due||S.homeDay||today()})},
 async auth(d){const join=location.hash.startsWith('#join='),r=await api(join?'/accept':'/login',{...d,key:location.hash.slice(6)});if(join)history.replaceState(null,'','/');await load();if(join)pop('به سیمبا خوش آمدید','<p>نام کاربری شما برای ورودهای بعدی: <b dir="ltr">'+esc(r.username)+'</b></p>')},
 quick(d){if(!write)return;const title=d.tasktitle.trim();if(!title)throw Error('عنوان کار را هم بنویسید.');const uid=d.taskuid?+d.taskuid:null,due=d.taskdue||'',remind=d.taskremind||'';if(remind&&(!uid||!due))throw Error('برای یادآوری، مسئول و تاریخ مهلت را انتخاب کنید.');if(remind&&Date.parse(due+'T'+remind+':00+03:30')<=Date.now())throw Error('زمان یادآوری باید در آینده باشد.');const o={title,uid,due,remind,project:d.taskproject||'',level:+d.tasklevel,state:+d.taskstate};modal.close();create(o)},
 addcheck(d,f){const v=d.t.trim();if(!v)return;const next=packSteps([...steps(task(S.peek)),{t:v,d:false}]);if(next.length>5000)throw Error('چک‌لیست بیش از حد بلند شده است.');f.reset();document.activeElement.blur();patch(S.peek,{steps:next});drawPeek(true);$('#addcheck input')?.focus()},
 sheetform(d){const t=d.title.trim();if(!t)throw Error('نام کاربرگ لازم است.');const inHub=page==='project';modal.close();if(d.id){if(page==='sheets'&&S.sheetMode!=='all')wbSelectScope(d.project||'-',d.id);commit(x=>{const s=find(x,'sheets',d.id);if(!s)return false;s.title=t;s.project=d.project||''},'تنظیمات کاربرگ ذخیره شد')}else{const s={id:crypto.randomUUID(),title:t,project:d.project||'',cols:['عنوان','وضعیت','مسئول','مهلت'],formats:['text','text','text','text'],rowIds:[crypto.randomUUID()],colIds:Array.from({length:4},()=>crypto.randomUUID()),rows:[['','','','']]};commit(x=>{if(!find(x,'sheets',s.id))x.sheets.unshift(structuredClone(s))},'کاربرگ ساخته شد');if(inHub||page==='sheets'&&S.sheetMode!=='all')wbSelectScope(s.project||'-',s.id);else S.sheet=s.id;if(inHub)go('sheets');else if(page==='sheets'){wbReleaseDeepLink();render(true)}}},
 colform(d){const id=S.sheet,n=d.name.trim();if(!n)throw Error('نام ستون لازم است.');const old=d.i===''?null:sheet().cols[d.i],cid=old===null?crypto.randomUUID():sheet().colIds[d.i]
  if(old!==null&&sheet().rows.some(r=>badCell({formats:{[d.i]:d.type}},d.i,r[d.i])))throw Error('بعضی مقدارهای این ستون با نوع انتخاب‌شده سازگار نیستند. اول آن‌ها را اصلاح کنید.')
  modal.close();commit(x=>{const s=find(x,'sheets',id);if(!s)return false;s.formats=s.cols.map((_,i)=>s.formats?.[i]||'text');if(old===null){s.colIds.push(cid);s.cols.push(n);s.formats.push(d.type);s.rows.forEach(r=>r.push(''))}else{const i=s.colIds.indexOf(cid);if(i<0||s.cols[i]!==old)return false;s.cols[i]=n;s.formats[i]=d.type}})},
 async projectform(d){await api('/project',d);modal.close();await load();toast('پروژه ساخته شد')},
 async rulesform(d){await api('/rules',d);modal.close();await load();toast('قواعد پروژه ذخیره شد')},
 reportform(d){
  const n=today(),a=db.tasks.filter(t=>(d.project==='*'||String(t.project||'')===d.project)&&(!d.person||(d.person==='none'?!t.uid:+d.person===t.uid))&&(!d.status||+d.status===t.state)&&(!d.level||+d.level===t.level)&&(!d.period||(d.period==='late'?late(t):d.period==='soon'?t.due>=n&&t.due<shift(n,7):!t.due))).sort(byDue)
  S.report={uid:me.id,filters:{...d}}
  const done=a.filter(t=>t.state===2).length
  const info=a.length?`<p class="report-totals">پیشرفت ${num(Math.round(100*done/a.length))}٪ · ${num(a.filter(late).length)} عقب‌افتاده · ${num(a.filter(t=>!t.uid).length)} بدون مسئول</p>`:''
  const members=window.SimbaProjectCharts?.data(a,people)?.members||[]
  const breakdown=members.length?`<details><summary>تفکیک بر اساس مسئول و وضعیت</summary>${members.map(m=>`<p><b>${esc(m.name)}</b><br><small>${STATES.map((v,i)=>v+' '+num(m.counts[i])).join(' · ')}</small></p>`).join('')}</details>`:''
  pop(num(a.length)+' کار',btn('report','تغییر فیلترها','','line-btn')+btn('resetreport','پاک کردن فیلترها')+info+breakdown+(STATES.map((s,i)=>group(s,a.filter(t=>t.state===i))).join('')||empty('کاری با این شرایط نیست.')))
 },
 async message(d,f){const t=String(d.text||'').trim(),uid=me?.id;if(!t)return;f.reset();chat115SyncComposer(f);try{await say(t)}catch(e){const next=page==='chat'&&me?.id===uid?$('#message textarea[name=text]'):null;if(next&&!next.value.trim()){next.value=t;chat115SyncComposer(next.form)}throw e}},
 async reminder(d){const ts=Date.parse(S.rday+'T'+d.time+':00+03:30')/1000;if(!(ts>Date.now()/1000))throw Error('زمانی در آینده انتخاب کنید.');await api('/reminder',{ts,text:d.text,period:+d.period});modal.close();await poll();render();toast('یادآوری ثبت شد')},
 async personform(d){await team({...d,id:+d.id,op:d.id?'edit':'create'})},
 async profile(d){await api('/profile',d);await load();toast('حساب ذخیره شد')},
 async bot(d){await api('/bot',d);modal.close();await load();toast('ربات تأیید شد')},
 async publicwebform(d){
  if(d.workspace!==undefined)await api('/public-web-settings',{scope:'workspace',enabled:d.workspace==='yes'});
  await api('/public-web-settings',{scope:'user',enabled:d.user==='yes'});
  modal.close();toast('تنظیمات بازیابی عمومی ذخیره شد')
 },
 async memoryform(d){
  await api('/assistant-memory',{depth:+d.depth,seconds:+d.seconds,reset:d.reset==='yes'})
  modal.close();toast('تنظیمات حافظه ذخیره شد')
 },
}

/* ========== رویدادها ========== */
let noClick=false
document.addEventListener('click',e=>{
 if(e.target.closest('.drag-handle')||noClick||window.SimbaKanban?.suppressClick()){e.preventDefault();return}
 if(e.target===modal){const r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modal.close();return}
 const m=e.target.closest('[data-md]');if(m)return mark(m.dataset.md)
 const b=e.target.closest('[data-act]')
 if(b){if(b.disabled)return;const [a,...r]=b.dataset.act.split(':');if(A[a])Promise.resolve().then(()=>A[a].apply(b,r)).catch(fail);return}
 const td=e.target.closest('.grid td:not(.edit)');if(td&&!e.target.closest('a')){if(td.getAttribute('aria-selected')==='true')editCell(td);else selectCell(+td.dataset.r,+td.dataset.c)}
})
let chat115BusyUid=null,chat115ImageUid=null;
function chat115CanSend(f){const field=f?.querySelector('textarea[name=text]');return !!(field&&field.value.trim()&&field.value.trim().length<=1500&&chat115BusyUid!==me?.id&&!f.classList.contains('voice-recording'))}
function chat115SyncComposer(f=$('#message')){const b=f?.querySelector('button[type=submit]');if(!b)return;const ready=chat115CanSend(f);b.disabled=!ready;b.setAttribute('aria-disabled',String(!ready))}
document.addEventListener('submit',e=>{
 e.preventDefault();const f=e.target,k=f.getAttribute('id'),b=$('button:not([type=button])',f),err=$('.error',f.closest('dialog,.auth')||f);if(!F[k])return
 if(k==='message'){if(!chat115CanSend(f)){chat115SyncComposer(f);return}const uid=me?.id;chat115BusyUid=uid;chat115SyncComposer(f);const data=Object.fromEntries(new FormData(f));Promise.resolve().then(()=>F.message(data,f)).catch(fail).finally(()=>{if(chat115BusyUid===uid)chat115BusyUid=null;chat115SyncComposer()});return}
 if(err)err.textContent='';if(b)b.disabled=true
 Promise.resolve().then(()=>F[k](Object.fromEntries(new FormData(f)),f)).catch(fail).finally(()=>{if(b)b.disabled=false})
})
let docTimer
function saveDoc(){
 clearTimeout(docTimer);const b=$('#docbody'),t=$('#doctitle');if(!b)return
 const id=S.doc,body=b.value,title=t.value.trim()||'سند بدون عنوان',d=find(db,'docs',id);if(!d||d.body===body&&d.title===title)return
 commit(x=>{const y=find(x,'docs',id);if(!y)return false;y.body=body;y.title=title})
}
function mark(k){const t=$('#docbody'),a=t.selectionStart,b=t.selectionEnd;t.focus();if(k==='**')t.setRangeText('**'+(t.value.slice(a,b)||'متن')+'**',a,b,'select');else{const s=t.value.lastIndexOf('\n',a-1)+1;t.setRangeText(k,s,s,'end')}t.dispatchEvent(new Event('input',{bubbles:true}))}
document.addEventListener('input',e=>{
 const t=e.target;if(t.matches('#message textarea[name=text]'))chat115SyncComposer(t.form);
 if(t.id==='dk-search'&&!e.isComposing){dkSearch(t.value);return}
 if(t.dataset.dkMention==='true'&&!e.isComposing){dkMentionInput(t);return}
 if(t.id==='search'&&!e.isComposing){S.q=t.value;render()}
 if(t.id==='project108-search'&&!e.isComposing){S.project108Query=t.value;render(true);return}
 if(t.id==='project108-hub-search'&&!e.isComposing){S.hub108Query=t.value;render(true);return}
 if(t.id==='cq'&&!e.isComposing){S.cq=t.value;S.cell=null;$('.grid').outerHTML=gridHTML(sheet())}
 if(t.id==='pq'&&!e.isComposing)hits()
 if(t.closest('#quick')){
  if(t.name==='text'&&!e.isComposing){delete S.quickOverrides.title;showParsed()}
  else if(t.name==='tasktitle')S.quickOverrides.title=t.value
  else if(t.name==='taskuid'){S.quickOverrides.uid=t.value?+t.value:null;const ok=t.closest('form')?.querySelector('button.primary');if(ok&&!t.disabled&&!t.selectedOptions[0]?.disabled)ok.disabled=false}
  else if(t.name==='taskproject'){S.quickOverrides.project=t.value;applyAssignmentPicker($('#quick select[name=taskuid]'),t.value,true)}
  else if(t.name==='tasklevel')S.quickOverrides.level=+t.value
  else if(t.name==='taskstate')S.quickOverrides.state=+t.value
  else if(t.name==='taskremind')S.quickOverrides.remind=t.value
 }
 if(t.id==='docbody'||t.id==='doctitle'){clearTimeout(docTimer);docTimer=setTimeout(saveDoc,1200)}
})
document.addEventListener('change',e=>{
 const t=e.target,f=t.dataset.f
 if(t.id==='dk-category'){DK.category=t.value;refreshDocChrome();return}
 if(t.closest('#dkimport')&&['file','project'].includes(t.name)){dkImportDraft=null;const form=t.form;$('#dk-import-preview',form).innerHTML='';$('button:not([type=button])',form).textContent='پیش‌نمایش';return}
 if(t.id==='owner'){taskMemberSet116([]);S.owner=t.value;t.blur();render(true)}
 if(t.id==='project'){taskProjectSet116(t.value?[t.value]:[]);t.blur();render(true)}
 if(t.id==='sheet-project-filter'){const old=S.sheetProject;if(!wbCanNavigate()){t.value=old;return}if(!wbScopeKnown(t.value))return;wbSelectScope(t.value);wbReleaseDeepLink();S.wbViewOpen=true;S.wbPickerQuery='';render(true);return}
 if(t.id==='doc-project-filter'){const next=t.value;dkSwitchScope('project',next).then(ok=>{if(ok===false&&t.isConnected){t.value=S.docProject;if(t.nextElementSibling?.classList.contains('choose8'))choiceButton8(t.nextElementSibling,t)}}).catch(fail);return}
 if(t.id==='docproject'){const id=S.doc,v=t.value;t.blur();commit(d=>{const x=find(d,'docs',id);if(!x)return false;x.project=v},'پروژهٔ سند عوض شد')}
 if(t.dataset.fontRole&&FONT_ROLES.includes(t.dataset.fontRole)){const k=t.dataset.fontRole;if((k!=='font'&&!t.value)||fontAllowed().some(([v])=>v===t.value)){ensureFontDraft()[k]=t.value;refreshFontSample()}return}
 if(t.name==='role')$('#rights').textContent=RIGHTS[t.value]
 if(t.id==='docbody'||t.id==='doctitle')saveDoc()
 if(t.dataset.line){const id=S.doc,i=+t.dataset.line,on=t.checked,l=find(db,'docs',id).body.split('\n')[i];commit(d=>{const x=find(d,'docs',id),a=x?.body.split('\n');if(!a||a[i]!==l)return false;a[i]=l.replace(/^- \[[ x]\]/,on?'- [x]':'- [ ]');x.body=a.join('\n')})}
 if(t.dataset.check)patch(S.peek,{steps:packSteps(steps(task(S.peek)).map((c,i)=>i==t.dataset.check?{...c,d:t.checked}:c))})
 if(t.dataset.early&&S.peek){
  const current=task(S.peek),values=new Set(current.notifyBefore||[]),m=+t.dataset.early
  if(t.checked&&Date.parse(current.due+'T'+(current.remind||'09:00')+':00+03:30')-60000*m<=Date.now()){t.checked=false;return toast('این زمان گذشته است.',null,true)}
  t.checked?values.add(m):values.delete(m);patch(S.peek,{notifyBefore:[...values]});drawPeek(true)
 }
 if(f&&S.peek){
  let v=t.value;if(f==='title'){v=v.replace(/\s*\n\s*/g,' ').trim();if(!v){t.value=task(S.peek).title;return toast('عنوان نمی‌تواند خالی باشد.')}}
  if(f==='uid'){const p=people.find(p=>p.id===+v);patch(S.peek,{uid:p?.id??null,owner:p?.name||''},p?'مسئول: '+p.name:'مسئول برداشته شد')}
  else{patch(S.peek,{[f]:v});if(f==='remind'&&v&&!task(S.peek).remind){t.value='';toast('این زمان گذشته است. ساعت دیگری انتخاب کنید.',null,true)}}
  if(t.tagName==='SELECT'||f==='remind')drawPeek(true)
 }
})
document.addEventListener('keydown',e=>{
 if(!me||e.isComposing||document.querySelector(".sim-clock[open]")||$('.web-voice-dialog[open]'))return
 const t=e.target,free=!t.matches('input,textarea,select')&&!t.isContentEditable&&!t.closest('[contenteditable=true]')
 const treeItem=t.closest('[data-dk-treeitem]');if(treeItem&&['ArrowDown','ArrowUp','ArrowLeft','ArrowRight','Home','End'].includes(e.key)){const items=[...$('#dk-tree-holder').querySelectorAll('[data-dk-treeitem]')],i=items.indexOf(treeItem),id=treeItem.closest('[data-dk-node]').dataset.dkNode;if(i>=0){e.preventDefault();if(e.key==='ArrowLeft'||e.key==='ArrowRight'){const open=DK.expanded.has(id);if(e.key==='ArrowLeft'&&!open||e.key==='ArrowRight'&&open)A.dkexpand(id);return}const n=e.key==='Home'?0:e.key==='End'?items.length-1:Math.max(0,Math.min(items.length-1,i+(e.key==='ArrowDown'?1:-1)));items[n].focus();return}}
 const tab=t.closest('[role=tab]');if(tab&&['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){const tabs=[...tab.closest('[role=tablist]').querySelectorAll('[role=tab]:not([disabled])')],i=tabs.indexOf(tab);if(i>=0&&tabs.length){e.preventDefault();const n=e.key==='Home'?0:e.key==='End'?tabs.length-1:(i+(e.key==='ArrowLeft'?1:-1)+tabs.length)%tabs.length;tabs[n].focus();tabs[n].click();return}}
 if((e.ctrlKey||e.metaKey)&&e.code==='KeyK'){if($('#pop').open||modal.open&&!modal.classList.contains('palette')&&!modal.classList.contains('ux-more-modal')||document.querySelector('dialog[open]:not(#modal):not(#pop)'))return;e.preventDefault();return palette()}
 if(t.id==='pq'){
  const a=$$('#hits [role=option]'),i=a.findIndex(b=>b.getAttribute('aria-selected')==='true');
  if(e.key==='Enter'){e.preventDefault();if(i>=0)a[i].click()}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(a.length){const n=i<0?(e.key==='ArrowDown'?0:a.length-1):(i+(e.key==='ArrowDown'?1:-1)+a.length)%a.length;uxCommandSelect(n,true)}}
  return
 }
 if(t.matches('#message textarea[name=text]')&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();if(chat115CanSend(t.form))t.form.requestSubmit();return}
 if(t.matches('#peek .title')&&e.key==='Enter'){e.preventDefault();return t.blur()}
 if(modal.open||$('#pop').open)return
 if(e.key==='Escape'&&page==='tasks'&&S.uxBaseFilters){e.preventDefault();const detail=$('.task116-multi[open]');if(detail){detail.open=false;detail.querySelector('summary')?.focus();return}task105Panel(false,true);return}
 if(e.key==='Escape'&&page==='tasks'&&S.uxTools&&task105Dock.matches){e.preventDefault();return A.uxtools()}
 if(e.key==='Escape'&&S.peek)return closePeek()
 if(e.key==='Tab'&&S.peek&&peekIsModal()){const p=$('#peek'),a=[...p.querySelectorAll('button:not(:disabled),input:not(:disabled):not([type=hidden]),select:not(:disabled),textarea:not(:disabled),a[href],summary,[tabindex="0"]')].filter(x=>x.getClientRects().length&&getComputedStyle(x).visibility!=='hidden');if(!a.length){e.preventDefault();p.focus()}else if(e.shiftKey&&(document.activeElement===a[0]||document.activeElement===p)){e.preventDefault();a.at(-1).focus()}else if(!e.shiftKey&&document.activeElement===a.at(-1)){e.preventDefault();a[0].focus()}return}
 if(t.matches('.grid td'))return gridKeys(e,t)
 const c=t.closest('[data-drag]');if(c&&e.shiftKey&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();const s=task(c.dataset.drag).state+(e.key==='ArrowLeft'?1:-1);if(s>=0&&s<3)patch(c.dataset.drag,{state:s},'وضعیت: '+STATES[s]);return}
 if(!free||e.ctrlKey||e.metaKey||e.altKey)return
 if(e.code==='KeyC'&&write){e.preventDefault();newTask()}
 if(e.code==='Slash'){e.preventDefault();palette()}
})

document.addEventListener('input',e=>{const t=e.target;if(page!=='tasks'||!t.matches?.('[data-task116-search]'))return;const list=t.closest('.task116-options')?.querySelector('.task116-option-list');if(!list)return;let n=0;for(const label of list.querySelectorAll('.task116-option')){label.hidden=!choiceMatch8(label.dataset.task116Label,t.value);if(!label.hidden)n++}list.querySelector('.task116-no-results').hidden=!!n});
document.addEventListener('pointerdown',e=>{if(page==='tasks'&&S.uxBaseFilters&&!e.target.closest('.task105-filter-anchor,dialog'))task105Panel(false)},true)

/* Document tree drag/drop and selection capture stay scoped to the knowledge page. */
document.addEventListener('pointerdown',e=>{if(page==='docs'&&e.target.closest('[data-act="dkpanel:comments"],[data-act="dkanchor:selection"]'))DK.capturedAnchor=dkReadAnchor()},true)
document.addEventListener('dragstart',e=>{const row=e.target.closest('.dk-tree-row[draggable=true]');if(!row||page!=='docs')return;DK.drag=row.dataset.dkNode;e.dataTransfer.setData('application/x-simba-doc-node',DK.drag);e.dataTransfer.effectAllowed='move'})
document.addEventListener('dragover',e=>{const row=e.target.closest('.dk-tree-row');if(!DK.drag||!row||page!=='docs')return;e.preventDefault();row.classList.add('dk-drop-target')})
document.addEventListener('dragleave',e=>{const row=e.target.closest('.dk-tree-row');if(row&&!row.contains(e.relatedTarget))row.classList.remove('dk-drop-target')})
document.addEventListener('drop',e=>{const row=e.target.closest('.dk-tree-row');if(!DK.drag||!row||page!=='docs')return;e.preventDefault();const source=DK.drag;DK.drag=null;$$('.dk-drop-target').forEach(x=>x.classList.remove('dk-drop-target'));dkDrop(source,row.dataset.dkNode).catch(fail)})
document.addEventListener('dragend',()=>{DK.drag=null;$$('.dk-drop-target').forEach(x=>x.classList.remove('dk-drop-target'))})

/* کشیدن و رها کردن: ماوس، قلم و لمس (در لمس با نگه‌داشتن) */
let D=null
function lift(){
 const r=D.el.getBoundingClientRect();D.live=true;D.ghost=D.el.cloneNode(true);D.ghost.classList.add('ghost');D.ghost.removeAttribute('data-flip')
 Object.assign(D.ghost.style,{width:r.width+'px',left:r.left+'px',top:r.top+'px'});D.dx=D.x-r.left;D.dy=D.y-r.top
 document.body.append(D.ghost);D.el.classList.add('lifted');document.body.classList.add('dragging');getSelection()?.removeAllRanges();if(D.touch)navigator.vibrate?.(12)
}
function endDrag(){if(!D)return;clearTimeout(D.timer);D.ghost?.remove();D.el.classList.remove('lifted');D.over?.classList.remove('over');document.body.classList.remove('dragging');D=null}
document.addEventListener('pointerdown',e=>{
 down=true;const el=e.target.closest('[data-drag]');if(!el||e.button||e.target.closest('.check'))return
 if(window.Sortable&&el.closest('.lane-list'))return
 D={el,id:el.dataset.drag,x:e.clientX,y:e.clientY,touch:e.pointerType==='touch'};if(D.touch)D.timer=setTimeout(lift,320)
})
document.addEventListener('pointermove',e=>{
 if(!D)return
 if(!D.live){const m=Math.hypot(e.clientX-D.x,e.clientY-D.y);if(D.touch){if(m>9)endDrag();return}if(m<6)return;lift()}
 D.ghost.style.left=e.clientX-D.dx+'px';D.ghost.style.top=e.clientY-D.dy+'px'
 const o=document.elementFromPoint(e.clientX,e.clientY)?.closest('[data-drop]')||null
 if(o!==D.over){D.over?.classList.remove('over');o?.classList.add('over');D.over=o}
 const l=$('.lanes');if(l&&l.scrollWidth>l.clientWidth)l.scrollLeft+=e.clientX<50?-14:e.clientX>innerWidth-50?14:0
 if(e.clientY<60)scrollBy(0,-12);else if(e.clientY>innerHeight-60)scrollBy(0,12)
})
document.addEventListener('touchmove',e=>{if(D?.live)e.preventDefault()},{passive:false})
document.addEventListener('contextmenu',e=>{if(D?.touch)e.preventDefault()})
function release(e){
 if(D?.live){
  noClick=true;setTimeout(()=>noClick=false,60);const id=D.id,to=D.over?.dataset.drop,t=task(id);endDrag()
  if(to&&t&&e.type==='pointerup'){const [k,v]=to.split(':');if(k==='state'&&t.state!==+v)patch(id,{state:+v},'وضعیت: '+STATES[v]);if(k==='day'&&t.due!==v)patch(id,{due:v},'مهلت: '+near(v))}
 }else endDrag()
 setTimeout(()=>{down=false;if(later)render()},0)
}
document.addEventListener('pointerup',release);document.addEventListener('pointercancel',release)

/* ========== شروع ========== */
{const h=location.hash.slice(1);if(PAGES[h])page=h}
async function beginSimba(){
 try{
  await window.SimbaBoot?.stylesReady();
  if(!window.SimbaBoot?.pending())return;
  if(location.hash.startsWith('#join='))login();
  else await load()
 }catch(e){
  if($('.auth'))return;
  if(e.status===0&&!navigator.onLine&&navigator.serviceWorker?.controller){
   if(SimbaDelegation.offlineGuard())window.SimbaBoot.fail('در ورود نیابتی، حالت آفلاین مجاز نیست. پس از اتصال دوباره تلاش کنید.');else location.replace('/offline.html');
   return
  }
  window.SimbaBoot.fail(e.message)
 }
}
beginSimba()

/* Structured view over the existing plain-text document */
function parts8(src){
 const rows=src.split('\n'),out=[]
 for(let i=0;i<rows.length;i++){
 const start=i
 if(rows[i].startsWith('```')){
 while(i+1<rows.length&&!rows[++i].startsWith('```')){}
 }
 out.push(rows.slice(start,i+1).join('\n'))
 }
 return out
}
function blocks8(){
 if(!write||!S.edit)return
 saveDoc()
 const id=S.doc,source=find(db,'docs',id).body,items=parts8(source)
 const types={'':'متن','## ':'تیتر','- ':'فهرست','- [ ] ':'چک‌لیست','- [x] ':'انجام شده','> ':'نقل‌قول','```':'کد'}
 pop('ویرایش بلوکی','<div id="blocks8"></div><div class="row"><button id="add8" type="button">＋ بلوک</button><button id="apply8" class="primary" type="button">ذخیره سند</button></div>')
 modal.classList.add('editor8')
 const host=$('#blocks8')
 function draw(idx){
 host.innerHTML=items.map((raw,i)=>{
 const key=Object.keys(types).sort((a,b)=>b.length-a.length).find(k=>raw.startsWith(k))
 return `<section><div class="line"><select aria-label="نوع بلوک" data-type="${i}">${opts(Object.entries(types),key)}</select><button aria-label="انتقال بالا" data-step="-1" ${i?'':'disabled'}>↑</button><button aria-label="انتقال پایین" data-step="1" ${i+1===items.length?'disabled':''}>↓</button><button data-step="0" aria-label="حذف بلوک" class="danger">حذف</button></div><textarea dir="auto" aria-label="متن بلوک" rows="${key==='```'?6:2}">${esc(key==='```'?raw:raw.slice(key.length))}</textarea></section>`
 }).join('')
 for(const [i,row] of [...host.children].entries()){
 const sel=row.querySelector('select'),ta=row.querySelector('textarea')
 let old=sel.value
 ta.oninput=()=>items[i]=(old==='```'?'':old)+ta.value
 sel.onchange=()=>{
 const body=old==='```'?ta.value.replace(/^```[^\n]*\n/,'').replace(/\n```$/,''):ta.value
 items[i]=sel.value==='```'?'```\n'+body+'\n```':sel.value+body
 draw(i)
 }
 for(const button of row.querySelectorAll('button'))button.onclick=()=>{
 const step=+button.dataset.step
 if(!step&&items[i]&&!confirm('این بلوک حذف شود؟'))return
 const [v]=items.splice(i,1);if(step)items.splice(i+step,0,v)
 draw(i+step)
 }
 }
 if(idx!=null)host.children[idx]?.querySelector('textarea').focus()
 }
 draw()
 $('#add8').onclick=()=>{items.push('');draw(items.length-1)}
 $('#apply8').onclick=()=>{
 if(S.doc!==id||find(db,'docs',id)?.body!==source||!$('#docbody'))return fail(Error('سند تغییر کرده است. قبل از ذخیره نسخه جدید را بررسی کنید.'))
 $('#docbody').value=items.join('\n');modal.close();saveDoc()
 }
}

const HEAD='M36 33c0-11 5-16 12-16s12 5 12 16c0 9-5 17-12 17s-12-8-12-17z',FACE='M38.5 34c0-9 4-13 9.5-13s9.500 4 9.500 13c0 8-4 14-9.500 14s-9.500-6-9.500-14z'
const HAIR='M35 34c-2-14 4-21 14-21 9 0 14 7 12 21-1-6-2-9-4-11-6 2-13 1-17-1-3 2-4 6-5 12z'
const coat=c=>`<path d="M8 98c0-21 10-31 28-35l12 6 12-6c18 4 28 14 28 35z" fill="${c}"/>`
const collar=(shirt,lapel,tie='')=>`<path d="M38 61l10 25 10-25-10 5z" fill="${shirt}"/>${tie&&`<path d="M48 67l-3.500 4 2 3-3 15 4.500 8 4.500-8-3-15 2-3z" fill="${tie}"/>`}<path d="M37 60.500l11 30-9-5-1-5-7 0 1-18z" fill="${lapel}"/><path d="M59 60.500l-11 30 9-5 1-5 7 0-1-18z" fill="${lapel}"/>`
const neck=s=>`<path d="M42 44h12v17l-6 5-6-5z" fill="${s}"/><path d="M42 47c3 4 9 4 12 0v6c-4 3-8 3-12 0z" fill="#0002"/>`
const headArt9=(s,d=HEAD)=>`<path d="${d}" fill="${s}"/>`
const shade='<path d="M48 17c7 0 12 5 12 16 0 9-5 17-12 17z" fill="#00000012"/>'
const scarf=c=>`<path d="M48 11c-12 0-18 9-17 22 1 9 0 15-5 23 7 12 37 12 44 0-5-8-6-14-5-23 1-13-5-22-17-22z" fill="${c}"/><path d="M36 49c5 8 16 12 30 9-6 7-24 9-34 2z" fill="#0000001c"/>`
const ART={
 owner:coat('#27313d')+neck('#d9a883')+collar('#f4f5f6','#1c242e','#7a2f3b')+'<circle cx="35.500" cy="35" r="2.500" fill="#d9a883"/><circle cx="60.500" cy="35" r="2.500" fill="#d9a883"/>'+headArt9('#e0b18d')+'<path d="M36 34c0 10 5 17 12 17s12-7 12-17c-1 5-3 7-5 7-4-2-10-2-14 0-2 0-4-2-5-7z" fill="#8b8a89"/>'+shade+`<path d="${HAIR}" fill="#77777a"/>`,
 admin:coat('#3d4654')+scarf('#59657a')+headArt9('#ecc3a2',FACE)+'<path d="M48 21c5.500 0 9.500 4 9.500 13 0 8-4 14-9.500 14z" fill="#00000012"/><path d="M27 68l14 28M69 68L55 96" stroke="#2c3440" stroke-width="2.500" fill="none"/>',
 manager:coat('#4d5b66')+neck('#bd8560')+collar('#dfe8ef','#3b4751')+'<circle cx="35.500" cy="35" r="2.500" fill="#bd8560"/><circle cx="60.500" cy="35" r="2.500" fill="#bd8560"/>'+headArt9('#c8926c')+'<path d="M37 39c1 7 5 12 11 12s10-5 11-12c-2 4-4 4-6 3-3-1.500-7-1.500-10 0-2 1-4 1-6-3z" fill="#2b2320cc"/>'+shade+`<path d="${HAIR}" fill="#2b2320"/>`,
 member:coat('#6d7f7c')+scarf('#a99b8a')+headArt9('#efc7a6',FACE)+'<path d="M48 21c5.500 0 9.500 4 9.500 13 0 8-4 14-9.500 14z" fill="#00000010"/><path d="M38.500 32c0-8 4-11.500 9.500-11.500 6 0 9.500 4 9.500 11-2-4-5-6-9-7-2 3-6 5-10 7.500z" fill="#4b3427"/>',
 viewer:coat('#56616f')+'<path d="M40 50h16v13c-4 5-12 5-16 0z" fill="#2f3742"/><path d="M36 62l12 30-10-6-7-22zM60 62L48 92l10-6 7-22z" fill="#444e5a"/><path d="M39 62c5 5 13 5 18 0l-9 27z" fill="#2f3742"/><circle cx="35.500" cy="35" r="2.500" fill="#d3a07b"/><circle cx="60.500" cy="35" r="2.500" fill="#d3a07b"/>'+headArt9('#ddac87')+shade+`<path d="${HAIR}" fill="#5c4030"/><g fill="#ffffff40" stroke="#1f262e" stroke-width="1.500"><rect x="37.500" y="31" width="9" height="7" rx="3"/><rect x="49.500" y="31" width="9" height="7" rx="3"/><path d="M46.500 33.500h3"/></g>`,
 guest:coat('#a3adb3')+neck('#d7a681')+'<path d="M38 60l10 8-7 7-7-13zM58 60l-10 8 7 7 7-13z" fill="#c3cbd0"/><circle cx="35.500" cy="35" r="2.500" fill="#d7a681"/><circle cx="60.500" cy="35" r="2.500" fill="#d7a681"/>'+headArt9('#e2b490')+shade+`<path d="${HAIR}" fill="#3b2d27"/><path d="M37 64l11 18 11-18" stroke="#35506b" stroke-width="2" fill="none"/><rect x="41" y="80" width="14" height="15" rx="2" fill="#fff"/><path d="M44 85h8M44 89h5" stroke="#35506b" stroke-width="1.600"/>`
}
const portrait=r=>`<svg class="av" viewBox="0 0 96 96" aria-hidden="true"><rect width="96" height="96" fill="var(--av)"/>${ART[r]}</svg>`


function roles9(){
 const ranks=['guest','viewer','member','manager','admin','owner']
 return '<h2 style="margin-block:1.6rem .8rem">نقش‌ها</h2><div class="roles9">'+Object.entries(ROLES).map(([k,title])=>{
 const rank=ranks.indexOf(k),invite=manage&&k!=='owner'&&(k!=='admin'||me.role==='owner')
 return `<article><div class="line">${portrait(k)}<div><b>${title}</b><small>${num(people.filter(p=>p.role===k&&p.active&&!p.pending).length)} عضو فعال</small></div></div><p>${RIGHTS[k]}</p><details name="roles9"><summary>سطح دسترسی</summary>${['دیدن کارهای خود','دیدن محتوای مجاز تیم','ساخت و ویرایش','حذف محتوا','مدیریت اعضا','تعیین مدیر و اتصال بات'].map((l,i)=>`<div class="row"><span>${l}</span><b>${rank>=i?'دارد':'ندارد'}</b></div>`).join('')}</details>${invite?btn('invite9:'+k,'دعوت '+title,'plus','line-btn'):''}</article>`
 }).join('')+'</div>'
}
function time9(scope){
 const input=scope.querySelector('input[type=time]')
 if(!input||input.hidden)return
 const b=document.createElement('button')
 const time=v=>v?v.replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[+d]):'انتخاب ساعت'
 b.type='button';b.className='time9';b.disabled=input.disabled;b.setAttribute('aria-haspopup','dialog')
 b.innerHTML=icon('clock')+'<bdi>'+time(input.value)+'</bdi>'
 input.hidden=true;input.after(b)
 b.onclick=e=>{
 e.preventDefault()
 const box=$('#pop'),[h,m]=(input.value||'09:00').split(':')
 const values=(n,v)=>Array.from({length:n},(_,i)=>`<option value="${String(i).padStart(2,'0')}" ${i===+v?'selected':''}>${time(String(i).padStart(2,'0'))}</option>`).join('')
 box.setAttribute('aria-label','ساعت یادآوری')
 box.innerHTML=`<div class="clock9"><div class="row"><strong>ساعت یادآوری</strong><small>به وقت تهران</small></div><div class="line" dir="ltr"><select aria-label="ساعت">${values(24,h)}</select><b>:</b><select aria-label="دقیقه">${values(60,m)}</select></div><div class="row time-presets" aria-label="ساعت‌های پیشنهادی">${['09:00','12:00','16:00','20:00'].map(t=>`<button type="button" data-at="${t}" aria-pressed="false">${time(t)}</button>`).join('')}</div><div class="row"><button type="button" data-reset>${input.required?'انصراف':'پاک کردن'}</button><button type="button" class="primary" data-save>تأیید ساعت</button></div></div>`
 const [hour,min]=box.querySelectorAll('select')
 function center(){box.querySelectorAll('[data-at]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.at===hour.value+':'+min.value)))}
 hour.onchange=min.onchange=center
 box.onclick=ev=>{
 const el=ev.target.closest('button')
 if(!el)return
 if(el.dataset.at){[hour.value,min.value]=el.dataset.at.split(':');center();return}
 box.close()
 if(!input.isConnected||input.required&&el.hasAttribute('data-reset'))return
 input.value=el.hasAttribute('data-save')?hour.value+':'+min.value:''
 input.dispatchEvent(new Event('change',{bubbles:true}))
 b.querySelector('bdi').textContent=time(input.value)
 }
 align8(b,box);center()
 }
}

function headerDisk(){return head('فضای ذخیره‌سازی','سرور سیمبا',btn('go:disk','تازه‌سازی','refresh','line-btn'))+'<div class="ds" aria-live="polite">در حال دریافت اطلاعات…</div>'}
async function drawDisk(v){
 const el=v.querySelector('.ds')
 try{
 const d=await api('/disk-summary')
 if(!el.isConnected)return
 const fmt=n=>n==null?'—':Number(n).toLocaleString('fa-IR',{maximumFractionDigits:2}),pct=n=>fmt(n*100)+'٪',bytes=n=>{if(n==null)return 'نامشخص';const i=Math.min(4,Math.max(0,Math.floor(Math.log(Math.abs(n)||1)/Math.log(1024))));return '<bdi dir="ltr">'+fmt(n/1024**i)+' '+['B','KiB','MiB','GiB','TiB'][i]+'</bdi>'},dt=t=>t?new Date(t*1000).toLocaleString('fa-IR',{timeZone:'Asia/Tehran',dateStyle:'short',timeStyle:'short'}):'—'
 const parts=[['مصرف‌شده',d.used,'var(--accent)'],['رزرو',d.reserved,'#d59b46'],['قابل استفاده',d.available,'#29a687']]
 const table=(labels,rows)=>'<div class="dswrap"><table><thead><tr>'+labels.map(x=>'<th scope="col">'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'+(rows.length?'':'<p>داده‌ای ثبت نشده است.</p>')+'</div>'
 const title=(t,body)=>'<h3>'+t+'</h3>'+body
 const levels={normal:'عادی',notice:'نیازمند توجه',warning:'هشدار',critical:'بحرانی',emergency:'اضطراری'}
 const ratio=d.used/(d.used+d.available),log=d.logical||{},users=log.users||[],projects=log.projects||[],files=log.files_by_kind||[]
 const alertLabels={disk:'فضای دیسک',inode:'تعداد inode',inventory:'نمونه‌برداری تفصیلی',free:'حداقل فضای آزاد',spike:'رشد ناگهانی',forecast:'پیش‌بینی اتمام فضا',backup:'پشتیبان‌گیری',backup_integrity:'اعتبارسنجی پشتیبان'}
 const alertRows=(d.alerts||[]).filter(a=>a.active).map(a=>[esc(alertLabels[a.code]||a.code),esc(levels[a.severity]||a.severity),dt(a.changed),a.acknowledged?'تأیید شده':a.snooze>Date.now()/1000?'تعویق': '<button type="button" class="line-btn dsalert" data-code="'+esc(a.code)+'" data-op="ack">تأیید مشاهده</button> <button type="button" class="line-btn dsalert" data-code="'+esc(a.code)+'" data-op="snooze">تعویق ۲۴ ساعت</button>'])
 const userRows=us=>us.map(u=>[esc(u.name),esc(u.role),u.active?'فعال':'غیرفعال',fmt(u.docs),bytes(u.doc_bytes),fmt(u.files),bytes(u.file_bytes),dt(u.latest)])
 const projectRows=ps=>ps.map(p=>[esc(p.name),fmt(p.items),bytes(p.entity_bytes),bytes(p.doc_bytes),bytes(p.sheet_bytes),fmt(p.files),bytes(p.file_bytes),bytes(p.max_file)])
 const physical=d.inventory_available?table(['بخش','اندازه'],[['دیتابیس PostgreSQL',bytes(d.database)],['سورس و وابستگی‌ها',bytes(d.app)],['پشتیبان‌ها',bytes(d.backup)],['ابزارها و نسخه‌های کاری',bytes(d.tools)],['محیط‌های آزمایشی شناسایی‌شده',bytes(d.stage_bytes)]]) : '<p class="dswarn">نمونه تفصیلی معتبر در دسترس نیست؛ مقدار فعلی دیسک و دیتابیس مستقل و معتبرند.</p>'+table(['بخش','اندازه'],[['دیتابیس PostgreSQL',bytes(d.database)]])
 const trend=d.trend||[],chart='<div class="ds-trend" role="list" aria-label="نمونه روزانه">'+trend.slice(-30).map(s=>'<div class="ds-trend-day" role="listitem" title="'+esc(dt(s.ts))+'"><i style="height:'+Math.max(1,Math.min(100,s.used/s.total*100))+'%"></i><span>'+fmt(new Date(s.ts*1000).getDate())+'</span></div>').join('')+'</div>'
 const forecast=table(['بازه','رشد خالص روزانه','زمان تا '+fmt(d.thresholds?.critical??90)+'٪'],(d.forecasts||[]).map(x=>[fmt(x.days)+' روز',x.daily==null?'داده کافی نیست':bytes(x.daily),x.remaining!=null?fmt(x.remaining)+' روز':x.reason==='no_growth'?'رشد مثبت ندارد':'—']))
 const overview='<section class="ds-hero"><div class="dslabel"><strong>'+bytes(d.available)+' آزاد از '+bytes(d.total)+'</strong><span class="ds-health">'+pct(ratio)+' مصرف قابل تخصیص · '+levels[d.health]+'</span></div><div class="dsmeter" role="img" aria-label="مصرف، رزرو و فضای آزاد">'+parts.map(([k,n,c])=>'<i style="width:'+n/d.total*100+'%;background:'+c+'"></i>').join('')+'</div><div class="dslabel">'+parts.map(([k,n,c])=>'<span><i style="background:'+c+'"></i>'+k+' '+bytes(n)+'</span>').join('')+'</div><p>مصرف inode '+pct(1-d.ifree/d.inodes)+' · اندازه‌گیری زنده: '+dt(d.ts)+'</p><p>تحلیل تفصیلی: '+dt(d.detail_ts)+' · آخرین نمونه تاریخی: '+dt(d.sample_ts)+(d.stale?' · قدیمی یا ثبت نشده':'')+'</p></section>'+
 title('مصرف فیزیکی',physical)+'<p>مصرف منطقی و جزئیات جدول‌ها در حجم دیتابیس لحاظ شده‌اند؛ دوباره با مصرف دیسک جمع نمی‌شوند. ارقام ذخیره شده بلوک‌ها با اندازه خام یکسان نیستند.</p>'+
 title('روند روزانه',trend.length<2?'<p>برای نمودار روند نمونه کافی نیست.</p>':chart)+forecast+
 title('رشد مصرف',table(['بازه','دیسک','دیتابیس'],(d.growth||[]).map(x=>[fmt(x.days)+' روز',bytes(x.used),bytes(x.database)])))+title('هشدارهای فعال',table(['موضوع','شدت','زمان','عملیات'],alertRows))+
 title('پنج کاربر پرمصرف',table(['نام','نقش','حساب','اسناد','بلوک‌های ذخیره‌شده','فایل','اندازه خام','آخرین بارگذاری'],userRows(users.slice(0,5))))+
 title('پنج پروژه پرمصرف',table(['پروژه','اقلام','داده پایه','بلوک سند','داده کاربرگ','فایل','اندازه خام فایل','بزرگ‌ترین'],projectRows(projects.slice(0,5))))
 const backupStatus={verified:'تأیید checksum',mismatch:'عدم تطابق',unknown:'نامشخص',success:'موفق',failed:'ناموفق'}
 const bjob=d.backup_service||{}
 const backupView=d.inventory_available?'<p>'+fmt(d.count)+' مجموعه شناسایی‌شده · اعتبارسنجی آخرین مجموعه‌ها با بودجه محدود؛ سایر موارد نامشخص</p><p>وضعیت آخرین اجرای سرویس پشتیبان: '+esc(backupStatus[bjob.status]||'نامشخص')+' · '+dt(bjob.completed_at)+'</p><p>برآورد حداقل حجم payload بعدی بر اساس آخرین مجموعه‌های اعتبارسنجی‌شده: '+bytes(d.backup_estimate)+'؛ سربار ذخیره‌سازی جدا است.</p>'+table(['زمان','اندازه','اعتبارسنجی','زمان بررسی','بازیابی آزموده','زمان بازیابی'],(d.copies||[]).map(c=>[dt(c.time),bytes(c.bytes),esc(backupStatus[c.validation]||'نامشخص'),dt(c.checked_at),c.restore_status==='verified'?'تأیید شده':'نامشخص',dt(c.restored_at)])):'<p>نمونه پشتیبان معتبر نیست.</p>'
 const tabs=[['overview','نمای کلی',overview.replace('</section>','<div class="uxHealth"><span>آخرین پشتیبان · '+esc(backupStatus[bjob.status]||'نامشخص')+'</span><span>هشدارهای فعال · '+fmt(alertRows.length)+'</span></div></section>')],['modules','مصرف ماژول‌ها',physical+title('فایل‌های دیتابیس (جدا از حجم فیزیکی جمع نشود)',table(['منبع','تعداد','خام','ذخیره‌شده'],files.map(f=>[esc(f.kind),fmt(f.files),bytes(f.bytes),bytes(f.stored)])))],['users','کاربران',table(['نام','نقش','حساب','اسناد','بلوک ذخیره شده','فایل','اندازه خام','آخرین بارگذاری'],userRows(users))+'<p>انتساب فایل به بارگذار، اسناد به ایجادکننده ثبت‌شده؛ کاربر مشاهده‌کننده سهم مصرف ندارد. مالک دارایی‌های قدیمی نامشخص است.</p>'],['projects','پروژه‌ها',table(['پروژه','اقلام','داده پایه','بلوک سند','داده کاربرگ (زیرمجموعه داده پایه)','فایل','اندازه خام فایل','بزرگ‌ترین'],projectRows(projects))],['files','اسناد و پیوست‌ها','<div class="ds-file-list" aria-live="polite">در حال دریافت…</div>'],['database','دیتابیس',table(['جدول','حجم کل','ایندکس','Heap','TOAST','ردیف تقریبی','آخرین نگهداری'],d.tables.map(t=>['<bdi>'+esc(t.relname)+'</bdi>',bytes(t.bytes),bytes(t.idx),bytes(t.heap),bytes(t.toast),fmt(t.rows),dt(t.maintained)]))],['backups','پشتیبان‌ها',backupView],['quota','سهمیه‌ها','<div class="ds-quota" aria-live="polite">در حال دریافت…</div>'],['review','فایل‌های قابل بررسی','<div class="ds-review-list" aria-live="polite">در حال اسکن مشخصات…</div><div class="ds-managed-list" aria-live="polite">در حال بررسی محدوده آزمایشی…</div>'],['alerts','هشدارها',table(['موضوع','شدت','زمان','عملیات'],alertRows)+'<div class="ds-notify" aria-live="polite">در حال دریافت تنظیمات…</div>'],['history','تاریخچه','<p>نمونه‌های ثبت‌شده، حداکثر ۳۰ روز</p>'+chart+title('عملیات مدیریتی اخیر',table(['شناسه عامل','زمان','عملیات','هدف','نتیجه'],(d.operations||[]).map(x=>[fmt(x.actor),dt(x.ts),esc(x.action),esc(x.target),esc(x.result)])))]]
 el.innerHTML='<div class="ds-tabs" role="tablist">'+tabs.map(([k,t],i)=>'<button type="button" class="line-btn" role="tab" aria-selected="'+(!i)+'" data-key="'+k+'">'+t+'</button>').join('')+'</div><div class="ds-body" role="tabpanel"></div>'
 const body=el.querySelector('.ds-body')
 let selected='overview'
 async function loadFiles(page=1){
  const box=body.querySelector('.ds-file-list');if(!box)return
  try{
   const f=await api('/disk-files?page='+page)
   if(!box.isConnected)return
   box.innerHTML=table(['نام','نوع','خام','ذخیره شده','بارگذار شناسه','پروژه شناسه','موجودیت شناسه','تاریخ','وضعیت'],f.rows.map(r=>[esc(r.name||'دارایی سند'),esc(r.mime),bytes(r.bytes),bytes(r.stored),fmt(r.owner),esc(r.project||'—'),esc(r.entity),dt(r.created),esc(r.state)]))+
    '<div class="dslabel"><span>'+fmt(f.total)+' مورد</span><button type="button" class="line-btn" data-page="'+(page-1)+'" '+(page<=1?'disabled':'')+'>قبلی</button><button type="button" class="line-btn" data-page="'+(page+1)+'" '+(page*f.page_size>=f.total?'disabled':'')+'>بعدی</button></div>'
  }catch{box.textContent='دریافت مشخصات فایل ناموفق بود.'}
 }
 async function loadReview(){
 const box=body.querySelector('.ds-review-list');if(!box)return
 try{const r=await api('/disk-review');if(!box.isConnected)return
 box.innerHTML=title('فایل‌های نگهداری شده یا مشابه',table(['نام','اندازه خام','دلیل','وضعیت'],r.task.map(x=>[esc(x.name),bytes(x.bytes),x.reason==='retained'?'نسخه نگهداری شده':x.reason==='verified_duplicate_review'?'محتوای بایتی یکسان؛ نیازمند بررسی':'هش ثبت شده مشابه؛ نیازمند بررسی','غیرقابل حذف'])))+title('دارایی‌های نسخه اسناد',table(['شناسه سند','اندازه خام','ارجاع تاریخی','وضعیت'],r.docs.map(x=>[esc(x.doc),bytes(x.bytes),fmt(x.refs),'نگهداری؛ حذف غیرفعال'])))+'<p>برآورد فضای آزادشده قابل اعتماد نیست. هیچ انتخاب عملیاتی یا تأیید حذف در این نسخه وجود ندارد.</p>'
 }catch{box.textContent='بررسی مشخصات ناموفق بود.'}
 }
 async function loadQuota(){
  const box=body.querySelector('.ds-quota');if(!box)return
  try{
   const r=await api('/disk-quota');if(!box.isConnected)return
   const scopes=[['workspace','مجموع پیوست کار و کاربرگ'],...users.map(u=>['user:'+u.id,u.name+(u.active?'':' (غیرفعال)')])]
   box.innerHTML='<p><strong>دامنه سهمیه: فقط حجم خام فایل‌های پیوست کار و کاربرگ</strong></p><p>سند، صدا، نسخه‌های پشتیبان، فضای سیستم و سهمیه پروژه/گروه در این دامنه نیستند. فایل حذف منطقی‌شده که هنوز نگهداری می‌شود در مصرف باقی می‌ماند. حد نرم هشدار است، حد سخت فقط افزایش حجم همین دو نوع را متوقف می‌کند.</p><div class="dslabel"><strong>مصرف مجموع '+bytes(r.workspace_used)+'</strong><span>سهمیه پیش‌فرض ندارد</span></div>'+
    table(['دامنه','مصرف فعلی','نرم','سخت','وضعیت'],r.policies.map(p=>[esc((scopes.find(x=>x[0]===p.scope)||[p.scope,p.scope])[1]),bytes(p.used_bytes),p.soft_bytes==null?'غیرفعال':bytes(p.soft_bytes),p.hard_bytes==null?'غیرفعال':bytes(p.hard_bytes),p.warning?'هشدار نرم':p.soft_bytes==null&&p.hard_bytes==null?'غیرفعال':'فعال']))+
    '<form class="ds-policy-form"><label>دامنه<select name="scope">'+scopes.map(([k,t])=>'<option value="'+esc(k)+'">'+esc(t)+'</option>').join('')+'</select></label><p class="ds-scope-used"></p><label>حد نرم (MiB)<input dir="ltr" type="number" step="any" min="0" name="soft" placeholder="بدون محدودیت"></label><label>حد سخت (MiB)<input dir="ltr" type="number" step="any" min="0" name="hard" placeholder="بدون محدودیت"></label><p>خالی گذاشتن هر حد یعنی غیرفعال کردن آن.</p><button class="primary" type="submit">بررسی و ثبت سهمیه</button><p class="error" role="alert"></p></form>'
   const f=box.querySelector('form'),scope=f.elements.scope,soft=f.elements.soft,hard=f.elements.hard,err=f.querySelector('.error')
   function current(){return r.policies.find(p=>p.scope===scope.value)}
   function fill(){
    const p=current(),n=scope.value==='workspace'?r.workspace_used:(r.usage_by_user||[]).find(x=>'user:'+x.owner===scope.value)?.bytes||0
    f.querySelector('.ds-scope-used').innerHTML='مصرف فعلی این دامنه: '+bytes(n)
    soft.value=p?.soft_bytes==null?'':p.soft_bytes/1048576;hard.value=p?.hard_bytes==null?'':p.hard_bytes/1048576;err.textContent=''
   }
   scope.onchange=fill;fill()
   f.onsubmit=async e=>{e.preventDefault();err.textContent=''
    const val=x=>x.value.trim()===''?null:Math.round(Number(x.value)*1048576)
    const s=val(soft),h=val(hard),key=scope.value,p=current(),label=scope.selectedOptions[0].textContent
    if([s,h].some(n=>n!=null&&(!Number.isSafeInteger(n)||n<0||n>1e15))||s!=null&&h!=null&&s>h){err.textContent='مقادیر معتبر و حد نرم حداکثر برابر حد سخت باشد.';return}
    const human=n=>n==null?'غیرفعال':fmt(n/1048576)+' MiB'
    if(!await ask('سهمیه '+label+'، نرم '+human(s)+' و سخت '+human(h)+' ثبت شود؟ این سیاست فقط پیوست کار و کاربرگ را محدود می‌کند.','تأیید سهمیه',false))return
    const button=f.querySelector('button');button.disabled=true
    try{await api('/disk-quota',{scope:key,soft_bytes:s,hard_bytes:h,expected_rev:p?.revision||0,confirmed:true});loadQuota()}catch(e){err.textContent=e.message||'ثبت سهمیه ناموفق بود.';button.disabled=false}
   }
  }catch{box.textContent='دریافت سهمیه‌ها ناموفق بود.'}
 }
 async function loadManaged(){
  const box=body.querySelector('.ds-managed-list');if(!box)return
  try{
   const r=await api('/disk-cleanup');if(!box.isConnected)return
   box.innerHTML='<h3>قرنطینه قابل بازیابی</h3><p>فقط فایل آزمایشیِ ثبت‌شده در محدوده اختصاصی. اسناد، پیوست‌ها، پشتیبان‌ها، فایل‌های سیستم و سایر داده‌های کاربر قابل انتخاب نیستند. انتقال به قرنطینه فضای فیزیکی آزاد نمی‌کند.</p>'
   if(!r.enabled){box.innerHTML+='<p>محدوده فایل آزمایشی فعال نشده است؛ عملیات مجاز نیست.</p>';return}
   box.innerHTML+=table(['شناسه آزمایشی','اندازه','ارجاع','وضعیت','عملیات'],r.rows.map(x=>['<bdi>'+esc(x.id)+'</bdi>',bytes(x.size_bytes),fmt(x.refs),x.pending_plan?'عملیات در انتظار تکمیل':x.state==='quarantine'?'قرنطینه':'فعال',x.refs? 'دارای وابستگی': '<button type="button" class="line-btn ds-managed-action" data-id="'+esc(x.id)+'">'+(x.pending_plan?'ادامه تأییدشده':x.state==='quarantine'?'بررسی بازیابی':'بررسی قرنطینه')+'</button>']))
   box.onclick=async e=>{
    const b=e.target.closest('.ds-managed-action');if(!b)return
    const row=r.rows.find(x=>x.id===b.dataset.id);if(!row)return
    b.disabled=true
    try{
     const operation=row.pending_operation||(row.state==='quarantine'?'restore':'quarantine')
     let p=row.pending_plan?{plan:row.pending_plan,bytes:row.size_bytes,refs:row.refs}:await api('/disk-cleanup',{op:'plan',item:row.id,operation,expected_rev:row.revision})
     const name=operation==='restore'?'بازیابی':'قرنطینه',size=fmt(p.bytes/1048576)+' MiB'
     if(!await ask(name+' فایل آزمایشی با حجم '+size+' و '+fmt(p.refs)+' ارجاع؟ فایل حذف نمی‌شود و فضای دیسک آزاد نخواهد شد.','تأیید '+name,false)){b.disabled=false;return}
     await api('/disk-cleanup',{op:'confirm',plan:p.plan,confirmed:true});loadManaged()
    }catch(e){b.disabled=false;toast(e.message||'عملیات انجام نشد.',null,true)}
   }
  }catch{box.textContent='بررسی محدوده آزمایشی ناموفق بود.'}
 }
 async function loadNotify(){
  const box=body.querySelector('.ds-notify');if(!box)return
  try{
   const r=await api('/disk-notify');if(!box.isConnected)return
   const cLabels={app:'مرکز اعلان',bale:'بله خصوصی',push:'PWA گوشی',desktop:'مرورگر دسکتاپ'}
   const v=r.thresholds
   const labels={notice:'اطلاع (%)',warning:'هشدار (%)',critical:'بحرانی (%)',emergency:'اضطراری (%)',min_free:'حداقل فضای آزاد (MiB)',inode_free:'حداقل inode آزاد (%)',spike_bytes:'رشد ناگهانی هر نمونه (MiB)',forecast_days:'هشدار پیش‌بینی (روز)'}
   box.innerHTML='<h3>تنظیم هشدارهای مدیریتی</h3><p>پیش‌فرض ارسال به هیچ کانالی فعال نیست. فقط با انتخاب و تأیید شما، هنگام تغییر وضعیت یا بازگشت به عادی اعلان جدید ثبت می‌شود. برای بله و PWA اتصال معتبر لازم است؛ زمان سکوت تنظیمات اعلان رعایت می‌شود.</p><form class="ds-policy-form ds-notify-form"><fieldset><legend>کانال‌های دریافت</legend>'+Object.entries(cLabels).map(([k,t])=>'<label class="ds-check"><input type="checkbox" name="'+k+'" '+(r.channels.includes(k)?'checked':'')+'>'+t+'</label>').join('')+'</fieldset>'+
    Object.entries(labels).map(([k,t])=>'<label>'+t+'<input type="number" dir="ltr" name="'+k+'" min="0" step="'+(['min_free','spike_bytes'].includes(k)?'any':'1')+'" value="'+(k==='min_free'||k==='spike_bytes'?v[k]/1048576:v[k])+'"></label>').join('')+
    '<p>صفر در حداقل فضای آزاد، inode، رشد ناگهانی یا پیش‌بینی یعنی غیرفعال‌کردن همان هشدار. آستانه‌های درصدی باید صعودی باشند.</p><button class="primary" type="submit">بررسی و ثبت تنظیمات</button><p class="error" role="alert"></p></form>'
   const f=box.querySelector('form'),err=f.querySelector('.error')
   f.onsubmit=async e=>{e.preventDefault();err.textContent=''
    const channels=Object.keys(cLabels).filter(k=>f.elements[k].checked),thresholds={}
    for(const k of Object.keys(labels)){const x=f.elements[k].value;if(x===''){err.textContent='همه آستانه‌ها را مشخص کنید.';return}thresholds[k]=['min_free','spike_bytes'].includes(k)?Math.round(Number(x)*1048576):Number(x)}
    const val=Object.values(thresholds)
    if(val.some(x=>!Number.isSafeInteger(x)||x<0)||!(1<=thresholds.notice&&thresholds.notice<thresholds.warning&&thresholds.warning<thresholds.critical&&thresholds.critical<thresholds.emergency&&thresholds.emergency<=100)||thresholds.inode_free>100||thresholds.forecast_days>365||thresholds.min_free>1e15||thresholds.spike_bytes>1e15){err.textContent='آستانه‌ها معتبر نیستند.';return}
    if(!await ask('تنظیم آستانه‌ها و کانال‌های '+(channels.length?channels.map(k=>cLabels[k]).join('، '):'هیچ کانال')+' برای انتقال وضعیت‌های آینده ثبت شود؟','تأیید تنظیمات',false))return
    const button=f.querySelector('button');button.disabled=true
    try{await api('/disk-notify',{channels,thresholds,expected_pref_rev:r.pref_revision,expected_threshold_rev:r.threshold_revision,confirmed:true});loadNotify()}catch(e){button.disabled=false;err.textContent=e.message||'ثبت تنظیمات ناموفق بود.'}
   }
  }catch{box.textContent='دریافت تنظیمات هشدار ناموفق بود.'}
 }
 function choose(k){selected=k;el.querySelectorAll('[role=tab]').forEach(b=>b.setAttribute('aria-selected',b.dataset.key===k));body.innerHTML=tabs.find(x=>x[0]===k)[2];if(k==='files')loadFiles();if(k==='review'){loadReview();loadManaged()}if(k==='quota')loadQuota();if(k==='alerts')loadNotify()}
 el.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.key)choose(b.dataset.key);else if(b.dataset.page&&!b.disabled)loadFiles(Number(b.dataset.page));else if(b.classList.contains('dsalert')){b.disabled=true;try{await api('/disk-alert',{code:b.dataset.code,op:b.dataset.op});drawDisk(v)}catch{toast('ثبت وضعیت هشدار ناموفق بود.');b.disabled=false}}})
 choose(selected)
 }catch(e){el.textContent='دریافت وضعیت دیسک ناموفق بود. '+e.message}
}

async function openAlert(id,refresh=false){
 if(refresh){
  if(modal.open||S.peek||page==='docs')return toast('اعلان تازه‌ای دارید.')
  try{await pull();feed=chatFeed(await api('/feed'))}catch{return toast('دریافت اعلان ممکن نشد.',null,true)}
 }
 if(!me||modal.open||S.peek)return
 const target=feed.notes?.find(n=>String(n.id)===String(id))?.task
 if(target&&task(target)){openPeek(target,{mode:'modal'})}
 else {go('alerts');const note=feed.notes.find(n=>String(n.id)===String(id));if(note?.notification_id&&note.event_type==='release')window.SimbaNotifications?.openEvent(note.notification_id)}
}
window.SimbaOpenNotificationTask=id=>{if(!task(id)){toast('این کار دیگر در دسترس نیست.');return false}openPeek(id,{mode:'modal'});return true};
window.SimbaRefreshNotifications=async()=>{await poll();render()};
function clockField(key,value='',disabled=false){
 return `<input type="hidden" ${key==='remind'?'data-f="remind"':'name="'+key+'"'} value="${esc(value||'')}"><button class="sim-time line-btn ux-picker-trigger" type="button" aria-haspopup="dialog" ${disabled?'disabled':''}>${icon('clock')}<span>${value?digits(value):'انتخاب ساعت'}</span></button>`
}
function openSimClock(button,input,clearable=true,onChange=null){
 if(!button||button.disabled||!input)return
 const dlg=document.createElement('dialog')
 dlg.className='sim-clock ux-picker-pop'
 dlg.setAttribute('aria-label','ساعت یادآوری به وقت تهران')
 const pad=i=>String(i).padStart(2,'0')
 const list=(text,n)=>'<label>'+text+'<select aria-label="'+text+'">'+Array.from({length:n},(_,i)=>'<option value="'+pad(i)+'">'+digits(pad(i))+'</option>').join('')+'</select></label>'
 dlg.innerHTML='<header>ساعت تهران · ۲۴ ساعته<button type="button" aria-label="بستن">'+(window.SimbaIcons?.render('x',{"size":16})||'×')+'</button></header><section dir="ltr">'+list('ساعت',24)+'<b>:</b>'+list('دقیقه',60)+'</section><div>'+['08:00','09:00','12:00','16:30'].map(t=>'<button type="button" dir="ltr" data-hour="'+t+'">'+digits(t)+'</button>').join('')+'</div><footer><button type="button" class="primary">تأیید ساعت</button>'+(clearable?'<button type="button">پاک کردن</button>':'')+'</footer>'
 const [h,m]=dlg.querySelectorAll('select')
 function set(v){[h.value,m.value]=v.split(':')}
 set(input.value||'09:00')
 dlg.onclick=event=>{
  if(event.target===dlg){dlg.close();return}
  const b=event.target.closest('button')
  if(!b)return
  if(b.dataset.hour)return set(b.dataset.hour)
  dlg.close()
  if(!b.closest('footer')||!input.isConnected)return
  input.value=b.classList.contains('primary')?h.value+':'+m.value:''
  if(onChange)onChange(input.value);else button.innerHTML=icon('clock')+'<span>'+esc(digits(input.value||'انتخاب ساعت'))+'</span>'
  input.dispatchEvent(new Event('input',{bubbles:true}))
  input.dispatchEvent(new Event('change',{bubbles:true}))
 }
 dlg.addEventListener('close',()=>dlg.remove(),{once:true})
 document.body.append(dlg);align8(button,dlg);h.focus({preventScroll:true})
}
document.addEventListener('click',e=>{
 const button=e.target.closest('.sim-time')
 if(!button||button.disabled)return
 e.preventDefault()
 const input=button.previousElementSibling;openSimClock(button,input,input?.name!=='time')
})

document.addEventListener('toggle',e=>{if(e.target.dataset?.uxState==='showCrew')S.showCrew=e.target.open},true)
document.addEventListener('click',e=>{document.querySelectorAll('.uxDanger[open]').forEach(x=>{if(!x.contains(e.target)||e.target.closest('button'))x.open=false})},true)
document.addEventListener('keydown',e=>{if(e.key==='Escape'){const menu=document.querySelector('.uxDanger[open]');if(menu){e.preventDefault();e.stopImmediatePropagation();menu.open=false;menu.querySelector('summary').focus()}}},true)

document.addEventListener('click',ev=>{
 const note=ev.target.closest('[data-ux-note]');if(!note||ev.target.closest('button,a,input')||getSelection()?.toString())return
 note.querySelector('[data-act^="opennote:"],[data-act^="notedetail:"]')?.click()
})

document.addEventListener('click',e=>document.querySelectorAll('.ux-view-menu[open],.cl-menu[open],.ux-page-menu[open],.wb-tool-menu[open]').forEach(x=>{if(!x.contains(e.target))x.open=false}),true)
document.addEventListener('keydown',e=>{if(e.key==='Escape'){const menu=document.querySelector('.ux-view-menu[open],.cl-menu[open],.ux-page-menu[open],.wb-tool-menu[open]');if(menu&&!document.querySelector('dialog[open]')){menu.open=false;menu.querySelector('summary')?.focus();e.preventDefault();e.stopImmediatePropagation()}}},true)
