/* Shared relation UI. Every label is textContent; server determines ACL and counts. */
(()=>{'use strict';
const kinds=[['','همه موارد'],['project','پروژه'],['task','کار'],['subtask','زیرکار'],['document','سند'],['block','بلوک سند'],['sheet','کاربرگ'],['record','رکورد'],['requirement','نیازمندی'],['service','سرویس'],['bug','باگ'],['test','سناریوی تست'],['meeting','جلسه'],['decision','مصوبه'],['release','نسخه انتشار'],['user','عضو']];
const el=(tag,cls,txt)=>{const a=document.createElement(tag);if(cls)a.className=cls;if(txt!==undefined)a.textContent=String(txt);return a};
const append=(a,...items)=>{for(const x of items.flat(Infinity))if(x!==null&&x!==undefined)a.append(x.nodeType?x:document.createTextNode(String(x)));return a};
const btn=(text,fn,cls='')=>{let b=el('button','rl-btn '+cls,text);b.type='button';b.onclick=fn;return b};
const row=(...x)=>append(el('div','rl-row'),x),sub=x=>el('small','rl-sub',x),grow=()=>el('span','rl-grow');
const choice=(opts,value='')=>{let s=el('select');for(const [v,t] of opts){let o=el('option','',t);o.value=String(v);s.append(o)}s.value=String(value);return s};
const input=(label,value='',type='text')=>{let e=el('input');e.type=type;e.value=value;e.setAttribute('aria-label',label);return e};
const field=(label,control)=>append(el('label','rl-field'),el('span','',label),control);
const num=v=>new Intl.NumberFormat('fa-IR').format(Number(v)||0);
const faDate=v=>{if(!v)return '';try{return new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'medium',timeZone:'Asia/Tehran'}).format(new Date(v+'T12:00:00+03:30'))}catch{return v}};
const endpoint=x=>({kind:x.kind,id:String(x.id),scope:x.scope||''});
const key=x=>[x.kind,x.scope||'',x.id].join(':');
const url=(path,q={})=>path+'?'+new URLSearchParams(Object.entries(q).filter(([,v])=>v!==undefined&&v!==null&&v!==''));
const api=async(s,path,d)=>{if(s.cfg.api)return s.cfg.api(path,d);const r=await fetch(path,d===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});let j=await r.json();if(!r.ok||j.error)throw Error(j.error||'عملیات انجام نشد.');return j};
const request=(s,path,args={})=>api(s,url(path,{...s.ref,...args}));
const role=s=>s.cfg.user?.role;
function status(s,t,bad=false){if(!s.dialog.isConnected)return;s.msg.textContent=t||'';s.msg.classList.toggle('rl-error',bad)}
async function busy(s,b,f){if(s.busy)return;s.busy=true;if(b)b.disabled=true;status(s,'در حال انجام…');try{await f();status(s,'انجام شد.')}catch(e){status(s,e.message||'عملیات انجام نشد.',true)}finally{s.busy=false;if(b?.isConnected)b.disabled=false}}
function confirmInline(s,text,fn){let d=el('div','rl-confirm');append(d,el('p','',text),row(grow(),btn('انصراف',()=>d.remove()),btn('تأیید',()=>{d.remove();fn()},'danger')));s.msg.after(d)}
function openTarget(s,x){if(s.cfg.openEntity){s.cfg.openEntity(x);return}if(x.href&&x.href.startsWith('/#'))window.open(x.href,'_blank','noopener')}
function entityRow(s,x,caption=null){
 let a=el('article','rl-item');let title=btn(x.title||'بدون عنوان',()=>openTarget(s,x),'plain');title.dir='auto';let tag=el('span','rl-pill',x.kind_label||x.kind);let direct=el('a','rl-direct','لینک مستقیم');if(x.href&&x.href.startsWith('/#')){direct.href=x.href;direct.target='_blank';direct.rel='noopener'}else direct.hidden=true;
 append(a,row(title,grow(),tag,direct),caption?sub(caption):null);
 let meta=[];if(x.status!==null&&x.status!==undefined&&x.kind==='task')meta.push(['برای انجام','در حال انجام','انجام شده'][x.status]||String(x.status));if(x.owner)meta.push('مسئول: '+x.owner);if(x.due)meta.push('مهلت: '+faDate(x.due));if(meta.length)a.append(sub(meta.join(' · ')));return a
}
function shell(title,cfg){
 const dialog=el('dialog','rl-dialog');dialog.lang='fa';dialog.dir='rtl';dialog.setAttribute('aria-label',title);
 const head=el('header','rl-head'),h=el('h2','',title),close=btn('×',()=>dialog.close(),'icon');close.setAttribute('aria-label','بستن');window.SimbaIcons?.set(close,'x',{size:16});append(head,h,grow(),close);
 const tabs=el('nav','rl-tabs'),msg=el('div','rl-msg'),body=el('main','rl-main');msg.setAttribute('role','status');
 append(dialog,head,tabs,msg,body);document.body.append(dialog);dialog.addEventListener('close',()=>dialog.remove());dialog.showModal();const state={dialog,head,h,tabs,msg,body,cfg,ref:null,busy:false,serial:0};dialog.addEventListener('close',()=>state.graphCleanup?.());return state
}
function selectTab(s,k){if(s.graphCleanup)s.graphCleanup();s.tab=k;for(const b of s.tabs.querySelectorAll('button')){b.classList.toggle('active',b.dataset.tab===k);b.setAttribute('aria-selected',String(b.dataset.tab===k))}s.body.replaceChildren();status(s,'')}
function addTab(s,id,title,fn){const b=btn(title,()=>{selectTab(s,id);Promise.resolve(fn()).catch(e=>status(s,e.message,true))});b.dataset.tab=id;b.setAttribute('role','tab');s.tabs.append(b)}
async function typeList(s,native=false){return (await api(s,url('/relation-types',{native:native?1:0}))).items||[]}
function relationItem(s,e){
 const base=entityRow(s,e.peer,e.label+(e.native?' · ارتباط موجود سامانه':''));if(e.description)base.append(el('div','rl-description',e.description));
 if(e.state!=='active')base.append(sub(e.state==='archived'?'بایگانی شده':'قطع شده'));
 if(e.can_edit){
 const acts=row(grow());acts.append(btn('ویرایش توضیح',()=>{let box=el('div','rl-edit'),v=input('توضیح ارتباط',e.description);v.maxLength=1000;let save=btn('ثبت',()=>busy(s,save,async()=>{await api(s,'/relation-action',{op:'edit',id:e.id,rev:e.rev,description:v.value});await loadLinks(s)}),'primary');append(box,v,row(grow(),btn('انصراف',()=>box.remove()),save));base.append(box)}),btn('قطع رابطه',()=>confirmInline(s,'فقط ارتباط قطع می‌شود؛ موجودیت‌ها حذف نمی‌شوند.',()=>busy(s,null,async()=>{await api(s,'/relation-action',{op:'remove',id:e.id,rev:e.rev});await loadLinks(s)})),'danger'));base.append(acts)
 }else if(!e.native&&e.state!=='active'&&['owner','admin'].includes(role(s)))base.append(row(grow(),btn('بازیابی ارتباط',()=>busy(s,null,async()=>{await api(s,'/relation-action',{op:'restore',id:e.id,rev:e.rev});await loadLinks(s)}))));
 return base
}
async function loadLinks(s,offset=0){
 if(s.tab!=='links')return;let seq=++s.serial;const f=s.filters||{};status(s,'در حال بارگیری…');
 let d=await request(s,'/relations',{q:f.q||'',filter_kind:f.kind||'',type:f.type||'',archived:f.archived?1:0,offset,limit:60});if(seq!==s.serial||s.tab!=='links')return;
 s.data=d;s.h.textContent=d.entity.title+' · اطلاعات مرتبط';s.body.replaceChildren();
 const q=input('جست‌وجو در روابط',f.q||'','search'),kind=choice(kinds,f.kind||''),type=choice([['','همه ارتباط‌ها'],...(await typeList(s,true)).map(x=>[x.id,x.forward])],f.type||'');
 if(seq!==s.serial||s.tab!=='links')return;
 const reload=()=>{s.filters={q:q.value,kind:kind.value,type:type.value,archived:archive?.checked||false};loadLinks(s).catch(e=>status(s,e.message,true))};
 let archive=null;const filter=row(q,field('نوع موجودیت',kind),field('نوع رابطه',type),btn('اعمال',reload));if(['owner','admin'].includes(role(s))){archive=input('نمایش روابط بایگانی','', 'checkbox');archive.checked=!!f.archived;filter.append(append(el('label','rl-check'),archive,el('span','','روابط قطع‌شده / بایگانی')))}
 q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();reload()}};kind.onchange=reload;type.onchange=reload;if(archive)archive.onchange=reload;s.body.append(filter);
 const chips=row(...d.groups.map(g=>btn(g.label+' · '+num(g.count),()=>{kind.value=g.kind;reload()},'chip')));if(d.groups.length)s.body.append(chips);
 if(d.can_write&&!f.archived)s.body.append(row(btn('+ افزودن رابطه',()=>addForm(s),'primary'),btn('اثر حذف',()=>impactPane(s))));
 const items=el('div','rl-items');if(!d.items.length)items.append(el('p','rl-empty','ارتباط قابل مشاهده‌ای وجود ندارد.'));
 const groups=new Map();for(const e of d.items){let k=e.peer.semantic,box=groups.get(k);if(!box){box=el('section','rl-group');box.append(el('h3','',e.peer.kind_label||k));groups.set(k,box);items.append(box)}box.append(relationItem(s,e))}
 s.body.append(items);if(offset||d.has_more)s.body.append(row(offset?btn('قبلی',()=>loadLinks(s,Math.max(0,offset-60))):null,grow(),d.has_more?btn('بعدی',()=>loadLinks(s,offset+60)):null));status(s,'')
}
async function impactPane(s){
 try{let d=await request(s,'/relation-impact');let box=el('div','rl-confirm');append(box,el('h3','','اثر حذف'),sub('فقط '+num(d.visible_count)+' ارتباط مجاز برای مشاهده نمایش داده شده است.'),...d.items.map(x=>row(sub(x.relation.peer.title),grow(),el('span','rl-pill',({restrict:'جلوگیری از حذف',archive:'بایگانی',unlink:'قطع رابطه'})[x.policy]||x.policy))),row(grow(),btn('بستن',()=>box.remove())));s.body.prepend(box)}catch(e){status(s,e.message,true)}
}
async function addForm(s){
 let types=await typeList(s),box=el('div','rl-add'),selected=null,serial=0;
 const t=choice(types.map(x=>[x.id,x.forward+' / '+x.reverse])),dir=choice([['out','این مورد مبدأ است'],['in','این مورد مقصد است']]),kind=choice(kinds),search=input('عنوان مقصد','','search'),results=el('div','rl-candidates'),chosen=el('div','rl-selected'),desc=input('توضیح اختیاری');desc.maxLength=1000;
 async function candidates(){let n=++serial;results.replaceChildren(sub('در حال جست‌وجو…'));try{let d=await api(s,url('/relation-search',{q:search.value,kind:kind.value,names_only:1,limit:30}));if(n!==serial)return;results.replaceChildren(...d.items.filter(x=>key(x.entity)!==key(s.ref)).map(x=>btn(x.entity.title+' · '+x.entity.kind_label,()=>{selected=x.entity;chosen.textContent=selected.title+' · '+selected.kind_label;results.replaceChildren()})));if(!results.children.length)results.append(sub('موردی پیدا نشد.'))}catch(e){if(n===serial)results.replaceChildren(sub(e.message))}}
 let timer;search.oninput=()=>{clearTimeout(timer);timer=setTimeout(candidates,250)};kind.onchange=candidates;
 let save=btn('ایجاد ارتباط',()=>{if(!selected||!t.value)return status(s,'نوع و مقصد ارتباط را مشخص کنید.',true);busy(s,save,async()=>{let a=endpoint(s.ref),b=endpoint(selected);if(dir.value==='in')[a,b]=[b,a];await api(s,'/relation-action',{op:'create',source:a,target:b,type:t.value,description:desc.value});await loadLinks(s)})},'primary');
 append(box,el('h3','','ارتباط جدید'),row(field('نوع ارتباط',t),field('جهت',dir)),row(field('نوع مقصد',kind),field('جست‌وجو',search)),results,chosen,field('توضیح',desc),row(grow(),btn('انصراف',()=>box.remove()),save));s.body.prepend(box);search.focus()
}
const svg=(tag,attrs={},txt)=>{let x=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))x.setAttribute(k,String(v));if(txt!==undefined)x.textContent=txt;return x};
function renderCytoscape(s,d,host,onFocus){
 if(typeof window.cytoscape!=='function')return false;
 const canvas=el('div','rl-cyto');canvas.setAttribute('role','img');canvas.setAttribute('aria-label','نمودار تعاملی ارتباطات');
 const selected=el('div','rl-graph-selected'),access=el('details','rl-graph-access');access.append(el('summary','','فهرست قابل دسترس نمودار'));
 const colors=getComputedStyle(s.dialog),color=(v,f)=>colors.getPropertyValue(v).trim()||f;
 const choose=n=>selected.replaceChildren(entityRow(s,n),row(btn('تمرکز روی این مورد',()=>onFocus(n),'primary')));
 for(const n of d.nodes)access.append(btn(n.title+' · '+n.kind_label,()=>choose(n),'plain'));
 const elements=d.nodes.map(n=>({data:{id:key(n),label:n.title,kind:n.kind_label,root:key(n)===key(d.root)?1:0}})).concat(d.edges.map(e=>({data:{id:'edge:'+e.id,source:key(e.source),target:key(e.target),label:e.forward}})));
 const toolbar=row(grow(),sub(num(d.nodes.length)+' مورد · '+num(d.edges.length)+' ارتباط'));
 host.replaceChildren(toolbar,canvas,selected,access);
 let cy;
 try{
  cy=window.cytoscape({container:canvas,elements,layout:{name:'preset'},minZoom:.12,maxZoom:4,wheelSensitivity:.25,boxSelectionEnabled:false,style:[
   {selector:'node',style:{'background-color':color('--paper','#fff'),'border-color':color('--accent','#7654ac'),'border-width':2,'width':44,'height':44,'label':'data(label)','font-family':colors.fontFamily||'sans-serif','font-size':12,'color':color('--ink','#222'),'text-valign':'bottom','text-margin-y':8,'text-wrap':'ellipsis','text-max-width':155,'text-background-color':color('--bg','#efefef'),'text-background-opacity':.88,'text-background-padding':3}},
   {selector:'node[root = 1]',style:{'background-color':color('--accent','#7654ac'),'border-width':3,'width':58,'height':58}},
   {selector:'node:selected',style:{'border-width':4}},
   {selector:'edge',style:{'width':1.4,'curve-style':'bezier','line-color':color('--edge','#888'),'target-arrow-color':color('--edge','#888'),'target-arrow-shape':'triangle','opacity':.85}},
   {selector:'edge:selected',style:{'label':'data(label)','font-size':11,'color':color('--ink','#222'),'text-background-color':color('--paper','#fff'),'text-background-opacity':1,'text-background-padding':4,'width':2.5}}
  ]});
  cy.layout({name:'breadthfirst',roots:cy.getElementById(key(d.root)),directed:false,padding:35,spacingFactor:1.15,avoidOverlap:true,animate:false}).run();
  cy.on('tap','node',e=>{let n=d.nodes.find(x=>key(x)===e.target.id());if(n)choose(n)});
  cy.on('tap','edge',e=>{let edge=d.edges.find(x=>'edge:'+x.id===e.target.id());if(edge)selected.replaceChildren(sub(edge.forward+' / '+edge.reverse))});
  const zoom=v=>cy.zoom({level:Math.max(cy.minZoom(),Math.min(cy.maxZoom(),cy.zoom()*v)),renderedPosition:{x:cy.width()/2,y:cy.height()/2}});
  toolbar.prepend(btn('+',()=>zoom(1.2),'icon'),btn('−',()=>zoom(.83),'icon'),btn('بازنشانی',()=>cy.fit(cy.elements(),30)));
  s.graphCleanup=()=>{cy.destroy();s.graphCleanup=null};canvas.dataset.graphEngine='cytoscape';return true
 }catch(e){if(cy)cy.destroy();return false}
}
function renderGraph(s,d,host,onFocus){
 if(s.graphCleanup)s.graphCleanup();if(renderCytoscape(s,d,host,onFocus))return;
 const g=svg('svg',{viewBox:'0 0 1000 640',class:'rl-graph-svg',role:'img','aria-label':'نمودار ارتباطات'}),defs=svg('defs'),arrow=svg('marker',{id:'rl-arrow',markerWidth:8,markerHeight:8,refX:6,refY:3,orient:'auto'});arrow.append(svg('path',{d:'M0 0 L6 3 L0 6Z',fill:'currentColor'}));defs.append(arrow);g.append(defs);
 const world=svg('g');g.append(world);let level=new Map(),positions=new Map();
 for(const n of d.nodes){if(!level.has(n.depth))level.set(n.depth,[]);level.get(n.depth).push(n)}
 const radius=26;let maxDepth=Math.max(0,...level.keys()),maxRows=Math.max(1,...[...level.values()].map(x=>x.length));const w=Math.max(1000,(maxDepth+1)*230),h=Math.max(640,maxRows*76);g.setAttribute('viewBox','0 0 '+w+' '+h);
 for(const [dep,nodes] of level){let x=100+(maxDepth-dep)*((w-200)/Math.max(1,maxDepth));for(let j=0;j<nodes.length;j++){let y=60+(j+1)*(h-120)/(nodes.length+1);positions.set(key(nodes[j]),{x,y})}}
 for(const e of d.edges){let a=positions.get(key(e.source)),b=positions.get(key(e.target));if(!a||!b)continue;let dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy)||1;let p=svg('line',{x1:a.x+dx/len*radius,y1:a.y+dy/len*radius,x2:b.x-dx/len*radius,y2:b.y-dy/len*radius,class:'rl-edge','marker-end':'url(#rl-arrow)'});p.append(svg('title',{},e.forward));world.append(p)}
 for(const n of d.nodes){let p=positions.get(key(n));let box=svg('g',{class:'rl-graph-node'+(key(n)===key(d.root)?' root':''),transform:'translate('+p.x+' '+p.y+')',tabindex:0,role:'button','aria-label':n.title});box.append(svg('circle',{r:radius}),svg('text',{'text-anchor':'middle',dy:5,class:'rl-node-kind'},String(n.kind_label||n.kind).slice(0,8)),svg('text',{'text-anchor':'middle',y:42,class:'rl-node-title'},n.title.length>24?n.title.slice(0,23)+'…':n.title),svg('title',{},n.title));box.addEventListener('click',e=>{e.stopPropagation();selected.replaceChildren(entityRow(s,n),row(btn('تمرکز روی این مورد',()=>onFocus(n),'primary')))});box.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();box.dispatchEvent(new Event('click',{bubbles:true}))}});world.append(box)}
 let scale=1,tx=0,ty=0,drag=null;const tr=()=>world.setAttribute('transform','translate('+tx+' '+ty+') scale('+scale+')');
 const zoom=v=>{scale=Math.max(.15,Math.min(5,scale*v));tr()};g.addEventListener('wheel',e=>{e.preventDefault();zoom(e.deltaY<0?1.12:.9)},{passive:false});
 g.addEventListener('pointerdown',e=>{if(e.target.closest('.rl-graph-node'))return;drag={x:e.clientX,y:e.clientY,tx,ty};g.setPointerCapture(e.pointerId)});
 g.addEventListener('pointermove',e=>{if(!drag)return;const rect=g.getBoundingClientRect();tx=drag.tx+(e.clientX-drag.x)*w/Math.max(1,rect.width);ty=drag.ty+(e.clientY-drag.y)*h/Math.max(1,rect.height);tr()});
 for(const name of ['pointerup','pointercancel'])g.addEventListener(name,()=>drag=null);
 const selected=el('div','rl-graph-selected');host.replaceChildren(row(btn('+',()=>zoom(1.2),'icon'),btn('−',()=>zoom(.83),'icon'),btn('بازنشانی',()=>{scale=1;tx=ty=0;tr()}),grow(),sub(num(d.nodes.length)+' مورد · '+num(d.edges.length)+' ارتباط')),g,selected)
}
async function graphPane(s){
 let focus=endpoint(s.ref),limit=100,seq=0;const depth=choice([['1','عمق ۱'],['2','عمق ۲'],['3','عمق ۳'],['4','عمق ۴'],['5','عمق ۵']],'2'),type=choice([['','همه ارتباط‌ها'],...(await typeList(s,true)).map(x=>[x.id,x.forward])]),host=el('div','rl-graph-host'),more=btn('بارگذاری بیشتر',()=>{limit=Math.min(300,limit+100);load()});
 append(s.body,row(field('عمق',depth),field('نوع ارتباط',type),btn('بازگشت به مرکز',()=>{focus=endpoint(s.ref);load()})),host,more);depth.onchange=type.onchange=()=>{limit=100;load()};
 async function load(){let n=++seq;if(s.graphCleanup)s.graphCleanup();host.replaceChildren(sub('در حال بارگیری نمودار…'));try{const d=await api(s,url('/relation-graph',{...focus,depth:depth.value,limit,types:type.value?JSON.stringify([type.value]):undefined}));if(n!==seq||s.tab!=='graph')return;renderGraph(s,d,host,x=>{focus=endpoint(x);load()});more.hidden=!d.truncated||limit>=300;if(d.truncated&&limit>=300)host.append(sub('نمودار به حد نمایش رسیده است؛ با تمرکز روی یک مورد، شاخه دیگر را باز کنید.'))}catch(e){if(n===seq)host.replaceChildren(el('p','rl-error',e.message))}}await load()
}
async function settingsPane(s){
 let types=await typeList(s);const select=choice([['','نوع جدید'],...types.filter(x=>!x.builtin).map(x=>[x.id,x.forward])]);const fwd=input('عنوان مستقیم'),rev=input('عنوان معکوس'),policy=choice([['restrict','جلوگیری از حذف'],['archive','بایگانی رابطه'],['unlink','قطع رابطه']]);let sym=input('رابطه متقارن','','checkbox'),from=choice(kinds.filter(x=>x[0])),to=choice(kinds.filter(x=>x[0]));from.multiple=to.multiple=true;from.size=5;to.size=5;
 const set=(sel,vals)=>{for(const x of sel.options)x.selected=vals.includes(x.value)};
 function fill(){let t=types.find(x=>x.id===select.value);fwd.value=t?.forward||'';rev.value=t?.reverse||'';policy.value=t?.delete_policy||'restrict';sym.checked=!!t?.symmetric;set(from,t?.source_types||[]);set(to,t?.target_types||[])}select.onchange=fill;fill();
 const save=btn('ثبت نوع رابطه',()=>busy(s,save,async()=>{let t=types.find(x=>x.id===select.value),vals=x=>[...x.selectedOptions].map(o=>o.value);await api(s,'/relation-action',{op:'type_set',...(t?{id:t.id,rev:t.rev}:{}),forward:fwd.value,reverse:rev.value,source_types:vals(from),target_types:vals(to),symmetric:sym.checked,delete_policy:policy.value});selectTab(s,'settings');await settingsPane(s)}),'primary');
 append(s.body,el('h3','','نوع ارتباط'),field('انتخاب نوع',select),row(field('عنوان مستقیم',fwd),field('عنوان معکوس',rev)),row(field('نوع مبدأ (بدون انتخاب = آزاد)',from),field('نوع مقصد (بدون انتخاب = آزاد)',to)),append(el('label','rl-check'),sym,el('span','','متقارن (عنوان و محدودیت هر دو جهت یکسان)')),field('سیاست حذف',policy),row(grow(),save))
 if(s.ref.kind==='sheet'){
 const sem=choice([['','رکورد عادی'],...kinds.filter(x=>['requirement','service','bug','test','meeting','decision','release'].includes(x[0]))]);append(s.body,el('h3','','نوع رکورد کاربرگ'),field('دسته رکوردهای این کاربرگ',sem),row(grow(),btn('ثبت دسته',()=>busy(s,null,async()=>{await api(s,'/relation-action',{op:'classify',sheet:endpoint(s.ref),semantic:sem.value})}),'primary')))
 }
}
function open(ref,cfg={}){
 let s=shell('اطلاعات مرتبط',cfg);s.ref=endpoint(ref);s.filters={};s.tabs.setAttribute('role','tablist');addTab(s,'links','اطلاعات مرتبط',()=>loadLinks(s));addTab(s,'graph','نمودار روابط',()=>graphPane(s));if(['owner','admin'].includes(role(s)))addTab(s,'settings','تنظیمات انواع',()=>settingsPane(s));selectTab(s,'links');loadLinks(s).catch(e=>status(s,e.message,true));return s.dialog
}
function mount(host,cfg){if(!host||!cfg?.ref)return;host.replaceChildren(btn('اطلاعات مرتبط',()=>open(cfg.ref,cfg),'rl-mount'))}
function searchDialog(cfg={}){
 const s=shell('جست‌وجوی سراسری',cfg);s.tabs.hidden=true;let q=input('جست‌وجو','','search'),kind=choice(kinds),results=el('div','rl-items'),seq=0,offset=0;let previous=btn('قبلی',()=>{offset=Math.max(0,offset-40);run()}),next=btn('بعدی',()=>{offset+=40;run()});previous.hidden=next.hidden=true;
 async function run(){let n=++seq;if(!q.value.trim()){results.replaceChildren(el('p','rl-empty','عبارت جست‌وجو را وارد کنید.'));return}status(s,'در حال جست‌وجو…');try{let d=await api(s,url('/relation-search',{q:q.value,kind:kind.value,offset,limit:40}));if(n!==seq)return;results.replaceChildren(...d.items.map(x=>{let a=entityRow(s,x.entity);for(const r of x.reasons)a.append(append(el('p','rl-snippet'),el('strong','',r.field+': '),r.snippet));return a}));if(!d.items.length)results.append(el('p','rl-empty','نتیجه‌ای پیدا نشد.'));previous.hidden=!offset;next.hidden=!d.has_more;status(s,'')}catch(e){if(n===seq)status(s,e.message,true)}}
 const submit=()=>{offset=0;run()};q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();submit()}};kind.onchange=submit;append(s.body,row(q,field('نوع',kind),btn('جست‌وجو',submit,'primary')),results,row(previous,grow(),next));q.focus();return s.dialog
}
async function confirmRemoval(ref,title,label='حذف',archive=false,impactData=null){
 const state=shell('بررسی اثر '+label,{});let approved=false;
 return new Promise(resolve=>{
  state.dialog.addEventListener('close',()=>resolve(approved),{once:true});
  state.body.append(el('p','rl-description',title+'؛ پیش از ادامه ارتباطات قابل مشاهده بررسی می‌شوند.'));
  (async()=>{
   try{
    const d=impactData||await api(state,url('/relation-impact',endpoint(ref)));
    if(!state.dialog.isConnected)return;
    const items=Array.isArray(d.items)?d.items:[];
    const visible=el('div','rl-items');let restricted=false;
    for(const item of items){
     const x=item.relation||{},peer=x.peer||{},native=!!x.native;
     const policy=archive?'بایگانی با موجودیت':native?'ارتباط فعلی سامانه':({restrict:'مانع حذف',archive:'بایگانی رابطه',unlink:'قطع رابطه'})[item.policy]||'بررسی سرور';
     if(!archive&&!native&&item.policy==='restrict')restricted=true;
     visible.append(row(el('span','',peer.title||'ارتباط'),grow(),el('span','rl-pill',policy)));
    }
    append(state.body,sub('تعداد ارتباطات قابل مشاهده: '+num(d.visible_count)),visible,el('p','rl-sub','مجوزها و سیاست‌های حذف دوباره در سرور بررسی می‌شوند. اطلاعات غیرمجاز نمایش داده نمی‌شوند.'));
    if(restricted)state.body.append(el('p','rl-error','حذف به علت ارتباط محدودکننده مجاز نیست. ابتدا رابطه را بررسی کنید.'));
    append(state.body,row(grow(),btn('انصراف',()=>state.dialog.close()),restricted?null:btn(label,()=>{approved=true;state.dialog.close()},'danger')));
   }catch(e){if(state.dialog.isConnected){status(state,'بررسی اثر حذف انجام نشد. دوباره تلاش کنید.',true);state.body.append(row(grow(),btn('بستن',()=>state.dialog.close())))}}
  })();
 });
}
window.SimbaRelations={open,mount,searchDialog,confirmRemoval};
})();
