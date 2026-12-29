const version='simba-shell-14',files=['/offline.html','/offline.js','/style.css?v=9','/modern.css?v=7','/assets/simba-192.png','/assets/simba-96.png','/assets/vazirmatn.woff2']
self.addEventListener('install',e=>e.waitUntil(caches.open(version).then(c=>c.addAll(files)).then(()=>self.skipWaiting())))
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('simba-shell-')&&k!==version).map(k=>caches.delete(k)))).then(()=>self.clients.claim())))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url)
 if(u.origin!==location.origin||e.request.method!=='GET')return
 if(e.request.mode==='navigate'&&u.pathname==='/')e.respondWith((self.navigator.onLine===false?Promise.reject():fetch(e.request)).catch(()=>caches.match('/offline.html')))
 else if(files.includes(u.pathname+u.search))e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request)))
})
self.addEventListener('push',e=>e.waitUntil(self.registration.showNotification('سیمبا',{body:'اعلان تازه‌ای دارید. برای مشاهده وارد سیمبا شوید.',icon:'/assets/simba-192.png',badge:'/assets/simba-96.png',lang:'fa',dir:'rtl',data:{id:e.data?.json()?.id},tag:'simba-'+(e.data?.json()?.id||Date.now())})))
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:'window'}).then(ws=>{
 const id=String(e.notification.data?.id||'')
 const valid=/^[0-9]+$/.test(id)
 const w=ws.find(w=>new URL(w.url).pathname==='/')
 if(w){w.postMessage(valid?{alertId:id}:'alerts');return w.focus()}
 return self.clients.openWindow(valid?'/#alert='+id:'/#alerts')
}))})
