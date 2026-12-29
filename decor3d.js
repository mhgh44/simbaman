/* Optional ornamental Three.js scene: local only, no analytics or user data. */
(()=>{
 const key='simba.decor3d',supported=()=>!navigator.connection?.saveData&&!['slow-2g','2g'].includes(navigator.connection?.effectiveType)&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&matchMedia('(min-width: 720px)').matches;
 // Three.js is an optional device-level preference. An unset key is off:
 // do not fetch ~2.18 MB of modules merely by opening Today's dashboard.
 let preference=false,storageBlocked=false;
 const enabled=()=>{if(!storageBlocked){try{preference=localStorage.getItem(key)==='on'}catch{storageBlocked=true}}return preference};
 let seq=0,instance=null,library=null,rounded=null,visible=null,pendingLoad=null,failed=false;
 function clean(){seq++;visible?.disconnect();visible=null;pendingLoad=null;if(!instance)return;const old=instance;instance=null;cancelAnimationFrame(old.frame);old.observer?.disconnect();old.scene.traverse(x=>{x.geometry?.dispose();if(x.material){for(const m of [].concat(x.material))m.dispose()}});old.renderer.dispose();old.renderer.forceContextLoss();old.renderer.domElement.remove();}
 function build(T,RoundedBoxGeometry,host,kind){
  const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});renderer.setClearColor(0,0);renderer.setPixelRatio(Math.min(1.5,devicePixelRatio||1));renderer.outputColorSpace=T.SRGBColorSpace;
  const scene=new T.Scene(),group=new T.Group();scene.add(group);const camera=new T.PerspectiveCamera(36,1,.1,30);camera.position.set(0,0,4.35);camera.lookAt(0,0,0);
  scene.add(new T.HemisphereLight(0xfffaf0,0x356070,2.4));const light=new T.DirectionalLight(0xfff0cf,3.8);light.position.set(-3,4,5);scene.add(light);const fill=new T.DirectionalLight(0x71c8d0,2);fill.position.set(4,-1,2);scene.add(fill);
  const gold=new T.MeshPhysicalMaterial({color:0xf7b638,roughness:.34,metalness:.16,clearcoat:.4,clearcoatRoughness:.35});const pearl=new T.MeshPhysicalMaterial({color:0xe6f3f5,roughness:.40,metalness:.05,clearcoat:.3});const teal=new T.MeshStandardMaterial({color:0x50acb2,roughness:.35,metalness:.15});
  const mesh=(g,m,x=0,y=0,z=0)=>{const a=new T.Mesh(g,m);a.position.set(x,y,z);group.add(a);return a};
  if(kind==='home'){
   const ring=mesh(new T.TorusGeometry(.89,.15,18,56),gold,-.15,0,0);ring.rotation.set(.63,-.43,-.1);
   mesh(new T.SphereGeometry(.53,24,16),pearl,-.15,0,0);mesh(new T.SphereGeometry(.17,16,12),teal,.94,.46,.12);group.rotation.y=-.12;
  }else if(kind==='projects'){
   for(let i=0;i<3;i++){const a=mesh(new RoundedBoxGeometry(1.32,.82,.22,3,.10),[teal,pearl,gold][i],(i-1)*.19,(i-1)*.16,(i-1)*.29);a.rotation.set(-.35,.35,-.18+i*.06)}group.scale.setScalar(1.05);
  }else{
   mesh(new T.SphereGeometry(.67,28,20),teal);const halo=mesh(new T.TorusGeometry(.84,.09,14,48),gold);halo.rotation.set(.4,.55,-.25);mesh(new T.SphereGeometry(.13,16,12),pearl,.4,.69,.36);
  }
  renderer.domElement.setAttribute('aria-hidden','true');host.append(renderer.domElement);host.classList.add('rendered');
  const draw=()=>{const active=instance?.renderer===renderer?instance.host:host;const w=active.clientWidth,h=active.clientHeight;if(!w||!h||document.hidden)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();renderer.render(scene,camera)};
  const observer=new ResizeObserver(draw);observer.observe(host);draw();
  instance={renderer,scene,group,observer,host,kind,draw,frame:0};
  const initial=group.rotation.y,start=performance.now();function animate(t){if(!instance||instance.host!==host||document.hidden)return;const f=Math.min(1,(t-start)/750);group.rotation.y=initial-.3*(1-f)**2;draw();if(f<1)instance.frame=requestAnimationFrame(animate)}instance.frame=requestAnimationFrame(animate);
  renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();if(instance?.renderer!==renderer)return;instance.host.classList.remove('rendered');failed=true;clean()},{once:true});
 }
 function mount(view,page){
  const sel={home:'.today-hero',projects:'.head',chat:'.head'}[page],target=sel&&view.querySelector(sel);if(!enabled()||!target){clean();return}
  const host=document.createElement('span');host.className='decor3d decor3d-'+page;host.setAttribute('aria-hidden','true');target.classList.add('decor3d-anchor');if(page==='home')target.append(host);else {target.firstElementChild.classList.add('decor3d-title');target.firstElementChild.prepend(host)}
  if(instance?.kind===page&&supported()&&!failed){instance.observer.disconnect();instance.host=host;host.append(instance.renderer.domElement);host.classList.add('rendered');instance.observer.observe(host);instance.draw();return}
  clean();if(!supported()||failed)return;const ticket=seq;
  let near=false,loading=false;
  // Wait until the optional ornament actually intersects the visible page.
  // Non-projects don't need the extra RoundedBoxGeometry module.
  const load=async()=>{
   if(loading||!near||!enabled()||document.hidden||!host.isConnected||ticket!==seq||!supported()||failed)return;
   loading=true;
   try{
    library=library||import('/assets/three.module.js');
    const T=await library;
    if(ticket!==seq||!host.isConnected||!enabled()||document.hidden||!supported())return;
    const RoundedBoxGeometry=page==='projects'?(await (rounded=rounded||import('/assets/rounded-box-geometry.js'))).RoundedBoxGeometry:null;
    if(ticket!==seq||!host.isConnected||!enabled()||document.hidden||!supported())return;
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
 window.SimbaDecor3D={mount,enabled,toggle(){const next=!enabled();if(!storageBlocked){try{localStorage.setItem(key,next?'on':'off')}catch{storageBlocked=true}}preference=next;clean()}};
})();
