const version='simba-shell-29',files=['/offline.html','/offline.js','/offline-store.js','/style.css?v=9','/modern.css?v=7','/assets/simba-192.png','/assets/simba-96.png','/assets/vazirmatn.woff2']
self.addEventListener('install',e=>e.waitUntil(caches.open(version).then(c=>c.addAll(files))))
self.addEventListener('message',e=>{if(e.data==='activate-update')e.waitUntil(self.skipWaiting());else if(e.data?.type==='pwa-version'&&e.ports?.[0])e.ports[0].postMessage({version})})
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('simba-shell-')&&k!==version).map(k=>caches.delete(k)))).then(()=>self.clients.claim())))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url)
 if(u.origin!==location.origin||e.request.method!=='GET')return
 if(e.request.mode==='navigate'&&['/','/offline.html'].includes(u.pathname))e.respondWith(fetch(e.request).catch(()=>caches.match('/offline.html')))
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
