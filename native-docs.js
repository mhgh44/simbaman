/* Native Simba document surface, using official local Editor.js tools. */
(()=>{
 const bundles=[['editor-editorjs-2.31.7.js','EditorJS'],['editor-header-2.8.9.js','Header'],['editor-list-2.0.9.js','EditorjsList'],['editor-code-2.9.4.js','CodeTool'],['editor-table-2.4.6.js','Table'],['editor-delimiter-1.4.2.js','Delimiter'],['editor-checklist-1.6.0.js','Checklist'],['editor-quote-2.7.6.js','Quote']];let modules=null,session=null;
 const load=()=>modules||(modules=(async()=>{for(const [file,name] of bundles){if(window[name])continue;await new Promise((ok,no)=>{const s=document.createElement('script');s.src='/assets/'+file;s.onload=()=>window[name]?ok():no(Error('کامپوننت بارگذاری نشد'));s.onerror=()=>no(Error('بارگیری ویرایشگر ناموفق بود'));document.head.append(s)})}})().catch(e=>{modules=null;throw e}));
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
 function safeHtml(html){const t=document.createElement('template');t.innerHTML=String(html??'');const dest=document.createElement('div'),allowed=new Set(['B','STRONG','I','EM','U','S','STRIKE','MARK','CODE','BR','A']);function copy(node,parent){if(node.nodeType===3){parent.append(document.createTextNode(node.textContent));return}if(node.nodeType!==1)return;if(['SCRIPT','STYLE','IFRAME','OBJECT','EMBED','SVG','MATH'].includes(node.tagName))return;let p=parent;if(allowed.has(node.tagName)){p=document.createElement(node.tagName.toLowerCase());if(node.tagName==='A'){const href=node.getAttribute('href')||'';if(/^(https?:\/\/|mailto:)/i.test(href)){p.href=href;p.rel='noopener noreferrer';p.target='_blank'}}parent.append(p)}else if(['DIV','P','LI'].includes(node.tagName)&&parent.childNodes.length)parent.append(document.createElement('br'));for(const n of node.childNodes)copy(n,p)}for(const n of t.content.childNodes)copy(n,dest);return dest.innerHTML}
 function text(html){const t=document.createElement('template');t.innerHTML=safeHtml(html);for(const n of t.content.querySelectorAll('br'))n.replaceWith(document.createTextNode('\n'));return t.content.textContent||''}
 const block=(type,data={})=>({type,data});const item=s=>({content:safeHtml(s),meta:{},items:[]});
 const validData=s=>typeof s==='string'&&s.length<=7000000&&/^data:[\w.+/-]+;base64,[A-Za-z0-9+/=]+$/.test(s)?s:'';
 function clean(b){const d=b.data||{},safe={};switch(b.type){case 'paragraph':safe.text=safeHtml(d.text);break;case 'header':safe.text=safeHtml(d.text);safe.level=[1,2,3,4,5,6].includes(d.level)?d.level:2;break;case 'code':safe.code=String(d.code||'');break;case 'delimiter':break;case 'quote':safe.text=safeHtml(d.text);safe.caption=safeHtml(d.caption);safe.alignment=d.alignment==='center'?'center':'left';break;case 'checklist':safe.items=(Array.isArray(d.items)?d.items:[]).map(x=>({text:safeHtml(x.text),checked:!!x.checked}));break;case 'list':{const rows=(a,depth=0)=>depth>8?[]:(Array.isArray(a)?a:[]).map(x=>typeof x==='string'?item(x):{content:safeHtml(x.content),meta:{checked:!!x.meta?.checked},items:rows(x.items,depth+1)});safe.style=['unordered','ordered','checklist'].includes(d.style)?d.style:'unordered';safe.meta={};safe.items=rows(d.items);break}case 'table':safe.withHeadings=!!d.withHeadings;safe.content=(Array.isArray(d.content)?d.content:[]).map(r=>(Array.isArray(r)?r:[]).map(safeHtml));break;case 'attachment':safe.name=String(d.name||'پیوست').slice(0,255);safe.url=validData(d.url);break;default:return block('paragraph',{text:esc('[بلوک پشتیبانی‌نشده]')})}return {...(typeof b.id==='string'&&/^[\w-]{1,60}$/.test(b.id)?{id:b.id}:{}),type:b.type,data:safe}}
 function legacy(b){switch(b.type){case 'title':return block('header',{text:safeHtml(b.text),level:2});case 'paragraph':return block('paragraph',{text:safeHtml(b.text)});case 'list':return block('list',{style:'unordered',meta:{},items:text(b.text).split(/\n/).filter(Boolean).map(s=>item(esc(s.replace(/^[-•]\s*/,''))))});case 'code':return block('code',{code:String(b.code||'')});case 'table':return block('table',{withHeadings:b.tableHeader!==false,content:(b.rows||[]).map(r=>r.map(safeHtml))});case 'divider':return block('delimiter');case 'image':case 'file':return block('attachment',{name:b.asset?.name||b.name||b.alt||'پیوست',url:validData(b.asset?.data||b.src||b.url)});case 'powered':return block('paragraph',{text:esc(b.name||'')});default:return block('paragraph',{text:'[بلوک قدیمی محفوظ است]'})}}
 function fromPlain(src){const out=[],lines=String(src||'').split('\n');for(let i=0;i<lines.length;i++){let l=lines[i],m;if(l.startsWith('```')){const a=[];while(i+1<lines.length&&!lines[i+1].startsWith('```'))a.push(lines[++i]);if(i+1<lines.length)i++;out.push(block('code',{code:a.join('\n')}));continue}if(m=l.match(/^(#{1,6}) (.*)$/)){out.push(block('header',{level:Math.max(2,m[1].length),text:esc(m[2])}));continue}if(m=l.match(/^- \[([ xX])\] (.*)$/)){out.push(block('checklist',{items:[{text:esc(m[2]),checked:m[1]!==' '}]}));continue}if(l.startsWith('- ')){const a=[item(esc(l.slice(2)))];while(lines[i+1]?.startsWith('- ')&&!lines[i+1].startsWith('- ['))a.push(item(esc(lines[++i].slice(2))));out.push(block('list',{style:'unordered',meta:{},items:a}));continue}if(l.startsWith('> ')){out.push(block('quote',{text:esc(l.slice(2)),caption:'',alignment:'left'}));continue}if(/^---$/.test(l)){out.push(block('delimiter'));continue}out.push(block('paragraph',{text:esc(l).replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>')}))}return out}
 function plain(bs){const list=(items,indent='')=>(items||[]).map(x=>indent+'- '+text(x.content??x)+'\n'+list(x.items,indent+'  ')).join('').trimEnd();return bs.map(b=>{const d=b.data||{};switch(b.type){case 'header':return '#'.repeat(d.level||2)+' '+text(d.text);case 'list':return list(d.items);case 'checklist':return(d.items||[]).map(x=>'- ['+(x.checked?'x':' ')+'] '+text(x.text)).join('\n');case 'code':return '```\n'+String(d.code||'')+'\n```';case 'quote':return '> '+text(d.text)+(text(d.caption)?'\n— '+text(d.caption):'');case 'table':return(d.content||[]).map(r=>'| '+r.map(text).join(' | ')+' |').join('\n');case 'delimiter':return '---';case 'attachment':return '[پیوست: '+d.name+']';default:return text(d.text)}}).join('\n')}
 class Attachment{static get toolbox(){return{title:'پیوست',icon:'<svg width="18" height="18" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" d="m9 12 5-5a3 3 0 0 1 4 4l-7 7a5 5 0 0 1-7-7l7-7"/></svg>'}}static get isReadOnlySupported(){return true}constructor({data,readOnly,block}){this.data={name:String(data?.name||'').slice(0,255),url:validData(data?.url)};this.readOnly=readOnly;this.block=block}render(){const root=document.createElement('div');root.className='native-attachment';const draw=()=>{root.replaceChildren();if(this.data.url){if(/^data:image\/(png|jpeg|gif|webp);/i.test(this.data.url)){const img=document.createElement('img');img.src=this.data.url;img.alt=this.data.name;root.append(img)}const a=document.createElement('a');a.textContent='📎 '+(this.data.name||'پیوست');a.href=this.data.url;a.download=this.data.name||'attachment';a.rel='noopener';root.append(a)}if(!this.readOnly){const inp=document.createElement('input');inp.type='file';inp.hidden=true;const b=document.createElement('button');b.type='button';b.textContent=this.data.url?'جایگزینی پیوست':'افزودن تصویر یا فایل';b.onclick=()=>inp.click();inp.onchange=()=>{const f=inp.files[0];if(!f)return;if(f.size>5*1024*1024){b.textContent='حداکثر ۵ مگابایت برای هر پیوست';return}const reader=new FileReader();reader.onload=()=>{const url=validData(reader.result);if(!url)return;this.data={name:f.name.slice(0,255),url};draw();this.block.dispatchChange()};reader.readAsDataURL(f)};root.append(b,inp)}if(!this.data.url&&this.readOnly)root.textContent=this.data.name||'پیوست در نسخه قبلی محفوظ است.'};draw();return root}save(){return this.data}}
 function config(){class SimbaQuote extends window.Quote{constructor(args){super(args);this.simReadOnly=args.readOnly}render(){const el=super.render(),cap=el.querySelector('.cdx-quote__caption');if(cap){cap.dir='auto';if(this.simReadOnly&&!text(cap.innerHTML).trim())cap.hidden=true}return el}}class SimbaCode extends window.CodeTool{constructor(args){super(args);this.simReadOnly=args.readOnly;this.simBlock=args.block}render(){const el=super.render(),bar=document.createElement('div');bar.className='native-code-tools';const copy=document.createElement('button');copy.type='button';copy.textContent='کپی';copy.onclick=async()=>{try{await navigator.clipboard.writeText(el.querySelector('textarea')?.value||'');copy.textContent='کپی شد'}catch{copy.textContent='کپی ناموفق'}};bar.append(copy);if(!this.simReadOnly){const format=document.createElement('button');format.type='button';format.textContent='مرتب‌سازی JSON';format.onclick=()=>{const t=el.querySelector('textarea');try{t.value=JSON.stringify(JSON.parse(t.value),null,2);t.dispatchEvent(new Event('input',{bubbles:true}));this.simBlock.dispatchChange();format.textContent='مرتب شد'}catch{format.textContent='JSON نامعتبر'}};bar.append(format)}el.prepend(bar);return el}}return{header:{class:window.Header,inlineToolbar:true,config:{levels:[2,3,4],defaultLevel:2}},list:{class:window.EditorjsList,inlineToolbar:true,config:{defaultStyle:'unordered',maxLevel:4}},checklist:{class:window.Checklist,inlineToolbar:true},quote:{class:SimbaQuote,inlineToolbar:true,config:{quotePlaceholder:'نقل‌قول',captionPlaceholder:'نویسنده (اختیاری)'}},code:SimbaCode,table:{class:window.Table,inlineToolbar:true,config:{rows:2,cols:2,maxRows:50,maxCols:15}},delimiter:window.Delimiter,attachment:Attachment}}
 const i18n={direction:'rtl',messages:{ui:{blockTunes:{toggler:{'Click to tune':'تنظیم بلوک','or drag to move':'یا بکشید برای جابه‌جایی'}},toolbar:{toolbox:{Add:'افزودن بلوک'}},popover:{Filter:'جست‌وجوی نوع بلوک','Nothing found':'نتیجه‌ای نیست'},inlineToolbar:{converter:{'Convert to':'تبدیل به'}}},toolNames:{Text:'متن',Heading:'تیتر',List:'فهرست','Unordered List':'فهرست نشانه‌دار','Ordered List':'فهرست شماره‌دار',Checklist:'چک‌لیست',Quote:'نقل‌قول',Code:'کد',Table:'جدول',Delimiter:'خط جداکننده',Attachment:'پیوست',Bold:'پررنگ',Italic:'مورب',Link:'پیوند'},blockTunes:{delete:{Delete:'حذف'},moveUp:{'Move up':'انتقال بالا'},moveDown:{'Move down':'انتقال پایین'}}}};
 const url=id=>'/native-doc?id='+encodeURIComponent(id);function status(s,t,error=false){const el=s.host.parentElement?.querySelector('.native-doc-status');if(el){el.textContent=t;el.classList.toggle('error',error)}}
 function discard(s){clearTimeout(s.timer);s.title?.removeEventListener('input',s.change);try{s.editor?.destroy()}catch{}if(session===s)session=null}
 async function get(id,editing){for(let i=0;i<6;i++){const r=await fetch(url(id));if(r.ok)return r.json();if(r.status===404&&editing&&i<5){await new Promise(resolve=>setTimeout(resolve,450));continue}throw Error(r.status===403?'دسترسی به سند ندارید.':'بارگذاری سند انجام نشد.')}}
 async function startEditor(s,initial){
  if(session!==s||!s.host.isConnected)return;if(s.editor)try{s.editor.destroy()}catch{}
  s.pendingConflict=false;s.ready=false;
  s.host.replaceChildren();const surface=document.createElement('div');surface.className='native-editor-surface';surface.dir='rtl';s.host.append(surface);
  s.editor=new window.EditorJS({holder:surface,readOnly:!s.editing,autofocus:false,minHeight:140,placeholder:'بنویسید یا با / نوع بلوک را انتخاب کنید…',tools:config(),i18n,data:{blocks:initial.map(clean)},onChange:s.change});
  await s.editor.isReady;if(session!==s||!s.host.isConnected)return;
  s.ready=true;if(s.title){s.title.disabled=false;s.title.value=s.state.title;s.title.removeEventListener('input',s.change);s.title.addEventListener('input',s.change)}
  s.fingerprint=s.editing?JSON.stringify((await s.editor.save()).blocks):'';status(s,s.editing?'آماده نوشتن · / برای افزودن بلوک':'');
 }
 const initialBlocks=state=>state.blocks!==null?state.blocks:state.legacy!==null?state.legacy.map(legacy):fromPlain(state.body);
 function previewCard(title,content,details){
  const card=document.createElement('section');card.className='native-conflict-card';
  const h=document.createElement('h3');h.textContent=title;card.append(h);
  const p=document.createElement('p');p.className='native-conflict-meta';p.textContent=details;card.append(p);
  const pre=document.createElement('pre');pre.dir='auto';pre.tabIndex=0;
  pre.textContent=String(content||'').slice(0,50000)||'(بدون متن)';card.append(pre);
  if(String(content||'').length>50000){const t=document.createElement('small');t.textContent='فقط ۵۰٬۰۰۰ نویسهٔ اول در پیش‌نمایش آمده است.';card.append(t)}
  return card;
 }
 function showConflict(s){
  if(session!==s||!s.host.isConnected)return;
  s.pendingConflict=true;s.ready=false;if(s.title){s.title.disabled=true;s.title.value=s.state.title}
  const st=s.state;let old=[],oldPreview='',previewOK=true,attachments=0;
  try{old=initialBlocks(st);oldPreview=plain(old.map(clean));attachments=old.filter(b=>b.type==='attachment'||b.type==='image'||b.type==='file').length}
  catch{previewOK=false;oldPreview='پیش‌نمایش نسخهٔ قدیمی قابل نمایش نیست. دادهٔ اصلی در سامانه محفوظ است.'}
  const panel=document.createElement('section');panel.className='native-conflict';panel.setAttribute('role','group');panel.setAttribute('aria-label','مقایسه دو نسخه سند');
  const h=document.createElement('h2');h.textContent='دو نسخهٔ متفاوت از این سند وجود دارد';panel.append(h);
  const desc=document.createElement('p');desc.textContent=st.conflict_reason==='unverified'?'هم‌خوانی نسخهٔ بلوکی قبلی با متن فعلی قابل تأیید نیست. برای جلوگیری از حذف اطلاعات، ذخیرهٔ خودکار متوقف شده است.':'متن فعلی سند پس از ذخیرهٔ نسخهٔ بلوکی قبلی تغییر کرده است. برای جلوگیری از بازنویسی ناخواسته، یک نسخه را با بررسی پیش‌نمایش انتخاب کنید.';panel.append(desc);
  const grid=document.createElement('div');grid.className='native-conflict-grid';
  const current=previewCard('متن فعلی سند',st.body,'آخرین متن ذخیره‌شده در سامانه');
  const previous=previewCard('نسخهٔ بلوکی قبلی',oldPreview,String(old.length)+' بلوک · '+String(attachments)+' پیوست');
  grid.append(current,previous);panel.append(grid);
  const note=document.createElement('p');note.className='native-conflict-note';
  note.textContent=s.editing?'با انتخاب یکی از نسخه‌ها، هر دو نسخه در تاریخچه محفوظ می‌مانند. سپس می‌توانید سند را ویرایش کنید.':'برای تعیین نسخهٔ اصلی، وارد حالت ویرایش شوید. هر دو نسخه تا آن زمان محفوظ می‌مانند.';
  panel.append(note);
  if(s.editing){
   const buttons=[];
   const add=(card,label,choice)=>{const b=document.createElement('button');b.type='button';b.className='native-conflict-choice'+(choice==='current'?' primary':'');b.textContent=label;b.onclick=()=>resolveConflict(s,choice,buttons);buttons.push(b);card.append(b)};
   add(current,'نگه‌داشتن متن فعلی', 'current');add(previous,'بازگرداندن نسخهٔ بلوکی قبلی','blocks');
   if(!previewOK){buttons[1].disabled=true;buttons[1].title='پیش‌نمایش نسخهٔ قبلی آماده نیست؛ بازیابی مستقیم متوقف شده است.'}
  }
  s.host.replaceChildren(panel);status(s,s.editing?'برای ادامه یکی از نسخه‌ها را صریحاً انتخاب کنید.':'تعارض نسخه‌ها؛ هیچ تغییری ذخیره نشده است.',true);
 }
 async function refreshConflict(s){
  if(session!==s)return;try{
   const fresh=await get(s.id,s.editing);if(session!==s)return;s.state=fresh;
   if(fresh.conflict)showConflict(s);else await startEditor(s,initialBlocks(fresh));
  }catch(e){status(s,'دریافت وضعیت تازه ناموفق بود. صفحه را تازه کنید.',true)}
 }
 async function resolveConflict(s,choice,buttons){
  if(session!==s||!s.pendingConflict||s.resolving)return;
  s.resolving=true;buttons.forEach(b=>b.disabled=true);
  const st=s.state;let persisted=false;
  try{
   const chosen=choice==='current'?fromPlain(st.body).map(clean):st.blocks!==null?st.blocks:st.legacy.map(legacy).map(clean);
   const content=choice==='current'?st.body:plain(chosen.map(clean));
   status(s,'در حال ثبت نسخهٔ انتخابی…');
   const r=await fetch(url(s.id),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rev:st.rev,legacy_rev:st.legacy_rev,base:st.base,body_sha:st.body_sha,resolution:choice,title:st.title,plain:content,blocks:chosen})});
   if(r.status===409){await refreshConflict(s);status(s,'نسخهٔ دیگری تغییر کرده است؛ پیش‌نمایش تازه را بررسی کنید.',true);return}
   if(!r.ok)throw Error('ذخیرهٔ نسخه تأیید نشد.');
   persisted=true;
   s.state={...st,...await r.json(),title:st.title,body:content.slice(0,50000),blocks:chosen,legacy:null};s.dirty=false;
   await startEditor(s,chosen);status(s,'✓ نسخهٔ انتخابی ذخیره شد؛ هر دو نسخه در تاریخچه محفوظ‌اند.');
   try{await s.onSaved?.()}catch{}
  }catch(e){
   if(session!==s)return;
   status(s,persisted?'نسخه ذخیره شد، اما ویرایشگر آماده نشد؛ صفحه را تازه کنید.':'نتیجهٔ ثبت نسخه مشخص نیست؛ برای جلوگیری از تکرار، وضعیت را دوباره بررسی کنید.',true);
   const retry=document.createElement('button');retry.type='button';retry.className='native-conflict-retry';retry.textContent='بررسی وضعیت تازه';retry.onclick=()=>refreshConflict(s);s.host.append(retry);
  }finally{s.resolving=false}
 }
 function mount(host,opt){if(!host)return;if(session?.host===host)return;if(session){if(session.editing&&session.dirty)return;discard(session)}
  const s={host,id:opt.id,editing:opt.editing,onSaved:opt.onSaved,title:host.parentElement.querySelector('#native-doc-title'),dirty:false,ready:false,saving:Promise.resolve(),timer:0,pendingConflict:false,resolving:false};session=s;
  s.change=()=>{if(!s.ready||!s.editing||s.pendingConflict||s.resolving)return;s.dirty=true;status(s,'تغییرات ذخیره نشده…');clearTimeout(s.timer);s.timer=setTimeout(()=>save(s),900)};
  s.loading=(async()=>{try{const [state]=await Promise.all([get(s.id,s.editing),load()]);if(session!==s||!host.isConnected)return;s.state=state;
   if(state.conflict)showConflict(s);else await startEditor(s,initialBlocks(state));
  }catch(e){if(session!==s)return;host.textContent='بارگذاری ویرایشگر انجام نشد. '+e.message;status(s,'صفحه را تازه کنید.',true)}})();
 }
 function save(s){clearTimeout(s.timer);if(s.pendingConflict||s.resolving)return Promise.resolve(false);if(!s.editing||!s.ready)return Promise.resolve(!s.dirty);const job=async()=>{try{const data=await s.editor.save(),title=(s.title?.value||s.state.title).trim()||'سند بدون عنوان';if(JSON.stringify(data.blocks)===s.fingerprint&&title===s.state.title){s.dirty=false;status(s,'ذخیره شده');return true}const sent=JSON.stringify(data.blocks);status(s,'در حال ذخیره…');const r=await fetch(url(s.id),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rev:s.state.rev,legacy_rev:s.state.legacy_rev,base:s.state.base,title,plain:plain(data.blocks),blocks:data.blocks})});if(!r.ok)throw Error(r.status===409?'نسخهٔ دیگری از سند تغییر کرده است؛ ذخیره متوقف شد. پیش‌نویس شما هنوز در ویرایشگر باقی است. متن را کپی کرده و سپس صفحه را تازه کنید.':'ذخیره ناموفق بود. اتصال را بررسی کنید.');Object.assign(s.state,await r.json(),{title});s.fingerprint=sent;s.dirty=JSON.stringify((await s.editor.save()).blocks)!==sent||(s.title?.value.trim()||'سند بدون عنوان')!==title;status(s,s.dirty?'تغییرات جدید در انتظار ذخیره…':'✓ ذخیره شد');if(s.dirty){clearTimeout(s.timer);s.timer=setTimeout(()=>save(s),900)}try{await s.onSaved?.()}catch{}return true}catch(e){s.dirty=true;status(s,e.message,true);return false}};s.saving=s.saving.catch(()=>{}).then(job);return s.saving}
 async function finish(){const s=session;if(!s||!s.editing)return true;await s.loading;if(s.resolving)return false;if(s.pendingConflict){discard(s);return true}const ok=await save(s);if(!ok||s.dirty)return false;discard(s);return true}
 function detach(){if(session&&!session.editing)discard(session)}
 window.addEventListener('beforeunload',e=>{if(session?.dirty){e.preventDefault();e.returnValue=''}});
 window.SimbaNativeDocs={mount,active:id=>!!session?.editing&&session.id===id,finish,detach};
})();
