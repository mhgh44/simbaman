/* Dashboard charts: Chart.js (MIT), with exact accessible counts. */
(() => {
 let instances=[];
 const counts=tasks=>[0,1,2].map(state=>tasks.filter(t=>t.state===state).length);
 function data(tasks,people) {
  const members=new Map();
  for(const t of tasks){
   const key=t.uid==null||!t.uid?'unassigned':String(t.uid);
   const name=people.find(p=>String(p.id)===key)?.name||t.owner||'بدون مسئول';
   if(!members.has(key))members.set(key,{name,counts:[0,0,0]});
   if([0,1,2].includes(t.state))members.get(key).counts[t.state]++;
  }
  return {counts:counts(tasks),members:[...members.values()].sort((a,b)=>b.counts.reduce((x,y)=>x+y,0)-a.counts.reduce((x,y)=>x+y,0)||a.name.localeCompare(b.name,'fa'))};
 }
 function destroy(){for(const chart of instances)chart.destroy();instances=[]}
 function draw(root,d,labels) {
  destroy();
  if(!window.Chart||!d.counts.some(Boolean))return;
  const css=getComputedStyle(document.documentElement),ink=css.getPropertyValue('--ink').trim(),sub=css.getPropertyValue('--sub').trim(),line=css.getPropertyValue('--line').trim(),paper=css.getPropertyValue('--paper').trim();
  const colors=['#8792a8',css.getPropertyValue('--accent').trim(),css.getPropertyValue('--green').trim()];
  const animation=matchMedia('(prefers-reduced-motion: reduce)').matches?false:{duration:180};
  const font={family:css.getPropertyValue('--font').trim()||'vazir',size:11};
  const fa=v=>Number(v).toLocaleString('fa-IR');
  const tooltip={rtl:true,textDirection:'rtl',bodyFont:font,titleFont:font,callbacks:{label:c=>labels[c.datasetIndex]&&c.chart.config.type==='bar'?labels[c.datasetIndex]+': '+fa(c.parsed.x):c.label+': '+fa(c.raw)}};
  const status=root.querySelector('#project-status-chart'),work=root.querySelector('#project-work-chart');
  if(status)instances.push(new Chart(status,{type:'doughnut',data:{labels,datasets:[{data:d.counts,backgroundColor:colors,borderColor:paper,borderWidth:3,hoverOffset:4}]},options:{responsive:true,maintainAspectRatio:false,cutout:'63%',animation,plugins:{legend:{display:false},tooltip}}}));
  if(work&&d.members.length)instances.push(new Chart(work,{type:'bar',data:{labels:d.members.map(m=>m.name),datasets:labels.map((label,i)=>({label,data:d.members.map(m=>m.counts[i]),backgroundColor:colors[i],borderRadius:3,maxBarThickness:22}))},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,animation,scales:{x:{beginAtZero:true,stacked:true,reverse:true,ticks:{precision:0,color:sub,font,callback:fa},grid:{color:line}},y:{position:'right',stacked:true,ticks:{color:ink,font},grid:{display:false}}},plugins:{legend:{display:false},tooltip}}}));
 }
 window.SimbaProjectCharts={data,draw,destroy};
})();
