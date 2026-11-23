const toggle=document.getElementById('togglePanels');
function setPanelsHidden(hidden){
 document.documentElement.classList.toggle('panels-hidden',hidden);
 toggle.textContent=hidden?'显示面板':'隐藏面板';
 toggle.setAttribute('aria-pressed',String(hidden));
 toggle.title=hidden?'恢复信息面板和操作工具（Esc）':'隐藏信息面板和操作工具，专注查看三维模型';
}
toggle.addEventListener('click',()=>setPanelsHidden(toggle.getAttribute('aria-pressed')!=='true'));
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'&&toggle.getAttribute('aria-pressed')==='true'){
  setPanelsHidden(false);
  toggle.focus({preventScroll:true});
 }
});
