/* Simba workbook; stable key server API, no dependencies. */
(function(){
'use strict';
const $=(s,el=document)=>el.querySelector(s), $$=(s,el=document)=>Array.from(el.querySelectorAll(s));
const el=(tag,html,cl)=>{const a=document.createElement(tag);if(cl)a.className=cl;if(html!==undefined)a.innerHTML=html;return a};
const e=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fa=x=>new Intl.NumberFormat('fa-IR').format(Number(x)||0);
const J=x=>{try{return JSON.parse(x)}catch{return null}};
const TYPE={text:'متن',long_text:'متن طولانی',rich_text:'متن غنی',number:'عدد',currency:'مبلغ',percentage:'درصد',date:'تاریخ',datetime:'تاریخ و ساعت',duration:'مدت زمان',checkbox:'تأیید / عدم تأیید',single_select:'تک‌انتخابی',multiple_select:'چندانتخابی',user:'عضو تیم',attachment:'پیوست',image:'تصویر',url:'پیوند',email:'ایمیل',phone:'تلفن',formula:'فرمول',relation:'رابطه',lookup:'نمایش مقدار مرتبط',rollup:'تجمیع',auto_number:'شماره خودکار',created_by:'ایجادکننده',created_at:'زمان ایجاد',updated_by:'ویرایش‌کننده',updated_at:'زمان ویرایش'};
const READONLY=new Set(['formula','lookup','rollup','auto_number','created_by','created_at','updated_by','updated_at']);
const ARRAY=new Set(['multiple_select','relation','attachment','image']);
const FILES=new Set(['attachment','image']);
const LTR=new Set(['number','currency','percentage','datetime','date','url','email','phone','duration','auto_number','created_at','updated_at']);
const OPS={eq:'برابر',ne:'نابرابر',contains:'شامل',not_contains:'فاقد',starts_with:'شروع با',ends_with:'پایان با',gt:'بزرگ‌تر / بعد از',gte:'بزرگ‌تر یا برابر',lt:'کوچک‌تر / قبل از',lte:'کوچک‌تر یا برابر',empty:'خالی',not_empty:'غیرخالی'};
const VIEWS={grid:'جدول',form:'فرم ثبت',kanban:'کانبان',calendar:'تقویم',gallery:'گالری',gantt:'گانت'};
const ICONS={plus:'M12 5v14M5 12h14',search:'M21 21l-4.4-4.4M10.7 18a7.3 7.3 0 1 1 0-14.6 7.3 7.3 0 0 1 0 14.6',filter:'M4 5h16M7 12h10M10 19h4',sort:'M7 4v16m-3-3 3 3 3-3M17 20V4m-3 3 3-3 3 3',group:'M4 4h16v6H4zM7 14h13M7 19h13',more:'M5 12h.01M12 12h.01M19 12h.01',download:'M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4',upload:'M12 16V4m-5 5 5-5 5 5M4 17v4h16v-4',chevron:'m9 6 6 6-6 6',back:'m15 6-6 6 6 6',undo:'M9 5 4 10l5 5M4 10h10a6 6 0 0 1 6 6v2',redo:'m15 5 5 5-5 5M20 10H10a6 6 0 0 0-6 6v2',x:'m6 6 12 12M18 6 6 18',edit:'m4 20 4-1L20 7l-4-4L4 15z',columns:'M3 4h18v16H3zM10 4v16M15 4v16',check:'m5 12 4 4L19 6',expand:'M9 3H3v6m12-6h6v6M3 15v6h6m12-6v6h-6',refresh:'M20 8V3m0 5h-5M20 8a9 9 0 1 0 1 8',table:'M3 4h18v16H3zM3 9h18M9 4v16',form:'M5 3h14v18H5zM8 8h8M8 12h8M8 16h6'};
const ic=k=>window.SimbaIcons?.workbook(k,{size:16})||'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(ICONS[k]||ICONS.more)+'"/></svg>';
const btn=(a,t,i,extra='')=>'<button type="button" class="wb-btn'+(extra.includes('class="wb-primary"')?' wb-primary':'')+'" data-wb="'+a+'" '+extra.replace('class="wb-primary"','')+'>'+ (i?ic(i):'')+'<span>'+e(t)+'</span></button>';
const icon=(a,t,i,extra='')=>'<button type="button" class="wb-btn wb-icon" data-wb="'+a+'" title="'+e(t)+'" aria-label="'+e(t)+'" '+extra+'>'+ic(i)+'</button>';
const opt=(items,value)=>items.map(([id,label])=>'<option value="'+e(id)+'" '+(String(id)===String(value)?'selected':'')+'>'+e(label)+'</option>').join('');
const states=new Map();
let active=null,stateUid=null;
function state(opts,holder){
 const uid=String(opts.me?.id??"");if(stateUid!==uid){states.clear();stateUid=uid}
 let s=states.get(opts.sheetId);
 if(!s){s={id:opts.sheetId,offset:0,limit:100,q:'',filters:{op:'and',conditions:[]},sort:[],groups:[],data:null,view:'',config:{},undo:[],redo:[],anchor:null,focus:null,collapsed:new Set(),serial:0,saving:false};states.set(s.id,s)}
 s.opts=opts;s.h=holder;return s;
}
function message(s,t,bad=false){if(!s.h?.isConnected)return;const x=$('.wb-status',s.h);if(x){x.textContent=t||'';x.classList.toggle('wb-error',bad)} if(bad&&s.opts.toast)s.opts.toast(t,null,true)}
const current=s=>s.h?.isConnected&&active===s;
const writable=s=>s.opts.write&&s.data?.canWrite!==false;
const deletable=s=>s.opts.del&&s.data?.canDelete!==false;
const canEdit=(s,f)=>writable(s)&&!READONLY.has(f.type)&&!f.settings?.readonly;
const DIRECTION_TYPES=new Set(['text','long_text']);
const directionKey=(row,field)=>JSON.stringify([String(row),String(field)]);
const cellDirection=(s,r,f)=>DIRECTION_TYPES.has(f.type)?(s.directionMap?.get(directionKey(r.id,f.id))||'auto'):(LTR.has(f.type)?'ltr':'auto');
const editorActive=s=>!!(s.editor?.input?.isConnected&&s.h.contains(s.editor.input));
function query(s,offset=s.offset,limit=s.limit){
 let x=new URLSearchParams({id:s.id,offset:String(offset),limit:String(limit),q:s.q,filters:JSON.stringify(wbCalendarFilters(s)),sort:JSON.stringify(s.sort),groups:JSON.stringify(s.groups)});
 if(s.view)x.set('view',s.view);return '/workbook?'+x;
}
const fields=s=>s.data?.fields||[];
const rows=s=>s.data?.rows||[];
const fieldBy=(s,id)=>fields(s).find(f=>String(f.id)===String(id));
const position=(s,id)=>fields(s).findIndex(f=>String(f.id)===String(id));
const val=(s,r,f)=>{const i=position(s,f.id);return String(r?.values?.[i]??'')};
function visibleFields(s){
 let f=fields(s).filter(x=>!(s.config.hidden||[]).includes(x.id));
 if(Array.isArray(s.config.order)){const order=new Map(s.config.order.map((id,i)=>[id,i]));f.sort((a,b)=>(order.get(a.id)??10000)-(order.get(b.id)??10000))}
 const pinned=new Set(s.config.freeze||[]);return f.filter(x=>pinned.has(x.id)).concat(f.filter(x=>!pinned.has(x.id)));
}
async function load(s,{preserve=false}={}){
 if(editorActive(s)){s.deferredLoad=true;return;}
 const serial=++s.serial;if(!preserve&&!s.data)render(s);
 message(s,'در حال بارگذاری…');
 try{
  let d=await s.opts.api(query(s));if(d?.error)throw Error(d.error);
  if(!current(s)||serial!==s.serial)return;
  if(editorActive(s)){s.deferredLoad=true;return;}
  const key=query(s);if(key!==s.lastQuery){s.lastQuery=key;s.windowStart=0;s.resetScroll=true}
  s.data={...d,fields:[...(d.fields||[])].sort((a,b)=>(a.ordinal??0)-(b.ordinal??0)),rows:d.rows||[],views:d.views||[],total:Number(d.total)||0};
  if(s.offset&&s.offset>=s.data.total){s.offset=Math.max(0,Math.floor(Math.max(0,s.data.total-1)/s.limit)*s.limit);return load(s)}
  s.directionMap=new Map((d.cell_directions||[]).filter(x=>['rtl','ltr'].includes(x.direction)).map(x=>[directionKey(x.row,x.field),x.direction]));
  s.loadedAt=Date.now();render(s);message(s,'');
 }catch(err){if(!current(s)||serial!==s.serial)return;s.error=err?.message||'بارگذاری ناموفق بود.';if(editorActive(s)){s.deferredLoad=true;return;}render(s);message(s,s.error,true)}
}
async function action(s,a,body={},reload=true){
 if(!current(s)||s.saving)throw Error('لطفاً تا پایان عملیات قبلی صبر کنید.');
 s.saving=true;message(s,'در حال ذخیره…');
 try{
  const d=await s.opts.api('/workbook-action',{sheet:s.id,action:a,...body},'POST');
  if(d?.error)throw Error(String(d.error));
  if(reload){await load(s,{preserve:true});if(a!=='cell'&&s.opts.refresh)try{await s.opts.refresh()}catch{}}
  message(s,reload?'ذخیره شد.':'');return d||{};
 }catch(err){message(s,err?.message||'عملیات انجام نشد.',true);throw err}
 finally{s.saving=false}
}
const RICH_TYPES={paragraph:'متن',heading:'عنوان',quote:'نقل‌قول',code:'کد',list_item:'مورد فهرست'};
const richKey=x=>Object.prototype.hasOwnProperty.call(RICH_TYPES,x);
const richTextValid=(x,max)=>typeof x==='string'&&Array.from(x).length<=max&&!/[\x00\uD800-\uDFFF]/u.test(x);
function richRead(raw){
 raw=String(raw??'');
 let obj=null;if(raw.startsWith('{')&&raw.length<=200000){try{obj=JSON.parse(raw)}catch{}}
 if(obj&&typeof obj==='object'&&!Array.isArray(obj)&&Object.keys(obj).length===1&&Array.isArray(obj.blocks)&&obj.blocks.length<=1000&&obj.blocks.every(b=>b&&typeof b==='object'&&!Array.isArray(b)&&Object.keys(b).length===2&&richKey(b.type)&&richTextValid(b.text,20000)))return {raw,structured:true,blocks:obj.blocks.map(b=>({type:b.type,text:b.text}))};
 return {raw,structured:false,blocks:[{type:'paragraph',text:raw}]};
}
function richEncode(original,blocks){
 const clean=blocks.map(b=>({type:b.type,text:b.text}));
 // Do not change raw legacy or previously structured values on an unchanged edit.
 if(JSON.stringify(clean)===JSON.stringify(original.blocks))return original.raw;
 if(!clean.length||!clean.some(b=>b.text.length))return '';
 if(!original.structured&&clean.length===1&&clean[0].type==='paragraph'){
  if(!richTextValid(clean[0].text,100000))throw Error('متن بیش از اندازه یا دارای نویسه نامعتبر است.');
  return clean[0].text;
 }
 if(clean.length>1000||!clean.every(b=>richKey(b.type)&&richTextValid(b.text,20000)))throw Error('هر بلوک حداکثر ۲۰ هزار نویسه و هر سلول حداکثر هزار بلوک دارد.');
 const raw=JSON.stringify({blocks:clean});if(Array.from(raw).length>100000)throw Error('متن غنی بیش از اندازه است.');
 return raw;
}
function richMarkup(blocks,limit=4){
 // No raw HTML, inline style, links or user-defined element/attribute names.
 const tag={paragraph:'p',heading:'h4',quote:'blockquote',code:'pre',list_item:'p'};
 const values=blocks.slice(0,limit).map(b=>{const type=richKey(b.type)?b.type:'paragraph',k=tag[type];
  return '<'+k+' class="wb-rich-'+type+'" dir="'+(type==='code'?'ltr':'auto')+'">'+e(b.text)+'</'+k+'>';
 }).join('');
 return '<div class="wb-rich-preview">'+values+(blocks.length>limit?'<small class="muted">+'+fa(blocks.length-limit)+' بلوک</small>':'')+'</div>';
}
const richDisplay=raw=>raw?richMarkup(richRead(raw).blocks):'<span class="wb-placeholder"></span>';
const fieldDefault=f=>(f.type==='rich_text'||ARRAY.has(f.type))&&f.settings?.default&&typeof f.settings.default==='object'?JSON.stringify(f.settings.default):String(f.settings?.default??'');
function richInput(f,v,key){
 return '<span class="wb-rich-control"><input type="hidden"'+key+' value="'+e(v)+'" data-rich-value><span class="wb-rich-summary">'+richDisplay(v)+'</span><button type="button" class="wb-btn wb-rich-open" data-rich-open="'+e(f.id)+'" aria-label="ویرایش متن غنی '+e(f.label)+'">'+ic('edit')+' ویرایش متن</button></span>';
}
function richEditor(s,f,stored,onSave,initial){
 const original=richRead(stored);let blocks=(initial===undefined?original.blocks:[{type:'paragraph',text:String(initial)}]).map(b=>({...b}));
 if(!blocks.length)blocks.push({type:'paragraph',text:''});
 const d=dialog(s,'متن غنی: '+f.label,'<p class="muted wb-rich-help">قالب هر بلوک را انتخاب کنید. متن و قالب به‌صورت امن ذخیره می‌شوند؛ HTML خام اجرا نمی‌شود.</p><div class="wb-rich-blocks"></div><button type="button" class="wb-btn" data-rich-add>'+ic('plus')+' بلوک جدید</button><details class="wb-rich-live"><summary>پیش‌نمایش</summary><div class="wb-rich-live-content"></div></details><p class="muted wb-rich-size" aria-live="polite"></p>'+foot('ثبت متن'),async()=>{const v=richEncode(original,blocks);await onSave(v)});
 d.classList.add('wb-rich-dialog');
 const list=$('.wb-rich-blocks',d),preview=$('.wb-rich-live-content',d),size=$('.wb-rich-size',d);
 const sync=()=>{preview.innerHTML=richMarkup(blocks,30);size.textContent=fa(blocks.length)+' بلوک · '+fa(blocks.reduce((n,b)=>n+Array.from(b.text).length,0))+' نویسه'};
 const draw=(focus=-1)=>{
  list.innerHTML=blocks.map((b,i)=>'<div class="wb-rich-block" data-rich-index="'+i+'" data-rich-type="'+b.type+'"><div class="wb-rich-toolbar"><select data-rich-type-pick aria-label="قالب بلوک '+fa(i+1)+'">'+opt(Object.entries(RICH_TYPES),b.type)+'</select><div class="wb-rich-controls"><button type="button" class="wb-btn wb-icon" data-rich-move="-1" '+(i===0?'disabled':'')+' aria-label="بالا بردن بلوک" title="بالا بردن">↑</button><button type="button" class="wb-btn wb-icon" data-rich-move="1" '+(i===blocks.length-1?'disabled':'')+' aria-label="پایین بردن بلوک" title="پایین بردن">↓</button><button type="button" class="wb-btn wb-icon" data-rich-remove aria-label="حذف بلوک" title="حذف بلوک">'+ic('x')+'</button></div></div><textarea class="wb-rich-text" rows="'+(b.type==='heading'?1:3)+'" maxlength="'+(!original.structured&&blocks.length===1&&b.type==='paragraph'?100000:20000)+'" dir="'+(b.type==='code'?'ltr':'auto')+'" aria-label="متن بلوک '+fa(i+1)+'">'+e(b.text)+'</textarea></div>').join('');
  sync();if(focus>=0){const t=$('[data-rich-index="'+focus+'"] textarea',d);t?.focus();try{t?.setSelectionRange(t.value.length,t.value.length)}catch{}}
 };
 list.addEventListener('input',ev=>{const x=ev.target;if(!x.matches('.wb-rich-text'))return;blocks[+x.closest('[data-rich-index]').dataset.richIndex].text=x.value;sync()});
 list.addEventListener('change',ev=>{const x=ev.target;if(!x.matches('[data-rich-type-pick]')||!richKey(x.value))return;const i=+x.closest('[data-rich-index]').dataset.richIndex;blocks[i].type=x.value;draw(i)});
 list.addEventListener('click',ev=>{const b=ev.target.closest('button'),row=b?.closest('[data-rich-index]');if(!row)return;const i=+row.dataset.richIndex;if(b.hasAttribute('data-rich-remove')){blocks.splice(i,1);if(!blocks.length)blocks.push({type:'paragraph',text:''});draw(Math.min(i,blocks.length-1))}else if(b.hasAttribute('data-rich-move')){const j=i+Number(b.dataset.richMove);if(j>=0&&j<blocks.length){[blocks[i],blocks[j]]=[blocks[j],blocks[i]];draw(j)}}});
 $('[data-rich-add]',d).addEventListener('click',()=>{if(blocks.length>=1000)return;blocks.push({type:'paragraph',text:''});draw(blocks.length-1)});
 d.addEventListener('keydown',ev=>{if(ev.isComposing)return;if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){ev.preventDefault();$('form',d).requestSubmit($('button[type=submit]',d))}});
 draw(0);return d;
}
function openRichControl(s,button){
 const control=button.closest('.wb-rich-control'),input=$('[data-rich-value]',control),f=fieldBy(s,button.dataset.richOpen);
 if(!f||!input||input.disabled||!canEdit(s,f))return;
 richEditor(s,f,input.value,async v=>{if(!input.isConnected)throw Error('فرم تغییر کرده است؛ دوباره باز کنید.');input.value=v;$('.wb-rich-summary',control).innerHTML=richDisplay(v);input.dispatchEvent(new Event('input',{bubbles:true}));input.dispatchEvent(new Event('change',{bubbles:true}))});
}
function rawArray(x){const a=J(x);return Array.isArray(a)?a: x?String(x).split(',').map(y=>y.trim()).filter(Boolean):[]}
function fileObjects(value){return rawArray(value).map(x=>typeof x==='object'&&x!==null?{id:String(x.id||''),name:String(x.name||x.id||''),mime:String(x.mime||'application/octet-stream')}:{id:String(x),name:String(x),mime:'application/octet-stream'}).filter(x=>x.id)}
function fileLink(s,file,image=false){const href='/workbook-file?id='+encodeURIComponent(s.id)+'&file='+encodeURIComponent(file.id);return '<a href="'+e(href)+'" target="_blank" rel="noopener noreferrer" class="wb-tag" title="'+e(file.name)+'" dir="auto">'+(image&&/^image\//.test(file.mime)?'<img src="'+e(href)+'" alt="" loading="lazy" width="24" height="24" style="object-fit:cover;vertical-align:middle;border-radius:4px;margin-inline-end:4px">':'')+e(file.name||file.id)+'</a>'}
async function uploadFile(s,file){if(!file||file.size>5*1024*1024)throw Error('حداکثر حجم هر فایل ۵ مگابایت است.');const data=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(String(reader.result).split(',')[1]);reader.onerror=no;reader.readAsDataURL(file)});const result=await action(s,'upload',{data,name:file.name,mime:file.type||'application/octet-stream'},false);if(!result.file?.id)throw Error('پاسخ بارگذاری معتبر نبود.');return result.file}
async function valueForInput(s,f,input){if(!FILES.has(f.type))return inputVal(f,input);const pending=Array.from(input.files||[]);if(!pending.length)return input.dataset.existing||'';const existing=fileObjects(input.dataset.existing||'');for(const file of pending)existing.push(await uploadFile(s,file));return JSON.stringify(existing)}
async function filePicker(s,r,f,prev){
 const chosen=fileObjects(prev),pending=[];
 const d=dialog(s,f.type==='image'?'مدیریت تصاویر':'مدیریت پیوست‌ها','<div class="wb-file-list" style="display:grid;gap:7px"></div><label>افزودن فایل<input type="file" name="files" multiple '+(f.type==='image'?'accept="image/*"':'')+'></label><p class="muted">حداکثر ۵ مگابایت برای هر فایل. حذف از این فهرست، پیوند فایل را از سلول جدا می‌کند.</p>'+foot('ثبت پیوست'),async()=>{while(pending.length){const file=pending[0];const uploaded=await uploadFile(s,file);chosen.push(uploaded);pending.shift();draw()}const value=JSON.stringify(chosen);if(value!==prev)await saveChanges(s,[{row:r.id,field:f.id,value,expected:prev}])});
 function draw(){const box=$('.wb-file-list',d);box.innerHTML=chosen.map((file,i)=>'<div class="wb-inline">'+fileLink(s,file,f.type==='image')+'<button type="button" class="wb-btn wb-icon" data-remove-file="'+i+'" title="جدا کردن فایل" aria-label="جدا کردن فایل">'+ic('x')+'</button></div>').join('')+pending.map((file,i)=>'<div class="wb-inline"><span class="wb-tag">'+e(file.name)+' · در انتظار بارگذاری</span><button type="button" class="wb-btn wb-icon" data-remove-pending="'+i+'" aria-label="لغو فایل">'+ic('x')+'</button></div>').join('')+(!chosen.length&&!pending.length?'<p class="muted">فایلی انتخاب نشده است.</p>':'')}
 $('[name=files]',d).addEventListener('change',ev=>{for(const file of Array.from(ev.target.files||[]))pending.push(file);ev.target.value='';draw()});
 d.addEventListener('click',ev=>{const a=ev.target.closest('[data-remove-file]'),b=ev.target.closest('[data-remove-pending]');if(a){chosen.splice(+a.dataset.removeFile,1);draw()}if(b){pending.splice(+b.dataset.removePending,1);draw()}});draw();
}
function options(f){let a=f.settings?.options||[];if(typeof a==='string')a=a.split('\n');return (Array.isArray(a)?a:[]).map(x=>typeof x==='object'?[String(x.id??x.value??x.label),String(x.label??x.name??x.value??x.id)]:[String(x),String(x)])}
function persianNumeric(raw){
 const m=/^([+-]?)([0-9]+)(?:\.([0-9]+))?$/.exec(raw);if(!m)return null;
 const digits=x=>x.replace(/[0-9]/g,k=>'۰۱۲۳۴۵۶۷۸۹'[+k]);
 const grouped=m[2].replace(/\B(?=(\d{3})+(?!\d))/g,'٬');
 return (m[1]==='-'?'−':m[1])+digits(grouped)+(m[3]?'٫'+digits(m[3]):'');
}
function display(s,f,value,direction='auto'){
 let v=String(value??'');if(v==='')return '<span class="wb-placeholder"></span>';
 if(v[0]==='#'&&READONLY.has(f.type))return '<span class="wb-error">'+e(v)+'</span>';
 if(f.type==='rich_text')return richDisplay(v);
 if(f.type==='checkbox'){const yes=['true','1','yes','بله'].includes(v.toLowerCase());return '<span class="wb-check '+(yes?'wb-checked':'')+'" aria-label="'+(yes?'تأییدشده':'تأیید نشده')+'">'+(yes?ic('check'):'')+'</span>'}
 if(FILES.has(f.type)){const files=fileObjects(v);return '<span class="wb-tags">'+files.slice(0,5).map(file=>fileLink(s,file,f.type==='image')).join('')+(files.length>5?'<small>+'+fa(files.length-5)+'</small>':'')+'</span>'}
 if(f.type==='single_select'||f.type==='multiple_select'||f.type==='relation'){
  const ary=f.type==='single_select'?[v]:rawArray(v),labels=new Map(options(f));return '<span class="wb-tags">'+ary.slice(0,8).map(x=>'<span class="wb-tag" dir="auto">'+e(labels.get(String(x))??(typeof x==='object'?x.label??x.name??x.id:String(x)))+'</span>').join('')+(ary.length>8?'<small>+'+fa(ary.length-8)+'</small>':'')+'</span>';
 }
 if(['user','created_by','updated_by'].includes(f.type)){let user=(s.opts.people||[]).find(p=>String(p.id)===v);return '<span class="wb-person">'+(window.SimbaUserAvatar?.render(user?.name||v,user?.id)||'<i>'+e((user?.name||v).slice(0,1))+'</i>')+e(user?.name||v)+'</span>'}
 if(f.type==='lookup'){const x=J(v);if(Array.isArray(x))return '<bdi dir="auto">'+e(x.map(i=>typeof i==='object'?i.label||i.name||i.id:String(i)).join('، '))+'</bdi>'}
 if(f.type==='url'&&/^https?:\/\//i.test(v))return '<a href="'+e(v)+'" target="_blank" rel="noopener noreferrer" dir="ltr">'+e(v)+'</a>';
 if(f.type==='date'||['datetime','created_at','updated_at'].includes(f.type)){
  const dt=new Date(v.length===10?v+'T12:00:00Z':v);if(!Number.isNaN(+dt))try{return '<bdi title="'+e(v)+'">'+e(new Intl.DateTimeFormat(f.settings?.calendar==='gregorian'?'fa-IR-u-ca-gregory':'fa-IR',{dateStyle:'medium',...(f.type==='date'?{timeZone:'UTC'}:{timeZone:'Asia/Tehran',timeStyle:'short'})}).format(dt))+'</bdi>'}catch{}
 }
 if(['number','currency','percentage','auto_number','rollup'].includes(f.type)){
  const n=persianNumeric(v);if(n!==null)return '<bdi class="wb-number" dir="ltr" title="'+e(v)+'">'+e(n)+(f.type==='percentage'?'٪':'')+'</bdi>'+(f.type==='currency'?' <span class="wb-numunit">'+e(f.settings?.currency||f.settings?.unit||'ریال')+'</span>':'');
 }
 return '<bdi dir="'+(LTR.has(f.type)?'ltr':DIRECTION_TYPES.has(f.type)&&['rtl','ltr'].includes(direction)?direction:'auto')+'">'+e(v)+'</bdi>';
}
const cfg=s=>s.config||{};
function getView(s){return s.data?.views?.find(x=>String(x.id)===String(s.view))}
function selectedConfig(s){return {...s.config,q:s.q,filters:s.filters,sort:s.sort,groups:s.groups}}
function setView(s,id){
 s.view=id;s.offset=0;s.focus=s.anchor=null;s.calCursor=wbTodayISO();s.calMode='month';s.ganttCursor='';s.filterOpen=false;s.filterDraft=null;s.searchOpen=false;
 const v=getView(s);s.config=structuredClone(v?.config||{});s.filters=s.config.filters||{op:'and',conditions:[]};s.sort=s.config.sort||[];s.groups=s.config.groups||[];s.q=s.config.q||'';s.collapsed.clear();load(s);
}
const wbKindNames={grid:'table-2',form:'clipboard-list',kanban:'columns-3',calendar:'calendar-days',gallery:'images',gantt:'chart-no-axes-gantt'};
function wbViewIcon(kind){return window.SimbaIcons?.workbook?.(wbKindNames[kind]||'table-2',{size:17})||ic(kind==='form'?'form':'table')}
function filterCount(group){return (group?.conditions||[]).reduce((n,c)=>n+(c.conditions?filterCount(c):1),0)}
function renderTree(s){
 const tree=s.opts.treeHolder?.();if(!tree?.isConnected||!s.data)return;
 const items=[{id:'',name:'نمای جدول',kind:'grid'},...s.data.views];
 tree.innerHTML=items.map(v=>'<button type="button" class="wb-tree-view" data-wb-tree-view="'+e(v.id)+'" aria-current="'+(String(v.id)===String(s.view)?'page':'false')+'">'+wbViewIcon(v.kind)+'<span dir="auto">'+e(v.name)+'</span>'+(v.shared?'<small>مشترک</small>':'')+'</button>').join('');
 tree.onclick=ev=>{const b=ev.target.closest('[data-wb-tree-view]');if(!b||!current(s)||s.saving||editorActive(s)||$('.wb-dialog[open]',s.h))return;const id=b.dataset.wbTreeView;if(id!==''&&!s.data.views.some(v=>String(v.id)===id))return;setView(s,id)};
 s.opts.filterTree?.()
}
function toolbar(s){
 const views=s.data?.views||[],v=getView(s),cnt=filterCount(s.filters),cards=s.uxCards??matchMedia('(max-width:700px)').matches,searchOpen=!!s.searchOpen;
 const mode=(v?.kind||'grid')==='grid'?btn('uxcards',cards?'نمای جدول کامل':'نمای رکوردها','table','aria-pressed="'+cards+'"'):''
 const compact=(a,t,i,on=false)=>icon(a,t,i,(on?'data-active="true"':''))
 const view='<div class="wb-viewbox">'+wbViewIcon(v?.kind||'grid')+'<select data-change="view" aria-label="نمای کاربرگ">'+opt([['','نمای جدول'],...views.map(x=>[x.id,x.name+(x.shared?' · مشترک':'')])],s.view)+'</select>'+(writable(s)?icon('viewmenu','تنظیمات نما','more'):'')+'</div>'
 const filter='<button type="button" class="wb-btn wb-filter-toggle" data-wb="filter" title="فیلتر" aria-label="فیلتر رکوردها" aria-controls="wb-filter-strip" aria-expanded="'+String(!!s.filterOpen)+'" '+(cnt?'data-active="true"':'')+'>'+ic('filter')+'<span>فیلتر</span>'+(cnt?'<b class="wb-filter-badge">'+fa(cnt)+'</b>':'')+'</button>'
 const more='<details class="wb-tool-menu"><summary title="ابزارها" aria-label="ابزارها و فیلترهای کاربرگ">'+ic('more')+'</summary><div class="wb-tool-menu-options">'+btn('sort','مرتب‌سازی','sort',s.sort.length?'data-active="true"':'')+btn('groups','گروه‌بندی','group',s.groups.length?'data-active="true"':'')+btn('columns','ستون‌ها','columns')+mode+(writable(s)?btn('undo','واگرد','undo',s.undo.length?'':'disabled')+btn('redo','انجام دوباره','redo',s.redo.length?'':'disabled')+btn('celldir','جهت متن سلول','edit'):'')+btn('actions','ورود و خروج و تنظیمات','more')+'</div></details>'
 return '<div class="wb-tool '+(searchOpen?'wb-tool-searching':'')+'">'+view+filter+'<div class="wb-toolbar-direct">'+compact('sort','مرتب‌سازی','sort',!!s.sort.length)+compact('groups','گروه‌بندی','group',!!s.groups.length)+compact('columns','ستون‌ها','columns')+'</div><span class="wb-tool-spacer"></span>'+(writable(s)?'<div class="wb-history" role="group" aria-label="واگرد و انجام دوباره">'+icon('undo','واگرد','undo',s.undo.length?'':'disabled')+icon('redo','انجام دوباره','redo',s.redo.length?'':'disabled')+'</div>':'')+more+(s.opts.contextHTML?'<div class="wb-context-slot">'+s.opts.contextHTML+'</div>':'')+'<div class="wb-record-search">'+icon('search-toggle','جست‌وجو در رکوردها','search','aria-controls="wb-record-q" aria-expanded="'+String(searchOpen)+'" '+(s.q?'data-active="true"':''))+'<label class="wb-search" '+(searchOpen?'':'hidden')+'><input id="wb-record-q" type="search" value="'+e(s.q)+'" aria-label="جست‌وجو در کاربرگ" placeholder="جست‌وجو…" data-change="search"></label></div>'+(writable(s)?btn('addrow','رکورد جدید','plus','class="wb-primary" aria-label="رکورد جدید"'):'')+'</div>';
}
function adaptToolbar(h){/* layout remains in DOM; CSS adapts, keeping the real view selector visible */}
function shown(s,r,f){if(FILES.has(f.type))return val(s,r,f);const d=r?.display?.[f.id];return d===undefined||d===null?val(s,r,f):typeof d==='object'?JSON.stringify(d):String(d)}
function conditionStyle(s,r,f){
 for(const rule of (s.config.colors||[])){
  if(rule.target&&rule.target!==f.id)continue;const rf=fieldBy(s,rule.field);if(!rf)continue;
  const x=val(s,r,rf),y=String(rule.value??'');const cmp=(x!==''&&y!==''&&Number.isFinite(Number(x))&&Number.isFinite(Number(y)))?Number(x)-Number(y):NaN;if(rule.op==='eq'?x===y:rule.op==='ne'?x!==y:rule.op==='contains'?!!y&&x.includes(y):rule.op==='empty'?(!x||x==='[]'):rule.op==='not_empty'?(!!x&&x!=='[]'):rule.op==='gt'?cmp>0:rule.op==='gte'?cmp>=0:rule.op==='lt'?cmp<0:rule.op==='lte'?cmp<=0:false){const c=['red','green','amber','accent'].includes(rule.color)?rule.color:'accent';return 'wb-color-'+c}
 }
 return '';
}
const width=(s,f)=>Math.max(100,Math.min(600,Number(s.config.widths?.[f.id]||f.settings?.width||({date:132,datetime:176,checkbox:100,number:144,currency:148,percentage:116,user:156,single_select:146,auto_number:112,long_text:280,rich_text:260,text:220}[f.type]||190))));
function compactGrid(s){
 const cards=s.uxCards??matchMedia('(max-width:700px)').matches
 if(!cards)return renderTable(s)
 const ff=visibleFields(s),titleField=ff.find(f=>f.id===s.config.cardTitle)||ff.find(f=>['text','long_text'].includes(f.type))||ff[0];
 const details=(Array.isArray(s.config.cardFields)?s.config.cardFields.map(id=>ff.find(f=>f.id===id)).filter(Boolean):ff).filter(f=>f!==titleField).slice(0,3)
 return '<div class="uxRecords">'+(rows(s).map((r,i)=>{
  const title=titleField?shown(s,r,titleField):''
  return '<button type="button" data-wb="record" data-r="'+e(r.id)+'"><strong dir="auto">'+e(title||'رکورد '+fa(s.offset+i+1))+'</strong>'+details.map(f=>'<span>'+e(f.name||f.label||'')+' <bdi>'+e(shown(s,r,f)??'—')+'</bdi></span>').join('')+'</button>'
 }).join('')||'<p>رکوردی برای نمایش وجود ندارد.</p>')+'</div>'
}
function renderTable(s){
 const ff=visibleFields(s),rr=rows(s),fixed=new Set(s.config.freeze||[]),dense=s.config.density==='compact',groupFields=s.groups.map(id=>fieldBy(s,id)).filter(Boolean);
 let sticky=58;
 const h=ff.map(f=>{let w=width(s,f),st=fixed.has(f.id)?'--wb-sticky:'+sticky+'px;':'';if(fixed.has(f.id))sticky+=w;
  const dir=s.sort.find(x=>x.field===f.id)?.direction;
  return '<th scope="col" data-field="'+e(f.id)+'" draggable="'+String(writable(s))+'" style="width:'+w+'px;min-width:'+w+'px;'+st+'" class="'+(st?'wb-fixed':'')+'"><button type="button" data-wb="field" data-f="'+e(f.id)+'" aria-label="تنظیم ستون '+e(f.label)+'"><span class="wb-field-type" title="'+e(TYPE[f.type]||f.type)+'">'+(READONLY.has(f.type)?'ƒ':f.type==='number'?'#':f.type==='checkbox'?'✓':ARRAY.has(f.type)?'≋':'ᵀ')+'</span><span class="wb-hname">'+e(f.label)+'</span>'+(dir?'<span class="wb-sort-arrow">'+(dir==='asc'?'↑':'↓')+'</span>':'')+ic('more')+'</button><span class="wb-resize" data-resize="'+e(f.id)+'" role="separator" aria-label="تغییر عرض '+e(f.label)+'"></span></th>';
 }).join('');
 const groupCounts=new Map((s.data.groups||[]).map(g=>[JSON.stringify(g.values),g.count]));
 let lastKey='',body='';const virtual=!groupFields.length&&rr.length>60,step=dense?30:38;
 const vStart=virtual?Math.min(Math.max(0,s.windowStart||0),Math.max(0,rr.length-35)):0,vEnd=virtual?Math.min(rr.length,vStart+55):rr.length;
 const space=n=>'<tr aria-hidden="true" class="wb-virtual"><td style="--wb-space:'+n*step+'px" colspan="'+(ff.length+2)+'"></td></tr>';
 if(vStart)body+=space(vStart);
 rr.slice(vStart,vEnd).forEach((r,local)=>{const ri=local+vStart;
  let key=groupFields.length?JSON.stringify(groupFields.map(f=>val(s,r,f))):'';
  if(key&&key!==lastKey){const vals=J(key)||[],g=groupFields.map((f,i)=>e(f.label)+': '+e(vals[i]||'خالی')).join(' · ');
   body+='<tr class="wb-grouprow"><td colspan="'+(ff.length+2)+'"><button type="button" data-wb="collapse" data-group="'+e(key)+'" aria-expanded="'+String(!s.collapsed.has(key))+'"><span>'+ (s.collapsed.has(key)?'▸':'▾')+'</span>'+g+' <small>'+fa(groupCounts.get(key)||rr.filter(q=>JSON.stringify(groupFields.map(f=>val(s,q,f)))===key).length)+' رکورد</small></button></td></tr>';lastKey=key}
  if(key&&s.collapsed.has(key))return;
  let sk=58;
  body+='<tr data-row="'+e(r.id)+'"><th scope="row" class="wb-rownum"><button type="button" data-wb="record" data-r="'+e(r.id)+'" title="باز کردن جزئیات رکورد" aria-label="جزئیات رکورد '+fa(s.offset+ri+1)+'">'+fa(s.offset+ri+1)+'<span>'+ic('expand')+'</span></button></th>'+ff.map((f,ci)=>{
   let st=fixed.has(f.id)?'--wb-sticky:'+sk+'px;':'';if(st)sk+=width(s,f);
   return '<td role="gridcell" tabindex="-1" data-r="'+ri+'" data-c="'+ci+'" data-row-id="'+e(r.id)+'" data-field-id="'+e(f.id)+'" class="'+(st?'wb-fixed ':'')+(canEdit(s,f)?'':'wb-readonly ') +(LTR.has(f.type)?'wb-ltr ':'')+(DIRECTION_TYPES.has(f.type)?'wb-direction-'+cellDirection(s,r,f)+' ':'')+conditionStyle(s,r,f)+'" style="'+st+'" aria-label="'+e(f.label)+'، ردیف '+fa(s.offset+ri+1)+'">'+display(s,f,shown(s,r,f),cellDirection(s,r,f))+'</td>';
  }).join('')+'<td class="wb-spacer"></td></tr>';
 });
 if(vEnd<rr.length)body+=space(rr.length-vEnd);
 if(!rr.length)body='<tr><td class="wb-empty" colspan="'+(ff.length+2)+'"><strong>رکوردی برای نمایش نیست.</strong><p>'+(s.q||s.filters.conditions?.length?'جست‌وجو یا فیلترها را تغییر دهید.':'برای شروع یک رکورد جدید اضافه کنید.')+'</p>'+(writable(s)?btn('addrow','رکورد جدید','plus'):'')+'</td></tr>';
 return '<div class="wb-gridwrap '+(dense?'wb-compact':'')+'" role="region" aria-label="جدول کاربرگ"><table class="wb-grid" role="grid" aria-rowcount="'+s.data.total+'" aria-colcount="'+ff.length+'"><thead><tr><th class="wb-rownum" scope="col">#</th>'+h+'<th class="wb-addcol">'+(writable(s)?icon('newfield','افزودن ستون','plus'):'')+'</th></tr></thead><tbody>'+body+'</tbody></table></div>';
}
function fieldInput(s,f,v='',attr='',direction='auto'){
 const key=' name="'+e(f.id)+'" '+attr,settings=f.settings||{};
 if(f.type==='checkbox')return '<select'+key+'>'+opt([['','—'],['true','تأیید'],['false','عدم تأیید']],v)+'</select>';
 if(f.type==='rich_text')return richInput(f,v,key);
 if(f.type==='long_text')return '<textarea'+key+' rows="3" dir="'+(['rtl','ltr'].includes(direction)?direction:'auto')+'">'+e(v)+'</textarea>';
 if(f.type==='multiple_select'){let values=rawArray(v).map(String);return '<select multiple'+key+'>'+options(f).map(([id,label])=>'<option value="'+e(id)+'" '+(values.includes(id)?'selected':'')+'>'+e(label)+'</option>').join('')+'</select>'}
 if(f.type==='single_select')return '<select'+key+'>'+opt([['','—'],...options(f)],v)+'</select>';
 if(f.type==='user')return '<select'+key+'>'+opt([['','—'],...(s.opts.people||[]).filter(p=>p.active!==false).map(p=>[p.id,p.name])],v)+'</select>';
 if(f.type==='relation'&&settings.target_sheet)return '<span class="wb-relation-control"><input type="hidden"'+key+' value="'+e(v)+'" data-relation-value><span class="wb-relation-summary">'+fa(rawArray(v).length)+' رکورد مرتبط</span><button type="button" class="wb-btn" data-relation-open="'+e(f.id)+'">'+ic('edit')+' انتخاب رکورد</button></span>';
 if(f.type==='relation')return '<input'+key+' value="'+e(rawArray(v).join(','))+'" dir="ltr" placeholder="شناسه رکوردهای مرتبط (با ویرگول)" autocomplete="off">';
 if(FILES.has(f.type))return '<span class="wb-tags">'+fileObjects(v).map(file=>fileLink(s,file,f.type==='image')).join('')+'</span><input'+key+' type="file" multiple data-existing="'+e(v)+'" '+(f.type==='image'?'accept="image/*"':'')+'>';
 let type=f.type==='date'?'date':f.type==='datetime'?'datetime-local':['url','email'].includes(f.type)?f.type:'text';
 if(type==='datetime-local'&&v)v=v.slice(0,16);
 return '<input'+key+' type="'+type+'" dir="'+(LTR.has(f.type)?'ltr':DIRECTION_TYPES.has(f.type)&&['rtl','ltr'].includes(direction)?direction:'auto')+'" value="'+e(v)+'" '+(['number','currency','percentage'].includes(f.type)?'inputmode="decimal"':'')+(settings.required?' required':'')+' autocomplete="off">';
}
function inputVal(f,input){
 let v=input.value;if(input.hasAttribute('data-relation-value'))return v;
 if(input.multiple)return JSON.stringify(Array.from(input.selectedOptions).map(x=>x.value));
 if(ARRAY.has(f.type))return JSON.stringify(v.split(/[,،\n]/).map(x=>x.trim()).filter(Boolean));
 if(f.type==='datetime'&&v&&!/[Zz]|[+-]\d\d:\d\d$/.test(v))return v+':00+03:30';
 return v;
}
function formHTML(s){
 const ff=visibleFields(s).filter(f=>!READONLY.has(f.type));
 return '<section class="wb-formview"><h3>'+e(getView(s)?.name||'افزودن رکورد')+'</h3><p class="muted">'+e(s.config.description||'فیلدهای مورد نیاز را تکمیل و رکورد را ثبت کنید.')+'</p><form data-wb-form="addrow">'+ff.map(f=>'<label class="wb-formlabel" data-form-field="'+e(f.id)+'">'+e(f.label)+(f.settings?.required?' <span class="wb-error">*</span>':'')+(f.settings?.description?'<small>'+e(f.settings.description)+'</small>':'')+fieldInput(s,f,fieldDefault(f))+'</label>').join('')+'<button type="submit" class="wb-btn wb-primary" '+(!writable(s)?'disabled':'')+'>'+ic('plus')+' ثبت رکورد</button></form></section>';
}
function applyFormRules(s){
 const form=$('[data-wb-form=addrow]',s.h);if(!form)return;const rules=s.config.formRules||[],cache=new Map(),resolving=new Set();
 const value=(id)=>{const inp=form.elements[id],f=fieldBy(s,id);return inp&&f?(FILES.has(f.type)?(inp.files?.length?'file':''):inputVal(f,inp)):''};
 function visible(id){
  if(cache.has(id))return cache.get(id);const f=fieldBy(s,id);if(!f||f.settings?.required||resolving.has(id))return true;
  resolving.add(id);const list=rules.filter(x=>x.target===id);
  const show=list.every(rule=>{const x=visible(rule.field)?String(value(rule.field)??''):'',y=String(rule.value??'');return rule.op==='eq'?x===y:rule.op==='ne'?x!==y:rule.op==='contains'?x.includes(y):rule.op==='empty'?!x:rule.op==='not_empty'?!!x:true});
  resolving.delete(id);cache.set(id,show);return show;
 }
 $$('[data-form-field]',form).forEach(label=>{const show=visible(label.dataset.formField);label.hidden=!show;$$('input,textarea,select',label).forEach(x=>x.disabled=!show)});
}
function wbDay(d) { return new Date(Date.parse(d+'T12:00:00Z')); }
const wbISO=d=>d.toISOString().slice(0,10);
const wbShift=(d,n)=>wbISO(new Date(wbDay(d).getTime()+n*86400000));
const wbToday=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tehran',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).filter(x=>['year','month','day'].includes(x.type)).reduce((o,x)=>(o[x.type]=x.value,o),{});
function wbTodayISO(){const d=wbToday();return d.year+'-'+d.month+'-'+d.day;}
const wbJ=new Intl.DateTimeFormat('en-US-u-ca-persian',{timeZone:'UTC',year:'numeric',month:'numeric',day:'numeric'});
const wbParts=d=>Object.fromEntries(wbJ.formatToParts(wbDay(d)).filter(x=>['year','month','day'].includes(x.type)).map(x=>[x.type,+x.value]));
const wbLabel=(d,full=false)=>new Intl.DateTimeFormat('fa-IR-u-ca-persian',{timeZone:'UTC',year:full?'numeric':undefined,month:'long',day:'numeric'}).format(wbDay(d));
function wbRange(s){
 const cursor=s.calCursor||wbTodayISO(),mode=s.calMode||'month';let start=cursor,end;
 if(mode==='undated')return {start:null,end:null};
 if(mode==='week'){start=wbShift(cursor,-((wbDay(cursor).getUTCDay()+1)%7));end=wbShift(start,7);}
 else {start=wbShift(cursor,1-wbParts(cursor).day);end=wbShift(start,29);while(wbParts(end).month===wbParts(start).month)end=wbShift(end,1);}
 return {start,end};
}
function wbCalField(s){const ff=visibleFields(s),k=s.config.groupField;return k?ff.find(f=>f.id===k&&['date','datetime'].includes(f.type)):ff.find(f=>['date','datetime'].includes(f.type));}
function wbTehranBoundary(d){const utc=Date.parse(d+'T00:00:00Z'),fmt=new Intl.DateTimeFormat('en-US',{timeZone:'Asia/Tehran',timeZoneName:'longOffset'});const off=fmt.formatToParts(new Date(utc)).find(x=>x.type==='timeZoneName')?.value.match(/([+-])(\d\d):(\d\d)/);return d+'T00:00:00'+(off?off[1]+off[2]+':'+off[3]:'+03:30');}
function wbCalendarFilters(s){const f=wbCalField(s);if(getView(s)?.kind!=='calendar'||!f)return s.filters;const {start,end}=wbRange(s);const rule=(op,value)=>({field:f.id,op,...(value===undefined?{}:{value})});const date=x=>f.type==='datetime'?wbTehranBoundary(x):x;
 return {op:'and',conditions:[s.filters,...(start?[rule('gte',date(start)),rule('lt',date(end))]:[rule('empty')])]};
}
function wbCard(s,r,ff){
 const title=ff.find(f=>f.id===s.config.cardTitle)||ff[0],image=ff.find(f=>f.id===s.config.cardImage&&f.type==='image'),detail=Array.isArray(s.config.cardFields)?s.config.cardFields.map(id=>ff.find(f=>f.id===id)).filter(Boolean):ff.filter(f=>f!==title&&f!==image).slice(0,4);
 return '<article class="wb-advanced-card"><button type="button" class="wb-card-open" data-wb="record" data-r="'+e(r.id)+'"><strong dir="auto">'+(title?e(shown(s,r,title)||'رکورد بدون عنوان'):'رکورد')+'</strong></button>'+(image?'<div class="wb-card-media">'+fileObjects(val(s,r,image)).filter(x=>/^image\//.test(x.mime)).slice(0,1).map(file=>'<img alt="'+e(file.name||'')+'" loading="lazy" src="/workbook-file?id='+encodeURIComponent(s.id)+'&file='+encodeURIComponent(file.id)+'">').join('')+'</div>':'')+detail.filter(f=>f!==title&&f!==image).map(f=>'<div class="wb-card-detail '+conditionStyle(s,r,f)+'"><small>'+e(f.label)+'</small>'+display(s,f,shown(s,r,f))+'</div>').join('')+'</article>';
}
function wbLaneOptions(s,f){if(f.type==='single_select')return [['','بدون مقدار'],...options(f)];if(f.type==='checkbox')return [['','بدون مقدار'],['true','انجام شد'],['false','انجام نشده']];if(f.type==='user')return [['','بدون مقدار'],...(s.opts.people||[]).filter(p=>p.active!==false).map(p=>[String(p.id),p.name])];return [];}
function wbCalendarHTML(s,ff,rr){
 const f=wbCalField(s);if(!f)return '<p class="wb-empty">یک ستون تاریخ یا تاریخ و ساعت را در تنظیم نما انتخاب کنید.</p>';
 const mode=s.calMode||'month',{start,end}=wbRange(s),days=new Map();const key=r=>{let v=val(s,r,f);if(f.type==='datetime'&&v){const d=new Date(v);if(!isNaN(d))return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tehran',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(d).filter(x=>['year','month','day'].includes(x.type)).map(x=>x.value).join('-');}return v.slice(0,10);};
 rr.forEach(r=>{const k=key(r);if(!days.has(k))days.set(k,[]);days.get(k).push(r)});
 let ret='<div class="wb-cal-controls">'+btn('calprev','قبلی','chevron',start?'':'disabled')+'<strong>'+e(start?wbLabel(start,true)+' تا '+wbLabel(wbShift(end,-1),true):'بدون تاریخ')+'</strong>'+btn('calnext','بعدی','back',start?'':'disabled')+btn('caltoday','امروز','refresh')+'<select data-change="calmode" aria-label="نمای تقویم">'+opt([['month','ماه'],['week','هفته'],['undated','بدون تاریخ']],mode)+'</select></div>';
 if(!start)return ret+'<div class="wb-gallery">'+rr.map(r=>wbCard(s,r,ff)).join('')+'</div>';
 const first=wbShift(start,-((wbDay(start).getUTCDay()+1)%7)),last=wbShift(end,(7-(wbDay(end).getUTCDay()+1)%7)%7);ret+='<div class="wb-cal-grid">'+['شنبه','یکشنبه','دوشنبه','سه‌شنبه','چهارشنبه','پنجشنبه','جمعه'].map(n=>'<b>'+n+'</b>').join('');
 for(let d=first;d<last;d=wbShift(d,1)){const recs=days.get(d)||[],out=d<start||d>=end;ret+='<section class="wb-cal-day'+(out?' wb-cal-out':'')+(d===wbTodayISO()?' wb-cal-today':'')+'"><header><b>'+fa(wbParts(d).day)+'</b><small>'+e(wbLabel(d))+'</small></header>'+recs.map(r=>wbCard(s,r,ff)).join('')+'</section>';}
 return ret+'</div>';
}
const WB_GANTT_DAYS=28;
function wbGanttDate(f,value){
 const v=String(value??'').trim();if(!v)return {date:'',missing:true};let d=v;
 try{
  if(f.type==='datetime'){const x=new Date(v);if(isNaN(x))return {date:'',invalid:true};d=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tehran',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(x).filter(y=>['year','month','day'].includes(y.type)).map(y=>y.value).join('-')}
  if(!/^\d{4}-\d{2}-\d{2}$/.test(d)||wbISO(wbDay(d))!==d)return {date:'',invalid:true};
  return {date:d}
 }catch{return {date:'',invalid:true}}
}
function wbGanttRows(s){
 const a=fieldBy(s,s.config.ganttStart),b=fieldBy(s,s.config.ganttEnd);
 if(!a||!b||a.id===b.id||!['date','datetime'].includes(a.type)||!['date','datetime'].includes(b.type))return null
 const title=fieldBy(s,s.config.cardTitle)||visibleFields(s).find(f=>['text','long_text'].includes(f.type))||visibleFields(s)[0];
 return rows(s).map((r,i)=>{const start=wbGanttDate(a,val(s,r,a)),end=wbGanttDate(b,val(s,r,b));
  const issue=start.invalid||end.invalid?'تاریخ نامعتبر':start.missing&&end.missing?'شروع و پایان ثبت نشده':start.missing?'شروع ثبت نشده':end.missing?'پایان ثبت نشده':start.date>end.date?'پایان قبل از شروع':'';
  return {r,title:(title&&shown(s,r,title))||'رکورد '+fa(s.offset+i+1),start:start.date,end:end.date,issue}
 })
}
function wbGanttHTML(s){
 const data=wbGanttRows(s);
 if(!data)return '<div class="wb-gantt-empty"><strong>ستون‌های تاریخ گانت را تنظیم کنید.</strong><p>برای نمایش زمان واقعی رکوردها دو ستون متفاوت تاریخ شروع و پایان لازم است.</p>'+(writable(s)?btn('viewmenu','تنظیم نما','edit'):'')+'</div>';
 const valid=data.filter(x=>!x.issue),earliest=valid.map(x=>x.start).sort()[0];
 const first=s.ganttCursor||(earliest||wbTodayISO());s.ganttCursor=first;const last=wbShift(first,WB_GANTT_DAYS-1);
 const days=Array.from({length:WB_GANTT_DAYS},(_,i)=>wbShift(first,i)),idx=x=>Math.round((wbDay(x)-wbDay(first))/86400000);
 let html='<div class="wb-gantt-controls">'+icon('ganttprev','بازه قبلی','chevron')+'<strong dir="auto">'+e(wbLabel(first,true)+' تا '+wbLabel(last,true))+'</strong>'+icon('ganttnext','بازه بعدی','back')+btn('gantttoday','امروز','refresh')+btn('ganttfit','اولین تاریخ','table',earliest?'':'disabled')+'</div><p class="wb-gantt-caption">رکوردهای صفحه جاری · '+fa(valid.length)+' دارای بازه معتبر · '+fa(data.length-valid.length)+' نیازمند تکمیل تاریخ. برای تغییر تاریخ، جزئیات رکورد را باز کنید.</p>';
 if(!data.length)return html+'<p class="wb-empty">رکوردی مطابق فیلتر نیست.</p>';
 html+='<div class="wb-gantt-scroll" role="region" aria-label="نمودار گانت" tabindex="0"><div class="wb-gantt-chart"><div class="wb-gantt-head"><strong class="wb-gantt-label">رکورد</strong><div class="wb-gantt-ticks">'+days.map((d,i)=>'<time datetime="'+d+'" title="'+e(wbLabel(d,true))+'" class="'+(d===wbTodayISO()?'wb-gantt-today':'')+'">'+fa(wbParts(d).day)+(i===0||wbParts(d).day===1?'<small>'+e(new Intl.DateTimeFormat('fa-IR-u-ca-persian',{month:'short',timeZone:'UTC'}).format(wbDay(d)))+'</small>':'')+'</time>').join('')+'</div></div>';
 for(const item of data){
  let track='';
  if(item.issue)track='<span class="wb-gantt-issue" role="note">'+e(item.issue)+'</span>';
  else if(item.end<first||item.start>last)track='<span class="wb-gantt-out" title="'+e(wbLabel(item.start,true)+' تا '+wbLabel(item.end,true))+'">بیرون بازهٔ فعلی</span>';
  else {const from=Math.max(0,idx(item.start)),to=Math.min(WB_GANTT_DAYS-1,idx(item.end));const dates=wbLabel(item.start,true)+' تا '+wbLabel(item.end,true);
    track='<button type="button" class="wb-gantt-bar" data-wb="record" data-r="'+e(item.r.id)+'" style="grid-column:'+(from+1)+' / '+(to+2)+'" aria-label="'+e(item.title+'، '+dates)+'" title="'+e(dates)+'"><span dir="auto">'+e(item.title)+'</span></button>'
  }
  html+='<div class="wb-gantt-row"><button type="button" class="wb-gantt-label" data-wb="record" data-r="'+e(item.r.id)+'" title="'+e(item.title)+'"><span dir="auto">'+e(item.title)+'</span></button><div class="wb-gantt-track">'+track+'</div></div>'
 }
 return html+'</div></div>'
}
function renderCards(s,kind){
 const ff=visibleFields(s),rr=rows(s);
 if(kind==='calendar')return wbCalendarHTML(s,ff,rr);
 if(kind==='gantt')return wbGanttHTML(s);
 if(kind==='kanban'){
  const g=s.config.groupField?ff.find(f=>f.id===s.config.groupField):ff.find(f=>f.type==='single_select');if(!g)return '<p class="wb-empty">ستون گروه‌بندی کانبان را در تنظیم نما انتخاب کنید.</p>';
  const choices=wbLaneOptions(s,g),all=new Map(choices.map(([id,label])=>[String(id),{label,recs:[]}]));
  rr.forEach(r=>{const k=val(s,r,g);if(!all.has(k))all.set(k,{label:shown(s,r,g)||'بدون مقدار',recs:[]});all.get(k).recs.push(r)});
  return '<p class="muted wb-view-hint">ستون: '+e(g.label)+' · رکوردهای صفحه جاری'+(choices.length&&canEdit(s,g)?' · انتقال با انتخاب مقصد':' · فقط نمایش')+'</p><div class="wb-lanes">'+[...all.entries()].map(([key,lane])=>'<section class="wb-advanced-lane"><h3>'+e(lane.label)+' <small>'+fa(lane.recs.length)+'</small></h3>'+lane.recs.map(r=>wbCard(s,r,ff)+(choices.length&&canEdit(s,g)?'<select class="wb-lane-move" data-lane-row="'+e(r.id)+'" data-lane-field="'+e(g.id)+'" aria-label="انتقال رکورد">'+opt(choices,key)+'</select>':'')).join('')+'</section>').join('')+'</div>';
 }
 return rr.length?'<div class="wb-gallery">'+rr.map(r=>wbCard(s,r,ff)).join('')+'</div>':'<p class="wb-empty">رکوردی مطابق فیلتر نیست.</p>';
}
function render(s){
 if(!current(s))return;if(editorActive(s)){s.deferredRender=true;return;}const h=s.h,wasGrid=!!document.activeElement?.closest?.('td[data-r]')&&h.contains(document.activeElement),grid=$('.wb-gridwrap',h),scroll=grid&&!s.resetScroll?[grid.scrollLeft,grid.scrollTop]:null,input=$('[data-change=search]',h),searching=input===document.activeElement,sel=searching?[input.selectionStart,input.selectionEnd]:null;
 if(!s.data){h.innerHTML='<section class="wb-shell" dir="rtl" lang="fa"><div class="wb-loading" role="status">'+e(s.error||'در حال بارگذاری کاربرگ…')+(s.error?btn('reload','تلاش دوباره','refresh'):'')+'</div><p class="wb-status" role="status"></p></section>';return}
 const kind=getView(s)?.kind||'grid',total=s.data.total;
 h.innerHTML='<section class="wb-shell" dir="rtl" lang="fa">'+toolbar(s)+filterStrip(s)+'<div class="wb-view-content">'+(kind==='grid'?compactGrid(s):kind==='form'?formHTML(s):renderCards(s,kind))+'</div><footer class="wb-footer"><span class="wb-count">'+fa(total)+' رکورد'+(total&&kind!=='form'?' · '+fa(s.offset+1)+' تا '+fa(Math.min(total,s.offset+rows(s).length)):'')+'</span><span class="wb-status" role="status" aria-live="polite"></span>'+(kind!=='form'?'<div class="wb-pages">'+icon('prev','صفحه قبلی','chevron',s.offset?'':'disabled')+'<select data-change="limit" aria-label="تعداد رکورد در صفحه">'+opt([[50,'۵۰ ردیف'],[100,'۱۰۰ ردیف'],[200,'۲۰۰ ردیف']],s.limit)+'</select>'+icon('next','صفحه بعدی','back',s.offset+s.limit<total?'':'disabled')+'</div>':'')+'</footer></section>';
 s.opts.enhanceContext?.(h);adaptToolbar(h);renderTree(s);
 s.resetScroll=false;
 if(scroll){const g=$('.wb-gridwrap',h);if(g){g.scrollLeft=scroll[0];g.scrollTop=scroll[1]}}
 if(searching&&s.searchOpen){const inp=$('[data-change=search]',h);inp.focus({preventScroll:true});try{inp.setSelectionRange(...sel)}catch{}}
 if(kind==='form')applyFormRules(s);
 mark(s,wasGrid&&!searching);
}
function mark(s,focus=true){
 if(!s.focus||$('.uxRecords',s.h))return;const a=s.anchor||s.focus,f=s.focus;
 $$('.wb-grid td[data-r]',s.h).forEach(td=>{const r=+td.dataset.r,c=+td.dataset.c,selected=r>=Math.min(a[0],f[0])&&r<=Math.max(a[0],f[0])&&c>=Math.min(a[1],f[1])&&c<=Math.max(a[1],f[1]),active=r===f[0]&&c===f[1];td.classList.toggle('wb-selected',selected);td.classList.toggle('wb-active',active);td.tabIndex=active?0:-1;td.setAttribute('aria-selected',String(selected))});
 const td=$('td[data-r="'+f[0]+'"][data-c="'+f[1]+'"]',s.h);if(td&&focus){td.focus({preventScroll:true});td.scrollIntoView({block:'nearest',inline:'nearest'})}
}
function select(s,td,extend=false,focus=true){let p=[+td.dataset.r,+td.dataset.c];s.focus=p;if(!extend||!s.anchor)s.anchor=p;mark(s,focus)}
function selected(s){const a=s.anchor||s.focus,b=s.focus;if(!a||!b)return null;return [Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[0],b[0]),Math.max(a[1],b[1])]}
function navigate(s,dr,dc,extend=false){
 if(!s.focus)return;
 let r=Math.max(0,Math.min(rows(s).length-1,s.focus[0]+dr)),c=Math.max(0,Math.min(visibleFields(s).length-1,s.focus[1]+dc));
 let td=$('td[data-r="'+r+'"][data-c="'+c+'"]',s.h);if(!td&&!s.groups.length&&rows(s).length>60){s.windowStart=Math.max(0,r-10);render(s);td=$('td[data-r="'+r+'"][data-c="'+c+'"]',s.h)}if(td)select(s,td,extend);
}
async function saveChanges(s,changes,append=[],record=true){
 if(!changes.length&&!append.length)return;
 const only=changes.length===1&&!append.length;
 const result=only?await action(s,'cell',changes[0]):await action(s,'batch',{changes,append});
 if(record&&!append.length){const canonical=new Map((result.normalization||[]).map(x=>[JSON.stringify([x.row,x.field]),x.value]));s.undo.push(changes.map(x=>{const key=JSON.stringify([x.row,x.field]),r=rows(s).find(y=>y.id===x.row),f=fieldBy(s,x.field);return {...x,value:canonical.has(key)?canonical.get(key):r&&f?val(s,r,f):x.value}}));s.undo=s.undo.slice(-40);s.redo=[];render(s)}
 if(append.length)message(s,'ذخیره شد. رکوردهای جدید با واگرد سلولی حذف نمی‌شوند.');
}
function edit(s,td,initial){
 if(!td||td.classList.contains('wb-editing')||s.saving)return;const r=rows(s)[+td.dataset.r],f=visibleFields(s)[+td.dataset.c];if(!r||!f||!canEdit(s,f))return;
 const prev=val(s,r,f);if(f.type==='rich_text'){richEditor(s,f,prev,async v=>{if(v!==prev)await saveChanges(s,[{row:r.id,field:f.id,value:v,expected:prev}])},initial);return}if(FILES.has(f.type)){filePicker(s,r,f,prev);return}if(f.type==='relation'&&f.settings?.target_sheet){relationPicker(s,r,f,prev);return}td.classList.add('wb-editing');td.innerHTML=fieldInput(s,f,initial===undefined?prev:initial,'data-editor');
 const inp=$('[data-editor]',td);if(!inp)return;
 const dir=cellDirection(s,r,f);if(DIRECTION_TYPES.has(f.type))inp.dir=dir;
 s.editor={input:inp,row:String(r.id),field:String(f.id)};inp.focus({preventScroll:true});
 // The first key is inserted via HTML, not a native input event. Set the logical caret explicitly after it.
 if(initial!==undefined&&typeof inp.setSelectionRange==='function')try{inp.setSelectionRange(inp.value.length,inp.value.length)}catch{}
 else if(initial===undefined&&inp.select&&inp.type==='text')inp.select();
 let done=false,composing=false,blurred=false;
 const finish=async(save,dr=0,dc=0,restoreFocus=true)=>{if(done)return;done=true;const v=inputVal(f,inp);s.editor=null;const deferred=s.deferredLoad,draw=s.deferredRender;s.deferredLoad=s.deferredRender=false;td.classList.remove('wb-editing');td.innerHTML=display(s,f,prev,dir);
  try{if(save&&v!==prev)await saveChanges(s,[{row:r.id,field:f.id,value:v,expected:prev}]);else if(deferred)await load(s,{preserve:true});else if(draw)render(s);}catch{await load(s,{preserve:true});message(s,'تغییر ذخیره نشد؛ مقدار تازه را بررسی کنید.',true)}
  if(dr||dc){const ri=rows(s).findIndex(x=>String(x.id)===String(r.id)),ci=visibleFields(s).findIndex(x=>String(x.id)===String(f.id));if(ri>=0&&ci>=0){s.focus=s.anchor=[ri,ci];navigate(s,dr,dc)}else mark(s,restoreFocus)}else mark(s,restoreFocus);
 };
 inp.addEventListener('compositionstart',()=>{composing=true});inp.addEventListener('compositionend',()=>{composing=false;if(blurred)finish(true,0,0,false)});
 inp.addEventListener('keydown',ev=>{ev.stopPropagation();if(ev.isComposing||composing||ev.keyCode===229)return;if(ev.key==='Escape'){ev.preventDefault();finish(false)}else if(ev.key==='Tab'){ev.preventDefault();finish(true,0,ev.shiftKey?-1:1)}else if(ev.key==='Enter'&&(inp.tagName!=='TEXTAREA'||ev.ctrlKey)){ev.preventDefault();finish(true,ev.shiftKey?-1:1)}});
 inp.addEventListener('blur',()=>{if(composing){blurred=true;return}finish(true,0,0,false)});
}
async function relationPicker(s,r,f,prev,onSave=null){
 const chosen=new Set(rawArray(prev).map(String)),target=f.settings.target_sheet,single=['one_to_one','many_to_one'].includes(f.settings.cardinality);
 const d=dialog(s,'انتخاب رکورد مرتبط','<label>جست‌وجو در کاربرگ مقصد<input type="search" name="rq" placeholder="نام یا مقدار رکورد"></label><p class="wb-relcount"></p><div class="wb-relation-list" aria-live="polite">در حال بارگذاری…</div>'+foot('ثبت رابطه'),async()=>{const v=JSON.stringify([...chosen]);if(!chosen.size&&!rawArray(prev).length)return;if(v!==prev){if(onSave)await onSave(v);else await saveChanges(s,[{row:r.id,field:f.id,value:v,expected:prev}])}});
 let seq=0,timer;
 const count=()=>{$('.wb-relcount',d).textContent=fa(chosen.size)+' رکورد انتخاب شده'};
 async function findRelated(){
  const mine=++seq,q=$('[name=rq]',d).value,box=$('.wb-relation-list',d);
  try{const p=await s.opts.api('/workbook?id='+encodeURIComponent(target)+'&offset=0&limit=100&q='+encodeURIComponent(q));if(mine!==seq||!d.open)return;
   box.innerHTML=(p.rows||[]).map(row=>'<label><input type="'+(single?'radio':'checkbox')+'" name="related" value="'+e(row.id)+'" '+(chosen.has(String(row.id))?'checked':'')+'> <span dir="auto">'+e(row.values?.find(x=>x)||row.id)+'</span><small dir="ltr">'+e(String(row.id).slice(0,8))+'</small></label>').join('')||'<p class="muted">نتیجه‌ای یافت نشد.</p>';
   if((p.total||0)>(p.rows||[]).length)box.insertAdjacentHTML('beforeend','<small>برای محدود کردن نتایج جست‌وجو کنید.</small>');
  }catch(err){box.textContent=err?.message||'دریافت رکوردهای مقصد ممکن نیست.'}
 }
 $('[name=rq]',d).addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(findRelated,250)});
 d.addEventListener('change',ev=>{const x=ev.target;if(x.name==='related'){if(single)chosen.clear();x.checked?chosen.add(x.value):chosen.delete(x.value);count()}});
 d.querySelector('.wb-relcount').insertAdjacentHTML('afterend','<button class="wb-btn wb-clear-related" type="button">پاک کردن انتخاب</button>');$('.wb-clear-related',d).addEventListener('click',()=>{chosen.clear();count();$$('[name=related]',d).forEach(i=>i.checked=false)});
 count();findRelated();
}
function tsv(s){
 const p=selected(s);if(!p)return '';const [r1,c1,r2,c2]=p,ff=visibleFields(s),rr=rows(s);
 const q=x=>/[\t\n\r"]/.test(x)?'"'+x.replace(/"/g,'""')+'"':x;
 return rr.slice(r1,r2+1).map(r=>ff.slice(c1,c2+1).map(f=>q(val(s,r,f))).join('\t')).join('\n');
}
function parseTSV(text){
 let a=[],r=[],v='',quoted=false;
 for(let i=0;i<text.length;i++){
  const c=text[i];
  if(quoted){if(c==='"'&&text[i+1]==='"'){v+='"';i++}else if(c==='"')quoted=false;else v+=c}
  else if(c==='"'&&v==='')quoted=true;
  else if(c==='\t'){r.push(v);v=''}
  else if(c==='\n'||c==='\r'){if(c==='\r'&&text[i+1]==='\n')i++;r.push(v);a.push(r);r=[];v=''}
  else v+=c;
 }if(r.length||v||!a.length){r.push(v);a.push(r)}return a;
}
async function paste(s,text){
 if(!writable(s)||!s.focus||!s.data)return;
 const block=parseTSV(text),range=selected(s),start=range.slice(0,2),ff=visibleFields(s);
 if(block.length*Math.max(...block.map(r=>r.length))>2000)throw Error('در هر بار حداکثر ۲۰۰۰ سلول بچسبانید.');
 if(block.some(r=>r.length+start[1]>ff.length))throw Error('ستون کافی نیست؛ ابتدا ستون‌های لازم را اضافه کنید. هیچ داده‌ای تغییر نکرد.');
 let rr=[...rows(s)],needed=start[0]+block.length;
 while(rr.length<needed&&s.offset+rr.length<s.data.total){const d=await s.opts.api(query(s,s.offset+rr.length,Math.min(200,needed-rr.length)));if(!d.rows?.length)break;rr.push(...d.rows)}
 const changes=[],append=[];
 block.forEach((row,i)=>{
  const rec=rr[start[0]+i],newvals={};
  row.forEach((v,j)=>{const f=ff[start[1]+j];if(!canEdit(s,f))throw Error('ستون «'+f.label+'» قابل ویرایش نیست؛ هیچ داده‌ای تغییر نکرد.');if(rec){let prev=val(s,rec,f);if(prev!==v)changes.push({row:rec.id,field:f.id,value:v,expected:prev})}else newvals[f.id]=v});
  if(!rec)append.push(newvals);
 });
 await saveChanges(s,changes,append);
}
async function clearRange(s){const p=selected(s);if(!p)return;const ff=visibleFields(s),rr=rows(s),changes=[];for(let r=p[0];r<=p[2];r++)for(let c=p[1];c<=p[3];c++){const f=ff[c],old=val(s,rr[r],f);if(!canEdit(s,f))throw Error('یکی از سلول‌ها فقط خواندنی است.');if(old)changes.push({row:rr[r].id,field:f.id,value:'',expected:old})}await saveChanges(s,changes)}
async function history(s,redo=false){
 const from=redo?s.redo:s.undo,to=redo?s.undo:s.redo,b=from.at(-1);if(!b)return;
 const changes=redo?b:b.map(x=>({...x,value:x.expected,expected:x.value}));await saveChanges(s,changes,[],false);from.pop();to.push(b);render(s);
}
function dialog(s,title,body,onSubmit){
 const d=el('dialog',undefined,'wb-dialog');d.dir='rtl';d.lang='fa';d.setAttribute('aria-label',title);d.innerHTML='<form class="wb-dialog-inner"><header><h2>'+e(title)+'</h2>'+icon('close-dialog','بستن','x')+'</header><div class="wb-dialog-body">'+body+'</div><p class="wb-dialog-error" role="alert"></p></form>';
 s.h.append(d);d.showModal();const f=$('form',d);d.addEventListener('close',()=>d.remove(),{once:true});
 d.addEventListener('click',ev=>{if(ev.target===d)d.close();if(ev.target.closest('[data-wb=close-dialog]'))d.close()});
 f.addEventListener('submit',async ev=>{ev.preventDefault();if(!onSubmit)return;const b=ev.submitter;if(b)b.disabled=true;const er=$('.wb-dialog-error',d);er.textContent='';try{const r=await onSubmit(f,d,ev);if(r!==false&&d.open)d.close()}catch(err){er.textContent=err?.message||'عملیات انجام نشد.'}finally{if(b)b.disabled=false}});
 return d;
}
const foot=(label='ذخیره')=>'<footer><button type="button" class="wb-btn" data-wb="close-dialog">انصراف</button><button type="submit" class="wb-btn wb-primary">'+e(label)+'</button></footer>';
function cellDirectionDialog(s){
 const a=s.anchor||s.focus;if(!s.focus||!a||s.focus[0]!==a[0]||s.focus[1]!==a[1]){message(s,'ابتدا یک سلول متنی را انتخاب کنید.',true);return;}
 const r=rows(s)[s.focus[0]],f=visibleFields(s)[s.focus[1]];if(!r||!f||!canEdit(s,f)||!DIRECTION_TYPES.has(f.type)){message(s,'جهت متن فقط برای سلول متنی قابل ویرایش است.',true);return;}
 const old=cellDirection(s,r,f);dialog(s,'جهت متن این سلول','<label>جهت نمایش و ویرایش متن<select name="direction">'+opt([['auto','خودکار'],['rtl','راست‌به‌چپ'],['ltr','چپ‌به‌راست']],old)+'</select></label><p class="muted">فقط جهت نمایش عوض می‌شود؛ مقدار سلول تغییر نمی‌کند.</p>'+foot('اعمال'),async form=>{if(form.elements.direction.value!==old)await action(s,'cell_direction',{row:r.id,field:f.id,direction:form.elements.direction.value,expected:old});mark(s)})
}
function menu(s,title,items){const d=dialog(s,title,'<label class="wb-menu-find">'+ic('search')+'<input type="search" aria-label="جست‌وجوی ابزارها" placeholder="جست‌وجوی گزینه…"></label><div class="wb-menu">'+items.map(([id,label,i,off])=>btn(id,label,i,off?'disabled':'')).join('')+'</div>');const q=$('.wb-menu-find input',d);q.oninput=()=>{const v=q.value.trim().toLocaleLowerCase('fa');$$('.wb-menu button',d).forEach(b=>b.hidden=!b.textContent.toLocaleLowerCase('fa').includes(v))};return d}
function report(s,err){message(s,err?.message||'عملیات انجام نشد.',true)}
function filterRule(s,c={field:fields(s)[0]?.id,op:'contains',value:''}){return '<div class="wb-condition" data-condition><select name="field" aria-label="ستون شرط">'+opt(fields(s).map(f=>[f.id,f.label]),c.field)+'</select><select name="op" aria-label="عملگر شرط">'+opt(Object.entries(OPS),c.op)+'</select><input name="value" aria-label="مقدار شرط" placeholder="مقدار" value="'+e(c.value??'')+'" dir="auto">'+icon('remove-cond','حذف شرط','x')+'</div>'}
function filterGroup(s,g={op:'and',conditions:[]},depth=0){
 return '<fieldset class="wb-filtergroup" data-groupbox data-depth="'+depth+'"><legend><select name="join" aria-label="ترکیب شروط">'+opt([['and','همهٔ شروط (و)'],['or','حداقل یکی (یا)']],g.op)+'</select></legend><div class="wb-conditionlist">'+(g.conditions||[]).map(c=>c.conditions?filterGroup(s,c,depth+1):filterRule(s,c)).join('')+'</div><div class="wb-inline">'+btn('add-cond','شرط جدید','plus')+(depth<2?btn('add-group','گروه شرط','plus'):'')+(depth?icon('remove-group','حذف گروه','x'):'')+'</div></fieldset>'
}
function readFilterGroup(g){return {op:$('select[name=join]',g).value,conditions:Array.from($('.wb-conditionlist',g).children).map(x=>x.matches('[data-groupbox]')?readFilterGroup(x):{field:$('[name=field]',x).value,op:$('[name=op]',x).value,value:$('[name=value]',x).value})}}
function filterStrip(s){if(!s.filterOpen)return '';const g=s.filterDraft||structuredClone(s.filters);
 return '<form id="wb-filter-strip" class="wb-filter-strip" aria-label="فیلتر رکوردها"><div class="wb-filter-head"><strong>'+ic('filter')+' فیلترهای نما</strong><small>شرط‌ها و گروه‌ها</small><span class="wb-tool-spacer"></span>'+btn('filter-clear','پاک کردن شرط‌ها','x')+'<button type="submit" class="wb-btn wb-primary">اعمال</button>'+icon('filter-close','جمع کردن فیلتر','x')+'</div>'+filterGroup(s,g)+'</form>'
}
function captureFilter(s){const g=$('#wb-filter-strip [data-groupbox]',s.h);if(g)s.filterDraft=readFilterGroup(g)}
function filterAction(s,b){
 const a=b.dataset.wb;if(a==='filter-close'){s.filterOpen=false;s.filterDraft=null;render(s);$('[data-wb=filter]',s.h)?.focus();return}
 if(a==='filter-clear'){s.filterDraft={op:'and',conditions:[]};render(s);return}
 const g=b.closest('[data-groupbox]');if(!g)return;const list=$('.wb-conditionlist',g),depth=Number(g.dataset.depth)||0;
 if(a==='add-cond'&&fields(s).length){list.insertAdjacentHTML('beforeend',filterRule(s));list.lastElementChild?.querySelector('select')?.focus()}
 else if(a==='add-group'&&depth<2)list.insertAdjacentHTML('beforeend',filterGroup(s,{op:'and',conditions:[]},depth+1))
 else if(a==='remove-cond')b.closest('[data-condition]')?.remove()
 else if(a==='remove-group'&&depth)g.remove()
 captureFilter(s)
}
function sortDialog(s,group=false){
 const entries=group?s.groups.map(x=>({field:x})):s.sort;
 const line=(r={field:fields(s)[0]?.id,direction:'asc'})=>'<div class="wb-condition" data-sortbox><select name="field" aria-label="ستون">'+opt(fields(s).map(f=>[f.id,f.label]),r.field)+'</select>'+(group?'':'<select name="direction" aria-label="ترتیب">'+opt([['asc','صعودی'],['desc','نزولی']],r.direction)+'</select>')+icon('remove-sort','حذف','x')+'</div>';
 const d=dialog(s,group?'گروه‌بندی':'مرتب‌سازی چندسطحی','<p class="muted">ترتیب از بالا به پایین اعمال می‌شود.</p><div class="wb-sortitems">'+entries.map(line).join('')+'</div>'+btn('add-sort','افزودن ستون','plus')+foot('اعمال'),async f=>{const all=$$('[data-sortbox]',f).map(x=>({field:$('[name=field]',x).value,direction:$('[name=direction]',x)?.value}));if(new Set(all.map(x=>x.field)).size!==all.length)throw Error('ستون تکراری انتخاب شده است.');if(group)s.groups=all.map(x=>x.field);else s.sort=all;s.offset=0;await load(s)});
 d.addEventListener('click',ev=>{const b=ev.target.closest('[data-wb]');if(b?.dataset.wb==='add-sort')$('.wb-sortitems',d).insertAdjacentHTML('beforeend',line());if(b?.dataset.wb==='remove-sort')b.closest('[data-sortbox]').remove()});
}
function columnsDialog(s){
 const ff=fields(s);
 const d=dialog(s,'ستون‌های نما','<label class="wb-menu-find">'+ic('search')+'<input type="search" aria-label="جست‌وجوی ستون" placeholder="جست‌وجوی ستون…"></label><div class="wb-columns">'+ff.map(f=>'<div><label><input type="checkbox" name="show" value="'+e(f.id)+'" '+(!(s.config.hidden||[]).includes(f.id)?'checked':'')+'> '+e(f.label)+'</label><label><input type="checkbox" name="freeze" value="'+e(f.id)+'" '+((s.config.freeze||[]).includes(f.id)?'checked':'')+'> ثابت</label><input type="number" aria-label="عرض '+e(f.label)+'" name="width:'+e(f.id)+'" min="100" max="600" value="'+width(s,f)+'"></div>').join('')+'</div><label>تراکم<select name="density">'+opt([['normal','معمولی'],['compact','متراکم']],s.config.density)+'</select></label>'+foot('اعمال'),async f=>{const visible=$$('[name=show]:checked',f).map(i=>i.value);if(!visible.length)throw Error('حداقل یک ستون باید نمایش داده شود.');s.config.hidden=ff.filter(x=>!visible.includes(x.id)).map(x=>x.id);s.config.freeze=$$('[name=freeze]:checked',f).map(i=>i.value);s.config.widths=Object.fromEntries(ff.map(x=>[x.id,Number($('input[name="width:'+CSS.escape(x.id)+'"]',f).value)]));s.config.density=$('[name=density]',f).value;render(s)});
 const q=$('.wb-menu-find input',d);q.oninput=()=>{const value=q.value.trim().toLocaleLowerCase('fa');$$('.wb-columns>div',d).forEach(row=>row.hidden=!row.querySelector('label').textContent.toLocaleLowerCase('fa').includes(value))};
}
async function fieldDialog(s,f=null,duplicating=false){
 if(!writable(s))return;const fields0=fields(s),old=f?.settings||{};
 const d=dialog(s,f&&!duplicating?'تنظیم ستون «'+f.label+'»':duplicating?'کپی ستون':'ستون جدید','<div class="wb-two"><label>نام ستون<input name="label" required maxlength="120" value="'+e(duplicating?f.label+' - کپی':f?.label||'')+'"></label><label>نوع داده<select name="type">'+opt(Object.entries(TYPE),f?.type||'text')+'</select></label></div><label>توضیحات<textarea name="description" rows="2">'+e(old.description||'')+'</textarea></label><div class="wb-type-settings"></div><label>مقدار پیش‌فرض<input name="default" value="'+e(typeof old.default==='object'?JSON.stringify(old.default):old.default??'')+'" dir="auto"></label><div class="wb-inline"><label><input type="checkbox" name="required" '+(old.required?'checked':'')+'> اجباری</label><label><input type="checkbox" name="unique" '+(old.unique?'checked':'')+'> غیرتکراری</label></div><label>موقعیت ستون<select name="position">'+opt(fields0.map((x,i)=>[i+1,'قبل از '+x.label]).concat([[fields0.length+1,'انتهای کاربرگ']]),f&&!duplicating?fields0.indexOf(f)+1:fields0.length+1)+'</select></label><p class="wb-field-preview" role="status"></p>'+foot('بررسی و ذخیره'),async (form,dlg)=>{
  const fd=new FormData(form),type=fd.get('type'),label=String(fd.get('label')).trim(),settings={...(f?.type===type?old:{}),description:String(fd.get('description')||''),cardTitle:String(fd.get('cardTitle')||''),cardImage:String(fd.get('cardImage')||''),cardFields:fd.getAll('cardFields').map(String),required:fd.has('required'),unique:fd.has('unique')};
  if(fd.has('default')&&fd.get('default')!=='')settings.default=String(fd.get('default'));else delete settings.default;
  for(const name of ['precision','currency','calendar','timezone','formula','target_sheet','cardinality','relation_field','target_field','aggregate','delimiter','prefix','start','on_delete','min','max','max_length'])if(fd.has(name)){let v=fd.get(name);settings[name]=['precision','start','max_length'].includes(name)?Number(v):String(v)}
  if(fd.has('options'))settings.options=String(fd.get('options')).split('\n').map(x=>x.trim()).filter(Boolean).map(label=>{const oldOpt=(old.options||[]).find(x=>(typeof x==='object'?x.label:x)===label);return oldOpt||label});
  if(type==='formula')settings.formula=String(settings.formula||'').trim();
  if(type==='lookup'||type==='rollup'){if(dlg.dataset.relatedReady!=='true')throw Error('ستون‌های مقصد هنوز در دسترس نیستند.');if(!settings.relation_field)throw Error('ستون رابطه را انتخاب کنید.');if(!settings.target_field)delete settings.target_field;if(type==='lookup'&&!settings.target_field)throw Error('ستون مقصد را انتخاب کنید.');if(type==='rollup'){settings.aggregate=String(settings.aggregate||'count').toLowerCase();if(settings.aggregate!=='count'&&!settings.target_field)throw Error('ستون عددی مقصد را انتخاب کنید.');const filterField=String(fd.get('filter_field')||'');if(filterField){const op=String(fd.get('filter_op')||'eq');if(!['eq','ne','contains'].includes(op))throw Error('شرط تجمیع معتبر نیست.');settings.filter={field:filterField,op,value:String(fd.get('filter_value')??'')};}else delete settings.filter}}
  if(!label)throw Error('نام ستون لازم است.');
  const id=f&&!duplicating?f.id:undefined,body={...(id?{field:id,expectedType:f.type}:{}),label,type,settings,position:Number(fd.get('position'))-1};if(duplicating)body.copy_from=f.id;
  const sig=JSON.stringify(body);
  if(dlg.dataset.preview!==sig){
   const response=await action(s,'field_preview',{...(id?{field:id}:{}),type,settings},false),errors=response.errors||response.invalid||[];
   if(Array.isArray(errors)&&errors.length){$('.wb-field-preview',dlg).textContent=fa(errors.length)+' مقدار ناسازگار یافت شد: '+errors.slice(0,3).map(x=>x.message||x.error||String(x)).join('، ');$('.wb-field-preview',dlg).classList.add('wb-error');return false}
   if(Number(response.invalidCount||0)>0)throw Error(fa(response.invalidCount)+' مقدار ناسازگار وجود دارد.');
   dlg.dataset.preview=sig;$('.wb-field-preview',dlg).classList.remove('wb-error');$('.wb-field-preview',dlg).textContent='پیش‌نمایش بدون ناسازگاری بود. برای اعمال، دوباره ذخیره را بزنید.';$('button[type=submit]',dlg).textContent='ذخیرهٔ تغییرات';return false
  }
  await action(s,'field_save',body);
 });
 let destSeq=0,destFields=[],destSheet='',destReady=false;
 const relatedStatus=()=>$('.wb-related-status',d);
 const fieldChoices=(list)=>list.map(x=>[x.id,x.label+' · '+(TYPE[x.type]||x.type)+' · '+String(x.id).slice(0,8)]);
 function fillDest(targetValue='',filterValue=''){
  const target=$('[name=target_field]',d),filter=$('[name=filter_field]',d),agg=$('[name=aggregate]',d)?.value||'lookup';if(!target)return;
  const isCount=agg==='count',allowed=agg==='lookup'||isCount?destFields:destFields.filter(x=>['number','currency','percentage','duration','auto_number'].includes(x.type));
  target.innerHTML=opt([['',isCount?'بدون ستون (شمارش رکوردها)':'انتخاب ستون'],...fieldChoices(allowed)],allowed.some(x=>x.id===targetValue)?targetValue:'');target.disabled=!destReady;target.required=!isCount;
  if(filter){filter.innerHTML=opt([['','بدون فیلتر'],...fieldChoices(destFields)],destFields.some(x=>x.id===filterValue)?filterValue:'');filter.disabled=!destReady;const off=!filter.value;$$('[name=filter_op],[name=filter_value]',d).forEach(x=>x.disabled=off||!destReady)}
 }
 async function loadDest(remember=false){
  const seq=++destSeq,rel=$('[name=relation_field]',d),type=$('[name=type]',d).value;
  if(!rel||!['lookup','rollup'].includes(type))return;
  const r=fields0.find(x=>x.id===rel.value&&x.type==='relation'),target=String(r?.settings?.target_sheet||'');destFields=[];destReady=false;destSheet=target;d.dataset.relatedReady='false';if(!remember){const op=$('[name=filter_op]',d),v=$('[name=filter_value]',d);if(op)op.value='eq';if(v)v.value=''}fillDest();const status=relatedStatus();
  if(!target){if(status)status.textContent='ابتدا یک ستون رابطه معتبر انتخاب کنید.';return}
  if(status)status.textContent='در حال دریافت ستون‌های قابل دسترس…';
  try{const result=await s.opts.api('/workbook?id='+encodeURIComponent(target)+'&offset=0&limit=1');if(seq!==destSeq||!d.open||!current(s))return;if(result.error||!Array.isArray(result.fields))throw Error(result.error||'ستون‌های مقصد در دسترس نیستند.');
   destFields=result.fields.filter(x=>x&&typeof x.id==='string'&&typeof x.label==='string');destReady=true;d.dataset.relatedReady='true';fillDest(remember?String(old.target_field||''):'',remember?String(old.filter?.field||''):'');if(status)status.textContent=fa(destFields.length)+' ستون مجاز در کاربرگ «'+String((s.opts.sheets||[]).find(x=>String(x.id)===target)?.title||'مقصد')+'»';
   if(!destFields.length&&status)status.textContent='ستونی برای انتخاب وجود ندارد.';
  }catch(err){if(seq!==destSeq||!d.open)return;destFields=[];destReady=false;d.dataset.relatedReady='false';fillDest();if(status)status.textContent=err?.message||'دریافت ستون‌های مقصد ناموفق بود.'}
 }
 function typeSettings(){
  const type=$('[name=type]',d).value,box=$('.wb-type-settings',d);++destSeq;destReady=false;d.dataset.relatedReady='false';
  let html='';
  if(['number','currency','percentage'].includes(type))html='<div class="wb-two"><label>دقت اعشار<input name="precision" type="number" min="0" max="12" value="'+e(old.precision??2)+'"></label>'+(type==='currency'?'<label>واحد پول<input name="currency" value="'+e(old.currency||old.unit||'ریال')+'"></label>':'')+'</div>';
  if(type==='single_select'||type==='multiple_select')html='<label>گزینه‌ها (هر خط یک گزینه)<textarea name="options" rows="5">'+e(options({settings:old}).map(x=>x[1]).join('\n'))+'</textarea></label>';
  if(type==='date'||type==='datetime')html='<label>نمایش تاریخ<select name="calendar">'+opt([['jalali','شمسی'],['gregorian','میلادی']],old.calendar||'jalali')+'</select></label>'+(type==='datetime'?'<label>منطقه زمانی<input name="timezone" value="'+e(old.timezone||'Asia/Tehran')+'" dir="ltr"></label>':'');
  if(type==='formula')html='<label>فرمول امن<textarea name="formula" rows="3" dir="ltr" placeholder="IF({field_id} > 0, 1, 0)">'+e(old.formula||'')+'</textarea></label><details><summary>شناسه‌های پایدار ستون‌ها</summary><ul>'+fields0.map(x=>'<li>'+e(x.label)+' <code dir="ltr">{'+e(x.id)+'}</code></li>').join('')+'</ul></details>';
  if(type==='relation')html='<label>کاربرگ مقصد<select name="target_sheet" required>'+opt([['','انتخاب'],...(s.opts.sheets||[]).map(x=>[x.id,x.title])],old.target_sheet)+'</select></label><label>نوع رابطه<select name="cardinality">'+opt([['many_to_many','چند به چند'],['one_to_many','یک به چند'],['many_to_one','چند به یک'],['one_to_one','یک به یک']],old.cardinality||'many_to_many')+'</select></label><label>رفتار هنگام حذف رکورد مقصد<select name="on_delete">'+opt([['restrict','جلوگیری از حذف'],['unlink','قطع رابطه']],old.on_delete||'restrict')+'</select></label>';
  if(type==='lookup'||type==='rollup')html='<label>ستون رابطه<select name="relation_field" required>'+opt([['','انتخاب رابطه'],...fields0.filter(x=>x.type==='relation').map(x=>[x.id,x.label])],old.relation_field)+'</select></label>'+(type==='rollup'?'<label>تابع تجمیع<select name="aggregate">'+opt([['count','تعداد'],['sum','جمع'],['avg','میانگین'],['min','کمینه'],['max','بیشینه']],old.aggregate||'count')+'</select></label>':'')+'<label>ستون مقصد<select name="target_field" disabled>'+opt([['','ستون‌های مقصد']], '')+'</select></label><p class="muted wb-related-status" role="status"></p>'+(type==='rollup'?'<details class="wb-rollup-filter" '+(old.filter?'open':'')+'><summary>فیلتر رکوردهای مرتبط (اختیاری)</summary><label>ستون شرط<select name="filter_field" disabled>'+opt([['','بدون فیلتر']],'')+'</select></label><div class="wb-two"><label>شرط<select name="filter_op" disabled>'+opt([['eq','برابر'],['ne','نابرابر'],['contains','شامل']],old.filter?.op||'eq')+'</select></label><label>مقدار<input name="filter_value" maxlength="1000" disabled value="'+e(old.filter?.value??'')+'"></label></div><p class="muted">شرط فقط روی رکوردهای مرتبط و مجاز اعمال می‌شود.</p></details>':'');
  if(type==='auto_number')html='<div class="wb-two"><label>شروع از<input name="start" type="number" min="1" value="'+e(old.start||1)+'"></label><label>پیشوند<input name="prefix" value="'+e(old.prefix||'')+'"></label></div>';
  box.innerHTML=html;$$('[name=required],[name=unique],[name=default]',d).forEach(x=>{x.disabled=READONLY.has(type)});if(type==='lookup'||type==='rollup'){const rel=$('[name=relation_field]',d);rel.addEventListener('change',()=>loadDest(false));$('[name=aggregate]',d)?.addEventListener('change',()=>fillDest($('[name=target_field]',d).value,$('[name=filter_field]',d)?.value||''));$('[name=filter_field]',d)?.addEventListener('change',x=>{$$('[name=filter_op],[name=filter_value]',d).forEach(i=>i.disabled=!x.target.value||!destReady)});loadDest(true)}
 }
 $('[name=type]',d).addEventListener('change',typeSettings);typeSettings();
}
function viewDialog(s,copy=false){
 const v=getView(s),c=selectedConfig(s);
 const pane=dialog(s,copy?'کپی نما':v?'تنظیم نما':'ساخت نما','<label>نام نما<input name="name" required value="'+e(copy?(v?.name||'جدول')+' - کپی':v?.name||'')+'" maxlength="100"></label><label>نوع نما<select name="kind">'+opt(Object.entries(VIEWS),v?.kind||'grid')+'</select></label><label>ستون مبنا (کانبان / تقویم)<select name="groupField">'+opt([['','خودکار'],...fields(s).map(f=>[f.id,f.label])],c.groupField)+'</select></label><div class="wb-gantt-settings"><label>تاریخ شروع گانت<select name="ganttStart">'+opt([['','انتخاب ستون'],...fields(s).filter(f=>['date','datetime'].includes(f.type)).map(f=>[f.id,f.label])],c.ganttStart)+'</select></label><label>تاریخ پایان گانت<select name="ganttEnd">'+opt([['','انتخاب ستون'],...fields(s).filter(f=>['date','datetime'].includes(f.type)).map(f=>[f.id,f.label])],c.ganttEnd)+'</select></label></div><label>عنوان کارت<select name="cardTitle">'+opt([['','خودکار'],...fields(s).map(f=>[f.id,f.label])],c.cardTitle)+'</select></label><label>تصویر کارت<select name="cardImage">'+opt([['','بدون تصویر'],...fields(s).filter(f=>f.type==='image').map(f=>[f.id,f.label])],c.cardImage)+'</select></label><label>جزئیات کارت<select name="cardFields" multiple size="4">'+fields(s).map(f=>'<option value="'+e(f.id)+'" '+((c.cardFields||fields(s).slice(1,5).map(x=>x.id)).includes(f.id)?'selected':'')+'>'+e(f.label)+'</option>').join('')+'</select></label><label>توضیحات فرم<textarea name="description" rows="2">'+e(c.description||'')+'</textarea></label><label class="wb-inline"><input type="checkbox" name="shared" '+(!copy&&v?.shared?'checked':'')+'> نمای مشترک با اعضای دارای دسترسی</label><p class="muted">نماهای جدید به‌صورت پیش‌فرض خصوصی‌اند. فیلتر، ترتیب، گروه‌بندی، ستون‌ها و عرض فعلی ذخیره می‌شوند.</p>'+foot('ذخیره نما'),async f=>{const fd=new FormData(f),config={...c,groupField:String(fd.get('groupField')||''),description:String(fd.get('description')||''),cardTitle:String(fd.get('cardTitle')||''),cardImage:String(fd.get('cardImage')||''),cardFields:fd.getAll('cardFields').map(String)};const kind=String(fd.get('kind'));if(kind==='gantt'){config.ganttStart=String(fd.get('ganttStart')||'');config.ganttEnd=String(fd.get('ganttEnd')||'');if(!config.ganttStart||!config.ganttEnd||config.ganttStart===config.ganttEnd)throw Error('دو ستون متفاوت تاریخ شروع و پایان لازم است.')}else{delete config.ganttStart;delete config.ganttEnd}const d=await action(s,'view_save',{...(v&&!copy?{view:v.id}:{}),name:String(fd.get('name')).trim(),kind,shared:fd.has('shared'),config});if(d.id||d.view?.id)setView(s,d.id||d.view.id)});
 const g=$('.wb-gantt-settings',pane),k=$('[name=kind]',pane);
 const sync=()=>{const show=k.value==='gantt';g.hidden=!show;$$('select',g).forEach(x=>{x.disabled=!show;x.required=show})};k.addEventListener('change',sync);sync();
}
function formRulesDialog(s){
 const v=getView(s);if(!v||v.kind!=='form')return;
 const ff=visibleFields(s).filter(f=>!READONLY.has(f.type)),optional=ff.filter(f=>!f.settings?.required);
 if(!optional.length){message(s,'هیچ ستون اختیاری برای نمایش شرطی وجود ندارد.',true);return}
 const row=(x={target:optional[0].id,field:ff[0].id,op:'eq',value:''})=>'<div class="wb-color-rule"><label>نمایش ستون<select name="target">'+opt(optional.map(f=>[f.id,f.label]),x.target)+'</select></label><label>اگر مقدار ستون<select name="field">'+opt(ff.map(f=>[f.id,f.label]),x.field)+'</select></label><label>شرط<select name="op">'+opt([['eq','برابر'],['ne','نابرابر'],['contains','شامل'],['empty','خالی'],['not_empty','غیرخالی']],x.op)+'</select></label><label>مقدار<input name="value" value="'+e(x.value??'')+'"></label>'+icon('remove-rule','حذف شرط','x')+'</div>';
 const d=dialog(s,'نمایش شرطی فیلدهای فرم','<p class="muted">ستون اختیاری فقط وقتی نمایش داده می‌شود که همهٔ شروط مربوط به آن برقرار باشند. فیلدهای اجباری همیشه نمایان می‌مانند.</p><div class="wb-form-rules" style="display:grid;gap:8px">'+(s.config.formRules||[]).map(row).join('')+'</div>'+btn('add-rule','شرط جدید','plus')+foot('ذخیره شروط'),async f=>{
  const rules=$$('.wb-color-rule',f).map(r=>Object.fromEntries($$('input,select',r).map(x=>[x.name,x.value]))),map=new Map();for(const rule of rules){if(rule.field===rule.target)throw Error('ستون نمی‌تواند شرط نمایش خودش باشد.');if(!map.has(rule.target))map.set(rule.target,[]);map.get(rule.target).push(rule.field)}
  const visiting=new Set(),done=new Set(),visit=id=>{if(visiting.has(id))throw Error('وابستگی حلقوی در شروط مجاز نیست.');if(done.has(id))return;visiting.add(id);for(const x of (map.get(id)||[]))visit(x);visiting.delete(id);done.add(id)};for(const id of map.keys())visit(id);
  const config={...selectedConfig(s),formRules:rules};await action(s,'view_save',{view:v.id,name:v.name,kind:v.kind,shared:!!v.shared,config});s.config=config;render(s)
 });
 d.addEventListener('click',ev=>{const b=ev.target.closest('[data-wb]');if(b?.dataset.wb==='add-rule')$('.wb-form-rules',d).insertAdjacentHTML('beforeend',row());if(b?.dataset.wb==='remove-rule')b.closest('.wb-color-rule').remove()});
}
function colorsDialog(s){
 const row=(x={field:fields(s)[0]?.id,op:'eq',value:'',color:'accent',target:''})=>'<div class="wb-color-rule"><select name="field" aria-label="ستون شرط">'+opt(fields(s).map(f=>[f.id,f.label]),x.field)+'</select><select name="op" aria-label="شرط">'+opt([['eq','برابر'],['contains','شامل'],['empty','خالی'],['gt','بزرگ‌تر'],['lt','کوچک‌تر']],x.op)+'</select><input name="value" value="'+e(x.value)+'" aria-label="مقدار"><select name="color" aria-label="رنگ">'+opt([['accent','رنگ اصلی'],['red','قرمز'],['amber','هشدار'],['green','سبز']],x.color)+'</select><select name="target" aria-label="هدف">'+opt([['','کل ردیف'],...fields(s).map(f=>[f.id,f.label])],x.target)+'</select>'+icon('remove-color','حذف','x')+'</div>';
 const d=dialog(s,'قالب‌بندی شرطی','<div class="wb-color-rules">'+(s.config.colors||[]).map(row).join('')+'</div>'+btn('add-color','شرط رنگی جدید','plus')+foot('اعمال'),async f=>{s.config.colors=$$('.wb-color-rule',f).map(r=>Object.fromEntries($$('input,select',r).map(x=>[x.name,x.value])));render(s)});
 d.addEventListener('click',ev=>{const b=ev.target.closest('[data-wb]');if(b?.dataset.wb==='add-color')$('.wb-color-rules',d).insertAdjacentHTML('beforeend',row());if(b?.dataset.wb==='remove-color')b.closest('.wb-color-rule').remove()});
}
function duplicateRecord(s,record){
 if(!writable(s)||!record)return;
 const ff=fields(s).filter(f=>canEdit(s,f)),fresh=ff.filter(f=>f.settings?.unique||f.type==='relation'||FILES.has(f.type)),excluded=new Set(fresh.map(f=>f.id)),values={};
 for(const f of ff){if(!excluded.has(f.id))values[f.id]=val(s,record,f)}
 const freshFields=fresh.map(f=>'<label>'+e(f.label)+fieldInput(s,f,'')+'</label>').join('');
 dialog(s,'کپی رکورد','<p>با این کار یک رکورد جدید قابل مشاهده برای اعضای دارای دسترسی به کاربرگ ایجاد می‌شود؛ سابقه، نظرات، فیلدهای محاسباتی، روابط و پیوست‌ها به‌صورت خودکار کپی نمی‌شوند. مقادیر یکتا را نیز دوباره وارد کنید.</p><p class="muted">'+fa(Object.keys(values).length)+' سلول قابل کپی</p>'+(freshFields?'<div class="wb-record-fields">'+freshFields+'</div>':'')+foot('ساخت کپی'),async f=>{
  for(const col of fresh){const inp=f.elements[col.id];if(inp)values[col.id]=await valueForInput(s,col,inp)}
  await action(s,'addrow',{values});message(s,'کپی رکورد ثبت شد.')
 });
}
async function recordDialog(s,id){
 let record=rows(s).find(x=>String(x.id)===String(id)),prefetched=null;if(!record){try{prefetched=await s.opts.api('/workbook-record?id='+encodeURIComponent(s.id)+'&row='+encodeURIComponent(id));record=prefetched.row}catch(err){report(s,err);return}}if(!record)return;
 if(prefetched?.cell_directions){for(const x of prefetched.cell_directions)if(['rtl','ltr'].includes(x.direction))(s.directionMap??=new Map()).set(directionKey(x.row,x.field),x.direction)}
 const f0=fields(s);const d=dialog(s,'جزئیات رکورد','<div class="wb-inline"><input class="wb-record-id" readonly aria-label="شناسه پایدار رکورد" dir="ltr" value="'+e(id)+'" style="flex:1;min-width:0">'+btn('copy-record-id','کپی لینک رکورد','columns')+(writable(s)?btn('row-up','بالا','sort')+btn('row-down','پایین','sort'):'')+'</div><div class="wb-record-fields">'+f0.map(f=>'<label>'+e(f.label)+(canEdit(s,f)?fieldInput(s,f,val(s,record,f),'',cellDirection(s,record,f)):'<span class="wb-record-value">'+display(s,f,val(s,record,f),cellDirection(s,record,f))+'</span>')+'</label>').join('')+'</div><section class="wb-record-extra"><h3>تاریخچه و نظرات</h3><p>در حال بارگذاری…</p></section>'+(writable(s)?'<label>نظر جدید<textarea name="comment" rows="2"></textarea></label>'+btn('comment','ثبت نظر','plus')+foot('ذخیره رکورد'):'')+(deletable(s)?'<div class="wb-destructive">'+btn('delete-record','حذف رکورد','x')+'</div>':''),async f=>{
  const changes=[];for(const col of f0){let input=f.elements[col.id];if(input&&canEdit(s,col)){const v=await valueForInput(s,col,input),prev=val(s,record,col);if(v!==prev)changes.push({row:id,field:col.id,value:v,expected:prev})}}await saveChanges(s,changes)
 });
 const extra=$('.wb-record-extra',d);if(extra&&window.SimbaRelations){const rh=document.createElement('section');extra.insertAdjacentElement('beforebegin',rh);window.SimbaRelations.mount(rh,{ref:{kind:'record',id:String(id),scope:String(s.id)},user:s.opts.me,api:s.opts.api})}
 try{const details=prefetched||await s.opts.api('/workbook-record?id='+encodeURIComponent(s.id)+'&row='+encodeURIComponent(id));
  const comments=details.comments||[],history=details.history||[],links=details.related||details.links||details.relations||[],acl=details.acl||{},me=s.opts.me||{};
  if(writable(s)&&acl.private===false){const top=$('.wb-record-id',d)?.parentElement;if(top)top.insertAdjacentHTML('beforeend',btn('duplicate-record','کپی رکورد','plus'))}
  const aclMembers=(acl.members||[]).map(x=>String(typeof x==='object'?x.id??x.uid:x)),creator=(s.opts.people||[]).find(p=>String(p.id)===String(acl.created_by));
  const canManage=writable(s)&&(['owner','admin','manager'].includes(me.role)||String(me.id)===String(acl.created_by)||acl.can_manage===true);
  const privacy='<h3>دسترسی رکورد</h3><p class="muted">'+(acl.private?'رکورد خصوصی':'رکورد قابل مشاهده برای اعضای دارای دسترسی کاربرگ')+(creator?' · سازنده: '+e(creator.name):'')+'</p>'+(canManage?'<fieldset style="border:1px solid var(--line);border-radius:7px;padding:8px;display:grid;gap:8px;min-width:0"><label class="wb-inline"><input name="row-private" type="checkbox" '+(acl.private?'checked':'')+'> فقط سازنده و اعضای مشخص شده</label><label>اعضای مجاز<select name="row-members" multiple size="4">'+(s.opts.people||[]).filter(p=>p.active!==false).map(p=>'<option value="'+e(p.id)+'" '+(aclMembers.includes(String(p.id))?'selected':'')+'>'+e(p.name)+'</option>').join('')+'</select></label>'+btn('save-privacy','ذخیره دسترسی','check')+'</fieldset>':'');
  extra.innerHTML=privacy+'<h3>نظرات</h3>'+(comments.length?comments.map(c=>'<div class="wb-comment"><strong>'+e(c.name||c.author||c.user||'عضو تیم')+'</strong><time>'+e(c.ts||c.created_at||c.created||c.changed||'')+'</time><p dir="auto">'+e(c.text||c.comment||c.body||'')+'</p></div>').join(''):'<p class="muted">نظری ثبت نشده است.</p>')+'<h3>تاریخچه</h3>'+(history.length?history.slice(0,30).map(c=>'<div class="wb-hist" dir="auto">'+e(c.label||c.action||c.text||((fields(s).find(f=>f.id===c.field)?.label||'تغییر')+' : '+(c.before_value||'—')+' ← '+(c.after_value||'—')))+' <small>'+e(c.ts||c.created_at||c.created||c.changed||'')+'</small></div>').join(''):'<p class="muted">تاریخچه‌ای موجود نیست.</p>')+'<h3>روابط</h3>'+(links.length?links.map(x=>'<p dir="auto">'+e(x.title||x.label||x.row||'رکورد مرتبط')+'</p>').join(''):'<p class="muted">رابطه‌ای ثبت نشده است.</p>');
 }catch{extra.innerHTML='<p class="wb-error">دریافت تاریخچه و نظرات ممکن نبود.</p>'}
 d.addEventListener('click',async ev=>{const b=ev.target.closest('[data-wb]');if(!b)return;try{if(b.dataset.wb==='copy-record-id'){const input=$('.wb-record-id',d);try{await navigator.clipboard.writeText(location.origin+'/#workbook='+encodeURIComponent(s.id)+'&row='+encodeURIComponent(id));message(s,'لینک رکورد کپی شد.')}catch{input.focus();input.select();message(s,'شناسه انتخاب شد؛ آن را کپی کنید.')}}if(b.dataset.wb==='duplicate-record'){d.close();duplicateRecord(s,record)}if(b.dataset.wb==='row-up'||b.dataset.wb==='row-down'){await action(s,'row_move',{row:id,direction:b.dataset.wb==='row-up'?-1:1});d.close()}if(b.dataset.wb==='save-privacy'){const priv=$('[name=row-private]',d).checked,members=Array.from($('[name=row-members]',d).selectedOptions).map(x=>Number(x.value)).filter(Number.isSafeInteger);await action(s,'row_privacy',{row:id,private:priv,members})}if(b.dataset.wb==='comment'){const t=$('[name=comment]',d).value.trim();if(t){await action(s,'comment',{row:id,text:t},false);d.close();await recordDialog(s,id)}}if(b.dataset.wb==='delete-record'){d.close();if(window.SimbaRelations?.confirmRemoval){if(await SimbaRelations.confirmRemoval({kind:'record',scope:s.id,id},'رکورد کاربرگ','حذف رکورد'))await action(s,'deleterow',{row:id})}else dialog(s,'حذف رکورد','<p>تمام مقادیر این رکورد حذف می‌شوند. در صورت وجود رابطه، سرور اجازه حذف نخواهد داد.</p>'+foot('حذف'),async()=>{await action(s,'deleterow',{row:id})})}}catch(err){report(s,err)}});
}
function importDialog(s){
 if(!writable(s))return;
 const d=dialog(s,'ورود اطلاعات از فایل','<p class="muted">فایل Excel یا CSV را انتخاب کنید. پیش از ورود اطلاعات، تطبیق ستون‌ها و خطاها را بررسی کنید.</p><label>فایل<input type="file" name="file" accept=".xlsx,.csv" required></label><div class="wb-import-preview"></div><label>رکوردهای تکراری<select name="duplicate_policy">'+opt([['error','گزارش خطا'],['skip','رد کردن تکراری‌ها'],['allow','ورود همه']], 'error')+'</select></label>'+foot('پیش‌نمایش'),async (f,dlg)=>{
  const file=$('[name=file]',f).files[0];if(!file)throw Error('ابتدا فایل را انتخاب کنید.');
  if(file.size>5*1024*1024)throw Error('حداکثر حجم فایل ۵ مگابایت است.');
  const kind=file.name.toLowerCase().endsWith('.xlsx')?'xlsx':'csv',data=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(String(reader.result).split(',')[1]);reader.onerror=no;reader.readAsDataURL(file)});
  const mapping=Object.fromEntries($$('[data-map]',f).filter(x=>x.value).map(x=>[x.dataset.map,x.value])),duplicate_policy=$('[name=duplicate_policy]',f).value,box=$('.wb-import-preview',f);
  if(!dlg.dataset.headers){const p=await action(s,'import_preview',{data,kind},false),headers=p.headers||p.table?.headers||[];if(!headers.length)throw Error('ستون معتبری در فایل پیدا نشد.');
   dlg.dataset.headers='1';box.innerHTML='<h3>نگاشت ستون‌های فایل</h3>'+headers.map((h,i)=>'<label>'+e(h)+'<select data-map="'+i+'">'+opt([['','نادیده گرفتن'],...fields(s).filter(col=>canEdit(s,col)).map(col=>[col.id,col.label])],fields(s).find(col=>col.label===h)?.id||'')+'</select></label>').join('');$('button[type=submit]',f).textContent='بررسی نگاشت';return false}
  if(!Object.keys(mapping).length)throw Error('حداقل یک ستون را نگاشت کنید.');
  if(new Set(Object.values(mapping)).size!==Object.keys(mapping).length)throw Error('یک ستون مقصد بیش از یک بار انتخاب شده است.');
  const signature=JSON.stringify([file.name,file.size,file.lastModified,mapping,duplicate_policy]);
  if(dlg.dataset.validation!==signature){
   const p=await action(s,'import_preview',{data,kind,mapping,duplicate_policy},false),errors=p.errors||p.issues||[],old=$('.wb-import-errors',box);if(old)old.remove();
   box.insertAdjacentHTML('beforeend','<div class="wb-import-errors"><p>رکورد قابل ورود: '+fa(p.count??p.rows?.length??p.valid??0)+' · خطا: '+fa(errors.length)+'</p>'+errors.slice(0,10).map(x=>'<p class="wb-error">ردیف '+fa(x.row||0)+'، ستون '+e(x.column||x.field||'—')+': '+e(x.message||x.error||x)+'</p>').join('')+'</div>');
   if(errors.length){dlg.dataset.validation='';return false}
   dlg.dataset.validation=signature;$('button[type=submit]',f).textContent='ورود نهایی';return false
  }
  await action(s,'import_apply',{data,kind,mapping,duplicate_policy});
 });
 $('[name=file]',d).addEventListener('change',()=>{delete d.dataset.headers;delete d.dataset.validation;$('.wb-import-preview',d).innerHTML='';$('button[type=submit]',d).textContent='پیش‌نمایش'});
}
function download(s,kind){
 const p=new URLSearchParams({id:s.id,kind,q:s.q,filters:JSON.stringify(wbCalendarFilters(s)),sort:JSON.stringify(s.sort),groups:JSON.stringify(s.groups),fields:JSON.stringify(visibleFields(s).map(f=>f.id))});if(s.view)p.set('view',s.view);
 const a=el('a');a.href='/workbook-export?'+p;a.download='کاربرگ.'+kind;a.hidden=true;document.body.append(a);a.click();a.remove();
}
function fieldMenu(s,f){
 if(!f)return;
 const d=menu(s,'ستون «'+f.label+'»',[['sort-asc','مرتب‌سازی صعودی','sort'],['sort-desc','مرتب‌سازی نزولی','sort'],['auto-width','عرض خودکار','columns'],['hide-field','پنهان کردن ستون','columns'],['freeze-field',(s.config.freeze||[]).includes(f.id)?'آزاد کردن ستون':'ثابت کردن ستون','columns'],['field-edit','تنظیم نوع و نام','edit',!writable(s)],['field-copy','کپی ساختار ستون','plus',!writable(s)],['field-revert','بازگردانی نوع و داده‌های قبلی','undo',!writable(s)],['field-delete','حذف ستون','x',!deletable(s)||fields(s).length<2]]);
 d.addEventListener('click',ev=>{const b=ev.target.closest('[data-wb]'),a=b?.dataset.wb;if(!a||a==='close-dialog')return;d.close();
 if(a==='sort-asc'||a==='sort-desc'){s.sort=[{field:f.id,direction:a==='sort-asc'?'asc':'desc'}];s.offset=0;load(s)}
 if(a==='auto-width'){s.config.widths={...s.config.widths,[f.id]:Math.min(500,Math.max(130,...rows(s).map(r=>val(s,r,f).length*8+32),f.label.length*9+55))};render(s)}
 if(a==='hide-field'&&visibleFields(s).length>1){s.config.hidden=[...(s.config.hidden||[]),f.id];render(s)}
 if(a==='freeze-field'){const fs=new Set(s.config.freeze||[]);fs.has(f.id)?fs.delete(f.id):fs.add(f.id);s.config.freeze=[...fs];render(s)}
 if(a==='field-edit')fieldDialog(s,f);if(a==='field-copy')fieldDialog(s,f,true);
 if(a==='field-revert')dialog(s,'بازگردانی ستون','<p>در صورت وجود نسخه پیشین، نوع و مقادیر ستون به آخرین نسخه قبل از تبدیل بازمی‌گردد.</p>'+foot('بازگردانی'),async()=>{await action(s,'field_revert',{field:f.id})});
 if(a==='field-delete'){
  const check=async()=>{
   let count=null;try{const r=await s.opts.api('/rpt',{op:'field_impact',sheet:s.id,field:f.id},'POST');if(Number.isInteger(r?.count)&&r.count>=0)count=r.count}catch{}
   const notice='<div class="wb-delete-notice"><strong>ستون «'+e(f.label)+'» و مقادیر همه رکوردهای آن حذف می‌شوند.</strong><p>این عملیات از طریق واگردانی جدول قابل بازگشت نیست. اگر فقط نمی‌خواهید ستون را ببینید، از «پنهان کردن ستون» استفاده کنید.</p></div><p>ستون دارای وابستگی در کاربرگ، به تشخیص سرور، حذف نمی‌شود.</p>'+(count===null?'<p class="wb-impact-error" role="alert">بررسی گزارش‌های وابسته ممکن نشد. برای جلوگیری از حذف ناخواسته، دوباره تلاش کنید.</p>':count?'<p class="wb-impact-warning">این ستون در '+fa(count)+' گزارش مجاز شما استفاده شده است؛ گزارش‌های وابسته پس از حذف نیاز به اصلاح دارند.</p>':'<p class="wb-impact-neutral">در گزارش‌های مجاز شما وابستگی شناسایی نشد.</p>');
   const confirm=dialog(s,'حذف ستون',notice+'<footer><button type="button" class="wb-btn" data-wb="close-dialog" autofocus>انصراف</button>'+(count===null?'<button type="button" data-wb="retry-impact" class="wb-btn wb-primary">تلاش دوباره</button>':'<button type="submit" class="wb-btn wb-danger-primary">حذف ستون</button>')+'</footer>',count===null?null:async()=>{await action(s,'field_delete',{field:f.id})});
   confirm.classList.add('wb-delete-dialog');confirm.querySelector('[data-wb=retry-impact]')?.addEventListener('click',()=>{confirm.close();check()});
  };check();
 }
 });
}
function bind(s){
 const h=s.h;if(h.dataset.wbBound)return;h.dataset.wbBound='1';
 let searchTimer=null,drag=null,rangeDrag=false,scrollFrame=0;
 h.addEventListener('scroll',ev=>{const box=ev.target;if(!box.matches?.('.wb-gridwrap')||s.groups.length||rows(s).length<=60||$('.wb-editing',h)||$('.wb-dialog[open]',h))return;
  cancelAnimationFrame(scrollFrame);scrollFrame=requestAnimationFrame(()=>{if(!box.isConnected)return;const step=s.config.density==='compact'?30:38,next=Math.min(Math.max(0,Math.floor(box.scrollTop/step)-10),Math.max(0,rows(s).length-35));if(Math.abs((s.windowStart||0)-next)>=8){s.windowStart=next;render(s)}});
 },true);
 h.addEventListener('input',ev=>{const x=ev.target;if(x.closest('#wb-filter-strip'))captureFilter(s);if(x.closest('[data-wb-form=addrow]'))applyFormRules(s);if(x.matches('[data-change=search]')){clearTimeout(searchTimer);s.q=x.value;s.offset=0;searchTimer=setTimeout(()=>load(s),300)}});
 h.addEventListener('change',ev=>{const x=ev.target;if(x.closest('#wb-filter-strip'))captureFilter(s);if(x.closest('[data-wb-form=addrow]'))applyFormRules(s);if(x.matches('[data-change=calmode]')){s.calMode=x.value;s.offset=0;load(s);return}if(x.matches('[data-lane-row]')){const r=rows(s).find(y=>String(y.id)===x.dataset.laneRow),f=fieldBy(s,x.dataset.laneField);if(r&&f&&canEdit(s,f)&&wbLaneOptions(s,f).some(([id])=>String(id)===x.value)){const old=val(s,r,f);if(old!==x.value)saveChanges(s,[{row:r.id,field:f.id,value:x.value,expected:old}]).catch(err=>{report(s,err);load(s)})}return}if(x.matches('[data-change=view]'))setView(s,x.value);if(x.matches('[data-change=limit]')){s.limit=+x.value;s.offset=0;load(s)}});
 h.addEventListener('pointerdown',ev=>{
  if(ev.target.closest('.wb-dialog'))return;
  const grip=ev.target.closest('[data-resize]');if(grip){ev.preventDefault();ev.stopPropagation();const f=fieldBy(s,grip.dataset.resize),start=ev.clientX,old=width(s,f),th=grip.closest('th');grip.setPointerCapture(ev.pointerId);
   const move=x=>{const w=Math.max(100,Math.min(600,old+start-x.clientX));th.style.width=w+'px';th.style.minWidth=w+'px';s.config.widths={...s.config.widths,[f.id]:w}};
   const end=()=>{grip.removeEventListener('pointermove',move);grip.removeEventListener('pointerup',end);grip.removeEventListener('pointercancel',end);render(s)};grip.addEventListener('pointermove',move);grip.addEventListener('pointerup',end);grip.addEventListener('pointercancel',end);return}
  const td=ev.target.closest('td[data-r]');if(td&&!td.classList.contains('wb-editing')&&!ev.target.closest('a')){rangeDrag=true;select(s,td,ev.shiftKey,false)}
 });
 h.addEventListener('pointerover',ev=>{if(!rangeDrag||!(ev.buttons&1)){rangeDrag=false;return}const td=ev.target.closest('td[data-r]');if(td&&!td.classList.contains('wb-editing'))select(s,td,true,false)});
 h.addEventListener('pointerup',()=>rangeDrag=false);
 h.addEventListener('dragstart',ev=>{const th=ev.target.closest('th[data-field]');if(th&&writable(s)){drag=th.dataset.field;ev.dataTransfer.setData('text/plain',drag);ev.dataTransfer.effectAllowed='move'}});
 h.addEventListener('dragover',ev=>{if(drag&&ev.target.closest('th[data-field]'))ev.preventDefault()});
 h.addEventListener('drop',ev=>{const t=ev.target.closest('th[data-field]');if(!drag||!t)return;ev.preventDefault();const field=drag;drag=null;const pos=position(s,t.dataset.field);if(field!==t.dataset.field)action(s,'field_move',{field,position:pos}).catch(err=>report(s,err))});
 h.addEventListener('dragend',()=>drag=null);
 h.addEventListener('dblclick',ev=>{if(ev.target.closest('.wb-dialog'))return;const td=ev.target.closest('td[data-r]');if(td)edit(s,td)});
 h.addEventListener('click',async ev=>{
  const rich=ev.target.closest('[data-rich-open]');if(rich){ev.preventDefault();ev.stopPropagation();openRichControl(s,rich);return}
  const rel=ev.target.closest('[data-relation-open]');if(rel){ev.preventDefault();ev.stopPropagation();const c=rel.closest('.wb-relation-control'),input=$('[data-relation-value]',c),f=fieldBy(s,rel.dataset.relationOpen);if(!f||!input||input.disabled||!canEdit(s,f))return;relationPicker(s,null,f,input.value,async v=>{if(!input.isConnected)throw Error('فرم تغییر کرده است.');input.value=v;$('.wb-relation-summary',c).textContent=fa(rawArray(v).length)+' رکورد مرتبط';input.dispatchEvent(new Event('input',{bubbles:true}));input.dispatchEvent(new Event('change',{bubbles:true}))});return}
  if(ev.target.closest('.wb-dialog'))return;
  const td=ev.target.closest('td[data-r]');if(td&&!td.classList.contains('wb-editing')&&!ev.target.closest('a')){select(s,td,ev.shiftKey);return}
  const b=ev.target.closest('[data-wb]');if(!b)return;const a=b.dataset.wb;
  if(b.closest('#wb-filter-strip')){filterAction(s,b);return}
  if(a==='search-toggle'){s.searchOpen=!s.searchOpen;render(s);(s.searchOpen?$('[data-change=search]',s.h):$('[data-wb=search-toggle]',s.h))?.focus();return}
  if(['ganttprev','ganttnext','gantttoday','ganttfit'].includes(a)){if(getView(s)?.kind!=='gantt')return;const first=s.ganttCursor||wbTodayISO();if(a==='gantttoday')s.ganttCursor=wbTodayISO();else if(a==='ganttfit')s.ganttCursor=(wbGanttRows(s)||[]).filter(x=>!x.issue).map(x=>x.start).sort()[0]||wbTodayISO();else s.ganttCursor=wbShift(first,a==='ganttprev'?-WB_GANTT_DAYS:WB_GANTT_DAYS);render(s);return}
  if(['calprev','calnext','caltoday'].includes(a)){const {start,end}=wbRange(s);if(a==='caltoday'){s.calCursor=wbTodayISO();if(s.calMode==='undated')s.calMode='month'}else if(start)s.calCursor=a==='calprev'?wbShift(start,-1):end;s.offset=0;load(s);return}
  try{
   if(a==='uxcards'){s.uxCards=!(s.uxCards??matchMedia('(max-width:700px)').matches);s.focus=s.anchor=null;render(s);$('[data-wb="uxcards"]',s.h)?.focus({preventScroll:true})}else if(a==='reload')await load(s);else if(a==='next'){s.offset+=s.limit;s.anchor=s.focus=null;await load(s)}else if(a==='prev'){s.offset=Math.max(0,s.offset-s.limit);s.anchor=s.focus=null;await load(s)}
   else if(a==='collapse'){const k=b.dataset.group;s.collapsed.has(k)?s.collapsed.delete(k):s.collapsed.add(k);render(s)}
   else if(a==='addrow'){if(writable(s)){const ff=fields(s).filter(f=>canEdit(s,f)&&f.settings?.required);if(ff.length){dialog(s,'رکورد جدید','<div class="wb-record-fields">'+fields(s).filter(f=>canEdit(s,f)).map(f=>'<label>'+e(f.label)+fieldInput(s,f,fieldDefault(f))+'</label>').join('')+'</div>'+foot('ایجاد رکورد'),async f=>{const values={};for(const col of fields(s)){const inp=f.elements[col.id];if(inp&&!inp.disabled)values[col.id]=await valueForInput(s,col,inp)}await action(s,'addrow',{values})})}else await action(s,'addrow',{values:{}})}}
   else if(a==='newfield')fieldDialog(s);else if(a==='field')fieldMenu(s,fieldBy(s,b.dataset.f));else if(a==='record')await recordDialog(s,b.dataset.r);
   else if(a==='filter'){s.filterOpen=!s.filterOpen;s.filterDraft=s.filterOpen?structuredClone(s.filters):null;render(s);(s.filterOpen?$('#wb-filter-strip select',s.h):$('[data-wb=filter]',s.h))?.focus()}else if(a==='sort')sortDialog(s);else if(a==='groups')sortDialog(s,true);else if(a==='columns')columnsDialog(s);else if(a==='celldir')cellDirectionDialog(s);else if(a==='undo')await history(s);else if(a==='redo')await history(s,true);
   else if(a==='actions'){const d=menu(s,'عملیات کاربرگ',[['import','ورود Excel یا CSV','upload',!writable(s)],['csv','دریافت CSV','download'],['xlsx','دریافت Excel','download'],['colors','قالب‌بندی شرطی','columns'],['reload','تازه‌سازی','refresh']]);d.addEventListener('click',x=>{const id=x.target.closest('[data-wb]')?.dataset.wb;if(!id||id==='close-dialog')return;d.close();if(id==='import')importDialog(s);else if(id==='colors')colorsDialog(s);else if(id==='reload')load(s);else download(s,id)})}
   else if(a==='viewmenu'){const v=getView(s),d=menu(s,'مدیریت نما',[['viewnew','نمای جدید','plus'],['viewedit',v?'تنظیم و ذخیره نما':'ذخیره به عنوان نما','edit'],['viewcopy','کپی نما','plus',!v],['formrules','شروط نمایش فرم','filter',v?.kind!=='form'],['viewdelete','حذف نما','x',!v]]);
    d.addEventListener('click',x=>{const id=x.target.closest('[data-wb]')?.dataset.wb;if(!id||id==='close-dialog')return;d.close();if(id==='viewdelete'&&v)dialog(s,'حذف نما','<p>فقط تنظیمات نما حذف می‌شوند؛ رکوردها باقی می‌مانند.</p>'+foot('حذف نما'),async()=>{await action(s,'view_delete',{view:v.id});setView(s,'')});else if(id==='formrules')formRulesDialog(s);else viewDialog(s,id==='viewcopy'||id==='viewnew'&&!!v)})}
  }catch(err){report(s,err)}
 });
 h.addEventListener('submit',async ev=>{if(ev.target.id==='wb-filter-strip'){ev.preventDefault();captureFilter(s);s.filters=structuredClone(s.filterDraft||{op:'and',conditions:[]});s.offset=0;await load(s);return}if(ev.target.dataset.wbForm!=='addrow')return;ev.preventDefault();try{const values={};for(const f of fields(s)){const input=ev.target.elements[f.id];if(input&&!input.disabled&&canEdit(s,f))values[f.id]=await valueForInput(s,f,input)}await action(s,'addrow',{values,view:s.view});message(s,'رکورد ثبت شد.')}catch(err){report(s,err)}});
 h.addEventListener('keydown',ev=>{
  const td=ev.target.closest('td[data-r]');if(!td||td.classList.contains('wb-editing')||ev.isComposing)return;
  const mv={ArrowUp:[-1,0],ArrowDown:[1,0],ArrowRight:[0,-1],ArrowLeft:[0,1],Tab:[0,ev.shiftKey?-1:1]};
  if(mv[ev.key]){ev.preventDefault();navigate(s,...mv[ev.key],ev.shiftKey&&ev.key!=='Tab');return}
  if((ev.ctrlKey||ev.metaKey)&&ev.key.toLowerCase()==='z'){ev.preventDefault();history(s,ev.shiftKey).catch(err=>report(s,err));return}
  if((ev.ctrlKey||ev.metaKey)&&ev.key.toLowerCase()==='y'){ev.preventDefault();history(s,true).catch(err=>report(s,err));return}
  if(ev.ctrlKey||ev.metaKey||ev.altKey)return;
  if(ev.key==='Enter'||ev.key==='F2'){ev.preventDefault();edit(s,td)}else if(ev.key==='Backspace'||ev.key==='Delete'){ev.preventDefault();clearRange(s).catch(err=>report(s,err))}else if(ev.key.length===1){ev.preventDefault();edit(s,td,ev.key)}
 });
 h.addEventListener('copy',ev=>{if(ev.target.matches('input,textarea,select')||!ev.target.closest('td[data-r]'))return;const t=tsv(s);if(s.focus){ev.clipboardData.setData('text/plain',t);ev.preventDefault()}});
 h.addEventListener('cut',ev=>{if(ev.target.matches('input,textarea,select')||!ev.target.closest('td[data-r]')||!writable(s))return;ev.clipboardData.setData('text/plain',tsv(s));ev.preventDefault();clearRange(s).catch(err=>report(s,err))});
 h.addEventListener('paste',ev=>{if(ev.target.matches('input,textarea,select')||!ev.target.closest('td[data-r]')||!writable(s))return;const text=ev.clipboardData?.getData('text/plain');if(typeof text!=='string'||!text)return;ev.preventDefault();paste(s,text).catch(err=>report(s,err))});
}
window.SimbaWorkbook={
 mount(holder,opts){if(!holder||!opts?.sheetId||typeof opts.api!=='function')return;
  if(holder.dataset.wbBound&&active?.h===holder)return;
  const s=state(opts,holder);active=s;bind(s);render(s);if(opts.recordId&&s.openedDeep!==opts.recordId){s.openedDeep=opts.recordId;return Promise.resolve(load(s,{preserve:!!s.data})).then(()=>recordDialog(s,opts.recordId)).catch(err=>report(s,err));}else if(!s.data||Date.now()-(s.loadedAt||0)>5000)return load(s,{preserve:!!s.data});
 },active(){return !!(active?.h?.isConnected&&($('.wb-dialog[open]',active.h)||$('.wb-editing',active.h)||active.saving))},
 refresh(){if(active?.h?.isConnected)return load(active,{preserve:true})}
};
})();