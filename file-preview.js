/* Offline preview. The original attachment data is immutable; only in-memory rendering. */
(()=>{'use strict';
const CAP=5*1024*1024,MAX_TEXT=1024*1024,MAX_EXPANDED=32*1024*1024;
const ASSET='/assets/';
const libs={purify:['preview-purify-3.5.2.js','DOMPurify'],marked:['preview-marked-18.4.5.js','marked'],mammoth:['preview-mammoth-1.13.1.js','mammoth']};
const loads=new Map();
const E=(tag,text,cls)=>{let n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
const B=(text,fn,cls='fp-btn')=>{let b=E('button',text,cls);b.type='button';b.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();fn(e)});return b};
const ext=name=>String(name||'').toLowerCase().split('.').pop();
const kinds={pdf:'pdf',docx:'docx',html:'html',htm:'html',txt:'text',md:'markdown',markdown:'markdown',json:'json'};
const titles={pdf:'PDF',docx:'Word',html:'HTML',text:'متن',markdown:'Markdown',json:'JSON'};
const mimeAllow={pdf:['application/pdf'],docx:['application/vnd.openxmlformats-officedocument.wordprocessingml.document','application/zip','application/x-zip-compressed'],html:['text/html','text/plain','application/xhtml+xml'],text:['text/plain'],markdown:['text/markdown','text/x-markdown','text/plain'],json:['application/json','text/json','text/plain']};
function identify(data){
 const kind=kinds[ext(data?.name)];if(!kind)return null;
 const match=typeof data.url==='string'&&data.url.match(/^data:([\w.+/-]+);base64,([A-Za-z0-9+/=]+)$/);
 if(!match)return null;const mime=match[1].toLowerCase();if(mime!=='application/octet-stream'&&!mimeAllow[kind].includes(mime))return null;
 const count=Math.floor(match[2].length*3/4)-(match[2].endsWith('==')?2:match[2].endsWith('=')?1:0);
 if(count<1||count>CAP)return null;return {kind,mime,count,base64:match[2]};
}
function bytes(meta){let s=atob(meta.base64);if(s.length!==meta.count)throw Error('فایل نامعتبر است.');let arr=new Uint8Array(s.length);for(let i=0;i<s.length;i++)arr[i]=s.charCodeAt(i);return arr}
function starts(a,b){return b.every((v,i)=>a[i]===v)}
function verify(meta,a){
 if(meta.kind==='pdf'&&!starts(a,[37,80,68,70,45]))throw Error('ساختار PDF معتبر نیست.');
 if(meta.kind==='docx'&&!starts(a,[80,75,3,4]))throw Error('ساختار Word معتبر نیست.');
 if(['text','html','markdown','json'].includes(meta.kind)&&a.length>MAX_TEXT)throw Error('پیش‌نمایش فایل متنی حداکثر ۱ مگابایت است؛ فایل اصلی قابل دانلود است.');
}
function decode(a){let enc='utf-8';if(starts(a,[255,254]))enc='utf-16le';else if(starts(a,[254,255]))enc='utf-16be';try{let s=new TextDecoder(enc,{fatal:true}).decode(a);if(s.includes('\0'))throw Error();return s}catch{throw Error('کدگذاری متن پشتیبانی نمی‌شود؛ فایل اصلی را دانلود کنید.')}} 
async function zipGuard(a){
 const d=new DataView(a.buffer,a.byteOffset,a.byteLength);let end=-1;
 for(let i=a.length-22;i>=Math.max(0,a.length-65557);i--)if(d.getUint32(i,true)===0x06054b50&&i+22+d.getUint16(i+20,true)===a.length){end=i;break}
 if(end<0||d.getUint16(end+4,true)!==0||d.getUint16(end+6,true)!==0)throw Error('فایل فشرده Word نامعتبر است.');
 let n=d.getUint16(end+10,true),size=d.getUint32(end+12,true),offset=d.getUint32(end+16,true);
 if(n!==d.getUint16(end+8,true)||n>1000||n<1||offset+size!==end||size>MAX_EXPANDED)throw Error('ساختار یا حجم فشرده Word پشتیبانی نمی‌شود.');
 let sum=0,p=offset,names=new Set(),ranges=[],entries=[];
 for(let i=0;i<n;i++){
   if(p+46>end||d.getUint32(p,true)!==0x02014b50)throw Error('فایل Word آسیب دیده است.');
   let flags=d.getUint16(p+8,true),method=d.getUint16(p+10,true),compressed=d.getUint32(p+20,true),expanded=d.getUint32(p+24,true),fn=d.getUint16(p+28,true),extra=d.getUint16(p+30,true),comment=d.getUint16(p+32,true),local=d.getUint32(p+42,true);
   if(p+46+fn+extra+comment>end||flags&1||![0,8].includes(method)||compressed>CAP||expanded>MAX_EXPANDED||local+30>offset||d.getUint32(local,true)!==0x04034b50)throw Error('فایل Word ناشناخته یا بیش از حد بزرگ است.');
   let name=new TextDecoder('utf-8',{fatal:true}).decode(a.subarray(p+46,p+46+fn));
   if(!name||name.includes('\\')||name.startsWith('/')||name.split('/').includes('..')||names.has(name))throw Error('مسیر داخلی فایل Word نامعتبر است.');
   names.add(name);sum+=expanded;if(sum>MAX_EXPANDED||expanded>1024*1024&&expanded>compressed*200)throw Error('فایل فشرده Word بیش از حد بزرگ است.');
   let lfn=d.getUint16(local+26,true),lextra=d.getUint16(local+28,true),dataStart=local+30+lfn+lextra;
   if(dataStart+compressed>offset||lfn!==fn||!a.subarray(local+30,local+30+lfn).every((v,k)=>v===a[p+46+k]))throw Error('ساختار فایل Word نامعتبر است.');
   if(d.getUint16(local+8,true)!==method||d.getUint16(local+6,true)!==flags)throw Error('ساختار فایل Word نامعتبر است.');
   ranges.push([local,dataStart+compressed]);entries.push({method,compressed,expanded,dataStart});p+=46+fn+extra+comment;
 }
 ranges.sort((x,y)=>x[0]-y[0]);for(let i=1;i<ranges.length;i++)if(ranges[i][0]<ranges[i-1][1])throw Error('فایل فشرده Word نامعتبر است.');
 if(p!==end||!names.has('[Content_Types].xml')||!names.has('word/document.xml'))throw Error('فایل DOCX معتبر نیست.');
 // Actual streaming decompression verifies central-directory size claims before Mammoth.
 for(let e of entries){if(e.method===0){if(e.compressed!==e.expanded)throw Error('ساختار فایل Word نامعتبر است.');continue}let stream;try{stream=new Blob([a.subarray(e.dataStart,e.dataStart+e.compressed)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))}catch{throw Error('مرورگر از پیش‌نمایش ایمن Word پشتیبانی نمی‌کند.')};let reader=stream.getReader(),out=0;try{for(;;){let x=await reader.read();if(x.done)break;out+=x.value.byteLength;if(out>e.expanded||out>MAX_EXPANDED){await reader.cancel();throw Error('حجم واقعی فایل Word بیش از حد است.')}}}finally{reader.releaseLock()}if(out!==e.expanded)throw Error('اندازه واقعی فایل Word معتبر نیست.') }
}
function script(name){if(loads.has(name))return loads.get(name);let [file,global]=libs[name];let p=new Promise((resolve,reject)=>{if(window[global])return resolve(window[global]);let s=E('script');s.src=ASSET+file;s.onload=()=>window[global]?resolve(window[global]):reject(Error('پیش‌نمایش آماده نیست.'));s.onerror=()=>reject(Error('بارگیری پیش‌نمایش ناموفق بود.'));document.head.append(s)}).catch(e=>{loads.delete(name);throw e});loads.set(name,p);return p}
function raster(src){
 if(typeof src!=='string'||src.length>3*1024*1024)return false;
 let m=src.match(/^data:image\/(png|jpeg|gif|webp);base64,([A-Za-z0-9+/=]+)$/i);if(!m)return false;
 try{let a=Uint8Array.from(atob(m[2].slice(0,32)),x=>x.charCodeAt(0)),type=m[1].toLowerCase();return type==='png'?starts(a,[137,80,78,71,13,10,26,10]):type==='jpeg'?starts(a,[255,216,255]):type==='gif'?starts(a,[71,73,70,56]):starts(a,[82,73,70,70])&&a[8]===87&&a[9]===69&&a[10]===66&&a[11]===80}catch{return false}
}
const SAFE_TAGS=['article','section','header','footer','main','div','span','p','br','hr','h1','h2','h3','h4','h5','h6','strong','b','em','i','u','s','del','ins','mark','sub','sup','small','code','pre','blockquote','ul','ol','li','dl','dt','dd','table','thead','tbody','tfoot','tr','th','td','caption','figure','figcaption','img','a','details','summary','kbd','samp'];
async function safeMarkup(html){
 if(typeof html!=='string'||html.length>2*1024*1024)throw Error('حجم محتوای پیش‌نمایش بیش از حد است.');
 let purify=await script('purify');
 // A template's content is inert, including resource fetches. Purify its
 // detached fragment, never insert untrusted HTML into the app DOM.
 let tpl=E('template');tpl.innerHTML=html;
 let safe=purify.sanitize(tpl.content,{ALLOWED_TAGS:SAFE_TAGS,ALLOWED_ATTR:['src','alt','title','dir','lang','colspan','rowspan','width','height','start','open'],ALLOW_DATA_ATTR:false,ALLOW_ARIA_ATTR:false,FORBID_TAGS:['script','style','iframe','object','embed','link','meta','base','form','input','button','svg','math','video','audio','source'],RETURN_DOM_FRAGMENT:true,KEEP_CONTENT:true});
 let nodes=safe.querySelectorAll('*');if(nodes.length>12000)throw Error('تعداد اجزای پیش‌نمایش بیش از حد است.');
 for(let n of nodes){if(n.hasAttribute('src')&&(n.tagName!=='IMG'||!raster(n.getAttribute('src'))))n.removeAttribute('src');for(let k of ['width','height','rowspan','colspan','start'])if(n.hasAttribute(k)&&!/^\d{1,4}$/.test(n.getAttribute(k)))n.removeAttribute(k)}
 let out=E('div');out.append(safe);return out.innerHTML;
}
const FRAME_STYLE='html{background:#fff;color:#20312b;font:16px/1.82 system-ui,sans-serif;overflow-wrap:anywhere}body{max-width:900px;margin:0 auto;padding:24px;direction:auto}h1,h2,h3{line-height:1.45;margin:1.2em 0 .45em}p{margin:.65em 0}pre,code,kbd,samp{font:13px/1.55 ui-monospace,monospace;background:#edf2ef;direction:ltr;unicode-bidi:isolate}pre{padding:10px;overflow:auto;white-space:pre-wrap}table{border-collapse:collapse;display:block;max-width:100%;overflow:auto}td,th{border:1px solid #c8d3ce;padding:7px 10px;text-align:start}th{background:#edf2ef}blockquote{border-inline-start:3px solid #aebcb6;margin:1em 0;padding:.1em 1em;color:#485950}img{max-width:100%;height:auto}a{color:inherit;text-decoration:underline}details{margin:.45em 0}';
function frame(root,content){let f=E('iframe',null,'fp-frame');f.title='پیش‌نمایش ایمن';f.setAttribute('sandbox','');f.setAttribute('referrerpolicy','no-referrer');f.srcdoc='<!doctype html><html lang="fa"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; font-src \'none\'; connect-src \'none\'; form-action \'none\'; base-uri \'none\'; frame-src \'none\'; object-src \'none\'; media-src \'none\'"><style>'+FRAME_STYLE+'</style></head><body dir="auto">'+content+'</body></html>';root.replaceChildren(f);return f}
async function documentView(root,kind,a,alive){
 let html;
 if(kind==='html')html=decode(a);
 else if(kind==='markdown'){let m=await script('marked');html=m.parse(decode(a),{async:false,gfm:true,breaks:false})}
 else {await zipGuard(a);let m=await script('mammoth');if(!alive())return;let result=await m.convertToHtml({arrayBuffer:a.buffer.slice(a.byteOffset,a.byteOffset+a.byteLength)},{externalFileAccess:false});html=result.value}
 let safe=await safeMarkup(html);if(alive())frame(root,safe);
}
function codeView(root,text,jsonMode=false){
 let toolbar=E('div',null,'fp-tools'),wrap=B('شکستن خطوط',()=>{pre.classList.toggle('fp-wrap');wrap.setAttribute('aria-pressed',String(pre.classList.contains('fp-wrap')))});wrap.setAttribute('aria-pressed','false');
 let pre=E('pre',null,'fp-code'),lines=E('div',null,'fp-lines'),code=E('code');pre.dir='ltr';pre.append(lines,code);
 let n=text.split('\n').length;lines.textContent=Array.from({length:Math.min(n,20000)},(_,i)=>i+1).join('\n');
 if(jsonMode){
   try{JSON.parse(text)}catch{root.replaceChildren(E('p','ساختار JSON نامعتبر است؛ متن اصلی نمایش داده می‌شود.','fp-note'),pre);code.textContent=text;return}
   // Highlight original tokens without reserializing numbers, strings or key order.
   let re=/"(?:\\.|[^"\\])*"(?=\s*:)?|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\b(?:true|false|null)\b/g,last=0,m,total=0;
   while((m=re.exec(text))&&total++<20000){code.append(document.createTextNode(text.slice(last,m.index)));let v=m[0],cls=v[0]==='"'?(text.slice(re.lastIndex).match(/^\s*:/)?'fp-key':'fp-string'):['true','false','null'].includes(v)?'fp-literal':'fp-number';code.append(E('span',v,cls));last=re.lastIndex}
   code.append(document.createTextNode(text.slice(last)));
   // Tree is optional; raw view is always exact. Unsafe numeric values avoid
   // JS precision loss by keeping raw view only.
   if(!/(?:^|[^\w])[-+]?\d{16,}(?:[^\w]|$)/.test(text)){
     let tree=B('نمای درختی',()=>{let parsed=JSON.parse(text),count=0;let box=E('div',null,'fp-json-tree');function node(key,v,depth){if(++count>2500||depth>20)return E('span','… (محدودیت نمایش)','fp-note');let label=key==null?'':JSON.stringify(key)+': ';if(v&&typeof v==='object'){let d=E('details');d.open=depth<1;let summary=E('summary',label+(Array.isArray(v)?'آرایه ['+v.length+']':'شیء {'+Object.keys(v).length+'}'));d.append(summary);for(let k of Object.keys(v).slice(0,200)){let row=E('div',null,'fp-json-node');row.append(node(k,v[k],depth+1));d.append(row)}return d}return E('span',label+JSON.stringify(v))}box.append(node(null,parsed,0));pre.hidden=true;root.querySelector('.fp-json-tree')?.remove();root.append(box);tree.textContent='نمای درختی';raw.hidden=false});let raw=B('متن اصلی',()=>{root.querySelector('.fp-json-tree')?.remove();pre.hidden=false;raw.hidden=true});raw.hidden=true;toolbar.append(tree,raw)
   }
 }else code.textContent=text;
 toolbar.append(wrap,E('span',n.toLocaleString('fa-IR')+' خط','fp-meta'));root.replaceChildren(toolbar,pre);
}
async function pdfView(root,a,alive,cleanup){
 let pdfjs=await import(ASSET+'preview-pdf-6.5.438.mjs');if(!alive())return;
 pdfjs.GlobalWorkerOptions.workerSrc=ASSET+'preview-pdf-worker-6.5.438.mjs';
 let loading=pdfjs.getDocument({data:a,isEvalSupported:false,enableXfa:false,useWasm:false,useWorkerFetch:false,disableRange:true,disableStream:true,disableAutoFetch:true,maxImageSize:16000000,canvasMaxAreaInBytes:64000000,stopAtErrors:true});
 cleanup.push(()=>loading.destroy());let doc=await loading.promise;if(!alive())return;
 if(doc.numPages>500)throw Error('تعداد صفحات بیش از حد پیش‌نمایش است.');
 let bar=E('div',null,'fp-tools'),page=1,scale=1,task=null,rev=0;
 let cnt=E('span',null,'fp-pdf-count'),stage=E('div',null,'fp-pdf-stage'),canvas=E('canvas');canvas.setAttribute('aria-label','صفحه PDF');stage.append(canvas);
 let prev=B('قبلی',()=>{if(page>1){page--;draw()}}),next=B('بعدی',()=>{if(page<doc.numPages){page++;draw()}}),minus=B('−',()=>{scale=Math.max(.65,scale-.2);draw()}),plus=B('+',()=>{scale=Math.min(2,scale+.2);draw()}),fit=B('اندازه صفحه',()=>{scale=1;draw()}),zoom=E('span','۱۰۰٪','fp-meta');bar.append(prev,cnt,next,minus,zoom,plus,fit);root.replaceChildren(bar,stage);
 cleanup.push(()=>{rev++;task?.cancel();canvas.width=0;canvas.height=0});
 async function draw(){
   let id=++rev;prev.disabled=page<=1;next.disabled=page>=doc.numPages;cnt.textContent=page.toLocaleString('fa-IR')+' / '+doc.numPages.toLocaleString('fa-IR');zoom.textContent=Math.round(scale*100).toLocaleString('fa-IR')+'٪';task?.cancel();try{
      let p=await doc.getPage(page);if(!alive()||id!==rev)return;
      let v=p.getViewport({scale:1}),fitScale=Math.min(1.7,Math.max(.45,(stage.clientWidth-24)/v.width)),view=p.getViewport({scale:fitScale*scale});
      let ratio=Math.min(1.5,devicePixelRatio||1,Math.sqrt(10000000/(view.width*view.height)));canvas.width=Math.max(1,Math.floor(view.width*ratio));canvas.height=Math.max(1,Math.floor(view.height*ratio));canvas.style.width=view.width+'px';canvas.style.height=view.height+'px';task=p.render({canvasContext:canvas.getContext('2d',{alpha:false}),canvas,viewport:view,transform:ratio===1?undefined:[ratio,0,0,ratio,0,0]});await task.promise
   }catch(e){if(e?.name==='RenderingCancelledException'||!alive()||id!==rev)return;stage.replaceChildren(E('p','صفحه PDF قابل نمایش نیست. فایل اصلی را دانلود کنید.','fp-note'))}
 }
 await draw();
}
let current=null;
function download(data,css='fp-btn'){
 let a=E('a','دانلود فایل اصلی',css);a.href=data.url;a.download=data.name||'attachment';a.rel='noopener';a.addEventListener('click',e=>e.stopPropagation());return a
}
function formatSize(n){return n>=1024*1024?(n/(1024*1024)).toLocaleString('fa-IR',{maximumFractionDigits:1})+' مگابایت':Math.max(1,Math.ceil(n/1024)).toLocaleString('fa-IR')+' کیلوبایت'}
function open(data){
 // Copy the strings only; we never modify data or request any additional bytes.
 let original={name:String(data?.name||'پیوست'),url:data?.url};
 let meta=identify(original);if(!meta)return false;
 current?.close();let active=true,cleanups=[],previous=document.activeElement,overlay=E('div',null,'fp-overlay'),panel=E('div',null,'fp-panel'),header=E('header',null,'fp-header'),title=E('div',null,'fp-title'),controls=E('div',null,'fp-controls'),body=E('main',null,'fp-body'),loading=E('p','در حال آماده‌سازی پیش‌نمایش…','fp-note');overlay.lang='fa';overlay.dir='rtl';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','پیش‌نمایش '+original.name);title.append(E('strong',original.name),E('small',titles[meta.kind]+' · '+formatSize(meta.count)+' · نسخه اصلی بدون تغییر'));
 controls.append(download(original,'fp-btn fp-primary'),B('×',close,'fp-close'));controls.lastChild.setAttribute('aria-label','بستن پیش‌نمایش');window.SimbaIcons?.set(controls.lastChild,'x',{size:16});header.append(title,controls);body.append(loading);panel.append(header,body);overlay.append(panel);document.body.append(overlay);current={close};controls.lastChild.focus();
 function close(){if(!active)return;active=false;for(let fn of cleanups.reverse())try{Promise.resolve(fn()).catch(()=>{})}catch{}overlay.remove();if(current?.close===close)current=null;if(previous?.isConnected)previous.focus()}
 overlay.addEventListener('click',e=>{if(e.target===overlay)close()});overlay.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();close()}if(e.key==='Tab'){let nodes=[...panel.querySelectorAll('button:not(:disabled),a[href],iframe,[tabindex="0"]')].filter(n=>!n.hidden);if(nodes.length&&e.shiftKey&&document.activeElement===nodes[0]){e.preventDefault();nodes.at(-1).focus()}else if(nodes.length&&!e.shiftKey&&document.activeElement===nodes.at(-1)){e.preventDefault();nodes[0].focus()}}});
 (async()=>{try{let a=bytes(meta);verify(meta,a);if(meta.kind==='pdf')await pdfView(body,a,()=>active,cleanups);else if(meta.kind==='text'||meta.kind==='json')codeView(body,decode(a),meta.kind==='json');else await documentView(body,meta.kind,a,()=>active)}catch(e){if(!active)return;body.replaceChildren(E('div','پیش‌نمایش در دسترس نیست. '+(String(e?.message||'').includes('پیش‌نمایش')||String(e?.message||'').includes('فایل')?String(e.message).slice(0,180):'فایل اصلی را دانلود کنید.'),'fp-note fp-error'));}})();
 return true
}
function mount(root,data){
 let meta=identify(data);if(!meta)return false;
 let b=B('پیش‌نمایش',()=>open(data),'fp-btn fp-inline');b.setAttribute('aria-label','پیش‌نمایش '+String(data.name||'پیوست'));root.append(b);return true
}
window.SimbaFilePreview={mount,open,identify: data=>{let v=identify(data);return v?{kind:v.kind,count:v.count}:null}};
})();
