/* Dedicated opt-in, single active account per browser. No document, body or attachment storage. */
window.SimbaOffline=(()=>{
 const dbp=()=>new Promise((resolve,reject)=>{const r=indexedDB.open('simba-offline-v2',1);r.onupgradeneeded=()=>r.result.createObjectStore('state');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)})
 async function tx(mode,fn){const db=await dbp();try{return await new Promise((ok,no)=>{const t=db.transaction('state',mode),s=t.objectStore('state');let value;const r=s.get('active');r.onsuccess=()=>{try{value=fn(r.result||null,s)}catch(e){t.abort();no(e)}};t.oncomplete=()=>ok(value);t.onerror=t.onabort=()=>no(t.error||Error('offline transaction'))})}finally{db.close()}}
 const load=()=>tx('readonly',x=>x)
 const purge=()=>tx('readwrite',(_,s)=>s.clear())
 async function remember(uid,rows,write){return tx('readwrite',(old,s)=>{if(old&&old.uid!==uid)s.clear();const queue=old?.uid===uid?(old.queue||[]):[];s.put({uid,ts:Date.now(),until:Date.now()+28800000,write,rows,queue},'active')})}
 async function enqueue(uid,id,version,action,patch){return tx('readwrite',(old,s)=>{if(!old||old.uid!==uid||!old.write||old.until<Date.now())throw Error('offline unavailable');if(old.queue.length>=100)throw Error('queue full');if(old.queue.some(q=>q.id===id))throw Error('pending change');old.queue.push({uid,id,version,action,patch,key:crypto.randomUUID()});s.put(old,'active')})}
 async function remove(uid,key){return tx('readwrite',(old,s)=>{if(old?.uid!==uid)return;old.queue=old.queue.filter(q=>q.key!==key);s.put(old,'active')})}
 async function mark(uid,key,status){return tx('readwrite',(old,s)=>{if(old?.uid!==uid)return;const q=old.queue.find(q=>q.key===key);if(q)q.status=status;s.put(old,'active')})}
 async function pushOwner(uid){return tx('readwrite',(_,s)=>uid==null?s.delete('push-meta'):s.put(uid,'push-meta'))}
 return {load,purge,remember,enqueue,remove,mark,pushOwner}

})()
