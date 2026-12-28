/* Local-only search with Persian normalization and Fuse.js fuzzy ranking. */
(()=>{
 const norm=s=>String(s??'').normalize('NFKC').toLowerCase().replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[ةۀ]/g,'ه').replace(/[\u064b-\u065f\u0670\u0640]/g,'').replace(/[\u200c\u200d\u200e\u200f]/g,' ').replace(/[۰-۹]/g,d=>String(d.charCodeAt(0)-1776)).replace(/[٠-٩]/g,d=>String(d.charCodeAt(0)-1632)).replace(/\s+/g,' ').trim();
 const compact=s=>s.replace(/\s/g,'');
 function matches(value,q){const a=norm(value),b=norm(q);return !b||a.includes(b)||compact(a).includes(compact(b))}
 function rank(rows,q,limit=8){
  const n=norm(q);if(!n)return rows.slice(0,limit);
  const items=rows.map((r,i)=>({r,i,title:norm(r.title),body:norm(r.body).slice(0,10000),extra:norm(r.extra),id:r.id}));
  const exact=items.filter(x=>matches(x.title,n)||matches(x.body,n)||matches(x.extra,n)).sort((a,b)=>Number(matches(b.title,n))-Number(matches(a.title,n))||a.i-b.i);
  const result=exact.slice(0,limit).map(x=>x.r);
  if(result.length>=limit||n.length<3||!window.Fuse)return result;
  const seen=new Set(exact.map(x=>x.i)),rest=items.filter(x=>!seen.has(x.i));
  const f=new window.Fuse(rest,{includeScore:true,threshold:.28,ignoreLocation:true,keys:[{name:'title',weight:.65},{name:'extra',weight:.2},{name:'body',weight:.15}]});
  return result.concat(f.search(n,{limit:limit-result.length}).map(x=>x.item.r));
 }
 window.SimbaSearch={norm,matches,rank};
})();
