/* Responsive standalone Three.js hourglass, adapted from the supplied Simba preview.
   Loaded only from an already-warmed cache. No dependency of application readiness. */
import * as T from '/assets/three.module.js';
export function mountHourglass(container,{dark=false,isActive=()=>true}={}){
 const canvas=document.createElement('canvas');canvas.setAttribute('aria-hidden','true');
 let play=()=>{},turn=()=>{},renderer,scene,observer,frame=0,disposed=false,mode='loading',time=0,last=0,flow=0,turnStart=0,flipping=false,resources=[];
 const cleanup=()=>{if(disposed)return;disposed=true;cancelAnimationFrame(frame);observer?.disconnect();document.removeEventListener('visibilitychange',play);container.removeEventListener('click',turn);canvas.removeEventListener('webglcontextlost',lost);if(scene){const g=new Set(),m=new Set();scene.traverse(o=>{if(o.geometry)g.add(o.geometry);if(o.material)for(const x of [].concat(o.material))m.add(x)});for(const x of g)x.dispose();for(const x of m)x.dispose()}renderer?.dispose();canvas.remove();container.removeAttribute('data-webgl');container.removeAttribute('data-turning');container.disabled=true};
 function lost(e){e.preventDefault();cleanup()}
 const PI=Math.PI,sin=Math.sin,cos=Math.cos,V=(x,y,z)=>new T.Vector3(x,y,z);
 try{
 renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'low-power'});renderer.setClearColor(0,0);renderer.setPixelRatio(Math.min(1.5,devicePixelRatio||1));
 scene=new T.Scene();const camera=new T.OrthographicCamera(-2.22,2.22,1.98,-1.7,.1,30);camera.position.set(0,1.52,8);camera.lookAt(0,0,0);
 function group(parent,x=0,y=0,z=0){const g=new T.Group();g.position.set(x,y,z);parent.add(g);return g}
 function mat(c,o={}){return new T.MeshStandardMaterial({color:c,roughness:.55,...o})}
 function mesh(p,g,m,x,y,z){const o=new T.Mesh(g,m);p.add(o);o.position.set(x,y,z);return o}
 const hemi=new T.HemisphereLight(0xfffaf1,0xf5c4ba,1.71);scene.add(hemi);
 function light(c,k,x,y,z){const l=new T.DirectionalLight(c,k);l.position.set(x,y,z);scene.add(l)}
 light(0xfff9f0,2.27,-4,7,4);light(0xffecd4,2.84,3.8,4,-4.8);light(0xdce9ff,.67,5,1.4,1.8);
 const all=group(scene),body=group(all,0,.196,-.13),hour=group(body);
const night={value:0}
const optics=`
 varying vec3 v,n,p;
 uniform float night;
 float band(float a,float w){return exp(-a*a/(w*w));}
 float panel(float x,float at,float w,float blur){return 1.-smoothstep(w,w+blur,abs(x-at));}
`
function finish(fragment,opts={}){
 return new T.ShaderMaterial({uniforms:{night},vertexShader:`
 varying vec3 v,n,p;
 void main(){
   vec4 pos=modelViewMatrix*vec4(position,1.);
   v=pos.xyz;n=normalMatrix*normal;p=position;
   gl_Position=projectionMatrix*pos;
 }`,fragmentShader:optics+fragment,...opts})
}
const crystal=finish(`
void main(){
 vec3 N=normalize(n);float x=N.x,y=N.y,z=abs(N.z);
 float s=x+0.12*y;float lip=smoothstep(.71,.95,abs(p.y));
 float edge=pow(1.-z,2.);
 float ref=panel(s,-.56,.055,.05)*(.34+.6*smoothstep(-.8,.4,p.y))+panel(s,-.685,.009,.014)*.57;
 ref+=panel(x,.69,.018,.035)*.72+.57*band(x-.36,.15)*band(y-.56,.24);
 ref+=band(x+.26,.33)*band(y-.66,.09)*.59+.69*band(abs(x)-.93,.031);
 float low=band(y+.56,.12)*.36;
 vec3 c=mix(vec3(.69,.86,.84),vec3(.39,.66,.68),night);
 c=mix(c,vec3(.09,.39,.39),clamp(.17+edge+lip*.48+low-.295*y,0.,.94));
 c=mix(c,vec3(.98,1.,1.),min(1.,ref*1.72));
 float opacity=.11+edge*.72+.14*lip+ref*.78+low;
 if(!gl_FrontFacing){opacity=.11+.32*edge+.2*lip+.12*abs(y);c=mix(vec3(.93,.99,.96),vec3(.17,.55,.49),edge+.17);}
 gl_FragColor=vec4(c,min(.97,opacity));
}`,{transparent:true,side:T.DoubleSide,depthWrite:false})
function metal(teal){
 return finish(`
 void main(){
 vec3 N=normalize(n);
 float f=N.x+.045*N.y;
 float shine=.48*band(f+.53,.135)+.41*band(f+.32,.036)+.30*band(f-.76,.115)+.11*band(f-.5,.022);
 float dark= .16*band(f+.03,.17)+.29*band(f+.87,.09);
 vec3 tint=${teal?'vec3(.058,.49,.415)':'vec3(.88,.68,.39)'};
 vec3 c=tint*(.94+.28*N.y-.18*N.x-dark);
 c=mix(c,vec3(.99,.97,.86),shine*(1.-abs(N.y))*${teal?'.56':'1.4'});
 c+=band(N.y-.65,.203)*.32+band(N.y+.45,.15)*.096;
 float top=smoothstep(.89,1.,N.y);
 float rr=length(p.xz);
 c+=top*(.038-.09*p.x-.096*p.z+band(p.x-.4*p.z+.35,.24)*.155);
 c*=1.-.085*band(rr-.608,.026)*top;
 c*=1.-.095*night;
 gl_FragColor=vec4(c,1.);
 }`)
}
const brass=metal(false),enamel=metal(true)
function lathe(parent,coords,m,offset=0){
 return mesh(parent,new T.LatheGeometry(coords.map(([r,y])=>new T.Vector2(r,y)),64),m,0,offset,0)
}
function rim(r,y,d,b,m){
 const f=d/2,profile=[[0,-f]]
 for(let j=0;j<=16;j++){
  const a=-PI/2+PI*j/16
  profile.push([r-b+b*cos(a),Math.sign(a)*(f-b)+b*sin(a)])
 }
 profile.push([0,f]);lathe(hour,profile,m,y)
}
for(const side of [-1,1]){
 rim(.694,side*.938,.054,.021,brass)
 rim(.771,side*1.016,.134,.042,enamel)
 rim(.773,side*1.034,.015,.006,brass)
 rim(.695,side*1.083,.015,.007,enamel)
 const fillet=mesh(hour,new T.TorusGeometry(.637,.007,10,128),brass,0,side*1.09,0)
 fillet.rotation.x=PI/2
}

function glassWidth(y){
 const h=Math.abs(y)
 return .068+.568*(1-Math.exp(-4.45*Math.pow(h,1.58)))-.15*Math.pow(h,16)
}
const samples=(n,f)=>Array.from({length:n+1},(_,i)=>f(i/n))
const vessel=lathe(hour,samples(96,t=>[glassWidth(1.86*t-.93),1.86*t-.93]),crystal)
vessel.renderOrder=10
const sand=finish(`
 void main(){
  vec3 N=normalize(n);float d=max(0.,dot(N,normalize(vec3(-.69,.75,.66))));
  vec3 c=mix(vec3(.79,.408,.09),vec3(1.,.797,.338),d);
  c=mix(c,vec3(1.,.887,.56),.47*max(0.,N.y));
  c+=.09*band(N.x-.82,.13);
  c*=1.-.19*smoothstep(.808,.94,abs(p.y));
  vec3 g=floor(p*155.);
  float grain=fract(sin(dot(mod(g,106.),vec3(36.76,64.12,12.95)))*4357.);
  c+=(grain-.45)*.121;
  gl_FragColor=vec4(c,1.);
 }`)
let topSand,baseSand,lastAmount=-1
function cut(amount){
 if(Math.abs(amount-lastAmount)<.012)return
 lastAmount=amount
 const w=y=>glassWidth(y)-.046
 if(topSand){hour.remove(topSand,baseSand);topSand.geometry.dispose();baseSand.geometry.dispose()}
 const h=.595-.18*amount,R=w(h)
 topSand=lathe(hour,[...samples(28,t=>[w(t*h),t*h]),...samples(10,t=>[R*(1-t),h-.058*t*t*t])],sand)
 const y=.795-.119*amount
 baseSand=lathe(hour,[...samples(16,t=>[w(.916-(.916-y)*t),-.916+(.916-y)*t]),...samples(25,t=>[w(y)*(1-t),-y+(.217+.038*amount)*(1-Math.pow(1-t,1.46))])],sand)
}
const stream=new T.InstancedMesh(new T.IcosahedronGeometry(.009,0),mat('#fcb32e'),64)
hour.add(stream)
const grain=new T.Object3D()
function fall(t,amount){
 const length=.596-.157*amount
 for(let i=0;i<stream.count;i++){
  const h=(i*.618034+t*1.76)%1
  const spread=.008+h*h*.015
  grain.position.set(sin(i*22.87)*spread,-length*(.31*h+.69*h*h),cos(i*13.04)*spread)
  grain.scale.set(1,1+h,1);grain.updateMatrix()
  stream.setMatrixAt(i,grain.matrix)
 }
 stream.instanceMatrix.needsUpdate=true
}


 night.value=dark?1:0;
 function draw(){if(disposed)return;const dt=time-turnStart,u=T.MathUtils.smoothstep(dt,.02,1.08);if(flipping&&dt>1.08){flow=0;flipping=false;container.removeAttribute('data-turning')}
 const flip=flipping?u:0;const breathe=sin(time*.91);all.rotation.set(.022,-.045,.001);all.position.y=.008*breathe;body.position.y=.196+.013*breathe+.079*sin(PI*flip);body.scale.setScalar(1.324);body.rotation.z=.013-PI*flip;
 const amount=Math.min(flow/15,1);cut(flipping?amount*(1-u):amount);hour.rotation.z=flipping&&u>.5?PI:0;stream.visible=!flipping;if(stream.visible)fall(flow,amount);renderer.render(scene,camera)}
 function resize(){if(disposed)return;const w=Math.max(1,container.clientWidth),h=Math.max(1,container.clientHeight);renderer.setSize(w,h,false);draw()}
 turn=function(){if(disposed||flipping||!isActive())return;flipping=true;turnStart=time;container.setAttribute('data-turning','')}
 function run(now){frame=0;if(disposed||document.hidden||!isActive())return;if(now-last>=40){const dt=Math.min(.07,(now-last)/1000);last=now;time+=dt;if(!flipping){flow+=dt;if(flow>=15)turn()}draw()}frame=requestAnimationFrame(run)}
 play=function(){if(!frame&&!disposed&&!document.hidden&&isActive()){last=performance.now();frame=requestAnimationFrame(run)}}
 function setMode(next){if(mode===next)return;mode=next;if(next==='slow'){flow=Math.max(flow,9);draw()}}
 canvas.addEventListener('webglcontextlost',lost);container.append(canvas);container.addEventListener('click',turn);document.addEventListener('visibilitychange',play);observer=new ResizeObserver(resize);observer.observe(container);resize();container.setAttribute('data-webgl','');container.disabled=false;play();return {dispose:cleanup,setMode};
 }catch(e){cleanup();throw e}
}
