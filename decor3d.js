/* Optional ornamental Three.js scene: local only, no analytics or user data. */
(()=>{
 const key='simba.decor3d',supported=(kind='')=>!navigator.connection?.saveData&&!['slow-2g','2g'].includes(navigator.connection?.effectiveType)&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&(kind==='chat'||matchMedia('(min-width: 720px)').matches);
 // Default to local Three.js on capable desktops; explicit device-level off is honored.
 let preference=true,storageBlocked=false;
 const enabled=()=>{if(!storageBlocked){try{preference=localStorage.getItem(key)!=='off'}catch{storageBlocked=true}}return preference};
 let seq=0,instance=null,library=null,rounded=null,visible=null,pendingLoad=null,failed=false;
 let chatMode='idle';
 const chatState=mode=>{chatMode=['idle','recording','sending','working','queued','response','error'].includes(mode)?mode:'idle';if(instance?.kind==='chat'){instance.host.dataset.artState=chatMode;instance.wake?.()}};
 const night=()=>document.documentElement.classList.contains('dark');
const colorsDay=['#fdf8ff','#e1e2ff','#b4b1f1','#9589df','#7468c8','#5f53ad','#4b448f','#3d377e','#282b62','#ffd9c3','#ffc669','#fff2dd','#fa7860','#847ed9','#5a59b4','#b09dec']
const colorsDark=['#e6edff','#b3ccf7','#8199da','#6d76bf','#565aa3','#3b427f','#303567','#252756','#161c40','#e6ceef','#ffd187','#fff4d8','#ff9079','#706cb9','#444e94','#7e77c4']
function world(){
 const c=night()?colorsDark:colorsDay
 const faces=[]
 const face=(k,...p)=>{for(let i=1;i<p.length-1;i++)faces.push([c[k],p[0],p[i],p[i+1]])}
 function peak(x,y,w,h,z,k){
  const pt=(a,b,d)=>[x+w*a,y+h*b,z+d]
  const top=pt(0,0,20), l=pt(-.34,.27,14),m=pt(-.11,.41,43),r=pt(.32,.23,18), f=pt(.14,.37,4),
   l2=pt(-.61,.44,25),lm=pt(-.42,.59,39),m2=pt(-.07,.75,72),rm=pt(.36,.56,22),r2=pt(.59,.51,6)
  const bottom=[pt(-1.22,1.08,0),pt(-.82,1.08,34),pt(-.49,1.08,25),pt(-.26,1.08,65),pt(.14,1.08,50),pt(.72,1.08,30),pt(1.33,1.08,1)]
  const [a,b,d,e,g,i,j]=bottom
  face(11,top,l,m);face(1,top,m,f);face(2,top,f,r)
  face(k,l,m,lm);face(k+1,l,lm,l2);face(k,l2,lm,a);face(k+2,lm,a,b)
  face(k+1,lm,b,d);face(k+2,lm,d,m2);face(k+1,m,lm,m2)
  face(k+2,m,f,m2);face(k+3,f,m2,rm);face(k+2,f,r,rm)
  face(k+3,r,r2,rm);face(k+2,rm,r2,j);face(k+1,m2,d,e)
  face(k+2,m2,e,g);face(k+3,m2,g,i);face(k+2,m2,rm,i);face(k+3,rm,i,j)
  const snow=pt(-.14,.28,36)
  face(0,top,l,snow);face(0,top,snow,pt(-.04,.21,40))
  face(1,top,pt(.17,.18,21),pt(.195,.31,28))
  face(0,l,pt(-.42,.39,29),pt(-.23,.27,28))
 }
 peak(85,105,182,155,0,2);peak(467,109,227,150,0,2);peak(213,82,186,168,92,3)
 peak(334,44,240,200,187,4)
 let seed=5;const rng=()=>{seed=seed*16807%2147483647;return seed/2147483647}
 function grove(x,y,s,z,k){
   const a=[x,y-s,z],l=[x-s*.19,y-s*.45,z],r=[x+s*.19,y-s*.45,z],f=[x,y,z+1]
   face(k,a,l,f);face(Math.min(k+1,8),a,r,f)
   face(k,[x,y-s*.7,z+1],[x-s*.26,y,z+1],f)
   face(Math.min(k+1,8),[x,y-s*.7,z+1],[x+s*.26,y,z+1],f)
 }
 for(const [z,k,start,end,h,a] of [[275,5,-12,585,157,31],[300,6,-14,545,178,34],[340,7,-14,540,212,29]]){
   const y=x=>h+a*Math.sin(x/110+z/19)-16*Math.cos(x/58)
   for(let x=start;x<end;x+=24){const l=[x,y(x),z],r=[x+24,y(x+24),z]
    face(k,l,r,[x+24,262,z],[x,262,z])
    for(let i=0;i<5;i++){const t=x+i*5;grove(t,y(t)+4,5+rng()*(k===7?29:15),z+2+i*.1,k)}
   }
 }
 for(const [x,y,h] of [[18,237,72],[46,227,54],[66,233,38],[409,242,62],[438,248,90],[465,234,43],[502,221,68]])grove(x,y,h,388,7)
 return faces
}
const routeLine='M86 214Q106 208 191 210 C295 211 263 191 232 188 S148 177 220 159 S352 155 319 132 S246 120 291 96 L326 61'
function landscape(progress){
 const dark=night(), stars=dark?Array.from({length:42},(_,i)=>`<circle cx="${(i*179)%620}" cy="${(i*i*73)%120}" r="${i%4*.34+.32}" fill="#fdf2d3"/>`).join(''):''
 const mountains=world().map(([color,...v])=>`<path fill="${color}" stroke="${color}" stroke-width=".6" d="M${v.map(p=>p.slice(0,2).join(',')).join('L')}Z"/>`).join('')
 return `<div class="summit98-stage" aria-hidden="true"><svg class="sky" viewBox="0 0 640 230" preserveAspectRatio="xMinYMid meet">
 ${stars}<circle cx="142" cy="93" r="63" opacity=".16" fill="#ffefcb"/><circle cx="142" cy="93" r="52" opacity=".25" fill="#fff5c9"/><circle cx="142" cy="93" r="43" fill="${dark?'#f4efff':'#ffce87'}"/>
 <g fill="#fff" opacity="${dark?.08:.72}"><path d="M-20 95Q-4 60 17 74C18 51 49 47 57 74Q76 70 84 85L134 95Z"/><path d="M336 95L398 85Q402 62 423 69C444 25 484 44 490 76Q516 71 525 89L605 95Z"/><path d="M115 73L154 68Q161 55 174 60Q182 40 202 63L249 73Z"/></g>
 <path fill="${dark?'#5e609b':'#d7c9f8'}" d="M0 113L64 88L124 117L162 90L229 118L288 80L391 117L482 86L566 126L660 87V230H0Z"/>
 <g fill="none" stroke="${dark?'#e6e3ff':'#66578f'}" stroke-width="1.7"><path d="M236 44q6 -1 9 4q2 -5 7 -6M261 35q4 0 6 3q2 -4 5 -4M222 32q4 -1 5 2q2 -4 5 -4"/></g>
 </svg><svg class="staticPeaks" viewBox="0 0 640 230" preserveAspectRatio="xMinYMid meet">${mountains}</svg>
 <svg class="pathline" viewBox="0 0 640 230" preserveAspectRatio="xMinYMid meet">
 <path stroke="#41307e" opacity=".4" stroke-width="5.5" d="${routeLine}"/><path stroke="#fff4e4" stroke-dasharray="3 5.5" stroke-width="2.25" data-art-trail="" d="${routeLine}"/>
 <path stroke="#ffca64" stroke-width="4" data-art-gold="" pathLength="100" stroke-dasharray="${progress} 100" d="${routeLine}"/>
 <g data-art-marker=""><circle r="13" fill="#ffce6f" opacity=".33"/><circle r="8" fill="#ffb745" stroke="#fff" stroke-width="3"/><path d="M-3 0L-1 2L3 -2" stroke="#573011" stroke-width="1.75"/></g>
 <path d="M334 45V16" stroke="#423468" stroke-width="2"/><path fill="#fa634b" d="M335 16Q343 11 355 16L366 15L360 21L365 27Q356 30 347 26Q340 23 335 26Z"/>
 <g class="air"><path fill="#ee7756" d="M72 54C71 28 110 28 109 54Q109 65 96 76H86Q72 64 72 54"/><path fill="#ffdc95" d="M87 36Q72 49 88 76H93Q110 46 94 36Z"/><path stroke="#8f5446" d="M86 76L88 82H94L96 76"/><rect x="87" y="81" width="8" height="6" rx="1" fill="#85503f"/></g></svg></div>`
}
 const localNumber=n=>new Intl.NumberFormat('fa-IR').format(n);
 function readProgress(view){const n=['todo','doing','done'].map(k=>{const t=view.querySelector('[data-home-count="'+k+'"]')?.textContent?.trim().replace(/[۰-۹]/g,c=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(c))).replace(/[٠-٩]/g,c=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(c))).replace(/[٬,\s]/g,'');return /^\d+$/.test(t||'')?Number(t):null});return n.some(x=>x===null)?null:{done:n[2],total:n.reduce((a,b)=>a+b,0)}}
 function summit(view){const target=view.querySelector('.home-heading'),actual=readProgress(view);if(!target||!actual)return null;target.querySelector('.summit98')?.remove();const compact=target.classList.contains('home117-compact'),value=actual.total?Math.round(actual.done*100/actual.total):null;
  const text=document.createElement('div');text.className='summit98-text';const label=actual.total?localNumber(actual.done)+' از '+localNumber(actual.total)+' کار تکمیل‌شده':'بدون کار دارای موعد';const count=document.createElement('strong');count.textContent=value===null?'—':localNumber(value)+'٪';const caption=document.createElement('small');caption.textContent=label;text.append(count,caption);if(value!==null){text.setAttribute('role','progressbar');text.setAttribute('aria-label','کارهای دارای موعد روز انتخابی');text.setAttribute('aria-valuemin','0');text.setAttribute('aria-valuemax','100');text.setAttribute('aria-valuenow',String(value));text.setAttribute('aria-valuetext',label)}else{text.setAttribute('aria-label',label)}if(!compact){const track=document.createElement('div');track.className='summit101-track';track.setAttribute('aria-hidden','true');if(value!==null){const fill=document.createElement('i');fill.style.width=value+'%';track.append(fill)}text.append(track)}
  const slot=target.querySelector('.home101-progress-slot');if(slot)slot.replaceChildren(text);else target.append(text);const shortcut=view.querySelector('.home101-short-orb');if(shortcut)shortcut.innerHTML=mascot();if(compact)return null;
  const d=document.createElement('div');d.className='summit98 summit101';d.innerHTML=landscape(value??0);const host=d.querySelector('.summit98-stage'),trail=host.querySelector('[data-art-trail]'),marker=host.querySelector('[data-art-marker]'),gold=host.querySelector('[data-art-gold]');if(actual.total){try{const point=trail.getPointAtLength(trail.getTotalLength()*value/100);marker.setAttribute('transform',`translate(${point.x} ${point.y})`)}catch{marker.setAttribute('display','none')}}else{marker.setAttribute('display','none');gold.setAttribute('display','none')}target.append(d);d.dataset.done=String(actual.done);d.dataset.total=String(actual.total);return host
 }
 function mascot(){return '<span class="art101-orbBody"><i></i><i></i></span>'}
 function setEnabled(next){next=!!next;if(!storageBlocked){try{localStorage.setItem(key,next?'on':'off')}catch{storageBlocked=true}}preference=next;clean()}
 function toggle(){setEnabled(!enabled())}
 function celebrate(id){if(document.hidden||matchMedia('(prefers-reduced-motion: reduce)').matches)return;const row=[...document.querySelectorAll('[data-flip]')].find(x=>x.dataset.flip===String(id)&&x.getClientRects().length),b=row?.querySelector('.check.s2');if(!b)return;const r=b.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight)return;b.classList.add('art98-confirmed');setTimeout(()=>b.classList.remove('art98-confirmed'),550)}
 function motion101(host,state){state.motionDispose?.();let raf=0,last=0,tx=0,ty=0;const max=state.kind==='home'?.055:.34;const tick=t=>{raf=0;if(!host.isConnected||document.hidden||!supported(state.kind))return;if(t-last<32){raf=requestAnimationFrame(tick);return}last=t;state.group.rotation.y+=(tx-state.group.rotation.y)*.19;state.group.rotation.x+=(ty-state.group.rotation.x)*.19;state.draw();if(Math.abs(tx-state.group.rotation.y)+Math.abs(ty-state.group.rotation.x)>.003)raf=requestAnimationFrame(tick)};const wake=()=>{if(!raf)raf=requestAnimationFrame(tick)};const move=e=>{if(e.pointerType&&e.pointerType!=='mouse'||!supported())return;const r=host.getBoundingClientRect();if(!r.width||!r.height)return;cancelAnimationFrame(state.frame);tx=((e.clientX-r.left)/r.width*2-1)*max;ty=((e.clientY-r.top)/r.height*2-1)*max*.52;wake()};const out=()=>{tx=ty=0;wake()};host.addEventListener('pointermove',move,{passive:true});host.addEventListener('pointerleave',out,{passive:true});state.motionDispose=()=>{cancelAnimationFrame(raf);host.removeEventListener('pointermove',move);host.removeEventListener('pointerleave',out)}}
 // The idle clock is a throttled timer, not a 60fps RAF. Pause fully offscreen.
 function chatMotion(host,state){
  state.motionDispose?.();let timer=0,near=false,px=0,py=0;
  let mode='',since=0;const now=()=>performance.now();
  const can=()=>near&&host.isConnected&&!document.hidden&&enabled()&&supported('chat');
  const stop=()=>{clearTimeout(timer);timer=0};
  const wake=()=>{if(can()&&!timer)timer=setTimeout(tick,0)};
  const tick=()=>{timer=0;if(!can())return;const t=now();if(mode!==chatMode){mode=chatMode;since=t}
   const age=t-since,active=['working','queued','sending','recording'].includes(mode),p=t/1000;
   const beat=.5+.5*Math.sin(p*(active?3.2:1.55));
   const blink=Math.abs((p%4.7)-4.45);const eyeScale=blink<.16?Math.max(.09,blink/.16):1;
   state.group.position.y=(mode==='working'?.115:mode==='queued'?.075:.045)*Math.sin(p*(mode==='working'?2.9:1.65))+(mode==='response'?Math.sin(Math.min(age,650)/650*Math.PI)*.12:0);
   state.group.scale.setScalar(1+.024*beat);state.group.rotation.y+=((px*.19+(mode==='working'?.25*Math.sin(p*2.7):.035*Math.sin(p*.8)))-state.group.rotation.y)*.25;
   state.group.rotation.x+=(py*.1+(mode==='working'?.14*Math.cos(p*2.1):0)-state.group.rotation.x)*.22;
   state.eyes.forEach(e=>e.scale.y=eyeScale*(mode==='error'?.62:1));
   state.halo.rotation.z=.13*Math.sin(p*.8)+(mode==='working'?p*1.4:mode==='queued'?p*.55:0);
   state.eyeMaterial.emissiveIntensity=mode==='recording'?1.45:mode==='sending'?1.1:mode==='queued'?.95:mode==='working'?1.5:.75;
   state.draw();timer=setTimeout(tick,active?1000/20:1000/12);
  };
  const intersect='IntersectionObserver' in window?new IntersectionObserver(rows=>{near=rows.some(x=>x.isIntersecting);near?wake():stop()}):null;if(intersect)intersect.observe(host);else {near=true;wake()};
  const visibility=()=>document.hidden?stop():wake();
  const move=e=>{if(e.pointerType&&e.pointerType!=='mouse')return;const r=host.getBoundingClientRect();if(r.width&&r.height){px=(e.clientX-r.left)/r.width*2-1;py=(e.clientY-r.top)/r.height*2-1;wake()}};
  const leave=()=>{px=py=0};host.addEventListener('pointermove',move,{passive:true});host.addEventListener('pointerleave',leave,{passive:true});document.addEventListener('visibilitychange',visibility);
  state.wake=wake;state.motionDispose=()=>{stop();intersect?.disconnect();document.removeEventListener('visibilitychange',visibility);host.removeEventListener('pointermove',move);host.removeEventListener('pointerleave',leave);state.wake=null};
 }
 function clean(){seq++;visible?.disconnect();visible=null;pendingLoad=null;if(!instance)return;const old=instance;instance=null;cancelAnimationFrame(old.frame);old.motionDispose?.();old.observer?.disconnect();old.scene.traverse(x=>{x.geometry?.dispose();if(x.material){for(const m of [].concat(x.material))m.dispose()}});old.renderer.dispose();old.renderer.forceContextLoss();old.renderer.domElement.remove();old.host.classList.remove('rendered');}
 function build(T,RoundedBoxGeometry,host,kind){
  const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});renderer.setClearColor(0,0);renderer.setPixelRatio(Math.min(kind==='chat'?1.25:1.5,devicePixelRatio||1));renderer.outputColorSpace=T.SRGBColorSpace;
  const scene=new T.Scene(),group=new T.Group();scene.add(group);const camera=kind==='home'?new T.OrthographicCamera(-320,320,115,-115,1,2000):new T.PerspectiveCamera(36,1,.1,30);camera.position.set(0,0,kind==='home'?1000:5.25);camera.lookAt(0,0,0);
  scene.add(new T.HemisphereLight(0xfffaf0,0x356070,2.4));const light=new T.DirectionalLight(0xfff0cf,3.8);light.position.set(-3,4,5);scene.add(light);const fill=new T.DirectionalLight(0x71c8d0,2);fill.position.set(4,-1,2);scene.add(fill);
  const gold=new T.MeshPhysicalMaterial({color:0xf7b638,roughness:.34,metalness:.16,clearcoat:.4,clearcoatRoughness:.35});const pearl=new T.MeshPhysicalMaterial({color:0xe6f3f5,roughness:.40,metalness:.05,clearcoat:.3});const teal=new T.MeshStandardMaterial({color:0x50acb2,roughness:.35,metalness:.15});
  const mesh=(g,m,x=0,y=0,z=0)=>{const a=new T.Mesh(g,m);a.position.set(x,y,z);group.add(a);return a};
  let eyes=[],halo=null,eyeMaterial=null;
  if(kind==='home'){
   const pos=[],rgb=[];for(const [hex,...pts] of world()){const tint=new T.Color(hex);for(const [x,y,z] of pts){pos.push(x-320,115-y,z-200);rgb.push(tint.r,tint.g,tint.b)}}const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('color',new T.Float32BufferAttribute(rgb,3));group.add(new T.Mesh(geo,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})));
  }else if(kind==='projects'){
   for(let i=0;i<3;i++){const a=mesh(new RoundedBoxGeometry(1.32,.82,.22,3,.10),[teal,pearl,gold][i],(i-1)*.19,(i-1)*.16,(i-1)*.29);a.rotation.set(-.35,.35,-.18+i*.06)}group.scale.setScalar(1.05);
  }else{
   const clay=new T.MeshStandardMaterial({color:0xa69aef,roughness:.45,metalness:.04}),maskMat=new T.MeshStandardMaterial({color:0x201e50,roughness:.3}),eye=new T.MeshStandardMaterial({color:0xc7fcff,emissive:0x7afff9,emissiveIntensity:.8});const body=mesh(new T.SphereGeometry(1,24,18),clay);body.scale.set(1.04,.92,.91);const mask=mesh(new T.SphereGeometry(1,28,18),maskMat,0,.03,.77);mask.scale.set(.73,.41,.30);eyeMaterial=eye;for(const x of [-.29,.29])eyes.push(mesh(new T.CapsuleGeometry(.064,.16,5,8),eye,x,.04,1.055));halo=mesh(new T.TorusGeometry(1.34,.042,10,64),gold);halo.rotation.set(1.24,-.23,-.24);mesh(new T.SphereGeometry(.115,14,12),gold,1.27,.41,0);
  }
  renderer.domElement.setAttribute('aria-hidden','true');renderer.domElement.classList.add('art98-webgl');host.append(renderer.domElement);host.classList.add('rendered');
  const draw=()=>{const active=instance?.renderer===renderer?instance.host:host;const w=active.clientWidth,h=active.clientHeight;if(!w||!h||document.hidden)return;if(renderer.domElement.width!==Math.floor(w*renderer.getPixelRatio())||renderer.domElement.height!==Math.floor(h*renderer.getPixelRatio()))renderer.setSize(w,h,false);if(kind!=='home')camera.aspect=w/h;camera.updateProjectionMatrix();renderer.render(scene,camera)};
  const observer=new ResizeObserver(draw);observer.observe(host);draw();
  instance={renderer,scene,group,observer,host,kind,dark:night(),draw,frame:0,eyes,halo,eyeMaterial};if(kind==='chat'){host.dataset.artState=chatMode;chatMotion(host,instance)}else motion101(host,instance);
  const initial=group.rotation.y,start=performance.now();function animate(t){if(!instance||instance.host!==host||document.hidden)return;const f=Math.min(1,(t-start)/750);group.rotation.y=initial-(kind==='home'?.022:.3)*(1-f)**2;draw();if(f<1)instance.frame=requestAnimationFrame(animate)}if(kind!=='chat')instance.frame=requestAnimationFrame(animate);
  renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();if(instance?.renderer!==renderer)return;instance.host.classList.remove('rendered');failed=true;clean()},{once:true});
 }
 let lastView=null,lastPage='';
 function mount(view,page){
  lastView=view;lastPage=page;
  let host=null;
  if(page==='home')host=summit(view);
  else if(page==='chat'){const slot=view.querySelector('.chat101-orb-slot');if(slot){slot.replaceChildren();host=document.createElement('span');host.className='decor3d decor3d-chat art98-mascot art101-orb';host.setAttribute('aria-hidden','true');host.innerHTML=mascot();host.dataset.artState=chatMode;slot.append(host)}}
  else if(page==='projects'){
   const target=view.querySelector('.head'),title=target?.firstElementChild;
   if(title){title.querySelector('.decor3d')?.remove();title.classList.remove('decor3d-title');if(page==='chat'||enabled()){host=document.createElement('span');host.className='decor3d decor3d-'+page;host.setAttribute('aria-hidden','true');if(page==='chat'){host.classList.add('art98-mascot');host.innerHTML=mascot()}title.classList.add('decor3d-title');title.prepend(host)}}
  }
  if(!host||!enabled()){clean();return}
  if(instance?.kind===page&&instance.dark===night()&&supported(page)&&!failed){instance.observer.disconnect();instance.host=host;host.append(instance.renderer.domElement);host.classList.add('rendered');instance.observer.observe(host);if(page==='chat')chatMotion(host,instance);else motion101(host,instance);instance.draw();return}
  clean();if(!supported(page)||failed)return;const ticket=seq;
  let near=false,loading=false;
  // Wait until the optional ornament actually intersects the visible page.
  // Non-projects don't need the extra RoundedBoxGeometry module.
  const load=async()=>{
   if(loading||!near||!enabled()||document.hidden||!host.isConnected||ticket!==seq||!supported(page)||failed)return;
   loading=true;
   try{
    library=library||import('/assets/three.module.js');
    const T=await library;
    if(ticket!==seq||!host.isConnected||!enabled()||document.hidden||!supported(page))return;
    const RoundedBoxGeometry=page==='projects'?(await (rounded=rounded||import('/assets/rounded-box-geometry.js'))).RoundedBoxGeometry:null;
    if(ticket!==seq||!host.isConnected||!enabled()||document.hidden||!supported(page))return;
    visible?.disconnect();visible=null;pendingLoad=null;
    build(T,RoundedBoxGeometry,host,page);
   }catch{
    if(ticket!==seq)return;
    failed=true;host.classList.remove('rendered');clean();
   }finally{loading=false}
  };
  pendingLoad=load;
  if('IntersectionObserver' in window){visible=new IntersectionObserver(entries=>{near=entries.some(e=>e.isIntersecting);if(near)load()},{rootMargin:'60px'});visible.observe(host)}else {near=true;load()}
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&instance){cancelAnimationFrame(instance.frame)}else if(instance)instance.draw();else if(!document.hidden)pendingLoad?.()});
 for(const q of ['(prefers-reduced-motion: reduce)','(min-width: 720px)'])matchMedia(q).addEventListener('change',()=>{if(lastView?.isConnected)mount(lastView,lastPage)});
 window.SimbaDecor3D={mount,enabled,toggle,setEnabled,available:()=>supported(lastPage)&&!failed,celebrate,chatState};
})();
