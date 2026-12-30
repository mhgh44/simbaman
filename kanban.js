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
 function boardInfo(root,kind){
  const legacy=kind!=='custom'&&root?.querySelector('#task-views-holder>.lanes');
  if(legacy)return {el:legacy,kind:'legacy',list:'.lane-list',card:'.card',key:x=>x.dataset.state,id:x=>x.dataset.flip};
  const custom=kind!=='legacy'&&root?.querySelector('#task-views-holder .tv-board-wrap');
  return custom?{el:custom,kind:'custom',list:'.tv-lane-body',card:'.tv-card',key:x=>x.closest('[data-tv-lane]')?.dataset.tvLane,id:x=>x.dataset.tvCard}:null;
 }
 function snapshot(root){
  const b=boardInfo(root);if(!b)return null;
  return {kind:b.kind,left:b.el.scrollLeft,lanes:[...b.el.querySelectorAll(b.list)].map(list=>{const box=list.getBoundingClientRect(),anchor=[...list.querySelectorAll(':scope>'+b.card)].find(card=>card.getBoundingClientRect().bottom>=box.top+1);return {state:b.key(list),top:list.scrollTop,id:anchor?b.id(anchor):null,offset:anchor?anchor.getBoundingClientRect().top-box.top:0}})};
 }
 function restore(root,snap){
  if(!root||!snap)return;const b=boardInfo(root,snap.kind);if(!b){root._simbaBoardScroll=snap;return}
  delete root._simbaBoardScroll;b.el.scrollLeft=snap.left;
  for(const a of snap.lanes){const list=Array.from(b.el.querySelectorAll(b.list)).find(x=>b.key(x)===a.state);if(!list)continue;list.scrollTop=a.top;const card=a.id?Array.from(list.querySelectorAll(':scope>'+b.card)).find(c=>b.id(c)===a.id):null;if(card)list.scrollTop+=card.getBoundingClientRect().top-list.getBoundingClientRect().top-a.offset}
 }
 function restorePending(root){if(root?._simbaBoardScroll)restore(root,root._simbaBoardScroll)}
 function init(root,manual,onDrop,onCancel){
  destroy();if(!window.Sortable)return;
  for(const list of root.querySelectorAll('.lane-list')){
   instances.push(new Sortable(list,{group:'simba-board',draggable:'.card',handle:'.drag-handle',animation:matchMedia('(prefers-reduced-motion: reduce)').matches?0:160,sort:manual,delay:140,delayOnTouchOnly:true,touchStartThreshold:4,forceFallback:true,fallbackOnBody:true,scroll:true,bubbleScroll:true,forceAutoScrollFallback:true,scrollSensitivity:56,scrollSpeed:20,emptyInsertThreshold:34,ghostClass:'sortable-ghost',chosenClass:'sortable-chosen',dragClass:'sortable-drag',onStart(){dragging=true;document.body.classList.add('sortable-active')},onEnd(e){
    const cards=[...e.to.querySelectorAll(':scope > .card')],i=cards.indexOf(e.item),id=e.item.dataset.drag,state=Number(e.to.dataset.state),prev=cards[i-1]?.dataset.drag||'',next=cards[i+1]?.dataset.drag||'';
    const changed=e.from!==e.to||manual&&e.oldIndex!==e.newIndex;
    dragging=false;clickGuard=Date.now()+250;document.body.classList.remove('sortable-active');
    queueMicrotask(()=>{if(changed&&id&&[0,1,2].includes(state))onDrop({id,state,prev,next,manual});else onCancel()});
   }}));
  }
 }
 window.SimbaKanban={init,destroy,move,snapshot,restore,restorePending,active:()=>dragging,suppressClick:()=>Date.now()<clickGuard};
})();
