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
 download:'<path d="M12 15V3M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5"/>',exit:'<path d="m16 17 5-5-5-5M21 12H9M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>',
 up:'<path d="m5 12 7-7 7 7M12 19V5"/>',down:'<path d="m19 12-7 7-7-7M12 5v14"/>'
}
const icon=n=>ICON[n]?`<svg viewBox="0 0 24 24" aria-hidden="true">${ICON[n]}</svg>`:''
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
const choiceLabel=s=>s.getAttribute('aria-label')||choiceNames[s.id]||choiceNames[s.name]||choiceNames[s.dataset.f]||s.closest('label')?.firstElementChild?.textContent?.trim()||'انتخاب'
function choiceMatch8(text,q){if(!q.trim())return true;if(window.SimbaSearch)return window.SimbaSearch.matches(text,q);const norm=x=>String(x).replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[\u064B-\u065F\u0670]/g,'').replace(/[\u200c\s]+/g,' ').toLowerCase().trim();return norm(text).includes(norm(q))}
function choiceButton8(b,s){const label=choiceLabel(s),v=s.selectedOptions[0]?.textContent?.trim()||'انتخاب';b.setAttribute('aria-label',label+'، '+v);b.innerHTML=(['uid','taskuid'].includes(s.dataset.f||s.name)&&s.value?'<b>'+esc(v[0])+'</b>':'')+'<span>'+esc(v)+'</span><i></i>';b.disabled=s.disabled}
function searchChoice8(b,s){
 const box=$('#pop');if(!box||s.disabled||!s.isConnected)return;if(box.open)box.close();
 const label=choiceLabel(s),options=Array.from(s.options);box.classList.add('list8');box.setAttribute('aria-label',label);
 box.innerHTML='<input type="search" aria-label="جست‌وجوی '+esc(label)+'" placeholder="جست‌وجوی '+esc(label)+'…" autocomplete="off"><div role="listbox" aria-label="'+esc(label)+'"></div>';
 const input=box.firstElementChild,list=box.lastElementChild;
 function paint(){const visible=options.filter(o=>!o.disabled&&choiceMatch8(o.textContent,input.value));list.innerHTML=visible.map(o=>'<button type="button" role="option" aria-selected="'+o.selected+'" data-index="'+o.index+'">'+(['uid','taskuid'].includes(s.dataset.f||s.name)&&o.value?'<b>'+esc(o.textContent.trim()[0])+'</b>':'')+'<span>'+esc(o.textContent)+'</span>'+(o.selected?icon('check'):'')+'</button>').join('')||'<small>موردی پیدا نشد</small>'}
 input.oninput=paint;paint();
 box.onclick=e=>{const item=e.target.closest('[data-index]');if(!item){if(e.target===box)box.close();return}const index=+item.dataset.index;box.close();if(!s.isConnected||s.disabled||s.selectedIndex===index)return;s.selectedIndex=index;choiceButton8(b,s);s.dispatchEvent(new Event('input',{bubbles:true}));if(s.isConnected)s.dispatchEvent(new Event('change',{bubbles:true}))};
 box.onkeydown=e=>{const a=[...list.querySelectorAll('button')],i=a.indexOf(e.target);if(e.key==='Enter'&&i<0){e.preventDefault();a[0]?.click()}if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();(a[i+(e.key==='ArrowDown'?1:-1)]||input).focus()}};
 box.addEventListener('close',()=>setTimeout(()=>{if(b.isConnected)b.focus({preventScroll:true});else if(b.id)document.getElementById(b.id)?.focus({preventScroll:true})},0),{once:true});
 align8(b,box);input.focus({preventScroll:true})
}
function enhanceChoice8(scope,selector){if(!scope)return;for(const s of scope.querySelectorAll(selector)){if(s.multiple||!s.options.length||s.required&&!s.value)continue;let b=s.nextElementSibling;if(!b?.classList.contains('choose8')){b=document.createElement('button');b.type='button';b.className='choose8 line-btn';b.setAttribute('aria-haspopup','dialog');if(s.id)b.id='choice8-'+s.id;s.hidden=true;s.after(b);b.onclick=()=>searchChoice8(b,s);s.addEventListener('change',()=>choiceButton8(b,s))}choiceButton8(b,s)}}
const hue=s=>[...String(s)].reduce((a,c)=>(a*31+c.charCodeAt(0))%360,7)
const avatar=(n,id)=>{const p=id==null?null:(me?.id==id?me:people.find(x=>x.id==id)),v=p?.avatar;return `<span class="avatar" style="--h:${hue(n)}" title="${esc(n)}">${v&&/^[a-f0-9]{24}$/.test(v)&&Number.isSafeInteger(+id)?`${esc(n?.trim()[0]||"؟")}<img class="avatar-photo" src="/avatar?id=${+id}&v=${v}" alt="">`:esc(n?.trim()[0]||'؟')}</span>` }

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
const PAGES={disk:['فضای ذخیره‌سازی','disk'],home:['امروز','sun'],projects:['پروژه‌ها','folder'],project:['پروژه','folder'],tasks:['کارها','board'],calendar:['تقویم','calendar'],sheets:['کاربرگ‌ها','table'],docs:['اسناد','doc'],alerts:['صندوق','bell'],chat:['دستیار','chat'],team:['تیم','users'],prefs:['تنظیمات','settings']}
const STATES=['برای انجام','در حال انجام','انجام شده'],LEVELS=['عادی','مهم','فوری']
const TYPES={text:'متن (تشخیص خودکار)',number:'عدد',url:'پیوند'} // فقط همین سه قالب را سرور می‌پذیرد
let me,people=[],projects=[],db,base,rev,write,del,manage,page='home',feed={notes:[],chat:[],pending:[],menu:[]}
let boardOrder='due'
let lastUid=0,pending=[],flushing=false,down=false,later=false,toastTimer,tick=0
const S={project:'',hubId:'',hubMine:false,docProject:'',sheetProject:'',view:'board',quick:'all',owner:'',q:'',day:today(),week:today(),peek:'',sheet:'',sort:{},cell:null,cq:'',rows:200,doc:'',edit:false,note:'all',tab:'look',ctx:{},just:''}
const allowed=k=>PAGES[k]&&(k!=='disk'||manage)&&!(me.role==='guest'&&['projects','project','sheets','docs','team'].includes(k))&&(k!=='project'||!!project(S.hubId))
const find=(d,k,id)=>d[k].find(x=>x.id===id),task=id=>find(db,'tasks',id)
const project=id=>projects.find(p=>String(p.id)===String(id||'')),projectList=()=>[['','بدون پروژه'],...projects.map(p=>[p.id,p.title])]
const projectMatch=(item,filter)=>!filter||String(item?.project||'-')===String(filter)
const preferredProject=kind=>{const id=page==='project'?S.hubId:page===kind?({tasks:S.project,docs:S.docProject,sheets:S.sheetProject})[kind]:'';return project(id)?String(id):''}
const projectFilterOptions=()=>[['','همهٔ پروژه‌ها'],['-','بدون پروژه'],...projects.map(p=>[p.id,p.title])]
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
function openProject(id,push=true){if(!me||me.role==='guest'||!project(id))return;const next=String(id);if(S.hubId!==next)S.hubMine=false;S.hubId=next;go('project',push)}

// گام‌ها در فیلد متنی steps، هر مورد یک خط؛ مورد انجام‌شده با [x] شروع می‌شود
const steps=t=>(t.steps||'').split('\n').filter(l=>l.trim()).map(l=>{const m=l.match(/^\[(x| )\] ?(.*)/);return{t:m?m[2]:l,d:m?.[1]==='x'}})
const packSteps=a=>a.map(c=>(c.d?'[x] ':'')+c.t).join('\n')
const ownerOf=t=>people.find(p=>p.id===t.uid)?.name||t.owner||''
const active=()=>people.filter(p=>p.active)
const late=t=>t.due&&t.due<today()&&t.state!==2
const byDue=(a,b)=>(a.due||'9')<(b.due||'9')?-1:(a.due||'9')>(b.due||'9')?1:b.level-a.level

const systemDark=matchMedia('(prefers-color-scheme: dark)')
function theme(){
 const h=document.documentElement;h.classList.toggle('dark',me.theme==='dark'||me.theme==='system'&&systemDark.matches)
 h.style.setProperty('--font',me.font==='system'?'system-ui':me.font);h.style.fontSize=me.size+'px';h.dataset.accent=me.accent
 $('meta[name=theme-color]').content=getComputedStyle(h).getPropertyValue('--bg').trim()
}
systemDark.onchange=()=>me&&theme()

function toast(text,undo,bad){
 const e=$('#toast');e.className=bad?'bad':'';e.innerHTML=`<span>${esc(text)}</span>${undo?'<button type="button">برگرداندن</button>':''}`
 e.hidden=false;if(undo)$('button',e).onclick=()=>{e.hidden=true;undo()}
 clearTimeout(toastTimer);toastTimer=setTimeout(()=>e.hidden=true,undo||bad?7000:2800)
}
function fail(e){const box=modal.open?$('.error',modal):$('.auth .error');if(box)box.textContent=e.message;else toast(e.message||String(e),null,true)}

/* ========== ارتباط با سرور ========== */
async function api(url,data,method='POST'){
 let r
 try{r=await fetch(url,data===undefined?{}:{method,headers:{'Content-Type':'application/json','If-Match':String(rev)},body:JSON.stringify(data)})}
 catch{throw Object.assign(Error('ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کنید.'),{status:0})}
 if(r.ok)return r.json()
 const text={401:url==='/login'?'نام کاربری یا رمز صحیح نیست.':'نشست شما تمام شده است. دوباره وارد شوید.',403:'مجوز این کار را ندارید یا رمز قبلی اشتباه است.',400:url==='/state'&&projects.some(p=>p.restricted)?'ثبت نشد. در پروژهٔ خصوصی، مسئول باید عضو پروژه باشد و سند یا کاربرگ مرتبط هم در همان پروژه باشد.':'',409:url==='/project'?'پروژه‌ای با این نام وجود دارد.':url==='/team'?'این نام کاربری تکراری است یا عضو در یک پروژهٔ خصوصی کار دارد.':'اطلاعات هم‌زمان تغییر کرد. دوباره تلاش کنید.',410:'این لینک منقضی یا استفاده شده است.',413:'حجم اطلاعات بیش از حد مجاز است.',429:'یک دقیقهٔ دیگر دوباره تلاش کنید.',502:'ارتباط با بله برقرار نشد. توکن ربات را بررسی کنید.'}[r.status]||'ثبت نشد. مقدارهای واردشده را بررسی کنید.'
 if(r.status===401&&url!=='/login'){clearDevice();login(text)}
 throw Object.assign(Error(text),{status:r.status})
}
const rebuild=()=>{db=structuredClone(base);for(const p of pending)p(db)}
async function pull(){
 const d=await api('/state?compact=1');if(me&&me.id===d.me.id&&d.rev<rev)return false
 const fresh=d.rev!==rev;if(lastUid&&lastUid!==d.me.id){pending=[];projectReminderCache.clear();S.hubId='';S.hubMine=false;S.docProject='';S.sheetProject=''}
 lastUid=d.me.id
 ;({me,people,rev}=d);base=d.value;projects=d.projects||[];rebuild()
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
async function flush(){
 if(flushing||!pending.length)return
 flushing=true;let tries=0
 try{
  while(pending.length){
   const next=structuredClone(base)
   try{
    if(pending[0](next)!==false){const r=await api('/state',{...delta(base,next),compact:true},'PUT');base=next;rev=r.rev}
    pending.shift();tries=0
    // قاعدهٔ «ارتقای اولویت» روی سرور اجرا می‌شود؛ نتیجه‌اش را قبل از ذخیرهٔ بعدی می‌گیریم
    if(projects.some(p=>p.promote))try{await pull();render()}catch{}
   }catch(e){
    if(e.status===409&&tries++<5){await pull();render();continue}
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
function chatFeed(f){if(chatPages.uid!==me?.id)chatPages={uid:me?.id,expanded:false,more:false,loading:false,error:false};const recent=chatIds(f.chat||[]);if(chatPages.expanded){const cutoff=recent[0]?.id??Infinity;const older=chatIds(feed.chat||[]).filter(x=>x.id<cutoff&&!x.ephemeral);f.chat=mergeChatRows([...older,...recent])}else chatPages.more=!!f.chat_more;return f}
function chatAnchor(h){if(!h)return null;const top=h.getBoundingClientRect().top,el=[...h.querySelectorAll('[data-msg-id]')].find(x=>x.getBoundingClientRect().bottom>=top);return {id:el?.dataset.msgId,offset:el?el.getBoundingClientRect().top-top:0,top:h.scrollTop,stick:h.scrollHeight-h.scrollTop-h.clientHeight<80}}
function restoreChat(h,a){if(!h||!a)return;if(a.stick){h.scrollTop=h.scrollHeight;return}const el=a.id?h.querySelector('[data-msg-id="'+CSS.escape(a.id)+'"]'):null;if(el)h.scrollTop+=el.getBoundingClientRect().top-h.getBoundingClientRect().top-a.offset;else h.scrollTop=a.top}
async function loadOlderChat(){if(!me||page!=='chat'||!chatPages.more||chatPages.loading)return;const before=chatIds(feed.chat||[])[0]?.id;if(!before)return;const uid=me.id,state=chatPages;state.expanded=true;state.loading=true;state.error=false;live(true);try{const p=await api('/chat-history?before='+encodeURIComponent(before));if(chatPages!==state||me?.id!==uid)return;feed.chat=mergeChatRows([...(p.messages||[]),...feed.chat]);state.more=!!p.has_more}catch(e){state.error=true}finally{state.loading=false;if(chatPages===state&&page==='chat')live(true)}}
function chatHints(){return (Array.isArray(feed.menu)?feed.menu.flat():[]).filter(x=>typeof x==='string').map(x=>btn('say:'+x,esc(x))).join('')}
async function load(){
 await pull();if(await drafts(me.id))await pull()
 theme();remember();feed=chatFeed(await api('/feed'))
 const deepProject=location.hash.match(/^#project=([a-zA-Z0-9_-]{1,64})$/)
 if(deepProject){if(me.role!=='guest'&&project(deepProject[1])){page='project';S.hubId=String(deepProject[1]);S.hubMine=false}else{page=me.role==='guest'?'home':'projects';S.hubId='';history.replaceState(null,'','#'+page)}}
 const deepWorkbook=location.hash.match(/^#workbook=([a-zA-Z0-9_-]{1,64})&row=([a-zA-Z0-9_-]{1,64})$/)
 if(deepWorkbook&&find(db,'sheets',deepWorkbook[1])){page='sheets';S.sheetProject='';S.sheet=deepWorkbook[1];S.record=deepWorkbook[2]}
 const deepDoc=location.hash.match(/^#document=([a-zA-Z0-9_-]{1,64})$/)
 if(deepDoc&&find(db,'docs',deepDoc[1])){page='docs';S.docProject='';S.doc=deepDoc[1]}
 if(!allowed(page))page='home'
 shell();render(true);flush()
 if(/^#alert=[0-9]+$/.test(location.hash))openAlert(location.hash.slice(7))
 const deep=location.hash.match(/^#task=([a-zA-Z0-9_-]{1,64})$/)
 if(deep){if(task(deep[1]))openPeek(deep[1]);else toast('این کار در دسترس نیست.',null,true)}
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
 live();paintNav()
}
let polling8=false
async function refresh8(){
 if(polling8||!me||document.hidden)return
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
function patch(id,ch,msg){
 const t=task(id);if(!t||!write)return
 const old={remind:t.remind||''};for(const k in ch)old[k]=structuredClone(t[k])
 commit(d=>{const x=find(d,'tasks',id);if(!x)return false;const p={...x};Object.assign(x,structuredClone(ch));fix(x,p)},msg,msg&&(()=>patch(id,old,'')))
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
 const invite=location.hash.startsWith('#join=');modal.close();me=null;S.peek=''
 root.innerHTML=`<div class="login"><div class="auth">${brand}<form id="auth" class="stack"><h1>${invite?'رمز حسابتان را بسازید':'ورود به فضای کار'}</h1>${note?`<p class="muted">${esc(note)}</p>`:''}${invite?'':field('نام کاربری','username','','required dir="ltr" autocomplete="username" autocapitalize="none"')}${field('رمز عبور','password','',`type="password" dir="ltr" minlength="12" maxlength="128" required autocomplete="${invite?'new-password':'current-password'}"`)}${invite?'<small>دست‌کم ۱۲ کاراکتر</small>':''}<p class="error" role="alert"></p><button class="primary">${invite?'ساخت رمز و ورود':'ورود'}</button></form></div></div>`
}
const nav=k=>btn('go:'+k,PAGES[k][0],PAGES[k][1],'','data-nav="'+k+'"')
function shell(){
 root.innerHTML=`<div class="app"><aside class="side">${brand}${write?btn('new','کار جدید','plus','primary'):''}<button type="button" class="find" data-act="palette">${icon('search')}جست‌وجو<kbd dir="ltr">Ctrl K</kbd></button>
 <nav aria-label="منوی اصلی" style="display:grid;gap:2px">${['home','tasks','projects','calendar','sheets','docs','alerts','chat'].filter(allowed).map(nav).join('')}</nav><div class="gap"></div>${['team','prefs'].filter(allowed).map(nav).join('')}
 <button type="button" class="meb" data-act="account">${avatar(me.name,me.id)}<span>${esc(me.name)}<br><small>${ROLES[me.role]}</small></span></button></aside>
 <main><div id="view"></div></main></div><aside id="peek" tabindex="-1" aria-label="جزئیات کار"></aside>
 <nav class="dock" aria-label="دسترسی سریع">${nav('home')}${nav('tasks')}${write?ibtn('new','کار جدید','plus','primary'):nav('alerts')}${nav('calendar')}${btn('more','بیشتر','more')}</nav>`
 paintNav()
}
function paintNav(){
 const n=feed.notes.filter(x=>!x.seen).length
 $$('[data-nav]').forEach(b=>{
  (b.dataset.nav===page||page==='project'&&b.dataset.nav==='projects')?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current')
  if(b.dataset.nav==='alerts'){let c=$('.count',b);if(!c)b.insertAdjacentHTML('beforeend','<span class="count"></span>'),c=$('.count',b);c.textContent=n?num(n):''}
 })
 document.title=(n?`(${num(n)}) `:'')+(page==='project'?project(S.hubId)?.title||'پروژه':PAGES[page][0])+' | سیمبا'
}
const typing=(box)=>{const a=document.activeElement;return box?.contains(a)&&a.matches('textarea,select,input:not([type=search]):not([type=checkbox])')}
function keepFocus(box,draw){
 const a=document.activeElement,inside=box.contains(a),key=!inside?'':a.id?'#'+a.id:a.dataset.act?`[data-act="${CSS.escape(a.dataset.act)}"]`:a.dataset.r?`td[data-r="${a.dataset.r}"][data-c="${a.dataset.c}"]`:'',pos=inside&&a.type==='search'?a.selectionStart:null
 draw();if(!key)return
 const b=$(key,box);if(b){b.focus({preventScroll:true});if(pos!==null)b.setSelectionRange(pos,pos)}
}
function render(force){
 const v=$('#view');if(!me||!v)return
 if(page==='project'&&!allowed('project')){page=allowed('projects')?'projects':'home';S.hubId='';history.replaceState(null,'','#'+page)}
 if(page==='chat'&&window.SimbaWebVoice?.active()){later=true;return}
 if(page!=='chat')window.SimbaWebVoice?.cancel();
 if(page==='sheets'&&!force&&window.SimbaWorkbook?.active()){later=true;return}
 if(page==='docs'&&window.SimbaNativeDocs?.active(S.doc)&&$('#native-doc-holder')){later=true;return}
 if(!force&&(down||typing(v)||window.SimbaKanban?.active())){later=true;return}
 later=false
 const same=v.dataset.page===page,oldChat=same&&page==='chat'?chatAnchor($('#history')):null,rects=new Map(),lanes=$('.lanes',v)?.scrollLeft,grid=$('.grid',v),gp=grid&&[grid.scrollLeft,grid.scrollTop]
 if(same)$$('[data-flip]',v).forEach(e=>rects.set(e.dataset.flip,e.getBoundingClientRect()))
 window.SimbaKanban?.destroy();
 window.SimbaProjectCharts?.destroy();
 keepFocus(v,()=>{v.innerHTML=VIEW[page]();v.dataset.page=page})
 if(page==='disk')drawDisk(v);
 if(page==='tasks')enhanceChoice8(v,'#project,#owner');
 if(page==='docs')enhanceChoice8(v,'#docproject,#doc-project-filter');
 if(page==='sheets')enhanceChoice8(v,'#sheet-project-filter');
 if(page==='project')loadProjectReminders(S.hubId);
 if(page==='sheets')requestAnimationFrame(keepSheetTabVisible);
 if(page==='sheets'&&$('#workbook-holder')&&window.SimbaWorkbook){window.SimbaWorkbook.mount($('#workbook-holder'),{sheetId:S.sheet,recordId:S.record,write,del,api,people,me,sheets:db.sheets,toast,refresh:async()=>{await pull()}})}
 if(page==='projects')window.SimbaProjectCharts?.draw(v,window.SimbaProjectCharts.data(db.tasks,people),STATES);
 if(page==='tasks'&&S.view==='board'&&write)window.SimbaKanban?.init(v,boardOrder==='manual',({id,state,prev,next,manual})=>{
  const t=task(id);if(!t)return render(true);
  if(!manual){patch(id,{state},'وضعیت: '+STATES[state]);return}
  commit(d=>window.SimbaKanban.move(d.tasks,id,state,prev,next,true,fix),'ترتیب یا وضعیت کار ذخیره شد');render(true)
 },()=>{if(later)render(true)});

 if(same){if(lanes)$('.lanes',v)?.scrollTo({left:lanes,behavior:'instant'});if(gp)$('.grid',v)?.scrollTo({left:gp[0],top:gp[1],behavior:'instant'})}
 if(rects.size&&rects.size<150&&!matchMedia('(prefers-reduced-motion: reduce)').matches)$$('[data-flip]',v).forEach(e=>{
  const o=rects.get(e.dataset.flip);if(!o)return
  const r=e.getBoundingClientRect(),x=o.left-r.left,y=o.top-r.top
  if(x||y)e.animate([{transform:`translate(${x}px,${y}px)`},{transform:'none'}],{duration:260,easing:'cubic-bezier(.2,.8,.2,1)'})
 })
 S.just='';live(true);if(oldChat)restoreChat($('#history'),oldChat);drawPeek();paintNav();window.SimbaDecor3D?.mount(v,page);if(page==='docs'&&S.doc)window.SimbaNativeDocs?.mount($('#native-doc-holder'),{id:S.doc,editing:S.edit&&write,onSaved:async()=>{await pull();remember()}});else window.SimbaNativeDocs?.detach()
}
function keepSheetTabVisible(){
 if(page!=='sheets')return
 const list=$('#view [role=tablist]'),tab=list?.querySelector('[role=tab][aria-selected=true]')
 if(!list||!tab)return
 const box=list.getBoundingClientRect(),r=tab.getBoundingClientRect()
 const dx=r.left<box.left?r.left-box.left-3:r.right>box.right?r.right-box.right+3:0
 if(dx)list.scrollBy({left:dx,behavior:'instant'})
}
addEventListener('resize',()=>{if(page==='sheets')requestAnimationFrame(keepSheetTabVisible)})
document.addEventListener('focusout',()=>setTimeout(()=>later&&render(),0))
function go(p,push=true){
 if(!me||!allowed(p))return
 if(page==='docs'&&p!=='docs'&&window.SimbaNativeDocs?.active(S.doc)){window.SimbaNativeDocs.finish().then(ok=>{if(ok)go(p,push)});return}
 if(modal.open)modal.close();closePeek();page=p;S.q='';S.edit=false;S.cell=null;S.record=null
 if(push)try{history.pushState(null,'',p==='project'?'#project='+encodeURIComponent(S.hubId):'#'+p)}catch{}
 scrollTo(0,0);if(p==='project')loadProjectReminders(S.hubId,true);render(true)
}
addEventListener('popstate',()=>{const h=location.hash.slice(1);if(h.startsWith('join='))return login();if(me){const pid=h.match(/^project=([a-zA-Z0-9_-]{1,64})$/);if(pid){if(project(pid[1])&&me.role!=='guest')return openProject(pid[1],false);return go(allowed('projects')?'projects':'home',false)}if(S.peek&&h===page)return closePeek();go(PAGES[h]&&h!=='project'?h:'home',false)}})

/* ========== اجزای مشترک ========== */
const head=(t,sub='',acts='')=>`<div class="head"><div><h1>${t}</h1>${sub?`<p>${sub}</p>`:''}</div><div class="line">${acts}</div></div>`
const search=(ph='جست‌وجو')=>`<input type="search" id="search" value="${esc(S.q)}" placeholder="${ph}" aria-label="${ph}">`
const has=s=>window.SimbaSearch?window.SimbaSearch.matches(s,S.q):String(s||'').toLowerCase().includes(S.q.trim().toLowerCase())
const empty=(t,a='')=>`<div class="empty"><p>${t}</p>${a}</div>`
const check=t=>`<button type="button" class="check s${t.state} ${S.just===t.id?'just':''}" data-act="done:${t.id}" aria-label="${t.state===2?'بازگرداندن':'انجام شد'}: ${esc(t.title)}" ${write?'':'disabled'}>${icon('check')}</button>`
const dueTag=t=>t.due?`<span class="${late(t)?'late':diff(t.due,today())<2&&t.state!==2?'soon':''}">${near(t.due)}</span>`:''
function meta(t,who=true){
 const c=steps(t),pr=project(t.project),tags=(t.tags||'').split(/[,،]/).map(x=>x.trim()).filter(Boolean)
 return `<span class="meta">${pr&&page!=='projects'&&page!=='project'&&S.project!==String(pr.id)?`<span class="tagp">${esc(pr.title)}</span>`:''}${tags.slice(0,2).map(x=>`<span class="pill" style="--h:${hue(x)}">${esc(x)}</span>`).join('')}${t.level?`<span class="pri${t.level}">${LEVELS[t.level]}</span>`:''}${dueTag(t)}${c.length?`<span class="prog">${icon('check')}${num(c.filter(x=>x.d).length)}/${num(c.length)}</span>`:''}${t.doc?icon('doc'):''}${t.sheet?icon('table'):''}${who&&ownerOf(t)?avatar(ownerOf(t),t.uid):''}</span>`
}
const drag=t=>write?`data-drag="${t.id}"`:''
const row=t=>`<div class="trow ${t.state===2?'done':''}" data-flip="${t.id}" data-act="task:${t.id}" ${drag(t)}>${check(t)}<button type="button" class="ttl" data-act="task:${t.id}">${esc(t.title)}</button>${meta(t)}</div>`
const card=t=>`<article class="card ${t.state===2?'done':''}" data-flip="${t.id}" data-act="task:${t.id}" ${drag(t)}><div class="top">${write?'<button type="button" class="drag-handle ic" aria-label="جابه‌جایی کار" title="جابه‌جایی کار"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="5" r="1.5"/><circle cx="15" cy="5" r="1.5"/><circle cx="9" cy="12" r="1.5"/><circle cx="15" cy="12" r="1.5"/><circle cx="9" cy="19" r="1.5"/><circle cx="15" cy="19" r="1.5"/></svg></button>':''}${check(t)}<button type="button" class="ttl" data-act="task:${t.id}">${esc(t.title)}</button></div>${meta(t)}</article>`
const group=(t,a,extra='')=>a.length?`<section class="group"><h2>${t} <small>${num(a.length)}</small>${extra}</h2>${a.map(row).join('')}</section>`:''
const bars=(a,max=9)=>`<span class="bars" aria-hidden="true">${a.slice(0,max).map(t=>`<i class="${t.state===2?'d':'l'+t.level}"></i>`).join('')}</span>`
function week(act,sel){
 const s=shift(S.week,-wk(S.week))
 return `<div class="week">${ibtn('week:-7','هفتهٔ قبل','right')}${WD.map((n,i)=>{const d=shift(s,i),a=db.tasks.filter(t=>t.due===d),open=a.filter(t=>t.state!==2).length
 return `<button type="button" class="day ${d===today()?'now':''} ${i===6?'off':''}" data-act="${act}:${d}" data-drop="day:${d}" aria-pressed="${sel===d}" aria-label="${longDay(d)}، ${num(open)} کار باز"><span>${n}</span><b>${num(jd(d))}</b>${bars(a.sort((x,y)=>x.state-y.state))}</button>`}).join('')}${ibtn('week:7','هفتهٔ بعد','left')}</div>`
}

/* ========== صفحه‌ها ========== */
const VIEW={
 disk(){return headerDisk()},
home(){
 const n=today(),selected=S.homeDay||n,all=S.homeAll&&me.role!=='guest',mine=db.tasks.filter(t=>(all||t.uid===me.id)&&t.state!==2).sort(byDue)
 const over=mine.filter(late),now=mine.filter(t=>t.due===n),next=mine.filter(t=>t.due>n),free=mine.filter(t=>!t.due),orphans=db.tasks.filter(t=>!t.uid&&!t.owner&&t.state!==2)
 const line=!mine.length?'کار بازی در این نما وجود ندارد.':[now.length?num(now.length)+' کار برای امروز':'برای امروز کاری ندارید',over.length?num(over.length)+' کار عقب‌افتاده':''].filter(Boolean).join(' و ')
 const one=selected!==n,dayTasks=mine.filter(t=>t.due===selected)
 const list=one?group(longDay(selected),dayTasks)||empty('برای این روز کاری ثبت نشده است.'):(group('عقب‌افتاده',over)+group('امروز',now)+(!now.length?'<p class="today-empty">برای امروز کاری ثبت نشده است.</p>':'')+group('پیش رو',next)+group('بدون مهلت',free))
 const hour=+new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Tehran',hour:'2-digit',hourCycle:'h23'}).format(new Date()),greet=hour<12?'صبح بخیر':hour<17?'روز بخیر':'عصر بخیر'
 const rem=[...feed.pending].filter(r=>r.ts>=Date.now()/1000).sort((a,b)=>a.ts-b.ts).slice(0,4)
 const notes=feed.notes.filter(x=>!x.seen).slice(0,3)
 const team=me.role==='guest'?'':`<section class="today-panel"><h2>تیم روی چه کار می‌کند؟</h2>${active().map(p=>{const a=db.tasks.filter(t=>t.uid===p.id&&t.state!==2),doing=a.filter(t=>t.state===1);return `<div class="member"><div class="row"><span class="line">${avatar(p.name,p.id)}<b>${esc(p.name)}</b></span><small>${a.length?num(a.length)+' کار باز':'بدون کار باز'}</small></div>${doing[0]?`<small>${esc(doing[0].title)}${doing.length>1?' و '+num(doing.length-1)+' کار دیگر':''}</small>`:''}${bars(a,14)}</div>`}).join('')}</section>`
 return `<div class="home-mobile-tools"><span>${longDay(n)}</span><div class="line">${ibtn('palette','جست‌وجو','search')}${btn('go:alerts','','bell','ic','aria-label="اعلان‌ها" data-nav="alerts"')}</div></div><section class="today-hero"><h1>${greet}، ${esc(me.name.split(' ')[0])}</h1><p>${line}</p>${week('homeday',selected)}</section><div class="today-layout"><div class="today-main">${write?`<form class="today-quick" id="homequick"><input name="text" required maxlength="400" autocomplete="off" aria-label="کار جدید" placeholder="کار جدید برای ${esc(selected===n?'امروز':longDay(selected))}…"><button class="primary" type="submit">${icon('plus')} افزودن</button></form>`:''}${me.role!=='guest'?seg('دامنه کارها',[['homeall:mine','کارهای من',!all],['homeall:all','همهٔ تیم',all]]):''}<div class="today-list">${list}</div>${orphans.length&&!all&&!one?group('بدون مسئول',orphans.slice(0,5)):''}</div><div class="today-side"><section class="today-panel"><div class="row"><h2>یادآوری‌ها</h2>${ibtn('reminder:'+selected,'افزودن یادآوری','plus')}</div>${rem.map(r=>`<div class="today-reminder"><b>${esc(r.text)}</b><small>${stamp(r.ts)}</small></div>`).join('')||'<p class="today-empty">یادآوری فعالی ندارید.</p>'}${btn('go:alerts','مشاهدهٔ یادآوری‌ها','bell','line-btn')}</section><section class="today-panel"><div class="row"><h2>تازه‌ها</h2>${notes.length?`<small>${num(notes.length)} جدید</small>`:''}</div>${notes.map(r=>`<div class="today-note"><b>${esc(r.text.slice(0,180))}</b><small>${stamp(r.ts)}</small></div>`).join('')||'<p class="today-empty">اعلان تازه‌ای ندارید.</p>'}${btn('go:alerts','دیدن همهٔ اعلان‌ها','bell','line-btn')}</section>${team}</div></div>`
},
tasks(){
 const n=today(),names=[...new Set(db.tasks.map(ownerOf).filter(Boolean))]
 const a=db.tasks.filter(t=>(!S.project||String(t.project||'-')===S.project)&&(S.quick==='all'||S.quick==='mine'&&t.uid===me.id||S.quick==='late'&&late(t)||S.quick===t.due)&&(!S.owner||ownerOf(t)===S.owner)&&(has(t.title)||has(t.body)||has(ownerOf(t))||has(t.tags)||has(t.steps)))
 if(S.view==='list'||boardOrder==='due')a.sort(byDue)
 const picked=/^\d/.test(S.quick)?S.quick:''

 const count=(S.project?1:0)+(S.owner?1:0)+(S.quick!=='all'?1:0)
 const bar=`<div class="bar task-bar">${search('جست‌وجو در کارها')}<div class="task-filter-desktop">${seg('محدوده',[['quick:all','همه',S.quick==='all'],['quick:mine','کارهای من',S.quick==='mine'],['quick:late','عقب‌افتاده',S.quick==='late']])}${projects.length?`<select id="project" aria-label="پروژه">${opts([['','همهٔ پروژه‌ها'],['-','بدون پروژه'],...projects.map(p=>[p.id,p.title])],S.project)}</select>`:''}<select id="owner" aria-label="مسئول">${opts([['','همهٔ اعضا'],...names.map(x=>[x,x])],S.owner)}</select><span class="push">${seg('نما',[['view:board','کانبان',S.view==='board'],['view:list','فهرست',S.view==='list']])}${S.view==='board'?seg('ترتیب کارت‌ها',[['boardorder:due','موعد',boardOrder==='due'],['boardorder:manual','دستی',boardOrder==='manual']]):''}</span></div>${btn('taskfilters','فیلترها'+(count?' · '+num(count):''),'filter','task-filter-mobile line-btn','aria-haspopup="dialog"')}</div>`
 const body=S.view==='list'?STATES.map((s,i)=>group(s,a.filter(t=>t.state===i))).join('')||empty('کاری با این شرایط پیدا نشد.'):
 `<div class="lanes">${STATES.map((s,i)=>{const g=a.filter(t=>t.state===i);return `<section class="lane" data-drop="state:${i}" aria-label="${s}"><header><i class="ring s${i}"></i><h2>${s}</h2><small>${num(g.length)}</small>${write?ibtn('new:'+i,'افزودن به '+s,'plus'):''}</header><div class="lane-list" data-state="${i}">${g.slice(0,i===2?40:400).map(card).join('')}</div></section>`}).join('')}</div>`
 return head(S.project==='-'?'بدون پروژه':esc(project(S.project)?.title||'کارها'),picked?`مهلت ${longDay(picked)} · ${num(a.length)} کار`:'',write?btn('new','کار جدید','plus','primary hidem'):'')+week('pick',picked)+bar+body
},
projects(){
 const line=p=>{
  const a=db.tasks.filter(t=>String(t.project||'')===String(p.id)),done=a.filter(t=>t.state===2).length,l=a.filter(late).length,doing=a.filter(t=>t.state===1).length,todo=a.filter(t=>t.state===0).length,docs=db.docs.filter(x=>String(x.project||'')===String(p.id)).length,sheets=db.sheets.filter(x=>String(x.project||'')===String(p.id)).length
  return `<section class="project-tile"><div class="project-tile-top"><button type="button" class="ttl" data-act="scope:${p.id||'-'}">${p.restricted?icon('lock')+'<span class="sr">خصوصی</span>':''}<span>${esc(p.title)}</span></button>${p.id&&(manage||del&&p.created_by===me.id)?ibtn('rules:'+p.id,'قواعد و اعضای '+p.title,'settings'):''}</div><div class="project-tile-status"><b class="project-pct">${num(a.length)} <small>کار</small></b><small>${num(docs)} سند · ${num(sheets)} کاربرگ</small></div><div class="project-tile-counts"><span>برای انجام <b>${num(todo)}</b></span><span>در حال انجام <b>${num(doing)}</b></span><span>انجام شده <b>${num(done)}</b></span></div><div class="project-tile-bottom"><small class="${l?'danger':''}">${l?num(l)+' کار عقب‌افتاده':'بدون عقب‌افتادگی'}</small>${a.length?`<span class="project-state-strip" role="img" aria-label="برای انجام ${num(todo)}، در حال انجام ${num(doing)}، انجام شده ${num(done)}">${[todo,doing,done].map((n,i)=>n?`<i class="s${i}" style="flex:${n}"></i>`:'').join('')}</span>`:''}</div></section>`
 }
 const over=db.tasks.filter(late).sort(byDue),d=window.SimbaProjectCharts?.data(db.tasks,people)||{counts:STATES.map((_,i)=>db.tasks.filter(t=>t.state===i).length),members:[]}
 const legend=`<div class="project-chart-legend">${STATES.map((s,i)=>`<span><i></i>${s} <b>${num(d.counts[i])}</b></span>`).join('')}</div>`
 const table=`<details><summary>مشاهده اعداد تقسیم کار</summary><table><thead><tr><th>مسئول</th>${STATES.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${d.members.map(m=>`<tr><th scope="row">${esc(m.name)}</th>${m.counts.map(n=>`<td>${num(n)}</td>`).join('')}</tr>`).join('')}</tbody></table></details>`
 const analytics=db.tasks.length?`<div class="project-analytics"><section class="project-chart-panel"><h2>وضعیت کارها</h2><div class="project-chart-box"><canvas id="project-status-chart" role="img" aria-label="${esc(STATES.map((s,i)=>s+' '+num(d.counts[i])).join('، '))}"></canvas></div>${legend}</section><section class="project-chart-panel"><h2>تقسیم کار</h2><div class="project-chart-box work" style="--height:${Math.min(560,Math.max(220,d.members.length*38+60))}px"><canvas id="project-work-chart" role="img" aria-label="کارهای هر عضو به تفکیک وضعیت؛ اعداد در جدول زیر"></canvas></div>${legend}${table}</section></div>`:'<div class="empty"><p>هنوز کاری برای نمایش در نمودارها وجود ندارد.</p></div>'
 const ps=[...projects,{id:'',title:'بدون پروژه'}]
 return head('پروژه‌ها','نمای کلی کارها، اسناد و تقسیم کار',btn('report','گزارش سفارشی','','line-btn')+(del?btn('newproject','پروژهٔ جدید','plus','primary'):''))+`<div class="project-cards">${ps.map(line).join('')}</div>`+analytics+(group('مهلت‌های گذشته',over)||'<p class="muted">هیچ کاری عقب نیست.</p>')
},
project(){
 const p=project(S.hubId);if(!p||me.role==='guest')return head('پروژه')+empty('این پروژه در دسترس نیست.',btn('go:projects','بازگشت','right','line-btn'))
 const id=String(p.id),all=db.tasks.filter(t=>projectMatch(t,id)),docs=db.docs.filter(x=>projectMatch(x,id)),sheets=db.sheets.filter(x=>projectMatch(x,id)),mine=all.filter(t=>t.uid===me.id)
 const tasks=(S.hubMine?mine:all).slice().sort((a,b)=>(a.uid===me.id?0:1)-(b.uid===me.id?0:1)||byDue(a,b))
 const taskList=STATES.map((name,i)=>{const a=tasks.filter(t=>t.state===i);return group(name,a.slice(0,20),a.length>20?` <small>از ${num(a.length)}</small>`:'')}).join('')||'<p class="muted">کاری برای نمایش نیست.</p>'
 const status=hubReminderState(id),rem=status?.rows||[],repeat={1:'هر روز',7:'هر هفته'}
 const reminderList=status?.loading&&!rem.length?'<p class="muted" role="status">در حال بارگذاری یادآوری‌های شما…</p>':status?.error?`<div class="row"><small class="danger">${esc(status.error)}</small>${btn('refreshhubreminders','تلاش دوباره','refresh','line-btn')}</div>`:rem.length?rem.map(x=>`<div class="note"><i class="dot"></i><div><p dir="auto">${esc(x.text)}</p><small>${stamp(x.ts)} · ${repeat[x.period]||'یک‌بار'}</small></div><div class="line">${x.task&&task(x.task)?btn('task:'+x.task,'باز کردن کار','','line-btn'):!x.task?btn('projectremindercancel:'+x.id,'لغو','','line-btn'):''}</div></div>`).join(''):'<p class="muted">یادآوری فعالی برای شما در این پروژه نیست.</p>'
 const resources=(items,act,ic)=>items.length?items.slice(0,12).map(x=>btn(act+':'+x.id,esc(x.title),ic,'project-hub-resource line-btn','title="'+esc(x.title)+'"')).join('')+(items.length>12?`<small>${num(items.length-12)} مورد دیگر در فهرست کامل</small>`:''):'<p class="muted">هنوز موردی ثبت نشده است.</p>'
 return `<div class="project-hub">${head(esc(p.title),num(all.length)+' کار · '+num(docs.length)+' سند · '+num(sheets.length)+' کاربرگ',btn('go:projects','پروژه‌ها','right','line-btn')+(write?btn('new','کار جدید','plus','primary'):'')+(manage||del&&p.created_by===me.id?ibtn('rules:'+id,'قواعد و اعضای پروژه','settings'):''))}
 <section class="project-hub-section project-hub-tasks" aria-labelledby="hub-task-title"><div class="row project-hub-heading"><h2 id="hub-task-title">کارها <small>${num(all.length)}</small></h2><div class="line">${seg('دامنه کارهای پروژه',[['hubmine:all','همه',!S.hubMine],['hubmine:mine','کارهای من · '+num(mine.length),S.hubMine]])}${btn('hubtasks','نمای کامل','list','line-btn')}</div></div><div class="project-hub-tasklist">${taskList}</div></section>
 <section class="project-hub-section project-hub-reminders" aria-labelledby="hub-rem-title"><div class="row project-hub-heading"><h2 id="hub-rem-title">یادآوری‌های من <small>${status&&!status.loading?num(rem.length):''}</small></h2><div class="line">${btn('projectreminder','یادآوری جدید','plus','line-btn')}${ibtn('refreshhubreminders','تازه‌سازی یادآوری‌ها','refresh')}</div></div><div class="project-hub-reminder-list" aria-live="polite">${reminderList}</div></section>
 <div class="project-hub-resources"><section class="project-hub-section project-hub-docs" aria-labelledby="hub-doc-title"><div class="row project-hub-heading"><h2 id="hub-doc-title">اسناد <small>${num(docs.length)}</small></h2><div class="line">${write?btn('docnew','سند جدید','plus','line-btn'):''}${btn('hubdocs','همه','','line-btn')}</div></div><div class="project-hub-resource-list">${resources(docs,'hubdoc','doc')}</div></section>
 <section class="project-hub-section project-hub-sheets" aria-labelledby="hub-sheet-title"><div class="row project-hub-heading"><h2 id="hub-sheet-title">کاربرگ‌ها <small>${num(sheets.length)}</small></h2><div class="line">${write?btn('sheetnew','کاربرگ جدید','plus','line-btn'):''}${btn('hubsheets','همه','','line-btn')}</div></div><div class="project-hub-resource-list">${resources(sheets,'hubsheet','table')}</div></section></div></div>`
},
calendar(){
 const start=shift(S.day,1-jd(S.day)),mark=d=>feed.pending.filter(r=>r.personal&&tehranDay(r.ts)===d);let d=start,cells='<div></div>'.repeat(wk(start))
 do{const a=db.tasks.filter(t=>t.due===d).sort((x,y)=>x.state-y.state||y.level-x.level),r=mark(d)
  cells+=`<div class="cell ${d===today()?'now':''} ${wk(d)===6?'off':''} ${d===S.day?'on':''}" data-act="day:${d}" data-drop="day:${d}"><button type="button" data-act="day:${d}" aria-label="${longDay(d)}، ${num(a.length)} کار">${num(jd(d))}</button>${a.slice(0,3).map(t=>`<span class="chip l${t.level} ${t.state===2?'d':''}" data-act="task:${t.id}" ${drag(t)}>${esc(t.title)}</span>`).join('')}${r.length?`<span class="chip rem">${num(r.length)} یادآوری</span>`:''}${a.length>3?`<small class="hidem">${num(a.length-3)} کار دیگر</small>`:''}</div>`
  d=shift(d,1)}while(jd(d)!==1)
 const a=db.tasks.filter(t=>t.due===S.day).sort(byDue),r=mark(S.day)
 return head(fa(start,{month:'long'})+' '+fa(start,{year:'numeric'}),'',ibtn('day:'+shift(start,-1),'ماه قبل','right')+btn('day:'+today(),'امروز','','line-btn')+ibtn('day:'+d,'ماه بعد','left'))+
 `<div class="calwrap"><div class="cal">${WD.map(x=>`<small>${innerWidth<820?x[0]:x}</small>`).join('')}${cells}</div><section><div class="row"><h2>${longDay(S.day)}</h2></div><div class="line" style="margin:.6rem 0">${write?btn('new::'+S.day,'کار در این روز','plus','line-btn'):''}${btn('reminder:'+S.day,'یادآوری','bell','line-btn')}</div>${a.map(row).join('')}${r.map(x=>`<div class="note"><i class="dot"></i><div><p>${esc(x.text)}</p><small>${clock(x.ts)}</small></div>${btn('cancel:'+x.id,'لغو')}</div>`).join('')}${a.length||r.length?'':'<p class="muted">برای این روز چیزی ثبت نشده است.</p>'}</section></div>`
},
sheets(){
 const visible=db.sheets.filter(x=>projectMatch(x,S.sheetProject)),s=visible.find(x=>x.id===S.sheet)||visible[0],projectLabel=x=>x.project?(project(x.project)?.title?'پروژه: '+project(x.project).title:'پروژه: در دسترس نیست'):'بدون پروژه';S.sheet=s?.id||''
 const filter=projectContentFilter('sheet-project-filter',S.sheetProject),bar=filter?'<div class="bar project-content-bar">'+filter+'</div>':'',tabs=`<div class="tabs" role="tablist" aria-label="کاربرگ‌ها">${visible.map(x=>tab8('sheet:'+x.id,esc(x.title)+'<small class="sheet-tab-project">'+esc(projectLabel(x))+'</small>',x===s,'sheet-tab-'+x.id,'workbook-holder',projectLabel(x))).join('')}</div>`
 if(!s)return head('کاربرگ','',write?btn('sheetnew','کاربرگ جدید','plus','primary'):'')+bar+empty(db.sheets.length?'کاربرگی با این فیلتر پیدا نشد.':'هنوز کاربرگی ندارید.')
 return head(esc(s.title),esc(projectLabel(s)),write?ibtn('sheetedit','تنظیمات کاربرگ','settings')+ibtn('sheetnew','کاربرگ جدید','plus'):'')+bar+tabs+'<div id="workbook-holder" aria-live="polite"></div>'+linked('sheet',s.id)

},
docs(){
 const a=db.docs.filter(d=>projectMatch(d,S.docProject)&&(has(d.title)||has(d.body))),d=a.find(x=>x.id===S.doc)||a[0];S.doc=d?.id||''
 const list=`<nav aria-label="فهرست اسناد">${search('جست‌وجو در اسناد')}${projectContentFilter('doc-project-filter',S.docProject)}${a.map(x=>btn('doc:'+x.id,esc(x.title),'doc','',x===d?'aria-current="true"':'')).join('')}${a.length?'':'<small>سندی پیدا نشد.</small>'}</nav>`
 if(!d)return head('اسناد','',write?btn('docnew','سند جدید','plus','primary'):'')+'<div class="bar project-content-bar">'+search('جست‌وجو در اسناد')+projectContentFilter('doc-project-filter',S.docProject)+'</div>'+empty(db.docs.length?'سندی با این فیلترها پیدا نشد.':'هنوز سندی نیست. از یک صورت‌جلسه یا راهنمای کوتاه شروع کنید.')
 return head('اسناد','',write?btn('docnew','سند جدید','plus','primary'):'')+`<div class="library">${list}<article class="doc native-document"><div class="row doc-native-head">${S.edit?`<input class="title" id="native-doc-title" aria-label="عنوان سند" maxlength="300" value="${esc(d.title)}">`:`<h1>${esc(d.title)}</h1>`}<span class="line">${write?btn('docedit',S.edit?'پایان ویرایش':'ویرایش',S.edit?'check':'pencil','primary'):''}${manage&&!S.edit?btn('dochistory:'+d.id,'تاریخچه','','line-btn'):''}${del&&!S.edit?ibtn('del:docs:'+d.id,'حذف سند','trash'):''}</span></div>${write&&projects.length?`<label class="line doc-native-project"><small>پروژه</small><select id="docproject" style="width:auto">${opts(projectList(),d.project)}</select></label>`:''}<div id="native-doc-holder" class="native-doc-holder" aria-live="off"><p class="muted">در حال بارگذاری سند…</p></div><div class="native-doc-status" role="status" aria-live="polite"></div>${linked('doc',d.id)}</article></div>`
},
alerts(){
 const p=feed.pending,n=feed.notes.filter(x=>S.note==='all'||!x.seen),unread=feed.notes.some(x=>!x.seen)
 const st={queued:'در صف بله',sent:'در بله هم ارسال شد',failed:'ارسال به بله ناموفق بود',sending:'در حال ارسال به بله'}
 const item=x=>`<div class="note ${x.seen?'':'new'}"><i class="dot"></i><div><p dir="auto">${esc(x.text)}</p><small>${stamp(x.ts)}${st[x.status]?' · '+st[x.status]:''}</small></div><div class="line">${x.task&&task(x.task)?btn('opennote:'+x.id+':'+x.task,'باز کردن','','line-btn'):''}${btn('snooze:'+x.id,'یک ساعت بعد')}${x.status==='failed'&&!x.task&&feed.linked?btn('retry:'+x.id,'ارسال دوباره'):''}${x.seen?'':ibtn('seen:'+x.id,'خواندم','check')}</div></div>`
 return `<div class="narrow">${head('صندوق','',btn('reminder','یادآوری جدید','plus','primary'))}${p.length?`<section class="group"><h2>یادآوری‌های پیش رو <small>${num(p.length)}</small></h2>${p.map(x=>`<div class="note"><i class="dot"></i><div><p dir="auto">${esc(x.text)}</p><small>${stamp(x.ts)} · ${{1:'هر روز',7:'هر هفته'}[x.period]||'یک‌بار'}</small></div>${x.personal?btn('cancel:'+x.id,'لغو'):''}</div>`).join('')}</section>`:''}<div class="bar">${seg('نمایش',[['note:all','همه',S.note==='all'],['note:new','خوانده‌نشده',S.note==='new']])}<span class="push">${unread?btn('read','همه را خواندم','check'):''}</span></div>${n.map(item).join('')||empty(S.note==='new'?'همه را خوانده‌اید.':'ارجاع‌ها، تغییر وضعیت‌ها و یادآوری‌ها اینجا می‌آیند.')}</div>`
},
 chat(){
  const own=me.role==='owner'?btn('aikey','کلید هوش مصنوعی')+btn('bot','ربات تیم'):''
  const controls=own+(feed.linked?btn('unlink','قطع اتصال بله'):feed.bot?btn('pair','اتصال به بله','','line-btn'):'')
  const compact=controls?'<details class="chat-top-menu"><summary aria-label="تنظیمات دستیار" title="تنظیمات دستیار">'+icon('more')+'</summary><div class="chat-top-panel">'+controls+'</div></details>':''
  return `<div class="narrow chat-screen ${S.chatQuick?'chat-quick-open':''}">${head('دستیار',feed.team_ai?'دستیار تیمی · ارسال متن به OpenAI':feed.linked?'همگام با ربات بله':'مدیریت کارها و یادآوری‌ها','<div class="chat-desktop-actions line">'+controls+'</div>'+compact)}<div class="chat" id="history" role="log" tabindex="0" aria-label="گفت‌وگو"></div><div class="hints" id="chat-hints" tabindex="0" role="group" aria-label="دستورات سریع">${chatHints()}</div><form id="message">${ibtn('webvoice','ارسال پیام صوتی','mic','voice-open')}<button type="button" class="chat-quick-toggle" data-act="chat-quick" aria-label="گزینه‌های سریع" aria-controls="chat-hints" aria-expanded="${!!S.chatQuick}"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><rect x="6.5" y="6.5" width="4.3" height="4.3" rx="1"/><rect x="13.2" y="6.5" width="4.3" height="4.3" rx="1"/><rect x="6.5" y="13.2" width="4.3" height="4.3" rx="1"/><rect x="13.2" y="13.2" width="4.3" height="4.3" rx="1"/></svg></button><textarea name="text" dir="auto" rows="1" maxlength="1500" required aria-label="پیام" placeholder="پیام به دستیار"></textarea><button class="primary ic" aria-label="ارسال">${icon('send')}</button></form></div>`
 },
team(){
 const a=people.filter(p=>has(p.name)||has(p.username)||has(ROLES[p.role]))
 const st=p=>!p.active?'غیرفعال':!p.pending?'فعال':p.expires>Date.now()/1000?'منتظر پذیرش دعوت':'دعوت منقضی شده'
 return head('تیم',num(active().length)+' عضو فعال',manage?btn('person','دعوت عضو','plus','primary'):'')+`<div class="bar">${search('جست‌وجوی عضو')}</div><table class="people"><thead><tr><th>عضو</th><th>نقش</th><th>کارهای باز</th>${manage?'<th>وضعیت</th><th>آخرین ورود</th><th></th>':''}</tr></thead><tbody>${a.map(p=>{const w=db.tasks.filter(t=>t.uid===p.id&&t.state!==2),can=manage&&p.id!==me.id&&p.role!=='owner'&&!(me.role==='admin'&&p.role==='admin')
 return `<tr><td><span class="line">${avatar(p.name,p.id)}<b>${esc(p.name)}</b>${p.username?`<small dir="ltr">${esc(p.username)}</small>`:''}</span></td><td>${ROLES[p.role]}</td><td><span class="line">${num(w.length)} کار</span>${bars(w,12)}</td>${manage?`<td>${st(p)}</td><td><small>${p.last?stamp(p.last):'—'}</small></td><td>${can?btn('person:'+p.id,'مدیریت','','line-btn'):''}</td>`:''}</tr>`}).join('')}</tbody></table>${roles9()}`
},
prefs(){
 const colors=[['iris','بنفش','#5b3fa8'],['teal','فیروزه‌ای','#00727f'],['amber','زعفرانی','#a14a00'],['sea','یشمی','#0f5c53'],['blue','لاجوردی','#2b4c9b'],['rose','ارغوانی','#9b2c5e']]
 const fonts=[['vazir','وزیرمتن'],['estedad','استعداد'],['pinar','پینار'],['sahel','ساحل'],['shabnam','شبنم'],['noto','نوتو'],['system','قلم دستگاه']]
 const look=()=>setting('حالت نمایش','',seg('حالت نمایش',[['light','روشن'],['dark','تاریک'],['system','مثل دستگاه']].map(([v,t])=>['pref:theme:'+v,t,me.theme===v])))+setting('رنگ اصلی','',`<div class="line" style="gap:.9rem">${colors.map(([v,t,c])=>`<button type="button" class="sw" style="--c:${c}" data-act="pref:accent:${v}" aria-pressed="${me.accent===v}" aria-label="${t}" title="${t}">${icon('check')}</button>`).join('')}</div>`)+setting('قلم','',`<select id="font" aria-label="قلم">${opts(fonts,me.font)}</select>`)+setting('اندازهٔ متن',num(me.size)+' پیکسل',`<span class="line">${btn('pref:size:'+Math.max(13,me.size-1),'کوچک‌تر','','line-btn')}${btn('pref:size:'+Math.min(21,me.size+1),'بزرگ‌تر','','line-btn')}</span>`)
 const decor=()=>setting('جلوه‌های سه‌بعدی','فقط ظاهر؛ در این دستگاه',btn('decor-toggle',window.SimbaDecor3D?.enabled()?'خاموش کردن':'روشن کردن','','line-btn'))
 const profile=()=>`<div class="profile-picture-row">${avatar(me.name,me.id)}<div class="profile-picture-actions"><b>عکس پروفایل</b><div class="line">${btn('avatarpick',me.avatar?'تغییر عکس':'انتخاب عکس','pencil','line-btn')}${me.avatar?btn('avatarremove','حذف عکس','trash','danger'):''}</div><small>عکس برای اعضای مجاز تیم نمایش داده می‌شود.</small></div></div><form id="profile" class="stack" style="max-width:420px;padding-top:1rem">${field('نام نمایشی','name',me.name,'required maxlength="60"')}<details><summary>تغییر رمز عبور</summary><div class="stack" style="padding-top:.8rem">${field('رمز فعلی','old','','type="password" dir="ltr" autocomplete="current-password"')}${field('رمز جدید (دست‌کم ۱۲ کاراکتر)','password','','type="password" dir="ltr" minlength="12" maxlength="128" autocomplete="new-password"')}</div></details><div class="line"><button class="primary">ذخیرهٔ حساب</button>${btn('logout','خروج از حساب','exit','danger')}</div></form>`
 const links=()=>setting('پیام‌رسان بله',feed.linked?'حساب شما متصل است.':'یادآوری‌ها را در بله هم بگیرید.',btn('go:chat','مدیریت','','line-btn'))+setting('ChatGPT و Codex','خواندن و ثبت کارها با مجوز حساب شما.',btn('plugin','وضعیت و اتصال','','line-btn'))+setting('حافظهٔ دستیار','تعداد پیام‌های قبلی و زمان استفاده از آن‌ها',btn('memory','مدیریت حافظه','','line-btn'))+setting('لغو دسترسی‌ها','همهٔ مجوزهای ChatGPT و Codex باطل می‌شوند.',btn('disconnect','لغو همه','','danger'))
 return `<div class="narrow">${head('تنظیمات','',manage?btn('go:disk','فضای ذخیره‌سازی','disk','line-btn'):'')}<div class="tabs" role="tablist" aria-label="بخش‌های تنظیمات">${[['look','ظاهر'],['profile','حساب'],['device','این دستگاه'],['links','اتصال‌ها']].map(([k,t])=>tab8('tab:'+k,t,S.tab===k,'prefs-tab-'+k,'prefs-panel')).join('')}</div><section id="prefs-panel" role="tabpanel" aria-labelledby="prefs-tab-${esc(S.tab)}">${({look:()=>look()+decor(),profile,device:devicePanel,links})[S.tab]()}</section></div>`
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
function live(force){
 const h=$('#history');if(!h)return
 if(!h._olderBound){h._olderBound=true;h.addEventListener('scroll',()=>{if(h.scrollTop<25&&h.scrollHeight>h.clientHeight+30&&!chatPages.error)loadOlderChat()},{passive:true})}
 const snap=JSON.stringify([feed.chat,chatPages.more,chatPages.loading,chatPages.error]);if(!force&&h._s===snap)return
 const playing=new Map($$('audio[data-voice-id]',h).map(a=>[a.dataset.voiceId,{time:a.currentTime,playing:!a.paused&&!a.ended}]));
 const anchor=h._s?chatAnchor(h):{stick:true};h._s=snap
 const older=chatPages.more?`<div class="chat-older-row">${chatPages.loading?'<small role="status">در حال بارگیری پیام‌ها…</small>':btn('chat-older',chatPages.error?'تلاش دوباره':'پیام‌های قبلی','','line-btn')}</div>`:'';
 h.innerHTML=older+(feed.chat.map((x,i)=>{
  const m=x.side==='bot'&&/^(🤖 پاسخ دستیار\n📋 پیش‌نمایش عملیات|ایجاد برای خودم|اتمام •|شروع •|پیشنهاد یادآوری •)/.test(x.text)&&x.text.match(/تا ۱۰ دقیقه بفرستید «تأیید (\d{6})» یا «انصراف»\.$/),open=m&&Date.now()/1000-x.ts<600&&!feed.chat.slice(i+1).some(y=>y.side!=='bot'&&/^(انصراف|تأیید|تایید)/.test(y.text))
  const text=m?x.text.replace(/\nتا ۱۰ دقیقه بفرستید «تأیید [0-9]{6}» یا «انصراف»\.$/,''):x.text
  return `<div class="msg ${x.side==='bot'?'':'mine'} ${open?'offer':''}" ${x.id?'data-msg-id="'+esc(String(x.id))+'"':''}>${x.voice_id?window.SimbaWebVoice.player(x):`<span dir="auto">${esc(text)}</span>`}${open?`<span class="line">${btn('say:تأیید '+m[1],'تأیید و ثبت','check','primary')}${btn('say:انصراف '+m[1],'انصراف','','line-btn')}</span>`:''}<small>${{bot:'سیمبا',web:'شما',bale:'شما در بله'}[x.side]||''} · ${stamp(x.ts)}</small></div>`
 }).join('')||empty('بنویسید «کارهای من» یا یکی از پیشنهادهای پایین را بزنید.'))
 window.SimbaWebVoice?.wire(h);
 for(const a of $$('audio[data-voice-id]',h)){const prev=playing.get(a.dataset.voiceId);if(!prev||!prev.time&&!prev.playing)continue;const restore=()=>{try{a.currentTime=prev.time;if(prev.playing)a.play().catch(()=>{})}catch{}};if(a.readyState)restore();else{a.addEventListener('loadedmetadata',restore,{once:true});a.load()}}
 restoreChat(h,anchor)
}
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
 await api('/message',{text});await poll();if(/^(تأیید|تایید) /.test(text)&&await pull())render()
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
 const inp=$('input',td);inp.value=start??old;inp.focus();if(start===undefined)inp.select()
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
let opener=''
function openPeek(id){const t=task(id);if(!t)return toast('این کار دیگر وجود ندارد.');opener=document.activeElement?.dataset?.act||'';S.peek=id;drawPeek(true);$('#peek').focus({preventScroll:true})}
function closePeek(){const p=$('#peek');if(!p||!S.peek)return;if(p.contains(document.activeElement))document.activeElement.blur();S.peek='';p.innerHTML='';if(opener)$(`#view [data-act="${CSS.escape(opener)}"]`)?.focus({preventScroll:true})}
function drawPeek(force){
 const p=$('#peek');if(!p)return
 const t=S.peek&&task(S.peek);if(!t){S.peek='';p.innerHTML='';return}
 if(!force&&typing(p))return
 const ppl=active().map(x=>[x.id,x.name]),validOwner=!!t.uid&&ppl.some(x=>x[0]===t.uid),canRemind=validOwner&&!!t.due&&t.state!==2;if(t.uid&&!ppl.some(x=>x[0]===t.uid))ppl.push([t.uid,ownerOf(t)])
 const link=(k,l,a,i)=>`<div class="prop"><span>${l}</span><span class="line" style="flex-wrap:nowrap"><select data-f="${k}" aria-label="${l}">${opts([['','بدون '+l],...a.map(x=>[x.id,x.title])],t[k])}</select>${t[k]?ibtn('goto:'+k+':'+t[k],'باز کردن '+l,i):''}</span></div>`,checks=steps(t)
 const top=p.scrollTop
 keepFocus(p,()=>p.innerHTML=`<div class="row">${seg('وضعیت',STATES.map((s,i)=>['set:state:'+i,s,t.state===i]))}<span class="line">${del?ibtn('del:tasks:'+t.id,'حذف کار','trash'):''}${ibtn('closepeek','بستن','x')}</span></div>
 <textarea class="title" data-f="title" rows="1" maxlength="300" aria-label="عنوان" dir="auto">${esc(t.title)}</textarea>
 <div class="prop"><span>مسئول</span><select data-f="uid" aria-label="مسئول">${opts([['',t.uid||!t.owner?'بدون مسئول':t.owner+' (قبلی)'],...ppl],t.uid)}</select></div>
 <div class="prop"><span>مهلت</span>${btn('due:'+t.id,t.due?longDay(t.due)+(late(t)?' — عقب‌افتاده':''):'انتخاب تاریخ','calendar',late(t)?'danger':'')}</div>
 <div class="prop"><span>اولویت</span><div>${seg('اولویت',LEVELS.map((s,i)=>['set:level:'+i,s,t.level===i]))}</div></div>
 ${canRemind&&write?`<div class="prop"><span>هشدار زودتر</span><details><summary>${num((t.notifyBefore||[]).length)} زمان · پیش از ${esc(t.remind||'09:00')} روز مهلت</summary>${[[15,'۱۵ دقیقه'],[60,'یک ساعت'],[1440,'یک روز'],[2880,'دو روز'],[10080,'یک هفته']].map(([m,l])=>`<label class="todo"><input type="checkbox" data-early="${m}" ${(t.notifyBefore||[]).includes(m)?'checked':''}>${l} زودتر</label>`).join('')}<small>فقط زمان‌های آینده ارسال می‌شوند.</small></details></div>`:''}
 <div class="prop"><span>یادآوری</span><span>${clockField('remind',t.remind,!canRemind)}${canRemind?'':!validOwner?'<small>نام قبلی، مسئول فعال نیست.</small><button type="button" data-act="remind-owner" class="line-btn">انتخاب مسئول فعال</button>':!t.due?btn('due:'+t.id,'تعیین مهلت','calendar','line-btn'):'<small>کار انجام شده است.</small>'}</span></div>
 ${me.role==='guest'?'':`<div class="prop"><span>پروژه</span><select data-f="project" aria-label="پروژه">${opts(projectList(),t.project)}</select></div>`}<div class="prop"><span>برچسب‌ها</span><input data-f="tags" maxlength="200" dir="auto" aria-label="برچسب‌ها" placeholder="با ویرگول جدا کنید" value="${esc(t.tags||'')}"></div>
 ${me.role==='guest'?'':link('doc','سند',db.docs,'doc')+link('sheet','کاربرگ',db.sheets,'table')}
 <h3>چک‌لیست ${checks.length?`<small>${num(checks.filter(c=>c.d).length)} از ${num(checks.length)}</small>`:''}</h3>${checks.map((c,i)=>`<div class="todo ${c.d?'on':''}"><input type="checkbox" data-check="${i}" aria-label="${esc(c.t)}" ${c.d?'checked':''}><span dir="auto">${esc(c.t)}</span>${write?ibtn('uncheck:'+i,'حذف مورد','x'):''}</div>`).join('')}${write?'<form id="addcheck"><input name="t" maxlength="300" placeholder="مورد جدید و Enter" aria-label="مورد جدید چک‌لیست" style="width:100%" autocomplete="off"></form>':''}
 <h3>توضیحات</h3><textarea data-f="body" rows="6" dir="auto" aria-label="توضیحات" placeholder="جزئیات، لینک یا معیار پایان کار">${esc(t.body)}</textarea>`)
 p.scrollTop=top;if(!write)$$('input,select,textarea,.seg button,.prop>button',p).forEach(e=>e.disabled=true)
 enhanceChoice8(p,'.prop select');time9(p)
}

/* ========== پنجره‌ها ========== */
function pop(title,html){modal.className='';modal.innerHTML=`<div class="dhead"><h2>${title}</h2>${ibtn('close','بستن','x')}</div>${html}<p class="error" role="alert"></p>`;if(!modal.open)modal.showModal();time9(modal);enhanceChoice8(modal,'select[name=project],select[name=person],select[name=owner],select[name=taskuid],select[name=taskproject]');$('[autofocus]',modal)?.focus()}
const form=(id,body,ok)=>`<form id="${id}" class="stack">${body}<button class="primary">${ok}</button></form>`
const picks=(k,l,o,v)=>`<label>${l}<select name="${k}">${opts(o,v)}</select></label>`
const memberPicks=l=>`<details><summary>${l}</summary><p class="muted">مالک، مدیران و سازندهٔ پروژه همیشه دسترسی دارند.</p>${active().filter(p=>!['owner','admin','guest'].includes(p.role)&&p.id!==me.id).map(p=>`<label class="todo"><input type="checkbox" name="pm_${p.id}"><span>${esc(p.name)}</span></label>`).join('')}</details>`
function ask(q,yes,danger=true){return new Promise(done=>{
 const d=document.createElement('dialog');d.innerHTML=`<div class="stack"><p>${esc(q)}</p><div class="line"><button type="button" class="${danger?'danger ':''}line-btn" value="1">${yes}</button><button type="button" autofocus>انصراف</button></div></div>`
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

function newTask(state=0,due=''){
 S.ctx={state:+state||0,project:preferredProject('tasks'),due:due||(page==='calendar'?S.day:/^\d/.test(S.quick)&&page==='tasks'?S.quick:'')}
 S.quickOverrides={}
 pop('کار جدید',form('quick',`<div class="quick-raw"><label>درخواستت را بگو یا بنویس<textarea name="text" autofocus rows="2" maxlength="800" aria-label="درخواست کار" placeholder="مثلاً: بررسی گزارش خطاها فردا @${esc(me.name.split(' ')[0])} فوری"></textarea></label><div class="quick-voice-row">${btn('quickvoice','ضبط یا انتخاب ویس','mic','line-btn')}<small>عنوان و جزئیات به‌صورت پیشنهادی استخراج می‌شوند.</small></div><p class="quick-confidence" role="status"></p><div class="quick-voice-row">${btn('quickassist','بررسی دقیق‌تر توسط دستیار','chat','line-btn')}<small>فقط با انتخاب شما، متن و نام اعضا و پروژه‌های مجاز به GPT فرستاده می‌شود.</small></div><p class="quick-assist-state" role="status"></p></div><div class="quick-part"><b>پیش‌نمایش قابل ویرایش</b><small>پیش از ثبت بررسی کن</small></div><div class="parsed"></div>`,'ثبت کار'))
 modal.classList.add('quick-task');showParsed()
}
function quickDraft(){const parsed=parseQuick($('[name=text]',modal)?.value||'');return {uid:me.id,level:0,state:0,project:'',due:'',remind:'',...S.ctx,...parsed,warnings:parsed.warnings||[],...S.quickOverrides}}
function showParsed(){
 const e=$('.parsed',modal);if(!e)return;const o=quickDraft(),extraOpen=!!e.querySelector('details.quick-extra[open]')
 const field=(label,ic,control,full=false)=>`<label class="quick-field ${full?'quick-full':''}"><span class="quick-label">${icon(ic)}${label}</span>${control}</label>`
 e.innerHTML=field('عنوان کار','pencil',`<input name="tasktitle" required maxlength="300" value="${esc(o.title)}" placeholder="عنوان نهایی کار">`,true)
 +field('مسئول','users',`<select name="taskuid">${opts([['','بدون مسئول'],...active().map(p=>[p.id,p.name])],o.uid??'')}</select>`)
 +field('پروژه','folder',`<select name="taskproject">${opts(projectList(),o.project)}</select>`)
 +field('مهلت','calendar',`<input type="hidden" name="taskdue" value="${esc(o.due||'')}">${btn('quickdue',o.due?longDay(o.due):'بدون مهلت','calendar','line-btn')}`)
 +field('اولویت','up',`<select name="tasklevel">${opts(LEVELS.map((x,i)=>[i,x]),o.level)}</select>`)
 +`<details class="quick-extra quick-full" ${extraOpen||o.remind||o.state!==0?'open':''}><summary>گزینه‌های بیشتر${o.remind?' · یادآوری '+digits(o.remind):o.state!==0?' · '+STATES[o.state]:''}</summary><div class="quick-extra-fields">${field('وضعیت','check',`<select name="taskstate">${opts(STATES.map((x,i)=>[i,x]),o.state)}</select>`)}${field('ساعت یادآوری (اختیاری)','clock',clockField('taskremind',o.remind))}</div></details>`+o.warnings.map(x=>`<small class="quick-full quick-confidence">${esc(x)}</small>`).join('');enhanceChoice8(e,'select[name=taskuid],select[name=taskproject]')
}

function palette(){
 pop('','');modal.className='palette';modal.innerHTML=`<input type="search" id="pq" role="combobox" aria-expanded="true" aria-controls="hits" aria-label="جست‌وجو در همه‌چیز" placeholder="کار، سند، کاربرگ یا دستور…" autocomplete="off"><div class="hits" id="hits" role="listbox"></div>`
 $('#pq').focus();hits()
}
let searchTimer
function hits(){
 clearTimeout(searchTimer)
 const q=$('#pq').value.trim(),m=s=>window.SimbaSearch?window.SimbaSearch.matches(s,q):!q||s.toLowerCase().includes(q.toLowerCase()),a=[]
 if(write&&q)a.push(['create','ثبت کار: '+$('#pq').value,'plus','']);if(write&&!q)a.push(['new','کار جدید','plus','C'])
 for(const k in PAGES)if(allowed(k)&&m(PAGES[k][0]))a.push(['go:'+k,PAGES[k][0],PAGES[k][1],'صفحه'])
 if(q){
  const rank=(rows,n)=>window.SimbaSearch?window.SimbaSearch.rank(rows,q,n):rows.filter(x=>m(x.title)||m(x.body)||m(x.extra)).slice(0,n)
  for(const t of rank(db.tasks.map(t=>({...t,extra:[ownerOf(t),t.tags,project(t.project)?.title,t.steps].filter(Boolean).join(' ')})),8))a.push(['jump:'+t.id,t.title,'check',STATES[t.state]]);
  if(allowed('docs')&&q.length<=120)searchTimer=setTimeout(async()=>{
   try{
    const r=await api('/doc-find',{q})
    if(!modal.open||$('#pq')?.value.trim()!==q)return
    for(const id of r.ids){
     const x=find(db,'docs',id)
     if(x&&!a.some(x=>x[0]==='goto:doc:'+id))$('#hits').insertAdjacentHTML('beforeend',btn('goto:doc:'+id,esc(x.title)+' · متن سند','doc'))
    }
   }catch{}
  },320)
  if(allowed('docs'))for(const d of rank(db.docs,5))a.push(['goto:doc:'+d.id,d.title,'doc','سند']);
  if(allowed('sheets'))for(const s of rank(db.sheets.map(s=>({...s,extra:[...s.cols,...s.rows.map(r=>r.join(' '))].join(' ')})),5))a.push(['goto:sheet:'+s.id,s.title,'table','کاربرگ']);
  if(allowed('projects'))for(const p of rank(projects,5))a.push(['scope:'+p.id,p.title,'folder','پروژه'])
 }
 if(m('حالت تاریک روشن'))a.push(['pref:theme:'+(document.documentElement.classList.contains('dark')?'light':'dark'),'عوض کردن حالت روشن و تاریک','sun','ظاهر'])
 $('#hits').innerHTML=a.map(([act,t,i,k],n)=>`<button type="button" role="option" aria-selected="${n===(q&&a.length>1&&act&&write?1:0)}" data-act="${esc(act)}">${icon(i)}<span>${esc(t)}</span><small>${k}</small></button>`).join('')||empty('چیزی پیدا نشد.')
}
let prefTimer
function pref(k,v){me[k]=k==='size'?+v:v;theme();render(true);clearTimeout(prefTimer);const {theme:t,font,size,accent}=me;prefTimer=setTimeout(()=>api('/prefs',{theme:t,font,size,accent}).catch(fail),500)}
async function team(d){const r=await api('/team',d);modal.close();await load();r.key?pop('لینک دعوت',`<div class="stack"><p>این لینک یک‌بارمصرف است و ۲۴ ساعت اعتبار دارد. فقط برای خود عضو بفرستید.</p><input readonly dir="ltr" id="link" value="${esc('https://simba.example.invalid/#join='+r.key)}">${btn('copy','کپی لینک','','primary')}</div>`):toast('تغییرات ذخیره شد')}
const copyField=(l,v)=>`<label>${l}<input readonly dir="ltr" value="${esc(v)}"></label>`

/* ========== دستورها ========== */

const A={
 taskfilters(){const names=[...new Set(db.tasks.map(ownerOf).filter(Boolean))],scopes=[['all','همه'],['mine','کارهای من'],['late','عقب‌افتاده']];if(/^\d/.test(S.quick))scopes.push([S.quick,'مهلت '+longDay(S.quick)]);pop('فیلتر کارها',form('taskfilters',picks('scope','محدوده',scopes,S.quick)+picks('project','پروژه',[['','همهٔ پروژه‌ها'],['-','بدون پروژه'],...projects.map(p=>[p.id,p.title])],S.project)+picks('owner','مسئول',[['','همهٔ اعضا'],...names.map(x=>[x,x])],S.owner)+picks('view','نما',[['board','کانبان'],['list','فهرست']],S.view)+picks('boardorder','ترتیب کارت‌ها',[['due','موعد'],['manual','دستی']],boardOrder)+btn('reset-task-filters','پاک کردن فیلترها','','line-btn'),'اعمال فیلترها'));enhanceChoice8($('#taskfilters'),'select')},
 'reset-task-filters'(){S.project='';S.owner='';S.quick='all';modal.close();render(true)},

 invite9(k){A.person();const role=modal.querySelector('[name=role]');role.value=k;role.dispatchEvent(new Event('change',{bubbles:true}))},
 go,new:newTask,palette,close:()=>modal.close(),
 boardorder(v){if(['due','manual'].includes(v)){boardOrder=v;render(true)}},closepeek:closePeek,task(id){if(modal.open)modal.close();openPeek(id)},
 scope(id){if(id==='-'){S.project='-';S.quick='all';S.owner='';go('tasks');return}openProject(id)},
 hubmine(v){S.hubMine=v==='mine';render(true)},
 hubtasks(){if(!project(S.hubId))return;S.project=S.hubId;S.quick=S.hubMine?'mine':'all';S.owner='';go('tasks')},
 hubdocs(){if(!project(S.hubId))return;S.docProject=S.hubId;S.doc='';go('docs')},
 hubsheets(){if(!project(S.hubId))return;S.sheetProject=S.hubId;S.sheet='';go('sheets')},
 hubdoc(id){const x=find(db,'docs',id);if(!project(S.hubId)||!x||!projectMatch(x,S.hubId))return;S.docProject=S.hubId;S.doc=id;go('docs')},
 hubsheet(id){const x=find(db,'sheets',id);if(!project(S.hubId)||!x||!projectMatch(x,S.hubId))return;S.sheetProject=S.hubId;S.sheet=id;go('sheets')},
 refreshhubreminders(){return loadProjectReminders(S.hubId,true)},
 projectreminder(){const p=project(S.hubId);if(!p||me.role==='guest')return;S.rday=shift(today(),1);pop('یادآوری شخصی در '+esc(p.title),form('projectreminder',`<input type="hidden" name="project" value="${esc(p.id)}">${field('عنوان یادآوری','title','','required maxlength="500" autofocus')}<div class="two"><label>روز${btn('rday',longDay(S.rday),'calendar','line-btn')}</label><label>ساعت به وقت تهران${clockField('time','09:00')}</label></div><label>تکرار<select name="period">${opts([[0,'یک‌بار'],[1,'هر روز'],[7,'هر هفته']],0)}</select></label><small>این یادآوری فقط برای حساب شما و همین پروژه ثبت می‌شود.</small>`,'ثبت یادآوری'))},
 async projectremindercancel(id){const pid=S.hubId,r=hubReminderState(pid)?.rows.find(x=>String(x.id)===String(id));if(!project(pid)||!r||r.task)return;if(!await ask('این یادآوری شخصی لغو شود؟','لغو یادآوری'))return;const result=await api('/project-reminders',{project:pid,action:'cancel',id:r.id});if(result.error)throw Error(result.error);await loadProjectReminders(pid,true);toast('یادآوری لغو شد')},
 newproject(){pop('پروژهٔ جدید',form('projectform',field('نام پروژه','title','','required maxlength="100" autofocus')+picks('privacy','دسترسی',[['shared','همهٔ اعضای داخلی'],['private','فقط اعضای منتخب و مدیران']],'shared')+memberPicks('اعضای پروژهٔ خصوصی')+picks('notify','وقتی کاری تمام شد',[['no','اعلان معمول'],['yes','به من هم خبر بده']],'no')+picks('promote','وقتی کار عادی شروع شد',[['no','اولویت را عوض نکن'],['yes','اولویت را «مهم» کن']],'no'),'ساخت پروژه'))},
 async removepm(pair){
  const [project,uid]=pair.split('_')
  if(!await ask('دسترسی این عضو به پروژه قطع شود؟','قطع دسترسی'))return
  try{await api('/remove-member',{project,uid});modal.close();await load();toast('عضویت لغو شد')}
  catch(e){if(e.status===409)toast('ابتدا مسئول کارهای این عضو را تغییر دهید.',null,true);else fail(e)}
 },
 rules(id){const p=project(id);pop(esc(p.title),form('rulesform',`<input type="hidden" name="pid" value="${p.id}">`+picks('notify','وقتی کاری تمام شد',[['no','اعلان معمول'],['yes','به سازندهٔ پروژه خبر بده']],p.notify_done?'yes':'no')+picks('promote','وقتی کار عادی شروع شد',[['no','اولویت را عوض نکن'],['yes','اولویت را «مهم» کن']],p.promote?'yes':'no')+(p.members||[]).filter(uid=>uid!=p.created_by&&!['owner','admin'].includes(people.find(x=>x.id==uid)?.role)).map(uid=>btn('removepm:'+p.id+'_'+uid,'قطع عضویت '+esc(people.find(x=>x.id==uid)?.name||uid),'','line-btn')).join('')+(p.restricted?memberPicks('افزودن عضو به پروژه'):''),'ذخیرهٔ قواعد')+'<details id="rule-runs"><summary>تاریخچهٔ قواعد · ۳۰ رویداد اخیر</summary><div>در حال دریافت…</div></details>')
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
 more(){pop('بیشتر',`<div class="stack">${btn('palette','جست‌وجو','search','line-btn')}<div class="two" style="grid-template-columns:1fr 1fr">${['projects','calendar','sheets','docs','alerts','chat','team','prefs'].filter(allowed).map(k=>btn('go:'+k,PAGES[k][0],PAGES[k][1],'line-btn')).join('')}</div></div>`)},
 account(){S.tab='profile';go('prefs')},
 quickdue(){const o=quickDraft();pickDate(this,o.due||today(),v=>{S.quickOverrides.due=v||'';showParsed()})},
 async quickassist(){
  const f=$('#quick');if(!f)return;const raw=f.querySelector('[name=text]'),text=(raw.value||f.querySelector('[name=tasktitle]').value).trim();
  if(!text)throw Error('متن درخواست را ابتدا وارد کنید.');
  const b=f.querySelector('[data-act=quickassist]'),status=f.querySelector('.quick-assist-state'),snapshot={...S.quickOverrides},original=raw.value;
  b.disabled=true;status.textContent='⏳ در حال بررسی دقیق‌تر…';
  try{
   const first=await fetch('/quick-assist',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})}),request=await first.json().catch(()=>({}));
   if(!first.ok||!request.request_id)throw Error(request.error||'اتصال دستیار برقرار نیست.');
   for(let i=0;i<50;i++){
    await new Promise(resolve=>setTimeout(resolve,2000));if(!f.isConnected)return;
    const r=await api('/quick-assist-result?id='+encodeURIComponent(request.request_id));
    if(r.state==='failed')throw Error('بررسی دستیار ناموفق بود؛ پیشنهاد محلی را بررسی کنید.');
    if(r.state!=='done')continue;
    if(raw.value!==original){status.textContent='متن درخواست تغییر کرده؛ برای متن جدید دوباره بررسی دقیق‌تر را بزنید.';return}
    const d=r.draft||{},delta={};
    if(d.title)delta.title=d.title;if(d.due)delta.due=d.due;if(d.assignee)delta.uid=+d.assignee;if(d.project)delta.project=d.project;if(d.level!=='')delta.level=+d.level;if(d.remind)delta.remind=d.remind;
    for(const k in delta)if(S.quickOverrides[k]===snapshot[k])S.quickOverrides[k]=delta[k];
    showParsed();status.textContent='✨ پیشنهاد دستیار آماده است؛ قبل از ثبت بررسی کن. '+(d.text||'');return
   }
   status.textContent='زمان بررسی طولانی شد؛ همچنان می‌توانی پیشنهاد محلی را ثبت کنی.';
  }catch(e){if(f.isConnected)status.textContent=e.message||'بررسی دقیق‌تر انجام نشد.'}
  finally{if(f.isConnected)b.disabled=false}
 },
 quickvoice(){if(!window.SimbaWebVoice)throw Error('ابزار ضبط بارگذاری نشد.');window.SimbaWebVoice.open(async result=>{const t=$('#quick textarea[name=text]');if(!t)return;delete S.quickOverrides.title;t.value=result.text;showParsed();const e=$('#quick .quick-confidence');if(e)e.textContent=typeof result.confidence==='number'&&result.confidence<.75?'متن را با دقت بررسی کنید؛ بخشی از گفتار نامطمئن بود.':'متن ویس تبدیل شد. پیش‌نمایش را بررسی کنید.';t.focus()},{quick:true})},
 'chat-quick'(){chatQuick(!S.chatQuick)},
 'chat-older'(){return loadOlderChat()},
 'decor-toggle'(){window.SimbaDecor3D?.toggle();render(true)},
 'remind-owner'(){const input=$('#peek select[data-f=uid]');if(!input)return;if(input.nextElementSibling?.classList.contains('choose8')){input.nextElementSibling.click();return}input.focus();try{input.showPicker?.()}catch{}},
 webvoice(){if(!window.SimbaWebVoice)throw Error('ابزار ضبط بارگذاری نشد؛ صفحه را تازه‌سازی کنید.');window.SimbaWebVoice.recordInline($('#message'),async()=>{await poll();live(true);for(const s of [2500,6000])setTimeout(()=>poll().catch(()=>{}),s)})},
 avatarpick(){if(!window.SimbaAvatarCrop)throw Error('ابزار برش عکس بارگذاری نشد؛ صفحه را تازه‌سازی کنید.');window.SimbaAvatarCrop.choose(async jpeg=>{await api('/avatar',{jpeg});await load();toast('عکس پروفایل ذخیره شد')},e=>fail(Error(e)))},
 async avatarremove(){if(!await ask('عکس پروفایل حذف شود؟','حذف عکس'))return;await api('/avatar',{remove:true});await load();toast('عکس پروفایل حذف شد')},

 jump(id){modal.close();openPeek(id)},
 create(){const o=parseQuick($('#pq').value);modal.close();if(o.title)create({uid:me.id,...o})},
 done(id){const t=task(id);S.just=id;patch(id,{state:t.state===2?0:2},t.state===2?'دوباره باز شد':'انجام شد')},
 set(k,v){const s={state:STATES,level:LEVELS}[k][v];patch(S.peek,{[k]:+v},(k==='state'?'وضعیت: ':'اولویت: ')+s)},
 due(id){pickDate(this,task(id).due,v=>patch(id,{due:v},v?'مهلت: '+near(v):'مهلت برداشته شد'))},
 uncheck(i){patch(S.peek,{steps:packSteps(steps(task(S.peek)).filter((_,n)=>n!=i))},'مورد حذف شد')},
 async del(k,id){const n=find(db,k,id)?.title;if(k==='tasks'||await ask('«'+n+'» حذف شود؟','حذف')){if(modal.open)modal.close();remove(k,id)}},
 goto(k,id){const kind=k==='doc'?'docs':'sheets',x=find(db,kind,id);if(!x)return;if(k==='doc'){S.doc=id;if(S.docProject&&!projectMatch(x,S.docProject))S.docProject=''}else{S.sheet=id;if(S.sheetProject&&!projectMatch(x,S.sheetProject))S.sheetProject=''}go(kind)},
 week(n){S.week=shift(S.week,+n);if(page==='home')S.homeDay=shift(S.homeDay||today(),+n);render(true)},
 homeday(d){S.homeDay=d;render(true)},
 homeall(v){S.homeAll=v==='all';render(true)},
 pick(d){if(page==='home'){S.quick=d;go('tasks')}else{S.quick=S.quick===d?'all':d;render(true)}},
 quick(k){S.quick=k;render(true)},view(k){S.view=k;render(true)},day(d){S.day=d;render(true)},note(k){S.note=k;render(true)},tab(k){S.tab=k;render(true)},
 pref(k,v){if(modal.open)modal.close();pref(k,v)},
 async dochistory(id){
  const {rows}=await api('/document-history?id='+encodeURIComponent(id))
  if(id!==S.doc||S.edit)return
  pop('تاریخچهٔ سند',rows.map(r=>`<details><summary>${stamp(r.ts)} · ${num(r.block_count)} بلوک</summary><p>${esc(r.title)} · نسخهٔ ${num(r.rev)}</p><p dir="auto">${esc(r.preview)}</p></details>`).join('')||'<p>هنوز نسخه‌ای جایگزین نشده است.</p>')
 },
 async doc(id){if(window.SimbaNativeDocs?.active(S.doc)&&!await window.SimbaNativeDocs.finish())return;S.doc=id;S.edit=false;render(true)},async docedit(){if(S.edit&&!await window.SimbaNativeDocs.finish())return;S.edit=!S.edit;render(true)},
 async docnew(){if(!write)return;if(window.SimbaNativeDocs?.active(S.doc)&&!await window.SimbaNativeDocs.finish())return;const inHub=page==='project',pid=preferredProject('docs'),d={id:crypto.randomUUID(),title:'سند بدون عنوان',body:'',project:pid};commit(x=>{if(!find(x,'docs',d.id))x.docs.unshift({...d})});S.doc=d.id;if(inHub){S.docProject=pid||'-';go('docs')}S.edit=true;S.q='';render(true)},
 sheet(id){S.sheet=id;S.record=null;S.cell=null;S.cq='';S.rows=200;render(true)},morerows(){S.rows+=300;render(true)},
 sheetnew(){pop('کاربرگ جدید',form('sheetform',field('نام کاربرگ','title','','required maxlength="300" autofocus placeholder="مثلاً: بانک باگ‌ها"')+`<label>پروژه<select name="project">${opts(projectList(),preferredProject('sheets'))}</select></label>`,'ساخت کاربرگ'))},
 sheetedit(){const s=sheet();pop('تنظیمات کاربرگ',form('sheetform',`<input type="hidden" name="id" value="${s.id}">`+field('نام کاربرگ','title',s.title,'required maxlength="300"')+`<label>پروژه<select name="project">${opts(projectList(),s.project)}</select></label>`,'ذخیره')+(del?btn('del:sheets:'+s.id,'حذف کاربرگ','trash','danger'):''))},
 addrow(){const id=S.sheet,rid=crypto.randomUUID();S.cq='';commit(d=>{const s=find(d,'sheets',id);if(!s)return false;s.rowIds.push(rid);s.rows.push(s.cols.map(()=>''))});S.rows=Math.max(S.rows,sheet().rows.length);render(true);selectCell(sheet().rows.length-1,0)},
 async rowmenu(r){const row=[...sheet().rows[r]],id=S.sheet,rid=sheet().rowIds[r],cols=JSON.stringify(sheet().colIds),snapshot=JSON.stringify(sheet());if(await ask('این ردیف حذف شود؟','حذف ردیف')&&id===S.sheet&&snapshot===JSON.stringify(sheet()))rowEdit(+r,(s,i)=>{s.rowIds.splice(i,1);s.rows.splice(i,1)},'ردیف حذف شد',()=>commit(d=>{const s=find(d,'sheets',id);if(!s||cols!==JSON.stringify(s.colIds)||s.rowIds.includes(rid))return false;s.rowIds.splice(r,0,rid);s.rows.splice(r,0,[...row])},'برگردانده شد'))},
 col(i){const s=sheet(),old=i!==undefined;if(old&&!write)return A.sort(i,1);pop(old?'ستون «'+esc(s.cols[i])+'»':'ستون جدید',(old?`<div class="line" style="margin-bottom:1rem">${btn('sort:'+i+':1','صعودی','up','line-btn')}${btn('sort:'+i+':-1','نزولی','down','line-btn')}${S.sort[s.id]?btn('sort','بدون ترتیب'):''}</div>`:'')+form('colform',`<input type="hidden" name="i" value="${i??''}">${field('نام ستون','name',old?s.cols[i]:'','required maxlength="120"')}<label>نوع ستون<select name="type">${opts(Object.entries(TYPES),old?s.formats?.[i]||'text':'text')}</select></label>`,old?'ذخیرهٔ ستون':'افزودن ستون')+(old&&del&&s.cols.length>1?btn('dropcol:'+i,'حذف ستون','trash','danger'):''))},
 sort(c,d){if(modal.open)modal.close();c===undefined?delete S.sort[S.sheet]:S.sort[S.sheet]={c:+c,d:+d};render(true)},
 async dropcol(i){const id=S.sheet,name=sheet().cols[i],cid=sheet().colIds[i];if(!await ask('ستون «'+name+'» و همهٔ داده‌هایش حذف شود؟','حذف ستون'))return;modal.close();delete S.sort[id];S.cell=null;commit(d=>{const s=find(d,'sheets',id);if(!s||s.colIds[i]!==cid||s.cols[i]!==name||s.cols.length<2)return false;s.colIds.splice(i,1);s.cols.splice(i,1);s.formats?.splice(i,1);s.rows.forEach(r=>r.splice(i,1))},'ستون حذف شد')},
 say,async seen(id){await api('/seen',{id:+id});await poll();render()},async read(){await api('/read',{});await poll();render()},async retry(id){await api('/retry',{id:+id});await poll();render()},async cancel(id){await api('/cancel',{id:+id});await poll();render();toast('یادآوری لغو شد')},
 async opennote(id,t){openPeek(t);await api('/seen',{id:+id});await poll();render()},
 async snooze(id){const n=feed.notes.find(x=>x.id==id);await api('/reminder',{ts:Math.floor(Date.now()/1000)+3600,text:n.text.replace(/^یادآوری • /,'').slice(0,500),period:0});await api('/seen',{id:+id});await poll();render();toast('یک ساعت دیگر یادآوری می‌شود')},
 reminder(d){S.rday=d&&d>=today()?d:shift(today(),1);pop('یادآوری جدید',form('reminder',`${field('چه چیزی را یادآوری کنم؟','text','','required maxlength="500" autofocus')}<div class="two"><label>روز${btn('rday',longDay(S.rday),'calendar','line-btn')}</label><label>ساعت به وقت تهران${clockField('time','09:00')}</label></div><label>تکرار<select name="period">${opts([[0,'یک‌بار'],[1,'هر روز'],[7,'هر هفته']],0)}</select></label>`,'ثبت یادآوری'))},
 rday(){pickDate(this,S.rday,v=>{S.rday=v;$('[data-act=rday] span',modal).textContent=longDay(v)},false)},
 person(id){const p=people.find(x=>x.id==id),r=Object.entries(ROLES).filter(([k])=>k!=='owner'&&(k!=='admin'||me.role==='owner'));pop(p?'مدیریت '+esc(p.name):'دعوت عضو',form('personform',`<input type="hidden" name="id" value="${id||''}">${field('نام نمایشی','name',p?.name,'required maxlength="60"')}${field('نام کاربری (انگلیسی، دست‌کم ۳ کاراکتر)','username',p?.username,'required dir="ltr" autocapitalize="none" pattern="[a-zA-Z0-9][a-zA-Z0-9._\\-]{2,31}" '+(p?'readonly':''))}<label>نقش<select name="role">${opts(r,p?.role||'member')}</select></label><small id="rights">${RIGHTS[p?.role||'member']}</small>`,p?'ذخیرهٔ تغییرات':'ساخت لینک دعوت')+(p?`<div class="line" style="margin-top:1rem">${p.active?btn('op:invite:'+id,p.pending?'دعوت دوباره':'لینک تغییر رمز','','line-btn')+btn('op:signout:'+id,'خروج از دستگاه‌ها'):''}${p.expires>Date.now()/1000?btn('op:revoke:'+id,'لغو لینک'):''}${p.active?btn('op:disable:'+id,'غیرفعال کردن','','danger'):btn('op:enable:'+id,'فعال کردن')}</div>`:''))},
 async op(op,id){const q={invite:['لینک قبلی باطل و لینک تازه ساخته شود؟','ساخت لینک'],signout:['همهٔ نشست‌ها و مجوزهای این عضو لغو شوند؟','خروج از دستگاه‌ها'],disable:['دسترسی این عضو قطع شود؟','غیرفعال کردن'],enable:['این عضو دوباره فعال شود؟','فعال کردن'],revoke:['لینک فعلی باطل شود؟','لغو لینک']}[op];if(await ask(...q))await team({op,id:+id})},
 async copy(){const v=$('#link').value;try{await navigator.clipboard.writeText(v)}catch{$('#link').select();document.execCommand('copy')}toast('کپی شد')},
 async install(){if(installPrompt){await installPrompt.prompt();installPrompt=null}else pop('نصب سیمبا','<div class="stack"><p><b>آیفون:</b> در Safari از منوی اشتراک‌گذاری، Add to Home Screen را بزنید.</p><p><b>اندروید و دسکتاپ:</b> در منوی Chrome گزینهٔ Install app را بزنید.</p></div>')},
 async push(v){await changePush(v==='on');render(true);toast(v==='on'?'اعلان این دستگاه روشن شد':'اعلان این دستگاه خاموش شد')},
 async offline(){if(enabled()){if((readLocal(queueKey(me.id))||[]).length&&!await ask('پیش‌نویس‌های ارسال‌نشده پاک شوند؟','پاک کردن'))return;dropLocal(queueKey(me.id));clearDevice()}else{localStorage.setItem('simba-allow',JSON.stringify(me.id));remember()}render(true)},
 async logout(){if(pending.length&&!await ask('تغییرهای ذخیره‌نشده از بین می‌روند. خارج می‌شوید؟','خروج'))return;pending=[];if(readLocal('simba-push')===me.id)try{await changePush(false)}catch{dropLocal('simba-push')}clearDevice();dropLocal(queueKey(me.id));await api('/logout',{});location.replace('/')},
 async memory(){
  const cfg=await api('/assistant-memory')
  const times=[...new Set([1800,7200,21600,86400,cfg.seconds])].sort((a,b)=>a-b).map(n=>[n,num(n/60)+' دقیقه'])
  pop('حافظهٔ دستیار',form('memoryform',picks('depth','تعداد گفت‌وگوهای اخیر',Array.from({length:17},(_,i)=>[i,i?num(i):'خاموش']),cfg.depth)+picks('seconds','بازهٔ زمانی',times,cfg.seconds)+'<p>فقط پیام‌های همین حساب و همین اتصال همراه درخواست بعدی فرستاده می‌شوند.</p><label><input type="checkbox" name="reset" value="yes"> حافظه از همین لحظه شروع شود</label><small>شروع دوباره یا خاموش کردن حافظه، استفاده از پیام‌های قبلی را متوقف می‌کند. تاریخچهٔ گفت‌وگو باقی می‌ماند.</small>','ذخیره'))
 },
 async disconnect(){if(await ask('همهٔ مجوزهای ChatGPT و Codex لغو شوند؟','لغو همه')){await api('/disconnect',{});toast('دسترسی‌ها لغو شدند')}},
 plugin(){pop('اتصال به ChatGPT و Codex',`<div class="stack"><section class="group"><b>دستیار تیمی</b><p>${feed.team_ai?'فعال برای این حساب؛ متن و متن تبدیل‌شدهٔ صوت به OpenAI ارسال می‌شود.':feed.ai?'خاموش برای این حساب.':'منتظر تنظیم کلید توسط مالک تیم.'}</p>${feed.ai?btn('say:'+(feed.team_ai?'خاموش کردن دستیار تیمی':'فعال کردن دستیار تیمی'),feed.team_ai?'خاموش کردن':'فعال کردن','','line-btn'):''}</section><section id="substatus" aria-live="polite">در حال بررسی اشتراک‌ها…</section><ol style="margin:0;padding-inline-start:1.2rem"><li>در بخش Plugins یک سرور MCP با نام Simba بسازید.</li><li>آدرس زیر را وارد و OAuth را انتخاب کنید.</li><li>روش ثبت را Dynamic Client Registration بگذارید.</li></ol><label>آدرس سرور<input readonly id="link" dir="ltr" value="${esc('https://simba.example.invalid')}/mcp"></label>${btn('copy','کپی آدرس','','primary')}${btn('manual','ثبت خودکار کار نکرد؟ تنظیم دستی')}</div>`)
 const box=$('#substatus')
 api('/connection-status').then(({subscriptions,connected,recent=[]})=>{
  if(!box.isConnected)return
  box.innerHTML='<strong>اتصال به دامنهٔ اصلی · '+(connected?'مجوز فعال':'در انتظار ورود')+'</strong><p>مسیر ارسال رویدادهای این حساب</p>'+[['sub_','درخواست کار'],['msg_','پیام متنی'],['voc_','پیام صوتی']].map(([key,title])=>{
   const rows=subscriptions.filter(r=>r.event===key)
   const status=!rows.length?'غیرفعال':rows.length>1?'چند اشتراک فعال · ارسال متوقف است':(rows[0].current?'simba.example.invalid':'اتصال قبلی')+' · تا '+stamp(rows[0].expires)
   const last=recent.find(r=>r.event===key)
   const phase=last&&({done:'پردازش شد',queued:'در صف',sending:'در حال ارسال',sent:'منتظر پاسخ',failed:'ناموفق'}[last.state]||'پایان نیافته')
   return '<p><b>'+title+'</b> · '+esc(status)+(last?'<br><small>آخرین درخواست · <bdi>'+esc(last.domain)+'</bdi> · '+stamp(last.created)+' · '+esc(phase)+'</small>':'')+'</p>'
  }).join('')+btn('plugin','بررسی دوباره','refresh','line-btn')
 }).catch(()=>{box.textContent='وضعیت اشتراک در دسترس نیست.'})
},
 manual(){pop('تنظیم دستی اتصال',form('pluginform','<p>در User-Defined OAuth Client آدرس Callback URL را کپی کنید و اینجا بگذارید.</p>'+field('Callback URL','callback','','required type="url" dir="ltr"'),'دریافت شناسهٔ اتصال'))},
 bot(){pop('ربات بلهٔ تیم',form('bot',field('توکن ربات','token','','required type="password" dir="ltr" autocomplete="off"')+'<small>فقط توکن همین ربات قابل جایگزینی است.</small>','بررسی و ذخیره'))},
 aikey(){pop('کلید هوش مصنوعی',form('aikey','<small>با ذخیرهٔ کلید، دستیار تیمی برای همه حساب‌های فعال پیش‌فرض می‌شود؛ متن درخواست آزاد و متن حاصل از Vosk به OpenAI ارسال می‌شود و هزینه مصرف دارد. تغییر وظایف فقط با تأیید کاربر انجام می‌شود. اعضا می‌توانند دستیار تیمی را خاموش کنند. کلید فقط روی سرور می‌ماند.</small>'+field('کلید OpenAI','key','','type="password" dir="ltr" autocomplete="off" required'),'ذخیرهٔ کلید')+(feed.ai?btn('aioff','حذف کلید و توقف پردازش','','danger'):''))},
 async aioff(){if(await ask('پردازش هوش مصنوعی برای کل تیم متوقف شود؟','توقف')){await api('/ai-key',{key:''});modal.close();await load()}},
 async pair(){const w=window.open('about:blank','_blank');if(w)w.opener=null;let r;try{r=await api('/pair',{})}catch(e){w?.close();throw e}const url='https://ble.ir/'+encodeURIComponent(feed.bot)+'?start='+r.code;if(w)w.location.replace(url);pop('اتصال به بله',`<div class="stack"><a id="baleLink" href="${url}" target="_blank" rel="noopener noreferrer">باز کردن ربات در بله</a><p>در بله «شروع» را بزنید. اگر متصل نشد، تا ۱۰ دقیقه این دستور را در گفت‌وگوی خصوصی ربات بفرستید و به کسی ندهید.</p><input readonly dir="ltr" id="link" value="/start ${r.code}">${btn('copy','کپی دستور','','primary')}</div>`)},
 async unlink(){if(await ask('همگام‌سازی با بله قطع شود؟','قطع اتصال')){await api('/unlink',{});await load()}}
}

const F={
 async projectreminder(d){const title=String(d.title||'').trim(),ts=Date.parse(S.rday+'T'+d.time+':00+03:30')/1000,period=Number(d.period);if(me.role==='guest'||!project(d.project)||!title||title.length>500||!Number.isFinite(ts)||ts<=Date.now()/1000||![0,1,7].includes(period))throw Error('عنوان، پروژه و زمان آینده معتبر را انتخاب کنید.');const result=await api('/project-reminders',{project:d.project,action:'create',title,ts,period});if(result.error)throw Error(result.error);modal.close();await loadProjectReminders(d.project,true);toast('یادآوری شخصی ثبت شد')},

 taskfilters(d){const scopes=['all','mine','late',S.quick];if(!scopes.includes(d.scope)||!['board','list'].includes(d.view)||!['due','manual'].includes(d.boardorder))throw Error('مقدار فیلتر معتبر نیست.');S.quick=d.scope;S.project=d.project==='-'||project(d.project)?d.project:'';S.owner=db.tasks.some(t=>ownerOf(t)===d.owner)?d.owner:'';S.view=d.view;boardOrder=d.boardorder;modal.close();render(true)},

 homequick(d,f){if(!write)return;const o=parseQuick(d.text);if(!o.title)throw Error('عنوان کار را وارد کنید.');f.reset();create({uid:me.id,...o,due:o.due||S.homeDay||today()})},
 async auth(d){const join=location.hash.startsWith('#join='),r=await api(join?'/accept':'/login',{...d,key:location.hash.slice(6)});if(join)history.replaceState(null,'','/');await load();if(join)pop('به سیمبا خوش آمدید','<p>نام کاربری شما برای ورودهای بعدی: <b dir="ltr">'+esc(r.username)+'</b></p>')},
 quick(d){if(!write)return;const title=d.tasktitle.trim();if(!title)throw Error('عنوان کار را هم بنویسید.');const uid=d.taskuid?+d.taskuid:null,due=d.taskdue||'',remind=d.taskremind||'';if(remind&&(!uid||!due))throw Error('برای یادآوری، مسئول و تاریخ مهلت را انتخاب کنید.');if(remind&&Date.parse(due+'T'+remind+':00+03:30')<=Date.now())throw Error('زمان یادآوری باید در آینده باشد.');const o={title,uid,due,remind,project:d.taskproject||'',level:+d.tasklevel,state:+d.taskstate};modal.close();create(o)},
 addcheck(d,f){const v=d.t.trim();if(!v)return;const next=packSteps([...steps(task(S.peek)),{t:v,d:false}]);if(next.length>5000)throw Error('چک‌لیست بیش از حد بلند شده است.');f.reset();document.activeElement.blur();patch(S.peek,{steps:next});drawPeek(true);$('#addcheck input')?.focus()},
 sheetform(d){const t=d.title.trim();if(!t)throw Error('نام کاربرگ لازم است.');const inHub=page==='project';modal.close();if(d.id)commit(x=>{const s=find(x,'sheets',d.id);if(!s)return false;s.title=t;s.project=d.project||''},'تنظیمات کاربرگ ذخیره شد');else{const s={id:crypto.randomUUID(),title:t,project:d.project||'',cols:['عنوان','وضعیت','مسئول','مهلت'],formats:['text','text','text','text'],rowIds:[crypto.randomUUID()],colIds:Array.from({length:4},()=>crypto.randomUUID()),rows:[['','','','']]};commit(x=>{if(!find(x,'sheets',s.id))x.sheets.unshift(structuredClone(s))},'کاربرگ ساخته شد');if(inHub||S.sheetProject&&!projectMatch(s,S.sheetProject))S.sheetProject=s.project||'-';S.sheet=s.id;if(inHub)go('sheets');else A.sheet(s.id)}},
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
 async message(d,f){const t=d.text.trim();if(!t)return;f.reset();await say(t)},
 async reminder(d){const ts=Date.parse(S.rday+'T'+d.time+':00+03:30')/1000;if(!(ts>Date.now()/1000))throw Error('زمانی در آینده انتخاب کنید.');await api('/reminder',{ts,text:d.text,period:+d.period});modal.close();await poll();render();toast('یادآوری ثبت شد')},
 async personform(d){await team({...d,id:+d.id,op:d.id?'edit':'create'})},
 async profile(d){await api('/profile',d);await load();toast('حساب ذخیره شد')},
 async bot(d){await api('/bot',d);modal.close();await load();toast('ربات تأیید شد')},
 async aikey(d){await api('/ai-key',d);modal.close();await load();toast('کلید ذخیره شد')},
 async memoryform(d){
  await api('/assistant-memory',{depth:+d.depth,seconds:+d.seconds,reset:d.reset==='yes'})
  modal.close();toast('تنظیمات حافظه ذخیره شد')
 },
 async pluginform(d){const r=await api('/register',{redirect_uris:[d.callback.trim()]}),o='https://simba.example.invalid';pop('تنظیمات اتصال',`<div class="stack"><label>OAuth client ID<input readonly id="link" dir="ltr" value="${esc(r.client_id)}"></label>${btn('copy','کپی شناسه','','primary')}<p>Client secret را خالی، Token endpoint auth method را none و PKCE (S256) را روشن بگذارید. OIDC خاموش باشد.</p>${copyField('Default scopes','tasks.read offline_access')}${[['Server URL','/mcp'],['Auth URL','/authorize'],['Token URL','/token'],['Authorization server base',''],['Resource','/mcp']].map(([l,p])=>copyField(l,o+p)).join('')}</div>`)}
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
document.addEventListener('submit',e=>{
 e.preventDefault();const f=e.target,k=f.getAttribute('id'),b=$('button:not([type=button])',f),err=$('.error',f.closest('dialog,.auth')||f);if(!F[k])return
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
 const t=e.target
 if(t.id==='search'&&!e.isComposing){S.q=t.value;render()}
 if(t.id==='cq'&&!e.isComposing){S.cq=t.value;S.cell=null;$('.grid').outerHTML=gridHTML(sheet())}
 if(t.id==='pq'&&!e.isComposing)hits()
 if(t.closest('#quick')){
  if(t.name==='text'&&!e.isComposing){delete S.quickOverrides.title;showParsed()}
  else if(t.name==='tasktitle')S.quickOverrides.title=t.value
  else if(t.name==='taskuid')S.quickOverrides.uid=t.value?+t.value:null
  else if(t.name==='taskproject')S.quickOverrides.project=t.value
  else if(t.name==='tasklevel')S.quickOverrides.level=+t.value
  else if(t.name==='taskstate')S.quickOverrides.state=+t.value
  else if(t.name==='taskremind')S.quickOverrides.remind=t.value
 }
 if(t.id==='docbody'||t.id==='doctitle'){clearTimeout(docTimer);docTimer=setTimeout(saveDoc,1200)}
})
document.addEventListener('change',e=>{
 const t=e.target,f=t.dataset.f
 if(t.id==='owner'){S.owner=t.value;t.blur();render(true)}
 if(t.id==='project'){S.project=t.value;t.blur();render(true)}
 if(t.id==='sheet-project-filter'){if(window.SimbaWorkbook?.active()){t.value=S.sheetProject;if(t.nextElementSibling?.classList.contains('choose8'))choiceButton8(t.nextElementSibling,t);toast('پس از پایان ویرایش یا ذخیره کاربرگ، فیلتر را تغییر دهید.',null,true);return}S.sheetProject=t.value;S.sheet='';S.record=null;t.blur();render(true);return}
 if(t.id==='doc-project-filter'){const next=t.value,apply=()=>{S.docProject=next;S.doc='';S.edit=false;t.blur();render(true)};if(window.SimbaNativeDocs?.active(S.doc)){window.SimbaNativeDocs.finish().then(ok=>{if(ok)apply();else if(t.isConnected){t.value=S.docProject;if(t.nextElementSibling?.classList.contains('choose8'))choiceButton8(t.nextElementSibling,t)}}).catch(fail)}else apply();return}
 if(t.id==='docproject'){const id=S.doc,v=t.value;t.blur();commit(d=>{const x=find(d,'docs',id);if(!x)return false;x.project=v},'پروژهٔ سند عوض شد')}
 if(t.id==='font')pref('font',t.value)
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
 const t=e.target,free=!t.matches('input,textarea,select')
 const tab=t.closest('[role=tab]');if(tab&&['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){const tabs=[...tab.closest('[role=tablist]').querySelectorAll('[role=tab]:not([disabled])')],i=tabs.indexOf(tab);if(i>=0&&tabs.length){e.preventDefault();const n=e.key==='Home'?0:e.key==='End'?tabs.length-1:(i+(e.key==='ArrowLeft'?1:-1)+tabs.length)%tabs.length;tabs[n].focus();tabs[n].click();return}}
 if((e.ctrlKey||e.metaKey)&&e.code==='KeyK'){e.preventDefault();return palette()}
 if(t.id==='pq'){
  const a=$$('#hits button'),i=a.findIndex(b=>b.getAttribute('aria-selected')==='true')
  if(e.key==='Enter'){e.preventDefault();a[i]?.click()}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();const n=(i+(e.key==='ArrowDown'?1:-1)+a.length)%a.length;a[i]?.setAttribute('aria-selected','false');a[n]?.setAttribute('aria-selected','true');a[n]?.scrollIntoView({block:'nearest'})}
  return
 }
 if(t.closest('#message')&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();return t.form.requestSubmit()}
 if(t.matches('#peek .title')&&e.key==='Enter'){e.preventDefault();return t.blur()}
 if(modal.open||$('#pop').open)return
 if(e.key==='Escape'&&S.peek)return closePeek()
 if(t.matches('.grid td'))return gridKeys(e,t)
 const c=t.closest('[data-drag]');if(c&&e.shiftKey&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();const s=task(c.dataset.drag).state+(e.key==='ArrowLeft'?1:-1);if(s>=0&&s<3)patch(c.dataset.drag,{state:s},'وضعیت: '+STATES[s]);return}
 if(!free||e.ctrlKey||e.metaKey||e.altKey)return
 if(e.code==='KeyC'&&write){e.preventDefault();newTask()}
 if(e.code==='Slash'){e.preventDefault();palette()}
})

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
if(!navigator.onLine&&navigator.serviceWorker?.controller)location.replace('/offline.html')
else if(location.hash.startsWith('#join='))login()
else load().catch(e=>{if(!$('.auth')){root.innerHTML=`<div class="boot"><p>${esc(e.message)}</p><button type="button" class="primary" id="again">تلاش دوباره</button></div>`;$('#again').onclick=()=>location.reload()}})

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
 const fmt=n=>n.toLocaleString('fa-IR',{maximumFractionDigits:2}),pct=n=>fmt(n*100)+'٪',bytes=n=>{const i=Math.min(4,Math.max(0,Math.floor(Math.log(Math.abs(n)||1)/Math.log(1024))));return '<bdi dir="ltr">'+fmt(n/1024**i)+' '+['B','KiB','MiB','GiB','TiB'][i]+'</bdi>'},dt=t=>new Date(t*1000).toLocaleString('fa-IR',{timeZone:'Asia/Tehran',dateStyle:'short',timeStyle:'short'})
 const parts=[['مصرف‌شده',d.used,'var(--accent)'],['رزرو',d.reserved,'#d59b46'],['قابل استفاده',d.available,'#29a687']]
 const table=(title,labels,rows,open=false)=>'<details '+(open?'open':'')+'><summary>'+title+'</summary><div class="dswrap"><table><thead><tr>'+labels.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></details>'
 const ratio=d.used/(d.used+d.available),health=ratio>=.95?'اضطراری':ratio>=.9?'بحرانی':ratio>=.8?'هشدار':ratio>=.7?'نیازمند توجه':'عادی'
 const growth=[7,30,90].map(days=>{
 const h=d.trend.filter(x=>x[0]>=d.ts-days*86400-3600)
 if(h.length<days||d.ts-h[0][0]<(days-1)*86400)return [num(days)+' روز','داده کافی نیست','—']
 const daily=(h[0][2]-d.available)*86400/(d.ts-h[0][0])
 return [num(days)+' روز',bytes(daily),ratio>=.9?'از آستانه گذشته':daily<=0?'رشد مثبت ندارد':num(Math.ceil((d.available-.1*(d.used+d.available))/daily))+' روز']
 })
 el.innerHTML='<section><div class="dslabel"><strong>'+bytes(d.available)+' آزاد از '+bytes(d.total)+'</strong><span>'+pct(ratio)+' مصرف قابل تخصیص · '+health+'</span></div><div class="dsmeter">'+parts.map(([k,n,c])=>'<i style="width:'+n/d.total*100+'%;background:'+c+'"></i>').join('')+'</div><div class="dslabel">'+parts.map(([k,n,c])=>'<span><i style="background:'+c+'"></i>'+k+' '+bytes(n)+'</span>').join('')+'</div><p>مصرف inode '+pct(1-d.ifree/d.inodes)+' · آخرین نمونه به وقت تهران '+dt(d.ts)+(d.stale?' · داده قدیمی است':'')+'</p></section>'+
 table('فضای مصرفی منتخب',['بخش','اندازه'],[['دیتابیس PostgreSQL',bytes(d.database)],['برنامه',bytes(d.app)],['پشتیبان‌های زمان‌بندی‌شده',bytes(d.backup)],['ابزارها و نسخه‌های کاری بدون پوشه پشتیبان',bytes(Math.max(0,d.tools-d.backup))]],true)+
 table('روند رشد و تخمین خطی تا آستانه ۹۰٪',['بازه','رشد روزانه','زمان تقریبی'],growth,true)+
 table('پایگاه داده · ایندکس در کل لحاظ شده',['جدول','حجم کل','ایندکس','تعداد تقریبی'],d.tables.map(t=>['<bdi>'+esc(t.relname)+'</bdi>',bytes(t.bytes),bytes(t.idx),num(t.rows)]))+
 table('پروژه‌ها · حجم منطقی داده پایه، بدون بلوک‌ها و پیوست‌ها',['پروژه','موجودیت','حجم JSON'],d.projects.map(p=>[esc(p.name),num(p.items),bytes(p.bytes)]))+
 table('۲۵ سند حجیم‌تر · اندازهٔ بلوک‌های ذخیره‌شده بدون ایندکس',['سند','پروژه','ویرایشگر داخلی','ویرایشگر پیشین'],(d.documents||[]).map(x=>[esc(x.title),esc(x.project),bytes(x.native),bytes(x.legacy)]))+
 table('پشتیبان‌ها · '+num(d.count)+' نسخه، نمایش حداکثر ۳۰ مورد اخیر',['ایجاد به وقت تهران','اندازه'],d.copies.map(c=>[dt(c.time),bytes(c.bytes)]))+
 '<p>اندازه‌های منطقی پروژه‌ها بخشی از محتوای پایگاه داده‌اند. در محاسبه دیسک آن‌ها را دوباره جمع نکنید.</p>'
 }catch(e){el.textContent='دریافت وضعیت دیسک ناموفق بود. '+e.message}
}

async function openAlert(id,refresh=false){
 if(refresh){
  if(modal.open||S.peek||page==='docs')return toast('اعلان تازه در صندوق شماست.')
  try{await pull();feed=chatFeed(await api('/feed'))}catch{return toast('دریافت اعلان ممکن نشد.',null,true)}
 }
 if(!me||modal.open||S.peek)return
 const target=feed.notes?.find(n=>String(n.id)===String(id))?.task
 if(target&&task(target))openPeek(target)
 else go('alerts')
}
function clockField(key,value='',disabled=false){
 return `<input type="hidden" ${key==='remind'?'data-f="remind"':'name="'+key+'"'} value="${esc(value||'')}"><button class="sim-time line-btn" type="button" aria-haspopup="dialog" ${disabled?'disabled':''}>${icon('clock')}<span>${value?digits(value):'انتخاب ساعت'}</span></button>`
}
document.addEventListener('click',e=>{
 const button=e.target.closest('.sim-time')
 if(!button||button.disabled)return
 e.preventDefault()
 const input=button.previousElementSibling,dlg=document.createElement('dialog')
 dlg.className='sim-clock'
 dlg.setAttribute('aria-label','ساعت یادآوری به وقت تهران')
 const pad=i=>String(i).padStart(2,'0')
 const list=(text,n)=>'<label>'+text+'<select aria-label="'+text+'">'+Array.from({length:n},(_,i)=>'<option value="'+pad(i)+'">'+digits(pad(i))+'</option>').join('')+'</select></label>'
 dlg.innerHTML='<header>ساعت تهران · ۲۴ ساعته<button type="button" aria-label="بستن">×</button></header><section dir="ltr">'+list('ساعت',24)+'<b>:</b>'+list('دقیقه',60)+'</section><div>'+['08:00','09:00','12:00','16:30'].map(t=>'<button type="button" dir="ltr" data-hour="'+t+'">'+digits(t)+'</button>').join('')+'</div><footer><button type="button" class="primary">تأیید ساعت</button>'+(input.name!=='time'?'<button type="button">پاک کردن</button>':'')+'</footer>'
 const [h,m]=dlg.querySelectorAll('select')
 function set(v){[h.value,m.value]=v.split(':')}
 set(input.value||'09:00')
 dlg.onclick=event=>{
  const b=event.target.closest('button')
  if(!b)return
  if(b.dataset.hour)return set(b.dataset.hour)
  dlg.close()
  if(!b.closest('footer')||!input.isConnected)return
  input.value=b.classList.contains('primary')?h.value+':'+m.value:''
  button.innerHTML=icon('clock')+'<span>'+esc(digits(input.value||'انتخاب ساعت'))+'</span>'
  input.dispatchEvent(new Event('input',{bubbles:true}))
  input.dispatchEvent(new Event('change',{bubbles:true}))
 }
 dlg.addEventListener('close',()=>dlg.remove(),{once:true})
 document.body.append(dlg);dlg.showModal();h.focus()
})
