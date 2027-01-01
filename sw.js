const version='simba-shell-68',files=['/offline.html','/offline.js','/offline-store.js','/assets/simba-192.png','/assets/simba-96.png']
const bootCache='simba-public-boot-133',bootFiles=["/boot-core.js?v=133-task-panel", "/boot-features.js?v=133-task-panel", "/boot-extra.js?v=139-guide-ack", "/style.css?v=141-native-settings", "/app.js?v=141-native-settings"];
async function cacheBoot(request){const c=await caches.open(bootCache);const hit=await c.match(request);if(hit)return hit;const r=await fetch(request);if(r.ok&&r.type!=='opaque')try{await c.put(request,r.clone())}catch{}return r}
const artCache='simba-boot-art-r188',artFiles=['/assets/three.module.js','/assets/three.core.js','/assets/simba-boot-hourglass-136.js'];
async function cacheArt(request){let c;try{c=await caches.open(artCache);const hit=await c.match(request);if(hit)return hit}catch{}const r=await fetch(request);if(c&&r.ok&&r.type!=='opaque')try{await c.put(request,r.clone())}catch{}return r}
// The offline shell contains only public files, independent of user offline permission.
const priorShell='simba-shell-67',navIdleMs=6500;
async function warmOfflineShell(){const c=await caches.open(version);await Promise.all(files.map(async path=>{if(await c.match(path))return;let prior;if(!['/offline.html','/offline.js'].includes(path)&&await caches.has(priorShell))prior=await (await caches.open(priorShell)).match(path);if(prior?.ok){await c.put(path,prior);return}const r=await fetch(new Request(path,{cache:'reload',credentials:'omit'}));if(!r.ok||r.type==='opaque')throw Error('offline shell incomplete');await c.put(path,r)}));}
async function offlineResponse(){
 try{for(const name of [version,priorShell]){if(!await caches.has(name))continue;const c=await caches.open(name),[page,theme,store]=await Promise.all(['/offline.html','/offline.js','/offline-store.js'].map(x=>c.match(x)));if(page&&theme&&store)return page}}catch{}
 // Storage can be evicted; an active worker can still return a public, self-contained page.
 const html='<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>سیمبا · اتصال</title><style>body{margin:0;min-height:100dvh;display:grid;place-items:center;background:#fff;color:#202728;font:16px/1.8 Tahoma,sans-serif;text-align:center;padding:20px;box-sizing:border-box}main{max-width:400px;border:1px solid #ddd;border-radius:20px;padding:24px}a{display:block;background:#9b2c5e;color:white;border-radius:12px;padding:13px;text-decoration:none}h1{font-size:23px}@media(prefers-color-scheme:dark){body{background:#161b1f;color:#f5f5f5}main{border-color:#444}a{background:#d795b4;color:#171717}}</style><main><p>سیمبا</p><h1>اتصال به سیمبا برقرار نیست</h1><p>اتصال را بررسی کنید و دوباره وارد سامانه شوید.</p><a href="/">بررسی دوبارهٔ اتصال</a></main></html>';
 return new Response(html,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none';style-src 'unsafe-inline';base-uri 'none';frame-ancestors 'none'"}});
}
async function navigateOrOffline(request){
 const u=new URL(request.url);
 if(self.navigator.onLine===false||(u.pathname==='/offline.html'&&u.searchParams.get('local')==='1'))return offlineResponse();
 const controller=new AbortController();let timer,ended=false,rejectIdle;
 const stalled=new Promise((_,no)=>{rejectIdle=no});
 const arm=()=>{clearTimeout(timer);if(!ended)timer=setTimeout(()=>{controller.abort();rejectIdle(Error('navigation inactive'))},navIdleMs)};
 const transfer=(async()=>{arm();const r=await fetch(request,{signal:controller.signal});if(!r.ok)return r;const reader=r.clone().body?.getReader();if(reader){try{for(;;){arm();const chunk=await reader.read();if(chunk.done)break}}finally{reader.releaseLock()}}return r})();
 try{return await Promise.race([transfer,stalled])}catch{controller.abort();return offlineResponse()}finally{ended=true;clearTimeout(timer)}
}
self.addEventListener('install',e=>e.waitUntil(warmOfflineShell()))
self.addEventListener('message',e=>{if(e.data?.type==='warm-offline-shell')e.waitUntil(warmOfflineShell().catch(()=>{}));else if(e.data?.type==='warm-boot-art')e.waitUntil(Promise.allSettled(artFiles.map(path=>cacheArt(new Request(path)))));else if(e.data==='activate-update')e.waitUntil(self.skipWaiting());else if(e.data?.type==='pwa-version'&&e.ports?.[0])e.ports[0].postMessage({version})})
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>(k.startsWith('simba-shell-')&&k!==version)||(k.startsWith('simba-public-boot-')&&k!==bootCache)).map(k=>caches.delete(k)))).then(()=>self.clients.claim())))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url)
 if(u.origin!==location.origin||e.request.method!=='GET')return
 if(bootFiles.includes(u.pathname+u.search))e.respondWith(cacheBoot(e.request).catch(()=>fetch(e.request)));else if(!u.search&&artFiles.includes(u.pathname))e.respondWith(cacheArt(e.request));else if(e.request.mode==='navigate'&&['/','/offline.html'].includes(u.pathname))e.respondWith(navigateOrOffline(e.request))
 else if(files.includes(u.pathname+u.search))e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request)))
})
async function ownPush(uid){
 if(!Number.isSafeInteger(uid))return false
 return new Promise(resolve=>{let r=indexedDB.open('simba-offline-v2',1);r.onupgradeneeded=()=>r.result.createObjectStore('state');r.onerror=()=>resolve(false);r.onsuccess=()=>{let db=r.result;try{const q=db.transaction('state').objectStore('state').get('push-meta');q.onsuccess=()=>{resolve(q.result===uid);db.close()};q.onerror=()=>{resolve(false);db.close()}}catch{db.close();resolve(false)}}})
}
self.addEventListener('push',e=>{
 let d={};try{d=e.data?.json()||{}}catch{}
 const id=String(d.notification_id||d.id||''),valid=/^[0-9]+$/.test(id)
 e.waitUntil(ownPush(d.uid).then(own=>self.registration.showNotification('سیمبا',{body:own&&typeof d.text==='string'?d.text.slice(0,160):'اعلان تازه‌ای دارید. برای مشاهده وارد سیمبا شوید.',icon:'/assets/simba-192.png',badge:'/assets/simba-96.png',lang:'fa',dir:'rtl',data:valid?{id,kind:d.notification_id?'notification':'alert'}:{},tag:'simba-'+(valid?id:Date.now())})))
})
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(ws=>{
 const id=String(e.notification.data?.id||''),valid=/^[0-9]+$/.test(id),ntf=e.notification.data?.kind==='notification'
 const w=ws.find(w=>new URL(w.url).pathname==='/')
 if(w){w.postMessage(valid?(ntf?{notificationId:id}:{alertId:id}):'alerts');return w.focus()}
 return self.clients.openWindow(valid?(ntf?'/#notification='+id:'/#alert='+id):'/#alerts')
}))})
