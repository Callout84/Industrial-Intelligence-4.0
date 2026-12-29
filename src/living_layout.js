/* Native fullscreen with a usable CSS fallback on restricted browsers. */
(function(){
 const panel=document.querySelector('.factory-panel'),btn=document.getElementById('twin-fullscreen');
 let fallback=false;
 const state=()=>document.fullscreenElement===panel||fallback;
 function update(){
  const on=state();btn.textContent=on?'⛶ Restaurar':'⛶ Tela cheia';
  btn.setAttribute('aria-pressed',String(on));btn.title=on?'Sair da visualização ampliada':'Ampliar fábrica';
  document.body.classList.toggle('living-lock',fallback);
  panel.classList.toggle('living-fullscreen',fallback);
  // FactoryTwin observes the stage dimensions, but a resize event also refreshes Plotly.
  requestAnimationFrame(()=>window.dispatchEvent(new Event('resize')));
 }
 async function toggle(){
  if(document.fullscreenElement===panel){try{await document.exitFullscreen()}catch(e){};update();return}
  if(fallback){fallback=false;update();return}
  try{if(panel.requestFullscreen){await panel.requestFullscreen();update();return}}catch(e){}
  fallback=true;update();
 }
 btn.addEventListener('click',toggle);document.addEventListener('fullscreenchange',update);
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&fallback){fallback=false;update();btn.focus()}});
 const clock=document.getElementById('twin-clock'),stageClock=document.getElementById('twin-stage-clock');
 const metrics=document.getElementById('twin-stage-metrics'),acc=document.getElementById('twin-accumulated');
 const sr=document.getElementById('twin-stage-regime'),ss=document.getElementById('twin-stage-speed'),sd=document.getElementById('twin-stage-day');
 sr.addEventListener('change',()=>document.querySelector('[data-regime="'+sr.value+'"]').click());
 for(const [from,to] of [[ss,'twin-speed'],[sd,'twin-day']])from.addEventListener('change',()=>{const target=document.getElementById(to);target.value=from.value;target.dispatchEvent(new Event('change',{bubbles:true}));});
 document.getElementById('twin-stage-reset').addEventListener('click',()=>document.getElementById('twin-reset').click());
 const fmt=x=>Number.isFinite(x)?x.toLocaleString('pt-BR',{maximumFractionDigits:0}):'—';
 const sync=()=>{stageClock.textContent=clock.textContent;
  const st=window.IndustrialApp?.getState(),f=window.IndustrialApp?.getVisualFrame();
  sr.value=String(window.IndustrialApp?.getScenario()?.inputs?.weekly_hours??42);ss.value=document.getElementById('twin-speed').value;sd.value=document.getElementById('twin-day').value;
  if(st?.mode!=='scenario'||!f?.valid){metrics.textContent='';return}
  metrics.textContent='Acumulado: '+fmt(f.accumulated?.good)+' un. boas | R$ '+fmt(f.accumulated?.cost)+' | '+fmt(f.running)+' máquinas | '+(Number(f.presentExpected)||0).toLocaleString('pt-BR',{maximumFractionDigits:1})+' eq. presentes';
 };
 new MutationObserver(sync).observe(clock,{childList:true,subtree:true,characterData:true});
 new MutationObserver(sync).observe(acc,{childList:true,subtree:true,characterData:true});sync();
 update();
})();
