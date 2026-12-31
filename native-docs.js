/* Native Simba document surface, using official local Editor.js tools. */
(()=>{
 const bundles=[['editor-editorjs-2.31.7.js','EditorJS'],['editor-header-2.8.9.js','Header'],['editor-list-2.0.9.js','EditorjsList'],['editor-code-2.9.4.js','CodeTool'],['editor-table-2.4.6.js','Table'],['editor-delimiter-1.4.2.js','Delimiter'],['editor-checklist-1.6.0.js','Checklist'],['editor-quote-2.7.6.js','Quote']];let modules=null,session=null;
 const load=()=>modules||(modules=(async()=>{for(const [file,name] of bundles){if(window[name])continue;await new Promise((ok,no)=>{const s=document.createElement('script');s.src='/assets/'+file;s.onload=()=>window[name]?ok():no(Error('کامپوننت بارگذاری نشد'));s.onerror=()=>no(Error('بارگیری ویرایشگر ناموفق بود'));document.head.append(s)})}})().catch(e=>{modules=null;throw e}));
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
 function safeHtml(html){const t=document.createElement('template');t.innerHTML=String(html??'');const dest=document.createElement('div'),allowed=new Set(['B','STRONG','I','EM','U','S','STRIKE','MARK','CODE','BR','A','SPAN']);function copy(node,parent){if(node.nodeType===3){parent.append(document.createTextNode(node.textContent));return}if(node.nodeType!==1)return;if(['SCRIPT','STYLE','IFRAME','OBJECT','EMBED','SVG','MATH'].includes(node.tagName))return;let p=parent;if(allowed.has(node.tagName)){p=document.createElement(node.tagName.toLowerCase());if(node.tagName==='SPAN'){const classes=[...node.classList].filter(c=>STYLE_CLASSES.has(c));if(classes.length)p.className=classes.join(' ')}if(node.tagName==='A'){const href=node.getAttribute('href')||'';if(/^(https?:\/\/|mailto:)/i.test(href)){p.href=href;p.rel='noopener noreferrer';p.target='_blank'}}parent.append(p)}else if(['DIV','P','LI'].includes(node.tagName)&&parent.childNodes.length)parent.append(document.createElement('br'));for(const n of node.childNodes)copy(n,p)}for(const n of t.content.childNodes)copy(n,dest);return dest.innerHTML}
 function text(html){const t=document.createElement('template');t.innerHTML=safeHtml(html);for(const n of t.content.querySelectorAll('br'))n.replaceWith(document.createTextNode('\n'));return t.content.textContent||''}
 const block=(type,data={})=>({type,data});const item=s=>({content:safeHtml(s),meta:{},items:[]});
 const validData=s=>typeof s==='string'&&s.length<=7000000&&/^data:[\w.+/-]+;base64,[A-Za-z0-9+/=]+$/.test(s)?s:'';
 function clean(b){const d=b.data||{},safe={};switch(b.type){case 'paragraph':safe.text=safeHtml(d.text);break;case 'header':safe.text=safeHtml(d.text);safe.level=[1,2,3,4,5,6].includes(d.level)?d.level:2;break;case 'code':safe.code=String(d.code||'');safe.language=Object.hasOwn(CODE_NAMES,d.language)?d.language:'auto';for(const k of ['wordWrap','minimized','highlighted','userToggled'])safe[k]=!!d[k];break;case 'delimiter':break;case 'quote':safe.text=safeHtml(d.text);safe.caption=safeHtml(d.caption);safe.alignment=d.alignment==='center'?'center':'left';break;case 'checklist':safe.items=(Array.isArray(d.items)?d.items:[]).map(x=>({text:safeHtml(x.text),checked:!!x.checked}));break;case 'list':{const rows=(a,depth=0)=>depth>8?[]:(Array.isArray(a)?a:[]).map(x=>typeof x==='string'?item(x):{content:safeHtml(x.content),meta:{checked:!!x.meta?.checked},items:rows(x.items,depth+1)});safe.style=['unordered','ordered','checklist'].includes(d.style)?d.style:'unordered';safe.meta=d.meta&&typeof d.meta==='object'?clone(d.meta):{};safe.items=rows(d.items);break}case 'table':safe.withHeadings=!!d.withHeadings;safe.content=(Array.isArray(d.content)?d.content:[]).map(r=>(Array.isArray(r)?r:[]).map(safeHtml));if(d.legacyFormat&&typeof d.legacyFormat==='object')safe.legacyFormat=clone(d.legacyFormat);break;case 'attachment':safe.name=String(d.name||'پیوست').slice(0,255);safe.url=validData(d.url);if(['image','file'].includes(d.kind))safe.kind=d.kind;break;case 'legacyReference':case 'embeddedSheet':return {...(typeof b.id==='string'&&/^[\w-]{1,60}$/.test(b.id)?{id:b.id}:{}),type:b.type,data:clone(d)};default:return block('paragraph',{text:esc('[بلوک پشتیبانی‌نشده]')})}if(d.compat&&d.compat.version===1&&d.compat.original&&typeof d.compat.original==='object')safe.compat=clone(d.compat);return {...(typeof b.id==='string'&&/^[\w-]{1,60}$/.test(b.id)?{id:b.id}:{}),type:b.type,data:safe}}
 function legacy(b){switch(b.type){case 'title':return block('header',{text:safeHtml(b.text),level:2});case 'paragraph':return block('paragraph',{text:safeHtml(b.text)});case 'list':return block('list',{style:'unordered',meta:{},items:text(b.text).split(/\n/).filter(Boolean).map(s=>item(esc(s.replace(/^[-•]\s*/,''))))});case 'code':return block('code',{code:String(b.code||'')});case 'table':return block('table',{withHeadings:b.tableHeader!==false,content:(b.rows||[]).map(r=>r.map(safeHtml))});case 'divider':return block('delimiter');case 'image':case 'file':return block('attachment',{name:b.asset?.name||b.name||b.alt||'پیوست',url:validData(b.asset?.data||b.src||b.url)});case 'powered':return block('paragraph',{text:esc(b.name||'')});default:return block('paragraph',{text:'[بلوک قدیمی محفوظ است]'})}}
 function fromPlain(src){const out=[],lines=String(src||'').split('\n');for(let i=0;i<lines.length;i++){let l=lines[i],m;if(l.startsWith('```')){const a=[];while(i+1<lines.length&&!lines[i+1].startsWith('```'))a.push(lines[++i]);if(i+1<lines.length)i++;out.push(block('code',{code:a.join('\n')}));continue}if(m=l.match(/^(#{1,6}) (.*)$/)){out.push(block('header',{level:Math.max(2,m[1].length),text:esc(m[2])}));continue}if(m=l.match(/^- \[([ xX])\] (.*)$/)){out.push(block('checklist',{items:[{text:esc(m[2]),checked:m[1]!==' '}]}));continue}if(l.startsWith('- ')){const a=[item(esc(l.slice(2)))];while(lines[i+1]?.startsWith('- ')&&!lines[i+1].startsWith('- ['))a.push(item(esc(lines[++i].slice(2))));out.push(block('list',{style:'unordered',meta:{},items:a}));continue}if(l.startsWith('> ')){out.push(block('quote',{text:esc(l.slice(2)),caption:'',alignment:'left'}));continue}if(/^---$/.test(l)){out.push(block('delimiter'));continue}out.push(block('paragraph',{text:esc(l).replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>')}))}return out}
 function plain(bs){const list=(items,indent='')=>(items||[]).map(x=>indent+'- '+text(x.content??x)+'\n'+list(x.items,indent+'  ')).join('').trimEnd();return bs.map(b=>{const d=b.data||{};switch(b.type){case 'header':return '#'.repeat(d.level||2)+' '+text(d.text);case 'list':return list(d.items);case 'checklist':return(d.items||[]).map(x=>'- ['+(x.checked?'x':' ')+'] '+text(x.text)).join('\n');case 'code':return '```\n'+String(d.code||'')+'\n```';case 'quote':return '> '+text(d.text)+(text(d.caption)?'\n— '+text(d.caption):'');case 'table':return(d.content||[]).map(r=>'| '+r.map(text).join(' | ')+' |').join('\n');case 'delimiter':return '---';case 'attachment':return '[پیوست: '+d.name+']';case 'legacyReference':return String(d.preview||'').slice(0,50000);case 'embeddedSheet':return '[کاربرگ]';default:return text(d.text)}}).join('\n')}
 class Attachment{static get toolbox(){return{title:'پیوست',icon:(window.SimbaIcons?.render('paperclip',{"size":18})||'<svg width="18" height="18" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" d="m9 12 5-5a3 3 0 0 1 4 4l-7 7a5 5 0 0 1-7-7l7-7"/></svg>')}}static get isReadOnlySupported(){return true}constructor({data,readOnly,block}){this.data={name:String(data?.name||'').slice(0,255),url:validData(data?.url),...(['image','file'].includes(data?.kind)?{kind:data.kind}:{})};this.readOnly=readOnly;this.block=block}render(){const root=document.createElement('div');root.className='native-attachment';const draw=()=>{root.replaceChildren();if(this.data.url){if(this.data.kind!=='file'&&/^data:image\/(png|jpeg|gif|webp|avif|bmp);/i.test(this.data.url)){const img=document.createElement('img');img.src=this.data.url;img.alt=this.data.name;root.append(img)}const a=document.createElement('a');a.textContent='📎 '+(this.data.name||'پیوست');a.href=this.data.url;a.download=this.data.name||'attachment';a.rel='noopener';root.append(a);window.SimbaFilePreview?.mount(root,this.data)}if(!this.readOnly){const inp=document.createElement('input');inp.type='file';inp.hidden=true;const b=document.createElement('button');b.type='button';b.textContent=this.data.url?'جایگزینی پیوست':'افزودن تصویر یا فایل';b.onclick=()=>inp.click();inp.onchange=()=>{const f=inp.files[0];if(!f)return;if(f.size>5*1024*1024){b.textContent='حداکثر ۵ مگابایت برای هر پیوست';return}const reader=new FileReader(),liveOwner=session;if(liveOwner)liveOwner.liveFileReads=(liveOwner.liveFileReads||0)+1;reader.addEventListener('loadend',()=>{if(liveOwner)liveOwner.liveFileReads--});reader.onload=()=>{const url=validData(reader.result);if(!url)return;this.data={name:f.name.slice(0,255),url,kind:/^image\/(png|jpeg|gif|webp|avif|bmp)$/i.test(f.type)?'image':'file'};draw();this.block.dispatchChange()};reader.readAsDataURL(f)};root.append(b,inp)}if(!this.data.url&&this.readOnly)root.textContent=this.data.name||'پیوست در نسخه قبلی محفوظ است.'};draw();return root}save(){return this.data}}
 const INLINE_STYLES={
  font:{default:'پیش‌فرض',vazir:'وزیر',amiri:'امیری',arial:'Arial',mono:'تک‌فاصله'},
  size:{default:'پیش‌فرض',sm:'کوچک',base:'معمولی',lg:'بزرگ',xl:'خیلی بزرگ'},
  color:{default:'پیش‌فرض',red:'قرمز',green:'سبز',blue:'آبی',purple:'بنفش',orange:'نارنجی',muted:'خاکستری'},
  bg:{default:'بدون رنگ',yellow:'زرد',green:'سبز',blue:'آبی',rose:'صورتی'}
 };
 const STYLE_CLASSES=new Set(Object.entries(INLINE_STYLES).flatMap(([kind,values])=>Object.keys(values).map(v=>'simba-inline-'+kind+'-'+v)));
 class SimbaInlineFormat{
  static get isInline(){return true}
  static get title(){return 'قلم و رنگ'}
  static get sanitize(){return {span:{class:true}}}
  constructor({api}){this.api=api;this.range=null;this.button=null;this.actions=null;this.selects={}}
  render(){const b=document.createElement('button');b.type='button';b.className=this.api.styles.inlineToolButton;b.textContent='Aa';b.title='قلم، اندازه و رنگ';b.setAttribute('aria-label','قلم، اندازه و رنگ');this.button=b;return b}
  renderActions(){const panel=document.createElement('div');panel.className='native-inline-format';panel.hidden=true;
   const labels={font:'قلم',size:'اندازه',color:'رنگ متن',bg:'رنگ زمینه'};
   for(const [kind,values] of Object.entries(INLINE_STYLES)){const sel=document.createElement('select');sel.setAttribute('aria-label',labels[kind]);sel.add(new Option(labels[kind]+' (بدون تغییر)',''));for(const [v,label] of Object.entries(values))sel.add(new Option(label,v));this.selects[kind]=sel;panel.append(sel)}
   const b=document.createElement('button');b.type='button';b.textContent='اعمال';b.onmousedown=e=>e.preventDefault();b.onclick=()=>this.apply(false);panel.append(b);
   const clear=document.createElement('button');clear.type='button';clear.textContent='پیش‌فرض';clear.onmousedown=e=>e.preventDefault();clear.onclick=()=>this.apply(true);panel.append(clear);
   this.actions=panel;return panel
  }
  surround(range){if(!range||range.collapsed)return;const start=range.startContainer.nodeType===1?range.startContainer:range.startContainer.parentElement,end=range.endContainer.nodeType===1?range.endContainer:range.endContainer.parentElement,edit=start?.closest('[contenteditable=true]');
   if(!edit||edit!==end?.closest('[contenteditable=true]')||!session?.host.contains(edit))return;this.range=range.cloneRange();this.edit=edit;try{this.api.selection.save()}catch{}if(this.actions)this.actions.hidden=false;
  }
  checkState(selection){const n=selection?.anchorNode,el=n?.nodeType===1?n:n?.parentElement,active=!!el?.closest('span[class*="simba-inline-"]');if(this.button&&this.api.styles.inlineToolButtonActive)this.button.classList.toggle(this.api.styles.inlineToolButtonActive,active);return active}
  clear(){this.range=null;this.edit=null;if(this.actions)this.actions.hidden=true}
  apply(reset){const r=this.range,edit=this.edit;if(!r||!edit?.isConnected||!session?.editing||!session.host.contains(edit)||!edit.contains(r.startContainer)||!edit.contains(r.endContainer)||r.collapsed)return;
   const choices=Object.entries(this.selects).map(([k,sel])=>[k,reset?'default':sel.value]).filter(([k,v])=>v&&Object.hasOwn(INLINE_STYLES[k],v));if(!choices.length)return;const span=document.createElement('span');span.className=choices.map(([k,v])=>'simba-inline-'+k+'-'+v).join(' ');
   try{const fragment=r.extractContents();for(const el of fragment.querySelectorAll('span'))for(const cls of [...el.classList])if(choices.some(([k])=>cls.startsWith('simba-inline-'+k+'-')))el.classList.remove(cls);span.append(fragment);r.insertNode(span);const selection=window.getSelection(),next=document.createRange();next.selectNodeContents(span);selection.removeAllRanges();selection.addRange(next);this.range=next.cloneRange();edit.dispatchEvent(new Event('input',{bubbles:true}));session?.change?.();for(const select of Object.values(this.selects))select.value='';}
   catch(e){if(span.childNodes.length&&!span.isConnected)try{r.insertNode(span)}catch{}if(session)status(session,'اعمال قالب‌بندی کامل نشد؛ پیش‌نویس و تاریخچه را بررسی کنید.',true)}
  }
 }
 // Observe paste before EditorJS's document-level paste handling. Use
 // beforeinput/input as a complementary path for browser/context-menu paste.
 const codePasteTargets=new WeakMap();
 for(const event of ['paste','beforeinput','input'])window.addEventListener(event,e=>{const target=codePasteTargets.get(e.target);if(target)target[event]?.(e)},true);
 const CODE_LANGUAGES=[['auto','تشخیص خودکار'],['json','JSON'],['javascript','JavaScript'],['markup','HTML'],['css','CSS'],['sql','SQL'],['bash','Bash / cURL'],['python','Python'],['text','متن']];
 const CODE_NAMES=Object.fromEntries(CODE_LANGUAGES);
 const FORMAT_LIMIT=500000,vendorLoads=new Map();
 function vendor(file,name){if(window[name])return Promise.resolve(window[name]);if(vendorLoads.has(name))return vendorLoads.get(name);const p=new Promise((ok,no)=>{const script=document.createElement('script');script.src='/assets/'+file;script.onload=()=>window[name]?ok(window[name]):no(Error('کامپوننت مرتب‌سازی آماده نشد'));script.onerror=()=>no(Error('بارگیری مرتب‌ساز ناموفق بود'));document.head.append(script)}).catch(e=>{vendorLoads.delete(name);throw e});vendorLoads.set(name,p);return p}
 const acornLoad=()=>vendor('code-acorn-8.15.0.js','acorn'),jsBeautify=()=>vendor('code-beautify-1.15.4.js','js_beautify'),cssBeautify=()=>vendor('code-beautify-css-1.15.4.js','css_beautify'),htmlBeautify=()=>vendor('code-beautify-html-1.15.4.js','html_beautify'),cssTree=()=>vendor('code-csstree-3.1.0.js','csstree'),sqlLoad=()=>vendor('code-sql-formatter-15.6.10.js','sqlFormatter');
 const fmtOptions={indent_size:2,indent_char:' ',preserve_newlines:true,end_with_newline:false,wrap_line_length:0,unescape_strings:false};
 function jsonTokens(src){JSON.parse(src);return src.match(/"(?:\\[\s\S]|[^"\\])*"|[{}\[\],:]|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null/g)||[]}
 function formatJSON(src){const tokens=jsonTokens(src);let depth=0,out='';const line=()=>{if(depth>128||depth<0||out.length>FORMAT_LIMIT*4)throw Error('ساختار JSON بیش از حد عمیق یا بزرگ است');out+='\n'+'  '.repeat(depth)};for(let i=0;i<tokens.length;i++){const t=tokens[i],prev=tokens[i-1],next=tokens[i+1];if(t==='{'||t==='['){out+=t;depth++;if(next!==(t==='{'?'}':']'))line()}else if(t==='}'||t===']'){depth--;if(prev!==(t==='}'?'{':'['))line();out+=t}else if(t===','){out+=t;line()}else if(t===':'){out+=': '}else out+=t;if(out.length>FORMAT_LIMIT*4)throw Error('خروجی JSON بیش از حد بزرگ است')}if(JSON.stringify(tokens)!==JSON.stringify(jsonTokens(out)))throw Error('توکن‌های JSON تغییر کردند');return out}
 function jsSignature(parser,src){
  let ast,tokens,comments;for(const sourceType of ['module','script']){tokens=[];comments=[];try{ast=parser.parse(src,{ecmaVersion:'latest',sourceType,onToken:tokens,onComment:comments,allowHashBang:true});break}catch{ast=null}}
  if(!ast)throw Error('ساختار JavaScript معتبر نیست');
  const tree=JSON.stringify(ast,(k,v)=>['start','end','loc','range'].includes(k)?undefined:typeof v==='bigint'?String(v)+'n':v);
  return JSON.stringify([tree,tokens.map(t=>[t.type.label,src.slice(t.start,t.end)]),comments.map(c=>[c.type,src.slice(c.start,c.end)])])
 }
 function cssSignature(parser,src){const ast=parser.parse(src,{positions:false,onParseError:e=>{throw e}}),tokens=[];parser.tokenize(src,(_type,start,end)=>{const raw=src.slice(start,end);if(!/^\s*$/.test(raw))tokens.push(raw)});return JSON.stringify([parser.generate(ast),tokens])}
 const HTML_VOID=new Set(['area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr']);
 const HTML_BLOCK=new Set(['html','head','body','div','section','article','main','aside','header','footer','nav','p','h1','h2','h3','h4','h5','h6','ul','ol','li','table','thead','tbody','tfoot','tr','td','th','form','fieldset','legend','blockquote','hr','meta','link','title','ol','dl','dt','dd','figure','figcaption']);
 function htmlSignature(src){
  // Conservative, static balanced HTML. Raw-text elements are left intact
  // instead of letting a formatter alter their embedded language or spaces.
  if(/<\s*(script|style|pre|textarea|svg|math)\b/i.test(src))throw Error('HTML دارای محتوای خام حساس است');
  const tokens=[],stack=[];let i=0;while(i<src.length){
   if(src.startsWith('<!--',i)){let end=src.indexOf('-->',i+4);if(end<0)throw Error('نظر HTML بسته نشده است');tokens.push({kind:'comment',raw:src.slice(i,end+3)});i=end+3;continue}
   if(src[i]!=='<'){const end=src.indexOf('<',i),stop=end<0?src.length:end;tokens.push({kind:'text',raw:src.slice(i,stop),parent:stack.at(-1)||''});i=stop;continue}
   let end=i+1,quote='';for(;end<src.length;end++){const c=src[end];if(quote){if(c===quote)quote=''}else if(c==='"'||c==="'")quote=c;else if(c==='>')break}
   if(end===src.length||quote)throw Error('تگ HTML بسته نشده است');const raw=src.slice(i,end+1);i=end+1;
   if(/^<!doctype\s+html\s*>$/i.test(raw)){tokens.push({kind:'tag',name:'html',raw:raw.toLowerCase().replace(/\s+/g,' ')});continue}
   const m=raw.match(/^<(\/?)([A-Za-z][\w:-]*)\b[\s\S]*>$/);if(!m)throw Error('تگ HTML نامعتبر است');const name=m[2].toLowerCase(),closing=m[1]==='/',self=/\/\s*>$/.test(raw);
   if(closing){if(stack.pop()!==name)throw Error('ترتیب تگ‌های HTML معتبر نیست')}else if(!self&&!HTML_VOID.has(name)){stack.push(name)}
   const parts=raw.match(/"[^"]*"|'[^']*'|[^\s"'=\/<>]+|[=\/<>]/g)||[];tokens.push({kind:'tag',name,raw:JSON.stringify(parts)})
  }
  if(stack.length)throw Error('تگ‌های HTML بسته نشده‌اند');
  // Ignore indentation only between known block-level tags. Preserve mixed text
  // and whitespace between inline tags exactly.
  const norm=[];for(let j=0;j<tokens.length;j++){const t=tokens[j];if(t.kind==='text'&&/^\s*$/.test(t.raw)){const before=tokens[j-1],after=tokens[j+1];if((!before||before.kind==='tag'&&HTML_BLOCK.has(before.name))&&(!after||after.kind==='tag'&&HTML_BLOCK.has(after.name))&&(!t.parent||HTML_BLOCK.has(t.parent)))continue}norm.push([t.kind,t.raw])}
  return JSON.stringify(norm)
 }
 function sqlSignature(src){const re=/--[^\r\n]*|\/\*[\s\S]*?\*\/|'(?:''|[^'])*'|"(?:""|[^"])*"|\x60(?:\x60\x60|[^\x60])*\x60|\[[^\]]*\]|[A-Za-z_$][\w$]*|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|::|<=|>=|<>|!=|\|\||->>?|[^\s]/g;return JSON.stringify(src.match(re)||[])}
 function guessCode(src){const t=src.trim();if(!t)return 'text';if(/^[{[]/.test(t)){try{jsonTokens(t);return 'json'}catch{}}
  if(/^<!doctype\s+html|^<[A-Za-z][\w:-]*[\s>]/i.test(t))return 'markup';
  if(/^(?:(?:async\s+)?def\s+\w+\s*\(|from\s+[\w.]+\s+import\b|import\s+[\w.]+(?:\s+as\s+\w+)?\s*(?:\n|$)|class\s+\w+(?:\([^)]*\))?\s*:|(?:async\s+)?with\b[^\n]*:\s*(?:\n|$))/.test(t))return 'python';
  if(/^(?:SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|EXPLAIN)\b/i.test(t))return 'sql';
  if(/^#!.*(?:sh|bash)|^curl(?:\s|$)/.test(t))return 'bash';
  if(/^(?:(?:async\s+)?function\b|(?:const|let|var|import|export|class)\b|if\s*\(|for\s*\(|while\s*\(|\(?[\w,$\s]*\)?\s*=>)/.test(t))return 'javascript';
  if(/^(?:@(?:media|supports|font-face|keyframes|layer)\b|[.#:[\w-][^{};]*\{)\s*[\s\S]*:[^{}]*[;}]/.test(t))return 'css';return 'text'
 }
 async function detectCode(src){if(typeof src!=='string'||src.length>FORMAT_LIMIT)return 'text';const kind=guessCode(src);try{if(kind==='javascript')jsSignature(await acornLoad(),src);else if(kind==='css')cssSignature(await cssTree(),src);else if(kind==='markup')htmlSignature(src);else if(kind==='sql')(await sqlLoad()).format(src,{language:'sql'});return kind}catch{return 'text'}}
 async function formatCodeSource(src,selected){if(typeof src!=='string'||src.length>FORMAT_LIMIT)throw Error('کد بزرگ است؛ متن بدون تغییر باقی ماند');let language=selected==='auto'?await detectCode(src):selected,out=src;
  if(language==='json')out=formatJSON(src);
  else if(language==='javascript'){const parser=await acornLoad(),before=jsSignature(parser,src),beautify=await jsBeautify();out=beautify(src,fmtOptions);if(before!==jsSignature(parser,out))throw Error('قالب‌بندی ممکن است ساختار JavaScript را تغییر دهد')}
  else if(language==='css'){const parser=await cssTree(),before=cssSignature(parser,src),beautify=await cssBeautify();out=beautify(src,fmtOptions);if(before!==cssSignature(parser,out))throw Error('قالب‌بندی ممکن است ساختار CSS را تغییر دهد')}
  else if(language==='markup'){const before=htmlSignature(src);await jsBeautify();await cssBeautify();const beautify=await htmlBeautify();out=beautify(src,{...fmtOptions,wrap_attributes:'preserve',content_unformatted:['pre','textarea','script','style'],unformatted:['a','span','b','i','strong','em','code']});if(before!==htmlSignature(out))throw Error('قالب‌بندی ممکن است محتوای HTML را تغییر دهد')}
  else if(language==='sql'){const before=sqlSignature(src),formatter=await sqlLoad();out=formatter.format(src,{language:'sql',tabWidth:2,keywordCase:'preserve',dataTypeCase:'preserve',functionCase:'preserve'});if(before!==sqlSignature(out))throw Error('قالب‌بندی ممکن است توکن‌های SQL را تغییر دهد')}
  else throw Error(language==='bash'?'مرتب‌ساز امن Bash/cURL فعال نیست؛ متن اصلی محفوظ است':language==='python'?'مرتب‌ساز امن Python فعال نیست؛ متن اصلی محفوظ است':'زبان کد با اطمینان تشخیص داده نشد؛ متن اصلی محفوظ است');
  if(typeof out!=='string'||out.length>FORMAT_LIMIT*4)throw Error('خروجی مرتب‌سازی نامعتبر است');return {language,code:out}
 }
 function config(s){class SimbaQuote extends window.Quote{constructor(args){super(args);this.simReadOnly=args.readOnly}render(){const el=super.render(),cap=el.querySelector('.cdx-quote__caption');if(cap){cap.dir='auto';if(this.simReadOnly&&!text(cap.innerHTML).trim())cap.hidden=true}return el}}class SimbaCode extends window.CodeTool{
  constructor(args){super(args);this.simReadOnly=args.readOnly;this.simBlock=args.block;const d=args.data||{};this.meta={language:Object.hasOwn(CODE_NAMES,d.language)?d.language:'auto',wordWrap:!!d.wordWrap,minimized:!!d.minimized,highlighted:!!d.highlighted,userToggled:!!d.userToggled};this.compat=d.compat}
  render(){const el=super.render(),bar=document.createElement('div');bar.className='native-code-tools';const t=el.querySelector('textarea');if(!t)return el;t.placeholder='کد را وارد کنید…';t.setAttribute('aria-label','متن کد');
   const shell=document.createElement('div');shell.className='native-code-shell';const nums=document.createElement('pre');nums.className='native-code-lines';nums.setAttribute('aria-hidden','true');t.before(shell);shell.append(nums,t);t.dir='ltr';t.wrap=this.meta.wordWrap?'soft':'off';t.style.whiteSpace=this.meta.wordWrap?'pre-wrap':'pre';safeStyle(t,this.compat?.original?.style);t.style.direction='ltr';
   const lines=()=>{nums.textContent=Array.from({length:Math.min(10000,t.value.split('\n').length)},(_,i)=>i+1).join('\n');nums.scrollTop=t.scrollTop};lines();t.addEventListener('input',lines);t.addEventListener('scroll',()=>nums.scrollTop=t.scrollTop);
   const button=(label,fn)=>{const b=document.createElement('button');b.type='button';b.className='native-code-action';b.textContent=label;b.onclick=fn;bar.append(b);return b};
   const copy=button('کپی',async()=>{try{await navigator.clipboard.writeText(t.value);copy.textContent='کپی شد'}catch{copy.textContent='کپی ناموفق'}});
   let collapsed=this.meta.minimized;shell.hidden=collapsed;const collapse=button(collapsed?'نمایش کد':'جمع‌کردن کد',()=>{collapsed=!collapsed;shell.hidden=collapsed;collapse.textContent=collapsed?'نمایش کد':'جمع‌کردن کد';if(!this.simReadOnly){this.meta.minimized=collapsed;this.meta.userToggled=true;this.simBlock.dispatchChange()}});
   if(!this.simReadOnly){
    const select=document.createElement('select');select.setAttribute('aria-label','زبان کد');for(const [v,label] of CODE_LANGUAGES)select.add(new Option(label,v));select.value=this.meta.language;bar.prepend(select);
    const indicator=document.createElement('span');indicator.className='native-code-status';indicator.setAttribute('role','status');indicator.setAttribute('aria-live','polite');let last=null,formatEpoch=0,editEpoch=0,pendingPaste=null;
    const updateLabel=()=>{format.textContent='تشخیص و مرتب‌سازی';indicator.textContent='زبان: '+CODE_NAMES[select.value]};
    select.onchange=()=>{this.meta.language=select.value;updateLabel();this.simBlock.dispatchChange()};
    const wrap=button(this.meta.wordWrap?'نمایش تک‌خطی':'شکستن خطوط',()=>{this.meta.wordWrap=!this.meta.wordWrap;t.wrap=this.meta.wordWrap?'soft':'off';t.style.whiteSpace=this.meta.wordWrap?'pre-wrap':'pre';wrap.textContent=this.meta.wordWrap?'نمایش تک‌خطی':'شکستن خطوط';this.simBlock.dispatchChange()});
    const runFormat=async(original=t.value,selected=select.value,mode='button')=>{
     const s=session;if(format.disabled&&mode!=='paste')return;const epoch=++formatEpoch,editAtStart=editEpoch;format.disabled=true;indicator.textContent='در حال تشخیص و قالب‌بندی…';const changed=()=>epoch!==formatEpoch||editAtStart!==editEpoch||t.value!==original||!t.isConnected||session!==s||select.value!==selected;
     try{
      const language=await detectCode(original);if(changed()){if(epoch===formatEpoch)indicator.textContent='کد تغییر کرد؛ متن بدون تغییر محفوظ است.';return}
      if(language==='text'){indicator.textContent='تشخیص نامطمئن؛ متن اصلی محفوظ است.';return}
      if(language==='python'||language==='bash'){this.meta.language=language;select.value=language;this.simBlock.dispatchChange();s?.change?.();updateLabel();indicator.textContent='زبان: '+CODE_NAMES[language]+' · مرتب‌ساز امن فعال نیست؛ متن اصلی محفوظ است.';return}
      const result=await formatCodeSource(original,language);if(changed()){if(epoch===formatEpoch)indicator.textContent='کد تغییر کرد؛ متن بدون تغییر محفوظ است.';return}
      // Snapshot the complete pasted text *before* applying the validated
      // output, so document undo and the local restore button keep it exact.
      if(s?.ready)await captureHistory(s);if(changed()){if(epoch===formatEpoch)indicator.textContent='کد تغییر کرد؛ متن بدون تغییر محفوظ است.';return}
      last={before:original,after:result.code,language:selected};t.value=result.code;this.meta.language=result.language;select.value=result.language;restore.hidden=result.code===original&&selected===result.language;lines();t.dispatchEvent(new Event('input',{bubbles:true}));this.simBlock.dispatchChange();s?.change?.();updateLabel();indicator.textContent=(result.code===original?'کد از قبل مرتب است · ':mode==='paste'?'خودکار مرتب شد · ':'مرتب شد · ')+CODE_NAMES[result.language]
     }catch(e){if(epoch===formatEpoch)indicator.textContent='مرتب‌سازی نشد؛ متن اصلی محفوظ است. '+(e.message||'ساختار کد را بررسی کنید.')}finally{if(epoch===formatEpoch)format.disabled=false}
    };
    const format=button('تشخیص و مرتب‌سازی',()=>runFormat());
    const restore=button('بازگردانی کد',async()=>{if(!last||t.value!==last.after||!t.isConnected)return;const s=session;if(s?.ready)await captureHistory(s);if(!last||t.value!==last.after||session!==s||!t.isConnected)return;t.value=last.before;select.value=last.language;this.meta.language=last.language;last=null;restore.hidden=true;lines();t.dispatchEvent(new Event('input',{bubbles:true}));this.simBlock.dispatchChange();s?.change?.();updateLabel();indicator.textContent='کد پیش از قالب‌بندی بازگردانده شد.'});restore.hidden=true;
    bar.append(indicator);updateLabel();if(select.value==='auto'&&t.value.trim()){const source=t.value;detectCode(source).then(kind=>{if(kind!=='text'&&t.isConnected&&t.value===source&&select.value==='auto')indicator.textContent='تشخیص زبان: '+CODE_NAMES[kind]+' · متن بدون تغییر محفوظ است.'})}t.addEventListener('input',()=>{editEpoch++;if(last&&t.value!==last.after)restore.hidden=true});
    const isWhole=()=>t.value.length===0||(t.selectionStart===0&&t.selectionEnd===t.value.length);
    const normalizePaste=s=>String(s??'').replace(/\r\n?/g,'\n');
    const getClipboard=e=>{try{const dt=e.clipboardData||e.dataTransfer;if(dt){const text=dt.getData('text/plain');if(typeof text==='string'&&text.length)return normalizePaste(text)}}catch{}return null};
    const trackPaste=(expected,fromBefore=false)=>{if(!isWhole()){pendingPaste=null;return null}const ticket={expected,selected:select.value,fromBefore,expires:performance.now()+1500};pendingPaste=ticket;return ticket};
    const completePaste=(ticket,inputType)=>{
     if(!ticket||pendingPaste!==ticket)return;
     pendingPaste=null;
     if(performance.now()>ticket.expires||!t.isConnected||select.value!==ticket.selected||!t.value.trim())return;
     const pasted=t.value;
     if(ticket.expected!==null){if(pasted!==ticket.expected)return}
     else if(inputType!=='insertFromPaste')return;
     const when=editEpoch;setTimeout(()=>{if(!t.isConnected||t.value!==pasted||editEpoch!==when||select.value!==ticket.selected)return;runFormat(pasted,ticket.selected,'paste')},0)
    };
    codePasteTargets.set(t,{
     paste(e){
      if(!isWhole()){pendingPaste=null;return}
      const ticket=trackPaste(getClipboard(e));if(!ticket)return;
      // Some browsers omit beforeinput/input for synthetic or custom paste.
      // Fallback still requires clipboard text to exactly match final value.
      if(ticket.expected!==null)setTimeout(()=>{if(pendingPaste===ticket&&t.value===ticket.expected)completePaste(ticket,'paste-fallback');else if(pendingPaste===ticket)pendingPaste=null},0)
     },
     beforeinput(e){
      if(e.inputType!=='insertFromPaste'){pendingPaste=null;return}
      if(!isWhole()){pendingPaste=null;return}
      if(!pendingPaste)trackPaste(getClipboard(e)??(typeof e.data==='string'&&e.data.length?normalizePaste(e.data):null),true)
     },
     input(e){
      const ticket=pendingPaste;if(!ticket)return;
      if(e.inputType&&e.inputType!=='insertFromPaste'){pendingPaste=null;return}
      // Do not observe a partially inserted value before the input event
      // reaches CodeTool and increments its editing epoch.
      setTimeout(()=>completePaste(ticket,e.inputType||''),0)
     }
    })
   }else{const label=document.createElement('small');label.textContent=CODE_NAMES[this.meta.language]||'متن';bar.prepend(label);if(this.meta.language==='auto'&&t.value.trim()){const source=t.value;detectCode(source).then(kind=>{if(kind!=='text'&&t.isConnected&&t.value===source)label.textContent=CODE_NAMES[kind]+' · تشخیص'})}}
   el.prepend(bar);return el
  }
  async save(el){return {...await super.save(el),...this.meta}}
 }class SimbaTable extends window.Table{constructor(args){super(args);this.legacyFormat=args.data?.legacyFormat}render(){const el=super.render();if(this.legacyFormat?.tableBanded!==false&&this.legacyFormat)el.classList.add('native-table-banded');return el}}const tools={simbaFormat:{class:SimbaInlineFormat},header:{class:window.Header,inlineToolbar:true,config:{levels:[1,2,3,4,5,6],defaultLevel:2}},list:{class:window.EditorjsList,inlineToolbar:true,config:{defaultStyle:'unordered',maxLevel:4}},checklist:{class:window.Checklist,inlineToolbar:true},quote:{class:SimbaQuote,inlineToolbar:true,config:{quotePlaceholder:'نقل‌قول',captionPlaceholder:'نویسنده (اختیاری)'}},code:SimbaCode,table:{class:SimbaTable,inlineToolbar:true,config:{rows:2,cols:2,maxRows:50,maxCols:15}},delimiter:window.Delimiter,attachment:Attachment,legacyReference:LegacyReference};if(window.SimbaDocEmbedTool)tools.embeddedSheet={class:window.SimbaDocEmbedTool,config:{docId:s.id}};return tools}
 const clone=o=>JSON.parse(JSON.stringify(o));
 function safeStyle(el,raw){const parsed=document.createElement('span').style;parsed.cssText=String(raw||'');const keys=['font-family','font-size','color','background-color','font-weight','font-style','text-decoration','text-align','border','border-top','border-bottom','border-left','border-right','padding','width'];for(const k of keys){const v=parsed.getPropertyValue(k);if(v&&!/(url\s*\(|expression\s*\(|javascript:|@import)/i.test(v))el.style.setProperty(k,v)}if(el.style.fontSize&&parseFloat(el.style.fontSize)>72)el.style.fontSize='72px';el.style.maxWidth='100%'}
 function legacyMarkup(value){const t=document.createElement('template');t.innerHTML=String(value??'');const out=document.createElement('div'),tags=new Set(['B','STRONG','I','EM','U','S','STRIKE','MARK','CODE','BR','A','SPAN','DIV','P','LI','UL','OL','FONT','SUB','SUP']);
  function copy(n,parent){if(n.nodeType===3){parent.append(document.createTextNode(n.textContent));return}if(n.nodeType!==1||['SCRIPT','STYLE','SVG','MATH','IFRAME','OBJECT','EMBED','FORM','INPUT','IMG','VIDEO','AUDIO'].includes(n.tagName))return;let p=parent;if(tags.has(n.tagName)){p=document.createElement(n.tagName==='FONT'?'span':n.tagName.toLowerCase());safeStyle(p,n.getAttribute('style'));if(n.tagName==='A'){const href=n.getAttribute('href')||'';if(/^(https?:\/\/|mailto:)/i.test(href)){p.href=href;p.rel='noopener noreferrer';p.target='_blank'}}if(n.tagName==='FONT'){p.style.fontFamily=n.getAttribute('face')||'';p.style.color=n.getAttribute('color')||''}parent.append(p)}for(const c of n.childNodes)copy(c,p)}for(const c of t.content.childNodes)copy(c,out);return out;
 }
 const palettes={
  blue:['#4472c4','#d9e2f3','#f5f8fc','#20344f'],green:['#548235','#d4e5c4','#f5f9f1','#294322'],teal:['#287c83','#d9ecec','#f0f8f8','#204347'],orange:['#c55a11','#fce4d6','#fff6ef','#63361d'],purple:['#8064a2','#e4dfee','#f7f4fb','#44315d'],red:['#a94450','#f2dce0','#fcf2f3','#5c2830'],slate:['#52647a','#dfe6ed','#f0f3f7','#28394c'],navy:['#203864','#cfd9e8','#eaf0f8','#20344f'],gold:['#997316','#f5e7bd','#fbf6e7','#58461c'],
  'dark-blue':['#213a5d','#263c54','#1c3047','#dce6f3'],'dark-green':['#245346','#253f38','#1c332d','#dcece5'],'dark-slate':['#384353','#2d3643','#222c39','#e0e7f0'],ice:['#d6e5f5','#e7eff8','#f4f7fb','#304c6b'],mint:['#cce7dd','#e2f0e9','#f3f8f5','#305b49'],peach:['#f4d6bf','#f8e7d9','#fcf5ef','#6b4630'],lavender:['#dfd7ef','#ece7f5','#f7f4fb','#514269'],rose:['#edcdd7','#f5e2e8','#fcf4f7','#72404f'],sand:['#e7dcbf','#f0e9d8','#faf7ef','#675634'],sky:['#c9e8f1','#dff1f7','#f0f8fb','#305968'],sage:['#d5dfcc','#e6ecdf','#f4f7ef','#46573c'],ocean:['#146b8c','#d7eaf0','#eff7fa','#204c60'],emerald:['#16765c','#d3eadf','#edf7f2','#245242'],indigo:['#4c51a5','#dfdff3','#f2f2fa','#373a6b'],plum:['#82466c','#ebdbe6','#f8f0f5','#58354a'],copper:['#a95c36','#f0dfd4','#fbf3ed','#623e29'],olive:['#727b2e','#e6e9ce','#f5f7e8','#4a5125'],wine:['#893b4d','#efd9df','#faf0f3','#60303b'],graphite:['#414b58','#dce2e9','#eff2f6','#303c4d'],'dark-teal':['#205c64','#243c43','#192f36','#d8ebee'],'dark-purple':['#51416b','#383147','#292337','#e8e0f4'],'dark-rose':['#673a4a','#432e3a','#32222d','#f0dfe6'],'dark-gold':['#69532b','#403a2b','#302b21','#f0e5c8']};
 function legacyTable(raw){const wrap=document.createElement('div');wrap.className='legacy-table-preview';const table=document.createElement('table'),body=document.createElement('tbody');table.append(body);wrap.append(table);const rows=Array.isArray(raw.rows)?raw.rows:[],header=raw.tableHeader!==false,banded=raw.tableBanded!==false,palette=palettes[raw.tableStyle];table.dir='rtl';const border=raw.tableBorder||'grid';
  for(let i=0;i<Math.min(rows.length,100);i++){const row=rows[i];if(!Array.isArray(row))continue;const tr=document.createElement('tr');for(let j=0;j<Math.min(row.length,20);j++){const th=header&&i===0,cell=document.createElement(th?'th':'td');cell.dir=raw.tableLatin===true?'ltr':'auto';cell.append(legacyMarkup(row[j]));if(raw.tableFirstColumn&&j===0||raw.tableTotalRow&&i===rows.length-1)cell.style.fontWeight='700';cell.style.padding=raw.tableDensity==='compact'?'.25rem .4rem':raw.tableDensity==='spacious'?'.8rem .7rem':'.45rem .5rem';if(palette){cell.style.backgroundColor=th?palette[0]:banded&&i%2?palette[1]:palette[2];cell.style.color=th?(raw.tableStyle.startsWith('dark-')||!['ice','mint','peach','lavender','rose','sand','sky','sage'].includes(raw.tableStyle)?'#fff':'#24364b'):palette[3]}else if(banded&&i%2)cell.style.backgroundColor='var(--bg)';
   if(border==='none')cell.style.border='0';else if(border==='horizontal')cell.style.borderInline='0';else if(border==='vertical')cell.style.borderBlock='0';else if(border==='header'){cell.style.border='0';if(th)cell.style.borderBottom='2px solid var(--line)'}else if(border==='outer'){cell.style.border='0';table.style.border='1px solid var(--line)'}else if(['dotted','dashed','double'].includes(border))cell.style.borderStyle=border;else if(border==='thick')cell.style.borderWidth='2px';
   safeStyle(cell,raw.rowsStyle?.[i]?.[j]);tr.append(cell)}body.append(tr)}
  if(rows.length>100||rows.some(r=>Array.isArray(r)&&r.length>20)){const p=document.createElement('p');p.className='muted';p.textContent='بخشی از جدول در پیش‌نمایش آمده است؛ تمام سطرها و ستون‌ها در نسخهٔ اصلی و خروجی JSON محفوظ‌اند.';wrap.prepend(p)}return wrap;
 }
 class LegacyReference{
  static get isReadOnlySupported(){return true}
  constructor({data,readOnly,api,block}){this.data=clone(data||{});this.readOnly=readOnly;this.api=api;this.block=block}
  render(){if(this.data.version===1&&this.data.original&&typeof this.block?.id==='string'&&session?.referenceById&&!session.referenceById.has(this.block.id))session.referenceById.set(this.block.id,clone(this.data));const root=document.createElement('section');root.className='native-legacy-reference';const raw=this.data.original||{},head=document.createElement('div');head.className='native-legacy-note';head.textContent='نسخهٔ سازگار · قالب اصلی محفوظ است';root.append(head);
   const detail=document.createElement('div');detail.className='native-legacy-view';
   if(raw.type==='table')detail.append(legacyTable(raw));else if(['title','paragraph','list'].includes(raw.type)){const p=legacyMarkup(raw.text);safeStyle(p,raw.style);if(raw.type==='title')p.classList.add('native-legacy-heading');detail.append(p)}
   else if(raw.type==='code'){const pre=document.createElement('pre');pre.dir='ltr';pre.textContent=String(raw.code||'');safeStyle(pre,raw.style);detail.append(pre)}
   else{const p=document.createElement('p');p.dir='auto';p.textContent=String(this.data.preview||raw.name||raw.alt||raw.type||'بلوک قدیمی');detail.append(p);if(['image','file'].includes(raw.type)){const note=document.createElement('small');note.textContent='پیوست اصلی به‌صورت خام محفوظ است؛ پیوند خارجی بارگیری نمی‌شود.';detail.append(note)}}
   root.append(detail);
   if(!this.readOnly&&this.data.suggestion){const button=document.createElement('button');button.type='button';button.className='native-legacy-convert';button.textContent='تبدیل به بلوک ساده قابل ویرایش';button.onclick=()=>{
    if(!window.confirm('قالب ویرایشی ساده‌تر ممکن است برخی تنظیمات نمایشی را تغییر دهد. اصل بلوک در تاریخچه و اطلاعات سازگاری محفوظ می‌ماند. تبدیل شود؟'))return;
    const i=this.api.blocks.getBlockIndex(this.block.id);if(i<0)return;const d=clone(this.data.suggestion),compat={version:1,original:clone(raw)};
    try{d.data.compat=compat;this.api.blocks.insert(d.type,d.data,undefined,i,true);const inserted=this.api.blocks.getBlockByIndex(i);if(!inserted||inserted.id===this.block.id)throw Error('insert');session?.compatById?.set(inserted.id,clone(compat));if(d.data.legacyFormat)session?.tableFormatById?.set(inserted.id,clone(d.data.legacyFormat));const oldIndex=this.api.blocks.getBlockIndex(this.block.id);if(oldIndex<0)throw Error('missing');this.api.blocks.delete(oldIndex);session?.change?.()}catch{button.textContent='تبدیل انجام نشد؛ اصل بلوک را بررسی کنید.'}
   };root.append(button)}return root;
  }
  save(){return clone(this.data)}
 }
 async function collect(s){const data=await s.editor.save();for(const b of data.blocks){if(b.type==='legacyReference'){const original=s.referenceById.get(b.id);if(!original)throw Error('شناسهٔ بلوک سازگار مشخص نیست؛ برای حفاظت از نسخهٔ اصلی ذخیره متوقف شد.');b.data=clone(original)}else if(s.compatById.has(b.id)){b.data={...b.data,compat:clone(s.compatById.get(b.id))}}if(b.type==='table'&&s.tableFormatById.has(b.id)){b.data.legacyFormat={...clone(s.tableFormatById.get(b.id)),tableHeader:!!b.data.withHeadings}}}return data}
 const i18n={direction:'rtl',messages:{ui:{blockTunes:{toggler:{'Click to tune':'تنظیم بلوک','or drag to move':'یا بکشید برای جابه‌جایی'}},toolbar:{toolbox:{Add:'افزودن بلوک'}},popover:{Filter:'جست‌وجوی نوع بلوک','Nothing found':'نتیجه‌ای نیست'},inlineToolbar:{converter:{'Convert to':'تبدیل به'}}},toolNames:{Text:'متن',Heading:'تیتر',List:'فهرست','Unordered List':'فهرست نشانه‌دار','Ordered List':'فهرست شماره‌دار',Checklist:'چک‌لیست',Quote:'نقل‌قول',Code:'کد',Table:'جدول',Delimiter:'خط جداکننده',Attachment:'پیوست',Bold:'پررنگ',Italic:'مورب',Link:'پیوند'},blockTunes:{delete:{Delete:'حذف'},moveUp:{'Move up':'انتقال بالا'},moveDown:{'Move down':'انتقال پایین'}}}};
 const url=id=>'/native-doc?id='+encodeURIComponent(id);function status(s,t,error=false){const el=s.host.parentElement?.querySelector('.native-doc-status');if(el){el.textContent=t;el.classList.toggle('error',error)}}

 // Live changes are saved block revisions, not shared keystrokes or a CRDT.
 // No poll while hidden, no overlapping fetch, and no block transfer if unchanged.
 function liveKey(st){return JSON.stringify([st.rev,st.legacy_rev,st.base,st.body_sha,!!st.conflict,st.source])}
 function liveCurrent(s){return session===s&&s.host.isConnected&&s.ready&&!document.hidden}
 function liveClean(s){return liveCurrent(s)&&!s.dirty&&!s.saveQueued&&!s.pendingConflict&&!s.resolving&&!s.mergeConflict&&!s.saveBlocked&&!s.historyBusy&&!s.historyApplying&&!s.manualBusy&&!s.liveApplying&&!s.composing&&!s.liveFileReads}
 function liveNotice(s,msg,error=false){if(s.liveNotice===msg)return;s.liveNotice=msg;status(s,msg,error)}
 function stopLive(s){clearTimeout(s.liveTimer);s.liveTimer=0;s.liveAbort?.abort()}
 function scheduleLive(s,delay){clearTimeout(s.liveTimer);s.liveTimer=0;if(!liveCurrent(s)||s.liveAbort||s.liveStopped)return;
  s.liveTimer=setTimeout(()=>pollLive(s),delay??Math.min(30000,3000*2**(s.liveFailures||0)))
 }
 async function liveFetch(s,path,signal){const r=await fetch(path+'?id='+encodeURIComponent(s.id),{signal,cache:'no-store'});if(!r.ok){const e=Error('status '+r.status);e.http=r.status;throw e}return r.json()}
 async function pollLive(s){
  s.liveTimer=0;if(!liveCurrent(s)||s.liveAbort||s.liveStopped)return;
  const abort=new AbortController();s.liveAbort=abort;const old=s.state,epoch=s.liveEpoch||0,key=liveKey(old);
  const alive=()=>!abort.signal.aborted&&liveCurrent(s)&&liveKey(s.state)===key;
  const safe=()=>alive()&&liveClean(s)&&(s.liveEpoch||0)===epoch;
  try{
   const head=await liveFetch(s,'/native-doc-meta',abort.signal);
   if(!alive())return;s.liveFailures=0;
   if(head.conflict||head.source==='legacy'){if(liveKey(head)!==key)liveNotice(s,'نسخهٔ دیگری از سند نیاز به بررسی دارد؛ پیش‌نویس شما محفوظ است.',true);return}
   if(liveKey(head)===key){s.liveNotice='';return}
   if(!safe()){if(!s.historyBusy&&!s.liveApplying)liveNotice(s,'تغییر همکار ثبت شد؛ تا پایان ذخیره، پیش‌نویس شما محفوظ است.');return}
   const incoming=await liveFetch(s,'/native-doc',abort.signal);
   if(!alive()||liveKey(incoming)!==liveKey(head))return;
   if(incoming.conflict||incoming.source==='legacy')return;
   if(!safe()){liveNotice(s,'تغییر همکار ثبت شد؛ تا پایان ذخیره، پیش‌نویس شما محفوظ است.');return}
   // Synchronous interaction lock before the first await: title is outside host.
   const focused=document.activeElement,wasTitle=focused===s.title,sel=wasTitle?[s.title.selectionStart,s.title.selectionEnd]:null;
   const sourceBlock=focused?.closest?.('.ce-block[data-id]')?.dataset.id||null;
   s.liveApplying=true;s.host.inert=true;if(s.title)s.title.disabled=true;
   const priorFingerprint=s.fingerprint,priorHistory=s.history,priorIndex=s.historyIndex,priorBytes=s.historyBytes,priorLimited=s.historyLimited;
   let beforeBlocks=null,rendering=false,changed=false;
   try{
    if(s.editing){
     beforeBlocks=(await collect(s)).blocks;
     // Last line of defense for delayed Editor.js change dispatch: never discard
     // content that differs from the persisted local fingerprint, even if dirty=false.
     if(JSON.stringify(beforeBlocks)!==priorFingerprint||snapshotTitle(s)!==old.title){changed=true;return}
    }else beforeBlocks=initialBlocks(old);
    if(!alive()||s.dirty||s.saveQueued||(s.liveEpoch||0)!==epoch)return;
    const blocks=initialBlocks(incoming);rendering=true;s.state=incoming;
    await startEditor(s,blocks);
    if(session!==s||!s.host.isConnected)return;
    if(!s.ready)throw Error('remote editor unavailable');
    s.dirty=false;s.liveNotice='';status(s,'✓ آخرین تغییرات همکار نمایش داده شد');
    if(!s.editing){const title=s.host.parentElement?.querySelector('.doc-native-head h1');if(title)title.textContent=incoming.title}
   }catch(e){
    if(session!==s||!s.host.isConnected)return;
    if(rendering){s.state=old;s.history=priorHistory;s.historyIndex=priorIndex;s.historyBytes=priorBytes;s.historyLimited=priorLimited;
     try{if(beforeBlocks)await startEditor(s,beforeBlocks,s.editing?{preserveHistory:true,historyTitle:old.title,historyBase:priorFingerprint}:{})}catch{}
    }
    s.liveStopped=true;status(s,'نمایش نسخهٔ تازه انجام نشد؛ نسخهٔ سرور محفوظ است. صفحه را تازه کنید.',true);
   }finally{
    s.liveApplying=false;if(session===s&&s.host.isConnected){s.host.inert=false;if(s.title)s.title.disabled=false;
     if(changed)s.change();
     if(wasTitle&&s.title){s.title.focus({preventScroll:true});try{s.title.setSelectionRange(...sel)}catch{}}
     else if(sourceBlock&&s.editing){const block=s.editor?.blocks?.getById?.(sourceBlock)?.holder;if(block){const input=block.querySelector('[contenteditable=true],textarea,input');input?.focus({preventScroll:true})}}
    }
   }
  }catch(e){
   if(abort.signal.aborted||session!==s)return;
   if([401,403,404].includes(e.http)){s.liveStopped=true;liveNotice(s,'دسترسی به دریافت نسخهٔ تازه برقرار نیست؛ پیش‌نویس شما محفوظ است.',true);return}
   s.liveFailures=Math.min(4,(s.liveFailures||0)+1);
  }finally{if(s.liveAbort===abort){s.liveAbort=null;scheduleLive(s)}}
 }
 document.addEventListener('visibilitychange',()=>{const s=session;if(!s)return;if(document.hidden){stopLive(s)}else{scheduleLive(s,0)}});
 function discard(s){s.toolboxGridCleanup?.();s.toolboxGridCleanup=null;s.blockGestureCleanup?.();s.blockGestureCleanup=null;s.relationCleanup?.();s.relationCleanup=null;stopLive(s);s.host.removeEventListener('beforeinput',s.liveInput,true);s.host.removeEventListener('input',s.liveInput,true);s.host.removeEventListener('change',s.liveInput,true);s.host.removeEventListener('compositionstart',s.liveComposeStart,true);s.host.removeEventListener('compositionend',s.liveComposeEnd,true);s.title?.removeEventListener('compositionstart',s.liveComposeStart,true);s.title?.removeEventListener('compositionend',s.liveComposeEnd,true);clearTimeout(s.timer);clearTimeout(s.historyTimer);s.history=[];s.historyIndex=-1;s.historyBytes=0;try{s.mentionCleanup?.()}catch{}s.title?.removeEventListener('input',s.change);try{s.editor?.destroy()}catch{}if(session===s)session=null}
 async function get(id,editing){for(let i=0;i<6;i++){const r=await fetch(url(id));if(r.ok)return r.json();if(r.status===404&&editing&&i<5){await new Promise(resolve=>setTimeout(resolve,450));continue}throw Error(r.status===403?'دسترسی به سند ندارید.':'بارگذاری سند انجام نشد.')}}
 const HISTORY_COUNT=30,HISTORY_MEMORY=24*1024*1024;
 const snapshotTitle=s=>(s.title?.value??s.state.title).trim()||'سند بدون عنوان';
 function historyButtons(s){if(!s.historyTools)return;const busy=!!(s.historyBusy||s.historyApplying||s.resolving||s.mergeConflict||!s.ready);s.historyUndo.disabled=busy||(!(s.historyIndex>0)&&!s.historyPending);s.historyRedo.disabled=busy||s.historyPending||s.historyIndex>=s.history.length-1;s.historySave.disabled=busy||!!s.manualBusy||!!s.saveBlocked;
  s.historyInfo.textContent=s.historyLimited?'حافظهٔ بازگشت این سند محدود است؛ نسخه‌های ذخیره‌شده در تاریخچهٔ سند محفوظ‌اند.':'بازگشت محلی تا ۳۰ نسخهٔ اخیر';
 }
 function recordHistory(s,blocks,title){
  if(!s.editing||s.historyApplying||s.mergeConflict)return;s.historyPending=false;
  const snap=JSON.stringify({title,blocks}),cost=snap.length*2;
  if(cost>HISTORY_MEMORY){s.history=[];s.historyIndex=-1;s.historyBytes=0;s.historyLimited=true;historyButtons(s);return}
  if(s.history[s.historyIndex]?.json===snap){historyButtons(s);return}
  const keep=s.history.slice(0,s.historyIndex+1);keep.push({json:snap,bytes:cost});let size=keep.reduce((n,x)=>n+x.bytes,0),limited=false;
  while(keep.length>HISTORY_COUNT||size>HISTORY_MEMORY){size-=keep.shift().bytes;limited=true}
  s.history=keep;s.historyIndex=keep.length-1;s.historyBytes=size;s.historyLimited=limited;historyButtons(s)
 }
 function captureHistory(s){
  clearTimeout(s.historyTimer);const job=async()=>{if(session!==s||!s.editing||!s.ready||s.pendingConflict||s.mergeConflict||s.historyApplying)return false;
   try{const data=await collect(s);if(session!==s||s.historyApplying)return false;recordHistory(s,data.blocks,snapshotTitle(s));return true}catch(e){status(s,'ثبت پیش‌نویس بازگشت ناموفق بود. '+e.message,true);return false}};
  s.historyQueue=s.historyQueue.catch(()=>{}).then(job);return s.historyQueue
 }
 function resetHistory(s,blocks,title){
  clearTimeout(s.historyTimer);s.history=[];s.historyIndex=-1;s.historyBytes=0;s.historyLimited=false;s.historyPending=false;s.historyQueue=Promise.resolve();
  recordHistory(s,blocks,title)
 }
 async function draftCall(s,op,extra={}){const r=await fetch('/doc-draft-action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({doc:s.id,op,...extra})});if(!r.ok)throw Error('پیش‌نویس در دسترس نیست یا عملیات ناموفق بود.');return r.json()}
 async function reviewDrafts(s){
  if(session!==s||!s.editing||!s.ready||s.historyApplying||s.liveApplying||s.manualBusy||s.resolving)return;
  const dialog=document.createElement('dialog');dialog.className='native-draft-dialog';dialog.setAttribute('aria-labelledby','native-draft-heading');
  const top=document.createElement('header'),h=document.createElement('h3'),close=document.createElement('button'),body=document.createElement('div'),note=document.createElement('div'),opener=document.activeElement;
  h.id='native-draft-heading';h.textContent='پیش‌نویس‌های شخصی سند';body.className='native-draft-body';close.type='button';close.className='native-draft-icon native-draft-close';close.title='بستن';close.setAttribute('aria-label','بستن');close.innerHTML=(window.SimbaIcons?.render('x')||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>');close.onclick=()=>dialog.close();top.append(h,close);note.className='native-draft-note';note.setAttribute('role','status');note.setAttribute('aria-live','polite');dialog.append(top,note,body);document.body.append(dialog);dialog.addEventListener('close',()=>{dialog.remove();if(opener?.isConnected)requestAnimationFrame(()=>opener.isConnected&&opener.focus({preventScroll:true}))},{once:true});dialog.showModal();
  const element=(tag,txt,cls)=>{const a=document.createElement(tag);if(txt!==undefined)a.textContent=txt;if(cls)a.className=cls;return a};
  const action=(txt,fn,cls='',glyph='')=>{const b=element('button',txt,cls);b.type='button';if(glyph==='trash'){b.title=txt;b.setAttribute('aria-label',txt);b.innerHTML=(window.SimbaIcons?.render('trash-2')||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M10 10v7m4-7v7"/></svg>')}b.onclick=async()=>{b.disabled=true;note.textContent='';try{await fn()}catch(er){note.textContent=er?.message||'عملیات ناموفق بود.'}finally{b.disabled=false}};return b};
  const active=()=>session===s&&dialog.open;
  async function list(){
   dialog.classList.remove('native-draft-review');body.replaceChildren(element('p','در حال بارگذاری…','native-draft-empty'));const r=await liveFetch(s,'/doc-drafts');if(!active())return;
   const toolbar=element('div',undefined,'native-draft-toolbar'),count=element('small',Number(r.rows?.length||0).toLocaleString('fa-IR')+' پیش‌نویس');
   toolbar.append(count,action('ذخیرهٔ پیش‌نویس فعلی',async()=>{if(!active())return;clearTimeout(s.timer);await s.saving.catch(()=>{});const data=await collect(s),t=s.title?.value.trim()||'سند بدون عنوان';const held=await draftCall(s,'stash',{rev:s.state.rev,base:s.state.base,title:t,plain:plain(data.blocks),blocks:data.blocks});if(!held.draft_saved)throw Error('ظرفیت پیش‌نویس پر است؛ تغییرات محلی حفظ شده‌اند.');await list()},'native-draft-primary'));body.replaceChildren(toolbar);
   if(!r.rows?.length){body.append(element('p','پیش‌نویس ذخیره‌شده‌ای برای این سند ندارید.','native-draft-empty'));return}
   const rows=element('div',undefined,'native-draft-list');body.append(rows);
   for(const d of r.rows){
    const box=element('section',undefined,'native-draft-item'),meta=element('div',undefined,'native-draft-meta'),title=element('strong',d.title||'سند بدون عنوان'),actions=element('div',undefined,'native-draft-actions');
    title.dir='auto';meta.append(title,element('small',new Date(d.created*1000).toLocaleString('fa-IR')+' · '+Math.ceil(d.bytes/1024).toLocaleString('fa-IR')+' کیلوبایت'));
    const remove=action('حذف پیش‌نویس',async()=>{const existing=box.querySelector('.native-draft-confirm');if(existing){existing.querySelector('button')?.focus();return}for(const old of rows.querySelectorAll('.native-draft-confirm'))old.remove();const confirm=element('div',undefined,'native-draft-confirm');confirm.setAttribute('role','group');confirm.setAttribute('aria-label','تأیید حذف پیش‌نویس');const message=element('p','فقط این پیش‌نویس حذف می‌شود؛ سند اصلی تغییر نمی‌کند.'),buttons=element('div',undefined,'native-draft-confirm-actions');const cancel=action('انصراف',async()=>{confirm.remove();remove.focus({preventScroll:true})},'native-draft-secondary');const yes=action('تأیید حذف',async()=>{if(!active())return;await draftCall(s,'discard',{id:d.id,confirm:true});await list()},'native-draft-danger');buttons.append(cancel,yes);confirm.append(message,buttons);box.append(confirm);requestAnimationFrame(()=>cancel.focus({preventScroll:true}))},'native-draft-icon native-draft-delete','trash');
    actions.append(action('مقایسه و بازیابی',()=>view(d.id),'native-draft-secondary'),remove);box.append(meta,actions);rows.append(box)
   }
  }
  const blockText=b=>{if(!b)return '— (بلوک موجود نیست)';let x='';try{x=plain([b])}catch{x=String(b.type||'بلوک')}return (b.data?.compat||b.type==='legacyReference'?'[دادهٔ اصلی سازگار محفوظ است]\n':'')+(b.data?.legacyFormat?'[قالب جدول محفوظ است]\n':'')+x.slice(0,2000)+(x.length>2000?'…':'')};
  async function view(id){const [draft,fresh]=await Promise.all([draftCall(s,'view',{id}),liveFetch(s,'/native-doc')]);if(!active())return;dialog.classList.add('native-draft-review');body.replaceChildren(action('بازگشت به فهرست',list,'native-draft-back'));body.append(element('p','نسخهٔ فعلی سمت راست است. پیش‌نویس فقط برای بلوک‌های انتخابی اعمال می‌شود؛ ذخیره جداگانه لازم است. بلوک افزوده‌شده در انتهای سند قرار می‌گیرد.'));
   if(fresh.source!=='native'||fresh.conflict||!Array.isArray(fresh.blocks)||!Array.isArray(draft.blocks)){body.append(element('p','ابتدا تعارض نسخهٔ اصلی یا انتقال سند قدیمی را برطرف کنید. پیش‌نویس همچنان محفوظ است.'),element('pre',draft.plain.slice(0,20000)));return}
   const good=bs=>bs.every(b=>typeof b.id==='string'&&b.id)&&new Set(bs.map(b=>b.id)).size===bs.length;
   if(!good(fresh.blocks)||!good(draft.blocks)){body.append(element('p','شناسهٔ یکی از بلوک‌ها پایدار نیست؛ جایگزینی خودکار مجاز نیست.'),element('pre',draft.plain.slice(0,20000)));return}
   const title=element('label','عنوان: '),titlePick=element('select');for(const [v,t] of [['current',fresh.title],['draft',draft.title]]){const o=element('option',t);o.value=v;titlePick.append(o)}title.append(titlePick);body.append(title);
   const cm=new Map(fresh.blocks.map(b=>[b.id,b])),dm=new Map(draft.blocks.map(b=>[b.id,b])),picks=new Map();let changed=0;
   for(const bid of new Set([...cm.keys(),...dm.keys()])){const c=cm.get(bid),x=dm.get(bid);if(JSON.stringify(c)===JSON.stringify(x))continue;changed++;const row=element('section',undefined,'native-draft-compare'),left=element('div'),right=element('div'),select=element('select');left.append(element('small','نسخهٔ فعلی'),element('pre',blockText(c)));right.append(element('small','پیش‌نویس من'),element('pre',blockText(x)));for(const [v,t] of [['current','حفظ نسخهٔ فعلی'],['draft',x?c?'انتخاب پیش‌نویس':'افزودن بلوک پیش‌نویس':'حذف بلوک فعلی']]){const o=element('option',t);o.value=v;select.append(o)}picks.set(bid,select);row.append(left,right,select);body.append(row)}
   if(!changed)body.append(element('p','محتوای بلوک‌ها یکسان است؛ فقط عنوان قابل انتخاب است.'));
   body.append(action('انتقال انتخاب‌ها به ویرایشگر (بدون ذخیره)',async()=>{if(!active())return;clearTimeout(s.timer);await s.saving.catch(()=>{});if(!active())return;
    if(s.dirty){const local=await collect(s),t=s.title?.value.trim()||'سند بدون عنوان';const held=await draftCall(s,'stash',{rev:s.state.rev,base:s.state.base,title:t,plain:plain(local.blocks),blocks:local.blocks});if(!held.draft_saved)throw Error('فضای پیش‌نویس کافی نیست. ابتدا یکی از پیش‌نویس‌های قبلی را حذف کنید؛ تغییرات فعلی حفظ شده‌اند.')}
    const now=await liveFetch(s,'/native-doc');if(!active())return;if(liveKey(now)!==liveKey(fresh))throw Error('نسخهٔ فعلی تغییر کرد؛ دوباره مقایسه را باز کنید.');
    const merged=[];for(const b of fresh.blocks){const select=picks.get(b.id);if(select?.value==='draft'){if(dm.has(b.id))merged.push(clone(dm.get(b.id)))}else merged.push(clone(b))}
    for(const b of draft.blocks)if(!cm.has(b.id)&&picks.get(b.id)?.value==='draft')merged.push(clone(b));
    const selectedTitle=titlePick.value==='draft'?draft.title:fresh.title;
    s.mergeConflict=false;s.saveBlocked=false;s.pendingConflict=false;s.recoveryPending=true;s.dirty=true;s.state=now;s.retryOnReconnect=false;dialog.close();await startEditor(s,merged);if(session!==s)return;clearTimeout(s.timer);s.fingerprint=JSON.stringify(now.blocks);if(s.title)s.title.value=selectedTitle;s.dirty=true;historyButtons(s);status(s,'انتخاب‌ها به ویرایشگر منتقل شدند؛ هنوز ذخیره نشده‌اند. برای ثبت، ذخیره را بزنید.')
   },'native-draft-primary'))
  }
  try{await list()}catch(e){note.textContent=e.message}
 }

 function mountHistoryTools(s){
  const bar=document.createElement('div');bar.className='native-history-tools';bar.setAttribute('role','toolbar');bar.setAttribute('aria-label','عملیات سند');
  const button=(label,shortcut,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.title=label+' ('+shortcut+')';b.setAttribute('aria-keyshortcuts',shortcut);b.onclick=fn;bar.append(b);return b};
  s.historyUndo=button('بازگشت','Control+Z',()=>travelHistory(s,-1));s.historyRedo=button('انجام دوباره','Control+Y',()=>travelHistory(s,1));
  const top=s.host.closest('.dk-document')?.querySelector('#dk-history-top');
  if(top){top.replaceChildren();for(const [b,path,label] of [[s.historyUndo,'M9 5 4 10l5 5M4 10h10a6 6 0 0 1 0 12','بازگشت (Ctrl+Z)'],[s.historyRedo,'M15 5l5 5-5 5m5-5H10a6 6 0 0 0 0 12','انجام دوباره (Ctrl+Y)']]){b.setAttribute('aria-label',label);b.title=label;b.innerHTML=(window.SimbaIcons?.render(b===s.historyUndo?'undo-2':'redo-2')||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>');top.append(b)}}
s.historySave=button('ذخیره','Control+S',()=>manualSave(s));s.historySave.className='native-history-save';button('پیش‌نویس‌های من','',()=>reviewDrafts(s)).className='native-draft-open';
  const info=document.createElement('small');info.className='native-history-info';bar.append(info);s.historyInfo=info;s.historyTools=bar;s.host.append(bar);historyButtons(s)
 }
 async function manualSave(s){
  if(session!==s||!s.ready||!s.editing||s.liveApplying||s.historyBusy||s.manualBusy||s.mergeConflict||s.saveBlocked||s.pendingConflict||s.resolving)return;
  s.manualBusy=true;historyButtons(s);try{clearTimeout(s.timer);await captureHistory(s);s.removalRetry=true;const ok=await save(s,true);if(ok&&!s.dirty)status(s,'✓ سند ذخیره شد')}finally{s.manualBusy=false;historyButtons(s)}
 }
 async function travelHistory(s,direction){
  if(session!==s||!s.ready||!s.editing||s.liveApplying||s.historyBusy||s.manualBusy||s.pendingConflict||s.mergeConflict||s.resolving)return;
  s.historyBusy=true;clearTimeout(s.timer);clearTimeout(s.historyTimer);historyButtons(s);s.host.inert=true;if(s.title)s.title.disabled=true;
  let previous=null,oldIndex=s.historyIndex,baseline=s.fingerprint;
  try{
   await s.saving.catch(()=>{});if(session!==s||s.mergeConflict||s.pendingConflict)return;
   await captureHistory(s);if(session!==s||s.mergeConflict)return;
   oldIndex=s.historyIndex;baseline=s.fingerprint;const next=oldIndex+direction;if(next<0||next>=s.history.length)return;
   previous=JSON.parse(s.history[oldIndex].json);const target=JSON.parse(s.history[next].json);
   s.historyApplying=true;await startEditor(s,target.blocks,{preserveHistory:true,historyTitle:target.title,historyBase:baseline});
   s.historyIndex=next;const rendered=await collect(s);s.dirty=JSON.stringify(rendered.blocks)!==baseline||snapshotTitle(s)!==s.state.title;s.historyPending=false;if(!removedSavedBlocks(s,rendered.blocks).length){s.removalApproved=null;s.removalRejected=null;s.removalRetry=false}
   status(s,s.dirty?'بازگردانی انجام شد؛ تغییرات در انتظار ذخیره است.':'بازگردانی انجام شد.');
  }catch(e){
   if(previous&&session===s){try{await startEditor(s,previous.blocks,{preserveHistory:true,historyTitle:previous.title,historyBase:baseline});s.historyIndex=oldIndex;s.dirty=JSON.stringify((await collect(s)).blocks)!==baseline||snapshotTitle(s)!==s.state.title}catch{}}
   status(s,'بازگردانی انجام نشد؛ پیش‌نویس قبلی در حافظهٔ بازگشت و تاریخچهٔ ذخیره‌شده محفوظ است. '+e.message,true)
  }finally{s.historyApplying=false;s.historyBusy=false;if(session===s){s.host.inert=false;if(s.title)s.title.disabled=false;historyButtons(s);if(s.ready&&s.dirty&&!s.mergeConflict&&!s.saveBlocked){clearTimeout(s.timer);s.timer=setTimeout(()=>save(s),900)}}}
 }
 window.addEventListener('keydown',e=>{const s=session;if(!s?.editing||!s.ready||s.pendingConflict||s.resolving||!s.host.parentElement?.contains(e.target)||document.querySelector('dialog[open]')||!(e.ctrlKey||e.metaKey)||e.altKey||e.isComposing)return;
  const k=e.key.toLowerCase();if(k==='s'&&!e.shiftKey){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)manualSave(s)}
  else if(k==='z'||k==='y'){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)travelHistory(s,k==='y'||e.shiftKey?1:-1)}
 },true);
 // Document-specific drag handles reorder Editor.js blocks through its public API.
 function mountBlockGestures(s,surface){
  const ctrl=new AbortController(),opt={signal:ctrl.signal};let source='',target='';
  const get=id=>s.editor.blocks.getById?.(id),index=id=>{for(let i=0;i<s.editor.blocks.getBlocksCount();i++){if(s.editor.blocks.getBlockByIndex(i)?.id===id)return i}return -1};
  const move=(id,to)=>{if(session!==s||!s.editing||!s.ready||s.pendingConflict||s.mergeConflict||s.saveBlocked||s.historyApplying||s.liveApplying)return;const from=index(id);if(from<0||to<0||to>=s.editor.blocks.getBlocksCount()||to===from)return;try{s.editor.blocks.move(to,from);s.change()}catch(e){status(s,'جابجایی بلوک انجام نشد.',true)}};
  const clear=()=>{source='';target='';surface.querySelectorAll('.dk-moving,.dk-drop-target').forEach(x=>x.classList.remove('dk-moving','dk-drop-target'))};
  const sync=()=>{if(!s.editing||session!==s)return;for(const holder of surface.querySelectorAll('.ce-block[data-id]')){if(holder.querySelector(':scope > .dk-block-grip'))continue;const b=document.createElement('button');b.type='button';b.className='dk-block-grip';b.draggable=true;b.title='جابه‌جایی بلوک (Alt + ↑/↓)';b.setAttribute('aria-label',b.title);b.textContent='⠿';holder.append(b)}};
  const obs=new MutationObserver(sync);if(s.editing){obs.observe(surface,{childList:true,subtree:true});sync()}
  surface.addEventListener('keydown',e=>{const b=e.target.closest?.('.dk-block-grip');if(!b||!e.altKey||!['ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();e.stopPropagation();const id=b.closest('.ce-block').dataset.id;move(id,index(id)+(e.key==='ArrowUp'?-1:1));queueMicrotask(()=>get(id)?.holder.querySelector('.dk-block-grip')?.focus({preventScroll:true}))},opt);
  surface.addEventListener('dragstart',e=>{const grip=e.target.closest?.('.dk-block-grip');if(!grip||!s.editing)return;const h=grip.closest('.ce-block[data-id]');source=h?.dataset.id||'';if(!source)return;h.classList.add('dk-moving');e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain','simba-doc-block')},opt);
  surface.addEventListener('dragover',e=>{if(!source)return;const h=e.target.closest?.('.ce-block[data-id]');if(!h||h.dataset.id===source)return;e.preventDefault();e.dataTransfer.dropEffect='move';if(target!==h.dataset.id){surface.querySelectorAll('.dk-drop-target').forEach(x=>x.classList.remove('dk-drop-target'));target=h.dataset.id;h.classList.add('dk-drop-target')}},opt);
  surface.addEventListener('drop',e=>{if(!source)return;e.preventDefault();const h=e.target.closest?.('.ce-block[data-id]');if(h&&h.dataset.id!==source)move(source,index(h.dataset.id));clear()},opt);
  surface.addEventListener('dragend',clear,opt);
  if(!s.editing&&typeof s.onEditBlock==='function')surface.addEventListener('dblclick',e=>{if(e.target.closest('a,button,input,textarea,select,[role=button],table,.native-attachment,.legacy-reference'))return;const h=e.target.closest('.ce-block[data-id]');if(h&&get(h.dataset.id))s.onEditBlock(h.dataset.id)},opt);
  surface.dataset.dkBlockReady='true';s.blockGestureCleanup=()=>{ctrl.abort();obs.disconnect();clear();delete surface.dataset.dkBlockReady};
 }

 // The toolbox is Editor.js-owned. Decorate its actual entries without changing
 // insertion callbacks, data payloads, native filter, or any other popover.
 function mountToolboxGrid(s,surface){
  if(!s.editing)return;const toolbox=surface.querySelector('.ce-toolbox');if(!toolbox)return;
  const ctrl=new AbortController(),opt={signal:ctrl.signal},narrow=matchMedia('(max-width:650px)');
  const icons={paragraph:'type',header:'heading',checklist:'list-checks',quote:'quote',code:'code',table:'table-2',delimiter:'minus',attachment:'paperclip',embeddedSheet:'sheet'};
  const visibleItems=root=>Array.from(root.querySelectorAll('.ce-popover__items>.ce-popover-item[data-item-name]')).filter(el=>!el.classList.contains('ce-popover-item--hidden')&&el.getClientRects().length&&getComputedStyle(el).display!=='none');
  let frame=0,positioned=null;
  const current=()=>toolbox.querySelector('.ce-popover--opened');
  function layout(){
   frame=0;const root=current();if(!root){if(positioned){delete positioned.dataset.simbaGridPositioned;positioned=null}return}
   const container=root.querySelector(':scope>.ce-popover__container');if(!container)return;
   for(const el of root.querySelectorAll('.ce-popover__items>.ce-popover-item[data-item-name]')){
    if(el.dataset.simbaGridReady)continue;el.dataset.simbaGridReady='1';const key=el.dataset.itemName,title=el.querySelector('.ce-popover-item__title'),box=el.querySelector('.ce-popover-item__icon');
    let label=title?.textContent?.trim()||key,name=icons[key];
    // Two genuine checklist variants intentionally coexist: list tool's
    // nested checklist and the separate simple checklist block.
    if(key==='list'){
     if(label.includes('نشانه'))name='list';
     else if(label.includes('شماره'))name='list-ordered';
     else {name='list-checks';label='چک‌لیست تودرتو';if(title)title.textContent=label}
    }else if(key==='checklist'){label='چک‌لیست ساده';if(title)title.textContent=label}
    // Lucide is optional: keep the original local Editor.js icon on older
    // releases or if the shared icon registry does not know this name.
    const svg=box&&name?window.SimbaIcons?.render?.(name,{size:20}):'';if(svg)box.innerHTML=svg;
    el.setAttribute('role','button');el.setAttribute('aria-label',label);el.title=label;el.tabIndex=-1;
   }
   const input=root.querySelector('.cdx-search-field__input');if(input)input.tabIndex=0;
   const list=visibleItems(root),selected=list.includes(document.activeElement)?document.activeElement:list.find(el=>el.tabIndex===0)||list[0];for(const el of root.querySelectorAll('.ce-popover__items>.ce-popover-item[data-item-name]'))el.tabIndex=el===selected?0:-1;
   if(narrow.matches){delete root.dataset.simbaGridPositioned;positioned=null;return}
   const anchor=surface.querySelector('.ce-toolbar__plus');if(!anchor||!container.offsetWidth||!container.offsetHeight)return;
   const rect=anchor.getBoundingClientRect(),width=container.offsetWidth,height=container.offsetHeight,bound=10;
   const left=Math.round(Math.max(bound,Math.min(rect.left,innerWidth-width-bound)));
   const below=rect.bottom+6,above=rect.top-height-6,top=Math.round(Math.max(bound,Math.min(below+height<=innerHeight-bound?below:above,innerHeight-height-bound)));
   root.style.setProperty('--simba-grid-left',left+'px');root.style.setProperty('--simba-grid-top',top+'px');root.dataset.simbaGridPositioned='1';positioned=root;
  }
  const schedule=()=>{if(!frame)frame=requestAnimationFrame(layout)};
  const observer=new MutationObserver(schedule);observer.observe(toolbox,{childList:true,subtree:true,attributes:true,attributeFilter:['class']});
  toolbox.addEventListener('keydown',e=>{
   const root=current();if(!root)return;
   const items=visibleItems(root);if(!items.length)return;
   const active=e.target.closest?.('.ce-popover-item[data-item-name]'),i=items.indexOf(active),input=e.target.matches?.('.cdx-search-field__input');
   let next=-1;
   if(input&&(e.key==='ArrowDown'||e.key==='ArrowUp'))next=e.key==='ArrowDown'?0:items.length-1;
   else if(i>=0){
    if(e.key==='ArrowLeft')next=Math.min(items.length-1,i+1);else if(e.key==='ArrowRight')next=Math.max(0,i-1);
    else if(e.key==='ArrowDown')next=Math.min(items.length-1,i+3);else if(e.key==='ArrowUp')next=Math.max(0,i-3);
    else if(e.key==='Home')next=0;else if(e.key==='End')next=items.length-1;
    else if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopImmediatePropagation();active.click();return}
   }
   if(next<0)return;e.preventDefault();e.stopImmediatePropagation();for(const el of items)el.tabIndex=el===items[next]?0:-1;items[next].focus({preventScroll:true});items[next].scrollIntoView({block:'nearest',inline:'nearest'});
  },{...opt,capture:true});
  window.addEventListener('resize',schedule,opt);document.addEventListener('scroll',schedule,{...opt,capture:true});
  s.toolboxGridCleanup=()=>{ctrl.abort();observer.disconnect();cancelAnimationFrame(frame);if(positioned)delete positioned.dataset.simbaGridPositioned};
  schedule();
 }
 async function startEditor(s,initial,options={}){
  if(session!==s||!s.host.isConnected)return;s.toolboxGridCleanup?.();s.toolboxGridCleanup=null;s.blockGestureCleanup?.();s.blockGestureCleanup=null;s.relationCleanup?.();s.relationCleanup=null;try{s.mentionCleanup?.()}catch{}s.mentionCleanup=null;if(s.editor)try{s.editor.destroy()}catch{}
  if(initial.some(b=>b.type==='embeddedSheet')&&!window.SimbaDocEmbedTool)throw Error('بلوک کاربرگ آماده نیست؛ ذخیره برای حفظ سند متوقف شد.');
  s.compatById=new Map();s.referenceById=new Map();s.tableFormatById=new Map();for(const b of initial){if(b.id&&b.data?.compat)s.compatById.set(b.id,clone(b.data.compat));if(b.id&&b.type==='legacyReference')s.referenceById.set(b.id,clone(b.data));if(b.id&&b.data?.legacyFormat)s.tableFormatById.set(b.id,clone(b.data.legacyFormat))}
  s.pendingConflict=false;s.ready=false;
  s.host.replaceChildren();s.historyTools=null;if(s.editing)mountHistoryTools(s);const surface=document.createElement('div');surface.className='native-editor-surface';surface.dir='rtl';
  if(s.onRelationBlock){
   const b=document.createElement('button');b.type='button';b.className='native-block-relation';b.title='ارتباطات این بلوک';b.setAttribute('aria-label','ارتباطات این بلوک');b.innerHTML=(window.SimbaIcons?.render('link-2')||'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 14a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 10a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2"/></svg>');
   let chosen='';const valid=x=>typeof x==='string'&&/^[a-zA-Z0-9_-]{1,64}$/.test(x),ctrl=new AbortController(),opt={signal:ctrl.signal};
   const eligible=id=>{if(!valid(id)||s.state.source!=='native'||!Array.isArray(s.state.blocks))return false;const block=s.state.blocks.find(x=>x.id===id);return !!block&&(block.type!=='paragraph'||!!text(block.data?.text).trim())};
   const refresh=()=>{const holder=eligible(chosen)?surface.querySelector('.ce-block[data-id="'+CSS.escape(chosen)+'"]'):null;if(holder){if(b.parentElement!==holder)holder.append(b)}else b.remove()};
   const choose=id=>{chosen=valid(id)?id:'';refresh()};
   s.relationRefresh=refresh;s.relationCleanup=()=>{ctrl.abort();b.remove();s.relationRefresh=null};
   const fromTarget=e=>{const block=e.target?.closest?.('.ce-block[data-id]');choose(block&&surface.contains(block)?block.dataset.id:'')};
   surface.addEventListener('pointerdown',fromTarget,opt);surface.addEventListener('focusin',fromTarget,opt);
   surface.addEventListener('keyup',e=>{if(e.target===b)return;const anchor=selectionAnchor(s.id);if(valid(anchor?.block))choose(anchor.block)},opt);
   document.addEventListener('pointerdown',e=>{if(!surface.contains(e.target))choose('')},{capture:true,signal:ctrl.signal});
   b.onclick=e=>{e.stopPropagation();const id=b.closest('.ce-block[data-id]')?.dataset.id;if(!eligible(id)||id!==chosen)return;s.onRelationBlock({kind:'block',scope:String(s.id),id:String(id)})};
  }
  s.host.append(surface);
  s.editor=new window.EditorJS({holder:surface,readOnly:!s.editing,autofocus:false,minHeight:140,placeholder:'بنویسید یا با / نوع بلوک را انتخاب کنید…',tools:config(s),i18n,data:{blocks:initial.map(clean)},onChange:s.change});
  await s.editor.isReady;if(session!==s||!s.host.isConnected)return;
  s.ready=true;if(s.title){s.title.disabled=!!s.liveApplying;s.title.value=options.preserveHistory?options.historyTitle:s.state.title;s.title.removeEventListener('input',s.change);s.title.addEventListener('input',s.change)}
  if(s.editing){const first=await collect(s),ids=new Set(first.blocks.map(b=>b.id));if([...s.compatById.keys(),...s.referenceById.keys()].some(id=>!ids.has(id))){s.ready=false;throw Error('شناسهٔ بلوک سازگار حفظ نشد؛ ذخیره متوقف شد.')};s.fingerprint=options.preserveHistory?options.historyBase:JSON.stringify(first.blocks);if(!options.preserveHistory)resetHistory(s,first.blocks,snapshotTitle(s));else historyButtons(s);const cleanMention=window.SimbaDocMention?.bind?.(s.host,{docId:s.id});if(typeof cleanMention==='function')s.mentionCleanup=cleanMention}else s.fingerprint='';
  mountBlockGestures(s,surface);mountToolboxGrid(s,surface);
  status(s,s.editing?'آماده نوشتن · / برای افزودن بلوک':'');scheduleLive(s);
 }
 const initialBlocks=state=>{if(state.blocks!==null)return state.blocks;if(state.legacy!==null){if(!Array.isArray(state.legacy_native)||state.compat_error)throw Error('ساختار نسخهٔ قدیمی قابل تبدیل امن نیست؛ اصل سند محفوظ است.');return state.legacy_native}return fromPlain(state.body)};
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
 function showMigration(s){
  if(session!==s||!s.host.isConnected)return;s.pendingConflict=true;s.ready=false;if(s.title){s.title.disabled=true;s.title.value=s.state.title}
  const panel=document.createElement('section');panel.className='native-conflict';panel.setAttribute('role','group');panel.setAttribute('aria-label','انتقال امن سند قدیمی');
  const h=document.createElement('h2');h.textContent='سند با ویرایشگر نسل قبل ساخته شده است';panel.append(h);
  const desc=document.createElement('p');desc.textContent='ابتدا نسخهٔ کامل قبلی، همراه داده‌ها و تنظیمات اصلی، به ساختار سازگار منتقل می‌شود. هیچ داده‌ای با این انتقال حذف نمی‌شود.';panel.append(desc);
  let bs=[],ok=true;try{bs=initialBlocks(s.state)}catch{ok=false}
  const card=previewCard('نسخهٔ قبلی سند',ok?plain(bs.map(clean)):'آماده‌سازی نسخهٔ سازگار ناموفق بود؛ اصل سند محفوظ است.',String(bs.length)+' بلوک');panel.append(card);
  const btn=document.createElement('button');btn.type='button';btn.className='native-conflict-choice primary';btn.textContent='انتقال نسخهٔ قبلی و آغاز ویرایش';btn.disabled=!ok;btn.onclick=()=>resolveConflict(s,'blocks',[btn]);panel.append(btn);
  s.host.replaceChildren(panel);status(s,ok?'برای آغاز ویرایش، ابتدا انتقال را تأیید کنید.':'انتقال متوقف شد؛ هیچ تغییری ذخیره نشده است.',!ok);
 }
 async function refreshConflict(s){
  if(session!==s)return;try{
   const fresh=await get(s.id,s.editing);if(session!==s)return;s.state=fresh;
   if(fresh.conflict)showConflict(s);else if(s.editing&&fresh.source==='legacy')showMigration(s);else await startEditor(s,initialBlocks(fresh));
  }catch(e){status(s,'دریافت وضعیت تازه ناموفق بود. صفحه را تازه کنید.',true)}
 }
 async function resolveConflict(s,choice,buttons){
  if(session!==s||!s.pendingConflict||s.resolving)return;
  s.resolving=true;buttons.forEach(b=>b.disabled=true);
  const st=s.state;let persisted=false;
  try{
   const chosen=choice==='current'?fromPlain(st.body).map(clean):initialBlocks(st);
   const content=choice==='current'||st.source==='legacy'&&!st.conflict?st.body:plain(chosen.map(clean));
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
  const s={host,id:opt.id,editing:opt.editing,onSaved:opt.onSaved,onRelationBlock:opt.onRelationBlock,onEditBlock:opt.onEditBlock,title:host.parentElement.querySelector('#native-doc-title'),dirty:false,ready:false,saving:Promise.resolve(),timer:0,pendingConflict:false,resolving:false,history:[],historyIndex:-1,historyBytes:0,historyTimer:0,historyQueue:Promise.resolve(),historyPending:false,historyLimited:false,historyBusy:false,historyApplying:false,manualBusy:false};session=s;
  s.change=()=>{if(!s.ready||!s.editing||s.liveApplying||s.pendingConflict||s.resolving||s.mergeConflict||s.historyApplying)return;s.liveEpoch=(s.liveEpoch||0)+1;s.dirty=true;s.historyPending=true;historyButtons(s);clearTimeout(s.historyTimer);s.historyTimer=setTimeout(()=>captureHistory(s),250);if(s.saveBlocked){status(s,'دسترسی ذخیره برقرار نیست؛ تغییرات محلی محفوظ‌اند.',true);return}if(s.recoveryPending){clearTimeout(s.timer);status(s,'انتخاب‌های بازیابی هنوز محلی‌اند؛ برای ثبت، ذخیره را بزنید.');return}status(s,'تغییرات ذخیره نشده…');clearTimeout(s.timer);s.timer=setTimeout(()=>save(s),900)};
  s.liveInput=()=>{if(session===s&&s.ready&&s.editing&&!s.liveApplying){s.liveEpoch=(s.liveEpoch||0)+1;s.dirty=true}};
  s.liveComposeStart=()=>{s.composing=true;s.liveInput()};s.liveComposeEnd=()=>{s.composing=false;s.liveInput()};
  host.addEventListener('beforeinput',s.liveInput,true);host.addEventListener('input',s.liveInput,true);host.addEventListener('change',s.liveInput,true);
  host.addEventListener('compositionstart',s.liveComposeStart,true);host.addEventListener('compositionend',s.liveComposeEnd,true);s.title?.addEventListener('compositionstart',s.liveComposeStart,true);s.title?.addEventListener('compositionend',s.liveComposeEnd,true);
  s.loading=(async()=>{try{const [state]=await Promise.all([get(s.id,s.editing),load()]);if(session!==s||!host.isConnected)return;s.state=state;
   if(state.conflict)showConflict(s);else if(s.editing&&state.source==='legacy')showMigration(s);else await startEditor(s,initialBlocks(state));
  }catch(e){if(session!==s)return;host.textContent='بارگذاری ویرایشگر انجام نشد. '+e.message;status(s,'صفحه را تازه کنید.',true)}})();
  return s.loading
 }
 function removedSavedBlocks(s,blocks){
  const keep=new Set(blocks.map(b=>b.id));
  return (Array.isArray(s.state?.blocks)?s.state.blocks:[]).map(b=>b?.id).filter(id=>typeof id==='string'&&!keep.has(id)).sort()
 }
 async function reviewBlockRemoval(s,removed,key){
  const retry=!!s.removalRetry;s.removalRetry=false;
  if(!removed.length){s.removalApproved=null;s.removalRejected=null;return true}
  if(s.removalApproved===key)return true
  if(s.removalRejected===key&&!retry){status(s,'حذف بلوک تأیید نشد؛ بازگشت یا ذخیره دستی برای بررسی مجدد.',true);return false}
  status(s,'در حال بررسی اثر حذف بلوک…');
  const response=await fetch('/relation-impact?kind=document&id='+encodeURIComponent(s.id),{cache:'no-store'});
  if(!response.ok)throw Error('اثر حذف بررسی نشد؛ پیش‌نویس محفوظ است. ذخیره را دوباره امتحان کنید.')
  const d=await response.json();
  if(!Array.isArray(d.items)||d.visible_count!==d.items.length)throw Error('پیش‌نمایش اثر حذف ناقص است.')
  const selected=new Set(removed),match=x=>x?.kind==='block'&&x.scope===s.id&&selected.has(x.id);
  const items=d.items.filter(x=>match(x?.relation?.source)||match(x?.relation?.target))
  if(session!==s||!s.editing)return false
  if(items.length){
   if(!window.SimbaRelations?.confirmRemoval)throw Error('پنجره بررسی حذف آماده نیست؛ پیش‌نویس محفوظ است.')
   const ok=await SimbaRelations.confirmRemoval({kind:'document',id:s.id},removed.length.toLocaleString('fa-IR')+' بلوک از سند','حذف بلوک‌ها',false,{items,visible_count:items.length})
   if(session!==s||!s.editing)return false
   if(!ok){s.removalRejected=key;s.removalApproved=null;status(s,'حذف تأیید نشد؛ بازگشت یا ذخیره دستی برای بررسی مجدد.',true);return false}
  }
  s.removalApproved=key;s.removalRejected=null;return true
 }
 function save(s,explicit=false){clearTimeout(s.timer);if(s.recoveryPending&&!explicit)return Promise.resolve(false);if(s.pendingConflict||s.resolving||s.mergeConflict||s.saveBlocked||s.historyApplying||s.liveApplying)return Promise.resolve(false);if(!s.editing||!s.ready)return Promise.resolve(!s.dirty);
  const job=async()=>{if(s.mergeConflict||s.saveBlocked||s.recoveryPending&&!explicit)return false;try{
   const data=await collect(s),title=snapshotTitle(s),sent=JSON.stringify(data.blocks);recordHistory(s,data.blocks,title);
   if(sent===s.fingerprint&&title===s.state.title){if(explicit)s.recoveryPending=false;s.dirty=false;s.removalApproved=null;s.removalRejected=null;s.removalRetry=false;status(s,'ذخیره شده');return true}
   const removed=removedSavedBlocks(s,data.blocks),removalKey=String(s.state.rev)+':'+removed.join(',');
   if(!await reviewBlockRemoval(s,removed,removalKey)){s.dirty=true;historyButtons(s);return false}
   if(session!==s||!s.editing)return false
   if(removed.length){
    const checked=await collect(s);
    if(JSON.stringify(checked.blocks)!==sent||snapshotTitle(s)!==title){s.dirty=true;status(s,'تغییرات تازه در انتظار ذخیره…');clearTimeout(s.timer);s.timer=setTimeout(()=>save(s),900);return false}
   }
   const content=plain(data.blocks),safeMerge=!!s.state.body_sha&&data.blocks.every(b=>typeof b.id==='string'&&b.id);
   s.retryOnReconnect=false;status(s,'در حال ذخیره…');
   const r=await fetch(url(s.id),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rev:s.state.rev,legacy_rev:s.state.legacy_rev,base:s.state.base,body_sha:s.state.body_sha,...(safeMerge?{merge:true}:{}),title,plain:content,blocks:data.blocks})});
   if(!r.ok){if(r.status===409){const detail=await r.json().catch(()=>null);if(detail?.error==='relation_restrict'){s.removalApproved=null;s.removalRejected=removalKey;s.retryOnReconnect=false;throw Error('حذف به علت ارتباط محدودکننده انجام نشد. بازگشت یا بررسی ارتباطات و سپس ذخیره دستی را انتخاب کنید. پیش‌نویس محفوظ است.')}s.mergeConflict=true;if(detail?.draft_saved)throw Error('تعارض ذخیره؛ نسخهٔ کامل شما در پیش‌نویس‌های من محفوظ شد. مقایسه و انتخاب بلوک‌ها را باز کنید.');}if(r.status===401||r.status===403){s.saveBlocked=true;throw Error('دسترسی ذخیرهٔ این سند برقرار نیست؛ تغییرات محلی حفظ شده‌اند. صفحه را پس از بررسی دسترسی تازه کنید.')}throw Error(r.status===409?'نسخهٔ دیگری از سند تغییر کرده است؛ ذخیره متوقف شد. تغییرات شما فقط در ویرایشگر محفوظ‌اند؛ صفحه را نبندید. پیش‌نویس‌های من را برای مقایسه باز کنید.':'ذخیره ناموفق بود. اتصال را بررسی کنید.')}
   const result=await r.json();s.removalApproved=null;s.removalRejected=null;const latest=await collect(s),latestTitle=(s.title?.value.trim()||'سند بدون عنوان'),unchanged=JSON.stringify(latest.blocks)===sent&&latestTitle===title;
   if(result.merged===true){
    if(!unchanged){s.mergeConflict=true;s.dirty=true;status(s,'نسخهٔ ادغام‌شده ذخیره شده، اما تغییرات تازهٔ شما هنوز در این ویرایشگر است. برای جلوگیری از حذف پیش‌نویس، ذخیره متوقف شد؛ پیش‌نویس‌های من را باز کرده و تغییرات فعلی را نگه دارید.',true);return false}
    if(!Array.isArray(result.blocks)||typeof result.title!=='string'){s.mergeConflict=true;s.dirty=true;throw Error('پاسخ ادغام ناقص است؛ پیش‌نویس حفظ شد، صفحه را تازه کنید.')}
    Object.assign(s.state,result,{title:result.title,body:String(result.plain||'').slice(0,50000),blocks:result.blocks});s.dirty=false;await startEditor(s,result.blocks);status(s,'✓ تغییرات مستقل ادغام و ذخیره شدند');
   }else{Object.assign(s.state,result,{title,body:content.slice(0,50000),blocks:data.blocks});s.fingerprint=sent;s.dirty=!unchanged;status(s,s.dirty?'تغییرات جدید در انتظار ذخیره…':'✓ ذخیره شد');if(s.dirty){clearTimeout(s.timer);s.timer=setTimeout(()=>save(s),900)}}
   if(explicit)s.recoveryPending=false;s.relationRefresh?.();try{await s.onSaved?.()}catch{}return true
  }catch(e){s.dirty=true;s.retryOnReconnect=!s.mergeConflict&&!s.saveBlocked&&(!navigator.onLine||e?.name==='TypeError');historyButtons(s);status(s,!navigator.onLine&&!s.mergeConflict&&!s.saveBlocked?'آفلاین هستید؛ تغییرات محلی محفوظ‌اند. بعد از اتصال دوباره برای ذخیره تلاش می‌شود.':e.message,true);return false}};
  s.saveQueued=(s.saveQueued||0)+1;s.saving=s.saving.catch(()=>{}).then(job).finally(()=>{s.saveQueued--;if(!s.saveQueued&&!s.dirty)scheduleLive(s,0)});return s.saving
 }
 async function finish(){const s=session;if(!s||!s.editing)return true;await s.loading;if(s.recoveryPending){status(s,'انتخاب‌های بازیابی هنوز ذخیره نشده‌اند؛ ابتدا ذخیره را بزنید.',true);return false}if(s.resolving||s.historyBusy||s.historyApplying||s.manualBusy||s.liveApplying)return false;if(s.pendingConflict){discard(s);return true}const ok=await save(s);if(!ok||s.dirty)return false;discard(s);return true}
 function detach(){if(session&&!session.editing)discard(session)}
 window.addEventListener('online',()=>{const s=session;if(!s?.editing||!s.ready||!s.dirty||!s.retryOnReconnect||s.pendingConflict||s.resolving||s.mergeConflict||s.saveBlocked||s.historyBusy||s.historyApplying||s.manualBusy)return;clearTimeout(s.timer);status(s,'اتصال برقرار شد؛ تلاش مجدد برای ذخیره…');s.timer=setTimeout(()=>save(s),300)});
 window.addEventListener('offline',()=>{const s=session;if(s?.editing&&s.dirty&&!s.mergeConflict&&!s.saveBlocked){s.retryOnReconnect=true;status(s,'آفلاین هستید؛ تغییرات محلی محفوظ‌اند.',true)}});
 window.addEventListener('beforeunload',e=>{if(session?.dirty){e.preventDefault();e.returnValue=''}});
 function editorState(id){const s=session;if(!s||s.id!==id||!s.state)return null;const {rev,legacy_rev,base,body_sha,conflict}=s.state;return {rev,legacy_rev,base,body_sha,conflict:!!conflict||!!s.mergeConflict,ready:s.ready,dirty:s.dirty,resolving:s.resolving}}
 function focusBlock(id,blockId){const s=session;if(!s?.ready||s.id!==id||typeof blockId!=='string'||!/^[-\w]{1,60}$/.test(blockId))return false;const holder=s.editor.blocks.getById?.(blockId)?.holder||s.host.querySelector('.ce-block[data-id="'+CSS.escape(blockId)+'"]');if(!holder)return false;holder.scrollIntoView({block:'center',behavior:'smooth'});holder.tabIndex=-1;holder.focus({preventScroll:true});return true}
 function selectionAnchor(id){const s=session;if(!s?.ready||s.id!==id)return null;const node=window.getSelection()?.anchorNode;const el=(node?.nodeType===1?node:node?.parentElement)||document.activeElement;const block=el?.closest?.('.ce-block[data-id]');if(!block||!s.host.contains(block))return null;const out={block:block.dataset.id};const cell=el.closest('.tc-cell'),row=cell?.closest('.tc-row');if(row&&cell){out.row=[...row.parentElement.children].indexOf(row);out.col=[...row.children].indexOf(cell)}return out}
 window.SimbaNativeDocs={mount,active:id=>!!session?.editing&&session.id===id,finish,detach,state:editorState,focusBlock,selectionAnchor};
})();
