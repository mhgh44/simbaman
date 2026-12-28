/* Adapter for SortableJS; only the board uses this, not calendar/list drag. */
(()=>{
 let instances=[],dragging=false,clickGuard=0;
 function destroy(){instances.forEach(i=>i.destroy());instances=[];dragging=false;document.body?.classList.remove('sortable-active')}
 function move(tasks,id,state,prev,next,manual,fix){
  const at=tasks.findIndex(t=>t.id===id);if(at<0||![0,1,2].includes(state))return false;
  const item=tasks[at],old={...item};
  if(!manual&&state===item.state)return false;
  item.state=state;fix?.(item,old);
  if(manual){
   tasks.splice(at,1);
   const p=tasks.findIndex(t=>t.id===prev&&t.state===state),n=tasks.findIndex(t=>t.id===next&&t.state===state);
   let pos=n>=0?n:p>=0?p+1:tasks.findLastIndex(t=>t.state===state)+1;
   if(!pos&&n<0&&p<0)pos=Math.min(at,tasks.length);
   tasks.splice(pos,0,item);
  }
  return true;
 }
 function init(root,manual,onDrop,onCancel){
  destroy();if(!window.Sortable)return;
  for(const list of root.querySelectorAll('.lane-list')){
   instances.push(new Sortable(list,{group:'simba-board',draggable:'.card',handle:'.drag-handle',animation:matchMedia('(prefers-reduced-motion: reduce)').matches?0:160,sort:manual,delay:140,delayOnTouchOnly:true,touchStartThreshold:4,forceFallback:true,fallbackOnBody:true,scroll:true,scrollSensitivity:60,scrollSpeed:16,emptyInsertThreshold:20,ghostClass:'sortable-ghost',chosenClass:'sortable-chosen',dragClass:'sortable-drag',onStart(){dragging=true;document.body.classList.add('sortable-active')},onEnd(e){
    const cards=[...e.to.querySelectorAll(':scope > .card')],i=cards.indexOf(e.item),id=e.item.dataset.drag,state=Number(e.to.dataset.state),prev=cards[i-1]?.dataset.drag||'',next=cards[i+1]?.dataset.drag||'';
    const changed=e.from!==e.to||manual&&e.oldIndex!==e.newIndex;
    dragging=false;clickGuard=Date.now()+250;document.body.classList.remove('sortable-active');
    queueMicrotask(()=>{if(changed&&id&&[0,1,2].includes(state))onDrop({id,state,prev,next,manual});else onCancel()});
   }}));
  }
 }
 window.SimbaKanban={init,destroy,move,active:()=>dragging,suppressClick:()=>Date.now()<clickGuard};
})();
