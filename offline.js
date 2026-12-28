const saved=JSON.parse(localStorage.getItem('simba-last')||'null')
const rows=document.getElementById('rows'),form=document.getElementById('draft')
function paint(){
 rows.replaceChildren()
 if(!saved||saved.until<Date.now()){form.hidden=true;localStorage.removeItem('simba-last');return}
 document.getElementById('status').textContent='آخرین دریافت '+new Date(saved.ts).toLocaleString('fa-IR')+' · با اتصال دوباره، وظایف جدید همگام می‌شوند.'
 form.hidden=!saved.write
 for(const x of [...JSON.parse(localStorage.getItem('simba-queue-'+saved.uid)||'[]'),...saved.tasks]){
 const row=document.createElement('p');row.className='panel';row.textContent=x.title+' · '+(['برای انجام','در حال انجام','انجام شده'][x.state]||'در انتظار ارسال')+(x.due?' · '+new Date(x.due+'T12:00').toLocaleDateString('fa-IR'):'');rows.append(row)
 }
}
form.onsubmit=e=>{e.preventDefault();if(!saved||saved.until<Date.now())return paint()
 const title=form.elements.title.value.trim();if(!title)return
 const k='simba-queue-'+saved.uid,q=JSON.parse(localStorage.getItem(k)||'[]')
 q.push({uid:saved.uid,title,id:crypto.randomUUID()});localStorage.setItem(k,JSON.stringify(q));form.reset();paint()}
paint()
addEventListener('online',()=>location.replace('/'))
if(saved)setTimeout(()=>location.reload(),Math.max(1000,saved.until-Date.now()+100))
