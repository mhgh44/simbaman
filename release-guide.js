/* Guide for a loaded release. Only an explicit dismissal acknowledges the account-scoped current release. */
(()=>{'use strict';
const prefix='simba.release-guide.ack-signal.v2:';
const markerPattern=/^[1-9]\d{0,5}(?:-[a-zA-Z0-9][a-zA-Z0-9-]{0,40})?$/;
const marker=()=>{try{const link=[...document.querySelectorAll('link[rel="stylesheet"]')].find(x=>new URL(x.href,location.href).pathname==='/style.css');const v=link&&new URL(link.href,location.href).searchParams.get('v');return markerPattern.test(v||'')?v:null}catch{return null}};
const E=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n};
const B=(text,cls,action)=>{const b=E('button',cls,text);b.type='button';b.addEventListener('click',action);return b};
const isoDate=d=>{try{return new Intl.DateTimeFormat('fa-IR-u-ca-persian',{day:'numeric',month:'long',year:'numeric',timeZone:'Asia/Tehran'}).format(new Date(d+'T12:00:00Z'))}catch{return d}};
const versionLabel=r=>'نسخه '+r.version.toLocaleString('fa-IR');
function prose(value){const p=E('p','');const parts=String(value).split(/([A-Z][A-Z0-9]{1,7}-(?:DOC|WS)-[0-9]{3,})/g);parts.forEach((v,i)=>{if(i%2){const b=E('bdi','rg-code',v);b.dir='ltr';p.append(b)}else p.append(document.createTextNode(v))});return p}
const categories=[{kind:'feature',title:'ویژگی‌های جدید',glyph:'spark'},{kind:'improvement',title:'بهبودها',glyph:'settings'},{kind:'fix',title:'رفع مشکلات',glyph:'tasks'}];
const glyphKeys={tasks:'check',calendar:'calendar',chat:'chat',docs:'doc',table:'table',settings:'settings',spark:'sun'};
function glyph(name){const n=E('span','rg-glyph');n.setAttribute('aria-hidden','true');if(typeof icon==='function')n.innerHTML=icon(glyphKeys[name]||'sun');return n}
function artwork(){const n=E('div','rg-art');n.setAttribute('aria-hidden','true');n.innerHTML='<svg viewBox="0 0 160 112" fill="none" focusable="false"><path class="rg-illustration-bg" d="M21 57C17 35 40 14 67 19c16 3 22 17 42 17 27 0 40 21 29 44-10 21-43 25-71 21S25 82 21 57Z"/><path class="rg-illustration-line" d="M18 92h124M127 20v17m-8-8h16M33 16v8m-4-4h8"/><rect class="rg-illustration-sheet" x="48" y="19" width="68" height="73" rx="11"/><path class="rg-illustration-line" d="M62 35h34M62 47h21M62 60h34M62 72h21"/><rect class="rg-illustration-accent" x="88" y="58" width="39" height="31" rx="8"/><path class="rg-illustration-check" d="m98 73 7 7 13-14"/><circle class="rg-illustration-dot" cx="30" cy="65" r="4"/><circle class="rg-illustration-dot" cx="136" cy="54" r="3"/></svg>';return n}
let active=null,source=null,fetching=null,timer=0,dialog=null,opening=false;
const sessionUser=()=>{try{return me&&me.id!=null?String(me.id):null}catch{return null}};
const delegated=()=>!!window.SimbaDelegation?.active?.();
// Legacy localStorage "seen" markers were written before the guide rendered.
 // They are never imported as evidence of acknowledgment. The server is authoritative.
 function isReady(a){return !!a&&active===a&&!delegated()&&sessionUser()===a.uid&&marker()===a.id&&document.getElementById('view')?.dataset.page}
 function eligible(a){return !a.acknowledged&&!a.suppressed}
 async function serverState(a,write=false){
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),12000);
  const init={credentials:'same-origin',cache:'no-store',signal:controller.signal};
  if(write)Object.assign(init,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({uid:a.uid,marker:a.id}),keepalive:true});
  try{const response=await fetch('/release-guide-state'+(write?'':'?marker='+encodeURIComponent(a.id)),init);
  if(!response.ok)throw Error('guide acknowledgment unavailable');
  const data=await response.json();
  if(data?.uid!==a.uid||data?.marker!==a.id||typeof data.acknowledged!=='boolean'||(write&&!data.acknowledged))throw Error('guide acknowledgment invalid');
  return data.acknowledged
  }finally{clearTimeout(timeout)}
 }
 function announce(a){try{localStorage.setItem(prefix+a.uid,a.id+':'+Date.now())}catch{}}
 async function acknowledge(host){
  const a=host.account;if(!host.rendered||!a||!isReady(a)){host.d.close();return}
  if(host.saving)return;
  host.pending=true;host.saving=true;host.close.disabled=host.done.disabled=true;
  host.status.textContent='در حال ثبت تأیید…';
  try{
   if(!a.acknowledged)await serverState(a,true);
   if(isReady(a)){a.acknowledged=true;announce(a)}
   host.pending=false;if(host.d.open)host.d.close()
  }catch{
   if(host.d.open)host.status.textContent='ثبت تأیید انجام نشد. اتصال را بررسی و دوباره تلاش کنید.'
  }finally{host.saving=false;host.close.disabled=host.done.disabled=false}
 }
function schedule(delay=1000){clearTimeout(timer);if(active&&isReady(active))timer=setTimeout(attempt,delay)}
function closeGuide(){if(dialog?.open)dialog.close();else if(dialog){dialog.remove();dialog=null}}
function disconnect(){clearTimeout(timer);active=null;closeGuide()}
function loadData(id){if(source?.id===id)return Promise.resolve(source);if(fetching?.id===id)return fetching.promise;
 const task=fetch('/release-guides.json?v='+encodeURIComponent(id),{credentials:'same-origin',cache:'no-store'}).then(r=>{if(!r.ok)throw Error('guide unavailable');return r.json()}).then(data=>{
  if(data?.schema_version!==1||!Array.isArray(data.releases))throw Error('invalid guide');
  const i=data.releases.findIndex(x=>x?.marker===id);
  if(i<0)throw Error('loaded release missing');
  const entries=data.releases.slice(0,i+1).filter(x=>markerPattern.test(x?.marker||'')&&Number.isInteger(x.version)&&typeof x.title==='string'&&typeof x.summary==='string'&&typeof x.date==='string'&&Array.isArray(x.sections)&&x.sections.length&&x.sections.every(s=>typeof s.title==='string'&&Array.isArray(s.features)&&s.features.length&&s.features.every(f=>typeof f.title==='string'&&typeof f.change==='string'&&typeof f.how==='string'&&categories.some(k=>k.kind===f.kind))));
  if(entries.at(-1)?.marker!==id)throw Error('guide invalid');
  return source={id,entries,current:entries.at(-1)}
 }).finally(()=>{if(fetching?.id===id)fetching=null});
 fetching={id,promise:task};return task
}
function shell(){if(dialog?.open)return null;
 const old=document.activeElement,d=E('dialog','rg-dialog');d.dir='rtl';d.lang='fa';d.setAttribute('aria-labelledby','rg-title');
 const head=E('header','rg-head'),label=E('div','rg-head-label');label.append(glyph('spark'),E('span','', 'تازه‌های نسخه'));
 let host;const close=B('','rg-close',()=>acknowledge(host));close.innerHTML=typeof icon==='function'?icon('x'):'×';close.setAttribute('aria-label','بستن راهنمای نسخه');head.append(label,close);
 const body=E('div','rg-content'),foot=E('footer','rg-foot'),status=E('span','rg-foot-status','این راهنما همیشه از بخش اعلان‌ها قابل مشاهده است.');
 const done=B('متوجه شدم','rg-primary',()=>acknowledge(host));foot.append(status,done);d.append(head,body,foot);document.body.append(d);
 host={d,body,head,close,done,status,account:active,rendered:false,saving:false,pending:false};
 d._simbaGuideHost=host;
 d.addEventListener('close',()=>{if(host.rendered&&host.account&&active===host.account&&!host.account.acknowledged)host.account.suppressed=true;d.remove();if(dialog===d)dialog=null;if(old?.isConnected)old.focus({preventScroll:true})},{once:true});
 d.addEventListener('click',e=>{if(e.target===d&&e.clientX>=0){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}});
 try{d.showModal();dialog=d;close.focus({preventScroll:true});return host}catch{d.remove();return null}
}
function renderGuide(host,data,release,manual){
 const body=host.body;body.replaceChildren();body.scrollTop=0;
 const hero=E('section','rg-hero'),intro=E('div','rg-hero-text'),meta=E('div','rg-meta');
 const version=E('span','rg-pill',versionLabel(release));if(release.marker===data.id)meta.append(version,E('span','rg-current','نسخهٔ جاری'));else meta.append(version);
 const date=E('time','rg-date',isoDate(release.date));date.dateTime=release.date;meta.append(date);
 const h=E('h1','rg-title',release.title);h.id='rg-title';intro.append(meta,h,E('p','rg-intro',release.summary));hero.append(intro,artwork());body.append(hero);
 const nav=E('section','rg-index');nav.setAttribute('aria-labelledby','rg-index-heading');
 const navHead=E('div','rg-index-head'),navTitle=E('div','rg-index-label'),heading=E('h2','rg-index-title','تغییرات و روش استفاده');heading.id='rg-index-heading';
 navTitle.append(glyph('docs'),heading);navHead.append(navTitle);
 const count=release.sections.reduce((n,s)=>n+s.features.length,0);navHead.append(E('span','rg-index-count',count.toLocaleString('fa-IR')+' تغییر'));
 const links=E('div','rg-index-links');nav.append(navHead,links);body.append(nav);
 for(const cat of categories){
  const sections=release.sections.map(s=>({title:s.title,features:s.features.filter(f=>f.kind===cat.kind)})).filter(s=>s.features.length);
  const total=sections.reduce((n,s)=>n+s.features.length,0);if(!total)continue;
  const group=E('section','rg-category rg-kind-'+cat.kind),groupHead=E('div','rg-category-head'),groupTitle=E('h3','rg-category-title',cat.title);groupTitle.id='rg-kind-'+cat.kind;group.setAttribute('aria-labelledby',groupTitle.id);
  groupHead.append(glyph(cat.glyph),groupTitle,E('span','rg-category-count',total.toLocaleString('fa-IR')));group.append(groupHead);
  const link=B('', 'rg-jump rg-kind-'+cat.kind,()=>{body.scrollTo({top:body.scrollTop+group.getBoundingClientRect().top-body.getBoundingClientRect().top-10,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});groupTitle.setAttribute('tabindex','-1');groupTitle.focus({preventScroll:true})});
  link.append(E('span','rg-jump-dot'),E('span','',cat.title),E('span','rg-jump-count',total.toLocaleString('fa-IR')));links.append(link);
  for(const s of sections){const section=E('section','rg-section'),title=E('h4','rg-section-title',s.title),grid=E('div','rg-grid');section.append(title,grid);
   for(const f of s.features){const card=E('article','rg-card'),cardHead=E('div','rg-card-head');cardHead.append(glyph(f.icon),E('h5','',f.title));const changed=E('div','rg-change');changed.append(E('b','rg-caption','چه چیزی تغییر کرد'),prose(f.change));const how=E('div','rg-how');how.append(E('b','rg-caption','چطور استفاده کنم؟'),prose(f.how));card.append(cardHead,changed,how);grid.append(card)}
   group.append(section)
  }
  body.append(group)
 }
}
function canShow(a){return isReady(a)&&!document.hidden&&navigator.onLine&&!dialog?.open&&!document.querySelector('dialog[open],.ntf-overlay,[aria-modal="true"],.wb-editing')}
async function workerCurrent(){
 const expected=window.SimbaBoot?.workerVersion,sw=navigator.serviceWorker;if(!expected||!sw)return true;
 const w=sw.controller;if(!w){try{return !(await sw.getRegistration())}catch{return true}}
 return new Promise(resolve=>{const ch=new MessageChannel();let finished=false;const finish=v=>{if(finished)return;finished=true;clearTimeout(t);ch.port1.close();resolve(v===expected)},t=setTimeout(()=>finish(null),900);ch.port1.onmessage=e=>finish(e.data?.version);try{w.postMessage({type:'pwa-version'},[ch.port2])}catch{finish(null)}});
}
async function attempt(){
 const a=active;if(!isReady(a)||!eligible(a)||opening)return;
 // Don't block the safe worker update while the new worker is still waiting.
 if(!await workerCurrent()){if(isReady(a)&&eligible(a))schedule(1800);return}
 if(!isReady(a)||!eligible(a)||opening)return;
 if(!window.SimbaUpdateGuard?.safe)return;
 if(!canShow(a)){schedule(2000);return}
 opening=true;
 try{
  if(await serverState(a)){if(isReady(a))a.acknowledged=true;return}
  if(!canShow(a)||!eligible(a)||!await window.SimbaUpdateGuard.safe()||!canShow(a))return;
  const data=await loadData(a.id);
  if(!canShow(a)||!await window.SimbaUpdateGuard.safe()||!canShow(a))return;
  const run=async()=>{
   if(!canShow(a)||!eligible(a)||!await window.SimbaUpdateGuard.safe()||!canShow(a))return;
   // Recheck because another tab or device could have acknowledged while content loaded.
   if(await serverState(a)){if(isReady(a))a.acknowledged=true;return}
   if(!canShow(a)||!eligible(a))return;
   const host=shell();if(!host)return;
   renderGuide(host,data,data.current,false);host.rendered=true
  };
  if(navigator.locks?.request)await navigator.locks.request(prefix+a.uid,{ifAvailable:true},async lock=>{if(lock)await run()});
  else await run()
 }catch{/* No generic update banner if the server status or metadata is unavailable. */}
 finally{opening=false;if(isReady(a)&&eligible(a)&&!dialog?.open)schedule(4000)}
}
function onReady(uid){
 const id=marker(),u=String(uid??'');
 if(!id||!u||delegated()||sessionUser()!==u){disconnect();return}
 if(active?.uid===u&&active.id===id)return;
 disconnect();active={uid:u,id,acknowledged:false,suppressed:false};schedule(800)
}
async function openArchive(preferred){
 const id=marker();if(dialog?.open)return;
 const uid=sessionUser(),host=shell();if(!host)return;
 const initial=E('h1','rg-title','تازه‌های نسخه');initial.id='rg-title';host.body.append(initial,E('p','rg-intro','در حال دریافت راهنمای نسخه…'));
 try{
  if(!id)throw Error('marker unavailable');
  const data=await loadData(id);if(!host.d.open||sessionUser()!==uid){if(host.d.open)host.d.close();return}
  const r=data.current;
  host.account=active?.uid===uid&&active?.id===id?active:null;
  renderGuide(host,data,r,true);host.rendered=true
 }catch{if(host.d.open){host.body.replaceChildren(initial,E('p','rg-intro','راهنمای این نسخه در دسترس نیست. پس از برقراری اتصال دوباره تلاش کنید.'));host.body.append(B('تلاش دوباره','rg-secondary',()=>{host.d.close();openArchive(preferred)}))}}
}
addEventListener('storage',e=>{if(active&&e.key===prefix+active.uid&&eligible(active))schedule(1200)});
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&active&&eligible(active))schedule(800);else clearTimeout(timer)});
addEventListener('online',()=>{const host=dialog?._simbaGuideHost;if(host?.pending&&host.d.open)acknowledge(host);else if(active&&eligible(active))schedule(800)});
window.SimbaReleaseGuide={onReady,disconnect,openArchive};
})();
