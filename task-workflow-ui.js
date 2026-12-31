(()=>{'use strict';
const SEM=['برای انجام','در حال انجام','انجام شده'],COLORS=['#8792a8','#f4b52e','#1d7044'],ROLES={owner:'مالک',admin:'مدیر',manager:'سرپرست',member:'عضو'};
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
const btn=(text,fn,cls='line-btn')=>{const b=el('button',cls,text);b.type='button';b.onclick=fn;return b};
const field=(title,c)=>{const l=el('label','tw-field');l.append(el('span','tw-label',title),c);return l};
const select=(options,value,fn)=>{const e=el('select');for(const [v,t] of options)e.append(new Option(t,v));e.value=String(value);e.onchange=()=>fn(e.value);return e};
const check=(title,value,fn)=>{const l=el('label','tw-check'),e=el('input');e.type='checkbox';e.checked=!!value;e.onchange=()=>fn(e.checked);l.append(e,el('span','',title));return l};
const input=(value,max,fn,placeholder='')=>{const e=el('input');e.type='text';e.value=value||'';e.maxLength=max;e.placeholder=placeholder;e.oninput=()=>fn(e.value);return e};
const uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('');
async function request(path,data){
 const r=await fetch(path,data===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 let out;try{out=await r.json()}catch{out={}}
 if(!r.ok||out.error)throw Error(typeof out.error==='string'?out.error:typeof out.message==='string'?out.message:r.status===403?'مجوز مدیریت گردش کار ندارید.':r.status===409?'گردش کار تغییر کرده است. دوباره بارگیری کنید.':'ارتباط یا ثبت انجام نشد.');
 return out
}
function validate(w){
 if(w.statuses.length<3||w.statuses.length>30)return 'حداقل سه و حداکثر ۳۰ وضعیت مجاز است.';
 const names=w.statuses.map(s=>s.name.trim());
 if(names.some(n=>!n)||new Set(names).size!==names.length)return 'نام وضعیت‌ها را کامل و بدون تکرار وارد کنید.';
 for(let i=0;i<3;i++){const rows=w.statuses.filter(s=>s.semantic===i);if(!rows.length||rows.filter(s=>s.default).length!==1)return 'در هر سه گروه دقیقاً یک وضعیت پیش‌فرض لازم است.'}
 if(!w.statuses.some(s=>s.semantic===0&&s.allow_create))return 'حداقل یک وضعیت آغازین باید اجازه ایجاد کار داشته باشد.';
 if(w.transitions!==null){
  const valid=new Set(w.statuses.map(s=>s.id)),pairs=new Set();
  for(const t of w.transitions){const p=t.from+'>'+t.to;if(!valid.has(t.from)||!valid.has(t.to)||t.from===t.to||pairs.has(p))return 'مبدأ و مقصد انتقال باید متفاوت و بدون تکرار باشند.';if(t.roles!==null&&!t.roles.length)return 'برای هر انتقال حداقل یک نقش یا همه نقش‌ها را انتخاب کنید.';pairs.add(p)}
 }
 return ''
}
let active=null;
async function open(project,title='',options={}){
 if(active&&active.open){active.focus();return}
 project=String(project??'');const origin=document.activeElement;
 const d=el('dialog','tw-dialog');active=d;d.dir='rtl';d.lang='fa';d.setAttribute('aria-labelledby','tw-title');
 const h=el('header','tw-head'),heading=el('div','tw-heading'),name=el('h2','','گردش کار');name.id='tw-title';heading.append(name,el('div','tw-project',title||'کارهای بدون پروژه'));h.append(heading);
 const main=el('div','tw-main'),notice=el('p','tw-notice'),foot=el('footer','tw-foot');notice.setAttribute('role','status');notice.setAttribute('aria-live','polite');
 let w=null,baseline='',busy=false,dirty=false,closed=false;
 const cancel=btn('بستن',askClose),save=btn('ذخیره گردش کار',submit,'tw-primary'),close=btn('×',askClose,'tw-icon');close.setAttribute('aria-label','بستن');window.SimbaIcons?.set(close,'x',{size:16});h.append(close);
 const discard=el('div','tw-discard');discard.hidden=true;discard.append(el('span','','تغییرات ذخیره نشده‌اند.'),btn('ادامه ویرایش',()=>{discard.hidden=true;save.focus()}),btn('خروج بدون ذخیره',()=>d.close(),'tw-danger'));
 foot.append(notice,discard,el('div','tw-actions'));foot.lastChild.append(cancel,save);d.append(h,main,foot);document.body.append(d);
 d.addEventListener('cancel',e=>{e.preventDefault();askClose()});
 d.addEventListener('close',()=>{closed=true;d.remove();if(active===d)active=null;if(origin?.isConnected)origin.focus()});
 function msg(t,error=false){notice.textContent=t;notice.classList.toggle('tw-error',error)}
 function askClose(){if(main.inert)return;if(dirty){discard.hidden=false;discard.querySelector('button').focus()}else d.close()}
 function changed(){dirty=JSON.stringify(w)!==baseline;save.disabled=busy||!dirty;msg('');discard.hidden=true}
 function update(st,key,value){st[key]=value;changed()}
 function defaults(){for(let i=0;i<3;i++){const g=w.statuses.filter(s=>s.semantic===i);if(g.length&&!g.some(s=>s.default))g[0].default=true}}
 function move(i,delta){const j=i+delta;if(j<0||j>=w.statuses.length)return;[w.statuses[i],w.statuses[j]]=[w.statuses[j],w.statuses[i]];changed();render()}
 function statusRow(st,index){
  const row=el('article','tw-status'),top=el('div','tw-status-top'),label=el('span','tw-status-name',st.name||'وضعیت جدید'),dot=el('span','tw-dot');dot.style.backgroundColor=st.color;top.append(dot,label);
  const controls=el('div','tw-reorder'),up=btn('↑',()=>move(index,-1),'tw-icon'),down=btn('↓',()=>move(index,1),'tw-icon'),remove=btn('حذف',()=>{w.statuses.splice(index,1);if(w.transitions!==null)w.transitions=w.transitions.filter(t=>t.from!==st.id&&t.to!==st.id);defaults();changed();render()},'tw-danger');
  up.setAttribute('aria-label','بالا بردن '+st.name);down.setAttribute('aria-label','پایین بردن '+st.name);up.disabled=index===0;down.disabled=index===w.statuses.length-1;remove.disabled=w.statuses.filter(s=>s.semantic===st.semantic).length<=1;controls.append(up,down,remove);top.append(controls);row.append(top);
  const grid=el('div','tw-status-grid'),group=select(SEM.map((s,i)=>[i,s]),st.semantic,v=>{const n=Number(v);if(n===st.semantic)return;st.semantic=n;st.default=false;defaults();changed();render()});
  const color=el('input');color.type='color';color.value=st.color;color.oninput=()=>{dot.style.backgroundColor=color.value;update(st,'color',color.value)};
  grid.append(field('نام وضعیت',input(st.name,120,v=>{update(st,'name',v);label.textContent=v||'وضعیت جدید';for(const o of main.querySelectorAll('.tw-transition select option'))if(o.value===st.id)o.textContent=v||'وضعیت جدید'},'نام وضعیت')),field('گروه اصلی',group),field('رنگ',color));row.append(grid);
  row.append(field('توضیحات',input(st.description,500,v=>update(st,'description',v),'توضیح کوتاه (اختیاری)')));
  const checks=el('div','tw-checks');checks.append(check('پیش‌فرض گروه',st.default,v=>{if(!v){render();return}for(const s of w.statuses)if(s.semantic===st.semantic)s.default=s.id===st.id;changed();render()}),check('ایجاد مستقیم کار مجاز است',st.allow_create,v=>update(st,'allow_create',v)));row.append(checks);return row
 }
 function render(){
  main.replaceChildren(el('p','tw-help','نام، ترتیب و رنگ وضعیت‌ها را فقط برای همین پروژه تنظیم کنید. هر وضعیت به یکی از سه گروه اصلی تعلق دارد.'));
  const section=el('section','tw-section'),bar=el('div','tw-section-head');bar.append(el('h3','','وضعیت‌ها'),btn('+ وضعیت جدید',()=>{if(w.statuses.length>=30)return;w.statuses.push({id:uid(),name:'',semantic:0,color:COLORS[0],description:'',default:false,allow_create:true});changed();render();main.querySelector('.tw-status:last-child input[type=text]')?.focus()}));bar.lastChild.disabled=w.statuses.length>=30;section.append(bar);const rows=el('div','tw-status-list');w.statuses.forEach((s,i)=>rows.append(statusRow(s,i)));section.append(rows);main.append(section);
  const rule=el('section','tw-section');rule.append(el('h3','','قواعد انتقال'),el('p','tw-help','در حالت آزاد همه انتقال‌ها برای نقش‌های دارای مجوز مجازند. در حالت محدود، فقط مسیرهای تعریف‌شده مجاز هستند.'));
  rule.append(field('نوع انتقال',select([['all','آزاد'],['custom','محدود به قواعد']],w.transitions===null?'all':'custom',v=>{w.transitions=v==='all'?null:[];changed();render()})));
  if(w.transitions!==null){
   const list=el('div','tw-transition-list'),opts=w.statuses.map(s=>[s.id,s.name||'وضعیت جدید']);
   if(!w.transitions.length)list.append(el('p','tw-help','هنوز مسیری تعریف نشده؛ همه تغییرهای وضعیت متوقف خواهند شد.'));
   w.transitions.forEach((t,i)=>{
    const row=el('article','tw-transition'),grid=el('div','tw-transition-grid');
    grid.append(field('از وضعیت',select(opts,t.from,v=>update(t,'from',v))),field('به وضعیت',select(opts,t.to,v=>update(t,'to',v))),btn('حذف',()=>{w.transitions.splice(i,1);changed();render()},'tw-danger'));row.append(grid);
    const roles=el('div','tw-checks');roles.append(check('همه نقش‌های مجاز',t.roles===null,v=>{t.roles=v?null:Object.keys(ROLES);changed();render()}));
    if(t.roles!==null)for(const [k,l] of Object.entries(ROLES))roles.append(check(l,t.roles.includes(k),v=>{t.roles=v?[...new Set([...t.roles,k])]:t.roles.filter(x=>x!==k);changed()}));
    row.append(roles);list.append(row)
   });
   const add=btn('+ مسیر انتقال',()=>{const used=new Set(w.transitions.map(x=>x.from+'>'+x.to));for(const a of w.statuses)for(const b of w.statuses)if(a.id!==b.id&&!used.has(a.id+'>'+b.id)){w.transitions.push({from:a.id,to:b.id,roles:null});changed();render();return}});
   add.disabled=w.transitions.length>=w.statuses.length*(w.statuses.length-1);rule.append(list,add)
  }
  rule.append(field('اگر کار وابستگی تکمیل‌نشده دارد',select([['prevent','جلوگیری از شروع یا تکمیل'],['warn','نمایش هشدار و اجازه ادامه']],w.blocked_policy,v=>update(w,'blocked_policy',v))));main.append(rule);
 }
 async function load(){
  busy=true;save.disabled=true;main.replaceChildren(el('p','tw-help','در حال بارگیری گردش کار…'));msg('');
  try{
   const out=await request('/task-core?'+new URLSearchParams({project}));if(closed)return;
   const source=(out.workflows||[]).find(x=>String(x.project??'')===project);if(!source)throw Error('گردش کار در دسترس نیست.');
   w=JSON.parse(JSON.stringify(source));w.statuses=w.statuses.map(s=>({...s,description:s.description||''}));baseline=JSON.stringify(w);dirty=false;render()
  }catch(e){if(!closed)main.replaceChildren(el('p','tw-error',e.message||'بارگیری نشد.'),btn('تلاش مجدد',load))}
  finally{busy=false;save.disabled=true}
 }
 async function submit(){
  if(!w||busy)return;const err=validate(w);if(err){msg(err,true);return}
  busy=true;save.disabled=cancel.disabled=close.disabled=true;main.inert=true;msg('در حال ذخیره…');
  let out;try{
   out=await request('/task-core-action',{op:'workflow_set',project,expected_rev:w.rev,statuses:w.statuses.map(s=>({...s,name:s.name.trim(),description:s.description.trim()})),transitions:w.transitions,blocked_policy:w.blocked_policy});
  }catch(e){if(!closed)msg(e.message||'ذخیره انجام نشد.',true)}
  finally{busy=false;main.inert=false;cancel.disabled=close.disabled=false;save.disabled=!dirty}
  if(out){dirty=false;d.close();if(typeof options.onSaved==='function')await options.onSaved(out);else document.dispatchEvent(new CustomEvent('simba:workflow-saved',{detail:{project,workflow:out.workflow,rev:out.rev}}))}
 }
 d.showModal();close.focus();await load()
}
function mount(container,project,title,options={}){if(!container)return null;const b=btn('گردش کار',()=>open(project,title,options));b.classList.add('tw-launch');container.append(b);return b}
window.SimbaTaskWorkflow={open,mount,validate};
})();
