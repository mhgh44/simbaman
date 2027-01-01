const version='simba-shell-63',files=['/offline.html','/offline.js','/offline-store.js','/assets/simba-192.png','/assets/simba-96.png']
const bootCache='simba-public-boot-133',bootFiles=["/boot-core.js?v=133-task-panel", "/boot-features.js?v=133-task-panel", "/boot-extra.js?v=135-current-guide", "/style.css?v=136-hourglass", "/app.js?v=133-task-panel"];
async function cacheBoot(request){const c=await caches.open(bootCache);const hit=await c.match(request);if(hit)return hit;const r=await fetch(request);if(r.ok&&r.type!=='opaque')try{await c.put(request,r.clone())}catch{}return r}
const artCache='simba-boot-art-r188',artFiles=['/assets/three.module.js','/assets/three.core.js','/assets/simba-boot-hourglass-136.js'];
async function cacheArt(request){let c;try{c=await caches.open(artCache);const hit=await c.match(request);if(hit)return hit}catch{}const r=await fetch(request);if(c&&r.ok&&r.type!=='opaque')try{await c.put(request,r.clone())}catch{}return r}
async function warmOfflineShell(){const c=await caches.open(version);await Promise.all(files.map(async path=>{if(await c.match(path))return;const r=await fetch(new Request(path,{cache:'reload',credentials:'omit'}));if(!r.ok||r.type==='opaque')throw Error('offline shell incomplete');await c.put(path,r)}));}
async function navigateOrOffline(request){try{const r=await fetch(request);if(r.ok)await r.clone().arrayBuffer();return r}catch{const c=await caches.open(version),saved=await c.match('/offline.html');if(saved)return saved;const prior=await caches.match('/offline.html');return prior||Response.error()}}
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
