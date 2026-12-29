(function(global){
'use strict';
const D=INDUSTRIAL_DATA, B=INDUSTRIAL_BENCHMARK, S=global.IndustrialScenario;
const $=id=>document.getElementById(id), fmt=(x,d=0)=>Number.isFinite(x)?x.toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d}):'—', compact=x=>Number.isFinite(x)?Intl.NumberFormat('pt-BR',{notation:'compact',maximumFractionDigits:2}).format(x):'—', brl=(x,d=0)=>Number.isFinite(x)?'R$ '+fmt(x,d):'—', pc=x=>Number.isFinite(x)?fmt(x,1)+'%':'—', div=(a,b)=>b>0?a/b:null;
const C={blue:'#38bdf8',green:'#10b981',amber:'#f59e0b',red:'#ef4444',violet:'#a78bfa',gray:'#94aac2'};
const STATUS={normal:'Normal',attention:'Atenção',critical:'Crítico',unavailable:'Sem recorte'},stateColor={normal:C.green,attention:C.amber,critical:C.red,unavailable:C.gray};
const TITLES={executive:['Central de operações','Asterion Componentes Industriais · Fábrica conceitual'],workforce:['Workforce Intelligence','Escalas de trabalho e planejamento de equipes'],production:['Produção & capacidade','Demanda, capacidade de atendimento e gargalos'],sensors:['Inteligência de ativos','Sensores históricos sintéticos · janela de 90 dias'],maintenance:['Manutenção preditiva','Confiabilidade histórica e benchmarks experimentais independentes'],quality:['Qualidade & eficiência','OEE, rejeições, desempenho e disponibilidade'],economics:['Economia & otimização','Simulações semanais e análise de sensibilidade'],governance:['Governança dos dados','Arquitetura, rastreabilidade e transparência metodológica']};
let active='executive', filters={start:null,end:null,line:'ALL',machine:'ALL'}, selected=D.machines[0].machine_id, scenario={...S.defaults}, scenarioResult=S.calculate(scenario), mode='scenario', pending=Promise.resolve(), factory=null;
let twinDay=0,twinShift=0,twinTimer=null,twinSpeed=1,twinMinute=null,twinLast=0,visualFrame=null,twinModel=null,twinModelResult=null,twinSector='all';
let twinDaysKey='',twinProjectionKey='',twinSectorKey='',twinFactoryKey='';
const dayNames=['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo'];
const phaseNames={entry:'Entrada e preparação',work:'Em turno',exit:'Saída e fechamento',rest:'Dia de descanso',idle:'Fora do turno',invalid:'Premissas inválidas',complete:'Semana concluída'};
const WEEK=global.IndustrialTemporal.weekMinutes, VM_PER_SECOND=120;
function getTemporal(){
 if(twinModelResult!==scenarioResult){twinModelResult=scenarioResult;twinModel=global.IndustrialTemporal.build(scenarioResult,D.machines);}
 if(twinMinute===null)twinMinute=twinModel.calendar[0]?.intervals?.[0]?.start??0;
 return twinModel;
}
function stopTwin(){
 if(twinTimer!==null){clearInterval(twinTimer);twinTimer=null;}
 if(factory)factory.motion=false;if(visualFrame?.playing)visualFrame={...visualFrame,playing:false};
}
function makeVisualFrame(){
 const model=getTemporal();
 if(!model.valid||twinMinute>=WEEK)stopTwin();
 const f=model.frame(twinMinute);f.playing=twinTimer!==null;f.speed=twinSpeed;f.virtualMinutesPerSecond=VM_PER_SECOND*twinSpeed;
 twinDay=f.day;twinShift=f.shift;return f;
}
function clockLabel(f){
 const m=Math.min(1440,Math.floor(f.clockMinute)),hh=String(Math.floor(m/60)).padStart(2,'0'),mm=String(m%60).padStart(2,'0');
 return dayNames[f.day]+' · '+hh+':'+mm+(f.on?' · T'+(f.shift+1):'');
}
function setTwinRegime(h){scenario.weekly_hours=h;scenario=S.inputs(scenario);scenarioResult=S.calculate(scenario);syncControls();setMode('scenario');}
function seekTwin(value,stop=true){
 if(stop)stopTwin();
 twinMinute=Math.max(0,Math.min(WEEK,Number(value)||0));
 if(mode!=='scenario'){setMode('scenario');return;}
 refreshTwinOnly();
}
function selectTwinPeriod(day,shift){getTemporal();seekTwin(twinModel.seekPeriod(day,shift));}
function advanceTwin(){
 const model=getTemporal(),current=model.frame(twinMinute);
 const next=current.on?model.calendar[current.day].intervals[current.shift+1]:null;
 if(next){seekTwin((next.start+next.end)/2);return;}
 if(current.day<6){selectTwinPeriod(current.day+1,0);return;}
 seekTwin(WEEK);
}
function stepTwin(){
 if(mode!=='scenario'||active!=='executive'||!scenarioResult.valid){stopTwin();refreshTwinOnly();return;}
 const now=performance.now();const dt=Math.max(0,Math.min(.5,(now-twinLast)/1000));twinLast=now;
 twinMinute=Math.min(WEEK,twinMinute+dt*VM_PER_SECOND*twinSpeed);
 refreshTwinOnly();
}
function toggleTwinPlay(){
 if(twinTimer!==null){stopTwin();refreshTwinOnly();return;}
 if(active!=='executive')return;
 if(!scenarioResult.valid){if(mode!=='scenario')setMode('scenario');refreshTwinOnly();return;}
 getTemporal();
 if(twinMinute>=WEEK)twinMinute=0;
 if(mode!=='scenario')setMode('scenario');
 twinLast=performance.now();twinTimer=setInterval(stepTwin,120);
 refreshTwinOnly();
}
function twinCard(k,v,n){return '<div><span>'+esc(k)+'</span><strong>'+v+'</strong><small>'+esc(n)+'</small></div>';}
function syncTwinControls(){
 const sc=scenarioResult,x=sc.inputs,f=visualFrame||makeVisualFrame(),playing=twinTimer!==null;
 const historical=mode==='history',valid=sc.valid&&!historical;
 document.querySelectorAll('[data-regime]').forEach(b=>b.setAttribute('aria-pressed',String(!historical&&Number(b.dataset.regime)===x.weekly_hours)));
 $('twin-day').value=String(f.day);
 if($('twin-shift').options.length!==x.shifts)setOptions($('twin-shift'),Array.from({length:x.shifts},(_,i)=>String(i)),Array.from({length:x.shifts},(_,i)=>'Turno '+(i+1)),String(f.shift));
 $('twin-shift').value=String(f.shift);
 $('twin-shift').disabled=historical||!sc.valid||!f.planned;
 const playLabel=playing?'❚❚ Pausar semana':'▶ Reproduzir semana';
 for(const id of ['twin-play','twin-motion']){const b=$(id);if(b){b.textContent=playLabel;b.setAttribute('aria-pressed',String(playing));b.disabled=!sc.valid;}}
 $('twin-speed').value=String(twinSpeed);
 $('twin-time').value=String(Math.floor(f.virtualMinute));$('twin-time').disabled=historical||!sc.valid;
 $('twin-reset').disabled=historical;
 $('twin-next').disabled=historical||!sc.valid||f.virtualMinute>=WEEK;
 $('twin-regime-status').textContent=historical?'MODO HISTÓRICO':sc.valid?'CENÁRIO SEMANAL':'PREMISSAS INVÁLIDAS';
 const label=historical?'Histórico · sem relógio virtual':clockLabel(f);
 $('twin-clock').textContent=label;
 if($('twin-stage-clock'))$('twin-stage-clock').textContent=label;
 $('twin-week-status').textContent=historical?'Reprodução disponível no cenário.':!sc.valid?'Corrija premissas para reproduzir.':(playing?'Em reprodução · '+twinSpeed+'×':'Pausada')+' · '+phaseNames[f.phase]+' · '+fmt(f.weekProgress*100,1)+'%';
 const dayKey=JSON.stringify([f.days,f.workDays,f.day,historical]);
 if(dayKey!==twinDaysKey){
   twinDaysKey=dayKey;
   $('twin-days').innerHTML=f.days.map((h,i)=>'<button type="button" data-day="'+i+'" class="'+(!h?'rest':'')+'" aria-pressed="'+(i===f.day)+'">'+dayNames[i].slice(0,3)+'<small>'+(h?fmt(h,Number.isInteger(h)?0:1)+'h':'Folga')+'</small></button>').join('');
 }
 const projectionKey=JSON.stringify([sc.inputs,historical]);
 if(projectionKey!==twinProjectionKey){
   twinProjectionKey=projectionKey;
   const base=S.calculate({...scenario,weekly_hours:44});
   const signed=(v,d=0)=>(v>0?'+':'')+fmt(v,d),rel=(v,b)=>b?signed((v-b)/Math.abs(b)*100,1)+'%':'—',delta=(v,b)=>signed(v-b)+' · '+rel(v,b);
   const fields=[['Horas da equipe',fmt((x.employees+x.hire_count)*x.weekly_hours)+' h',delta((x.employees+x.hire_count)*x.weekly_hours,(base.inputs.employees+base.inputs.hire_count)*44)+' vs 44h'],
    ['Produção boa',fmt(sc.good_units)+' un.',delta(sc.good_units,base.good_units)+' vs 44h'],
    ['Capacidade',fmt(sc.capacity_units)+' un.','Capacidade agregada semanal'],
    ['Custo semanal',brl(sc.total_cost),'Pessoal, fixos e material'],
    ['Resultado semanal',brl(sc.operating_profit),delta(sc.operating_profit,base.operating_profit)+' vs 44h (R$)'],
    ['Postos cobertos',pc(sc.coverage_pct),'Cobertura agregada']];
   $('twin-comparison').innerHTML=historical?'':fields.map(([k,v,n])=>twinCard(k,sc.valid?v:'—',sc.valid?n:'Rever premissas')).join('');
 }
 const a=f.accumulated;
 $('twin-accumulated').innerHTML=historical?'':[
  ['Produção acumulada',fmt(a.production)+' un.','Produção boa: '+fmt(a.good)+' un.'],
  ['Custo acumulado',brl(a.cost,2),'Resultado: '+brl(a.profit,2)],
  ['Capacidade acumulada',fmt(a.capacity)+' un.',fmt(a.productive_hours,1)+' h produtivas'],
  ['Presença esperada',fmt(f.presentExpected,1)+' eq.','Representação: '+fmt(f.positionsOccupied)+' postos ilustrativos'],
  ['Postos ocupados',fmt(f.positionsOccupied)+' / '+fmt(f.positionsTotal),'Desocupados: '+fmt(f.positionsEmpty)],
  ['Máquinas / materiais',f.running+' / '+D.machines.length,'Fluxo: '+fmt(f.flow.material_rate,1)+' un./h']
 ].map(([k,v,n])=>twinCard(k,valid?v:'—',valid?n:'Rever premissas')).join('');
 $('twin-frame-note').textContent=historical?'Histórico sintético: selecione uma jornada para voltar à simulação.':!sc.valid?'Cenário inválido: '+sc.reason:phaseNames[f.phase]+(f.on?' · '+fmt(f.planned,Number.isInteger(f.planned)?0:1)+' h contratuais/dia · '+f.operatorCount+' operadores em postos ilustrativos':'')+(f.alerts.length?' · '+f.alerts.join(' · '):'')+'. Custo fixo e pessoal apropriados proporcionalmente no calendário; material por peça. Sem escala individual ou telemetria.';
 const sectors=[...['Usinagem','Montagem','Embalagem'].map(k=>[k,D.machines.filter(m=>m.line===k&&f.cells[m.machine_id].running).length+' máquinas em movimento',D.machines.filter(m=>m.line===k).reduce((n,m)=>n+f.cells[m.machine_id].workers,0)+' operadores']),
  ['Manutenção',f.support.maintenance+' postos ocupados','Equipe de apoio'],
  ['Qualidade',f.support.quality+' postos ocupados','Equipe de apoio'],
  ['Logística',f.support.logistics+' postos ocupados','Rotas conceituais']];
 const sectorKey=JSON.stringify([sectors,historical]);
 if(sectorKey!==twinSectorKey){
   twinSectorKey=sectorKey;
   $('twin-sector-strip').innerHTML=historical?'':sectors.map(([k,v,n])=>'<div><b>'+k+'</b>'+v+'<span> · '+n+'</span></div>').join('');
 }
 $('twin-caption').textContent=!historical?'Modelo conceitual com alocação temporal determinística reconciliada ao cenário semanal. Verde: operação; âmbar: posto ocupado em espera; cinza: parado. Sem medição individual.':'Modelo conceitual; estados históricos refletem o último mês do recorte. Sem animação temporal dos registros mensais.';
}
function updateSectorContext(rs){
 const el=$('twin-sector-context');if(!el)return;
 if(twinSector==='all'){el.innerHTML='';return;}
 const ff=visualFrame,production=D.machines.filter(m=>m.line===twinSector);
 let values=[];
 if(mode==='scenario'&&ff){
   if(production.length){
     const cs=production.map(m=>ff.cells[m.machine_id]);values=[['Equipamentos operando',cs.filter(c=>c.running).length+' / '+cs.length],['Operadores nos postos',fmt(cs.reduce((a,c)=>a+c.workers,0))],['Capacidade semanal alocada',fmt(cs.reduce((a,c)=>a+c.projectedCapacity,0))+' un.'],['Produção boa acumulada',fmt(cs.reduce((a,c)=>a+c.good,0))+' un.']];
   }else{
     const role=twinSector==='Manutenção'?'maintenance':twinSector==='Qualidade'?'quality':'logistics';
     values=[['Estado',ff.on?'Turno conceitual':'Sem atividade de turno'],['Postos de apoio',fmt(ff.support[role]||0)],['Fluxo da fábrica',ff.flow.active?fmt(ff.flow.material_rate,1)+' un./h':'Parado']];
   }
 }else if(production.length){
   const ar=aggregate(rs.filter(r=>machineMap[r.machine_id].line===twinSector));values=[['Equipamentos',fmt(production.length)],['Produção boa no recorte',fmt(ar.good_units)+' un.'],['OEE no recorte',pc(ar.oee_pct)]];
 }else values=[['Estado','Sem medida histórica específica']];
 el.innerHTML='<div class="asset-code"><strong>SETOR · '+esc(twinSector)+'</strong></div><div class="asset-metrics">'+values.map(([k,v])=>'<div class="asset-metric"><span>'+esc(k)+'</span><strong>'+esc(v)+'</strong></div>').join('')+'</div><p class="asset-note">Alocação conceitual, não capacidade individual medida.</p>';
}
function selectSector(value,focus=true){
 twinSector=value||'all';if($('twin-sector'))$('twin-sector').value=twinSector;
 if(focus&&factory?.focusSector)factory.focusSector(twinSector);
 updateSectorContext(rows());
}
function applyTwinFrame(rs){
 if(!factory)return;
 factory.motion=mode==='scenario'&&twinTimer!==null;
 const states=factoryStates(rs),key=JSON.stringify([states,selected,mode]);
 if(key!==twinFactoryKey){factory.update(states,selected,mode);twinFactoryKey=key;}
 factory.setSimulation(mode==='scenario'?visualFrame:null);
 updateInspector(rs);updateSectorContext(rs);
}
function refreshTwinOnly(){
 visualFrame=makeVisualFrame();syncTwinControls();
 if(active==='executive'&&mode==='scenario'){
   applyTwinFrame(rows());
   let op=$('operation-strip').querySelectorAll('.op strong');
   if(op.length>=4){op[1].textContent=visualFrame.running+' / '+D.machines.length;op[2].textContent=Object.values(visualFrame.cells).filter(c=>!c.running&&c.workers).length;op[3].textContent='—';}
 }
}
let months=[...new Set(D.monthly.map(x=>x.month))].sort(), lines=[...new Set(D.machines.map(x=>x.line))], machineMap=Object.fromEntries(D.machines.map(m=>[m.machine_id,m]));
const fields=['planned_hours','staffed_hours','run_hours','downtime_hours','failures','repair_hours','demand_units','planned_units','produced_units','good_units','rejected_units','ideal_hours','labor_cost_brl','material_cost_brl','energy_cost_brl','maintenance_cost_brl','overhead_cost_brl','revenue_brl','cost_brl','margin_brl'];
function aggregate(rows){
 const t={rows:rows.length};for(let k of fields)t[k]=rows.reduce((s,r)=>s+(Number(r[k])||0),0);
 t.availability_pct=t.planned_hours?100*t.run_hours/t.planned_hours:null;
 t.performance_pct=t.run_hours?100*t.ideal_hours/t.run_hours:null;
 t.quality_pct=t.produced_units?100*t.good_units/t.produced_units:null;
 t.oee_pct=[t.availability_pct,t.performance_pct,t.quality_pct].every(Number.isFinite)?t.availability_pct*t.performance_pct*t.quality_pct/10000:null;
 t.rejection_pct=t.produced_units?100*t.rejected_units/t.produced_units:null;
 t.coverage_pct=t.planned_hours?100*t.staffed_hours/t.planned_hours:null;
 t.fulfillment_pct=t.demand_units?100*t.good_units/t.demand_units:null;
 t.mtbf=div(t.run_hours,t.failures);t.mttr=div(t.repair_hours,t.failures);t.unit_cost=div(t.cost_brl,t.good_units);t.margin_pct=t.revenue_brl?100*(t.revenue_brl-t.cost_brl)/t.revenue_brl:null;
 for(let k of ['temperature_c','vibration_mm_s','power_kw']){let n=0,d=0;for(let r of rows){if(Number.isFinite(r[k])){let w=r.observations||1;n+=r[k]*w;d+=w;}}t[k]=d?n/d:null;}
 t.deficit_units=Math.max(0,t.demand_units-t.good_units);t.idle_hours=Math.max(0,t.planned_hours-t.run_hours);return t;
}
function matches(r){return r.month>=filters.start&&r.month<=filters.end&&(filters.line==='ALL'||machineMap[r.machine_id].line===filters.line)&&(filters.machine==='ALL'||r.machine_id===filters.machine);}
function rows(){return D.monthly.filter(matches)}
function sensors(){return D.sensors.filter(r=>matches({...r,month:r.date.slice(0,7)}))}
function grouped(rs,key){let m=new Map();for(let r of rs){let k=key(r);if(!m.has(k))m.set(k,[]);m.get(k).push(r);}return [...m.entries()].sort((a,b)=>String(a[0]).localeCompare(String(b[0]))).map(([key,v])=>({key,...aggregate(v)}));}
function series(rs){return grouped(rs,r=>r.month)}
function byAsset(rs){return grouped(rs,r=>r.machine_id)}
function setOptions(el,list,labels,chosen){el.replaceChildren(...list.map((v,i)=>new Option(labels?labels[i]:v,v)));el.value=chosen;}
function currentMonthLabel(x){return x?x.slice(5)+'/'+x.slice(0,4):'—';}
function spark(vals,color){vals=vals.filter(Number.isFinite);if(vals.length<2)return '';let min=Math.min(...vals),max=Math.max(...vals),span=max-min||1,pts=vals.map((v,i)=>((i/(vals.length-1)*100).toFixed(2))+','+(20-(v-min)/span*17).toFixed(2)),id='s'+(++spark.n);return '<svg class="spark" viewBox="0 0 100 23" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1"><stop stop-color="'+color+'" stop-opacity=".34"/><stop offset="1" stop-color="'+color+'" stop-opacity=".015"/></linearGradient></defs><path d="M0,23 L'+pts.join(' L')+' L100,23 Z" fill="url(#'+id+')"/><polyline points="'+pts.join(' ')+'" fill="none" stroke="'+color+'" stroke-width="1.4" vector-effect="non-scaling-stroke"/></svg>'}spark.n=0;
function kpi(label,val,note,tone,vs=[]){return '<article class="panel kpi" style="--tone:'+tone+'"><span class="kpi-label">'+label+'</span><strong class="kpi-value">'+val+'</strong><small>'+note+'</small>'+spark(vs,tone)+'</article>';}
function result(label,val,note,tone=C.blue){return '<div class="result-card" style="--tone:'+tone+'"><span>'+label+'</span><strong>'+val+'</strong><small>'+note+'</small></div>'}
function esc(s){return String(s??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));}
function table(id,headers,data){$(id).innerHTML='<table class="data-table"><thead><tr>'+headers.map(h=>'<th scope="col">'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+data.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
const layoutBase={paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:'Inter, system-ui, sans-serif',color:'#d7e8f9',size:11},margin:{l:54,r:17,t:27,b:48},hoverlabel:{bgcolor:'#102638',bordercolor:'#4a6682',font:{color:'#f0f7ff',size:12}},legend:{orientation:'h',x:0,y:1.12,font:{size:10}},xaxis:{gridcolor:'#263b50',zerolinecolor:'#3b5168',linecolor:'#3b5168',tickfont:{size:10,color:'#a9c3d9'},automargin:true},yaxis:{gridcolor:'#263b50',zerolinecolor:'#3b5168',tickfont:{size:10,color:'#a9c3d9'},automargin:true}};
const config={responsive:true,displaylogo:false,displayModeBar:'hover',scrollZoom:false,locale:'pt-BR',modeBarButtonsToRemove:['lasso2d','select2d'],toImageButtonOptions:{format:'png',filename:'titanium-industrial',width:1280,height:720,scale:1}};
const line=(x,y,name,color,units='%')=>({type:'scatter',mode:x.length>2?'lines':'lines+markers',x,y,name,line:{color,width:2.2},marker:{color,size:6},hovertemplate:'%{x}<br>'+name+': %{y:,.2f} '+units+'<extra></extra>',connectgaps:false});
const bar=(x,y,name,color,units='un.')=>({type:'bar',x,y,name,marker:{color},hovertemplate:'%{x}<br>'+name+': %{y:,.2f} '+units+'<extra></extra>'});
function plot(id,traces,extra={}){
 let el=$(id);if(!el)return Promise.resolve();
 const has=traces.some(t=>Array.isArray(t.y)&&t.y.length||Array.isArray(t.z)&&t.z.length||Array.isArray(t.values)&&t.values.length);
 let l={...layoutBase,...extra,xaxis:{...layoutBase.xaxis,...(extra.xaxis||{})},yaxis:{...layoutBase.yaxis,...(extra.yaxis||{})},uirevision:id};
 if(!has){l.annotations=[{text:'Sem registros no recorte',showarrow:false,x:.5,y:.5,xref:'paper',yref:'paper',font:{color:C.gray,size:15}}];}
 return Plotly.react(el,traces,l,config);
}
const amountLine=(ts,k,n,c,u='un.')=>line(ts.map(x=>x.key),ts.map(x=>x[k]),n,c,u);
const barAsset=(ars,k,n,c,u)=>bar(ars.map(x=>x.key),ars.map(x=>x[k]),n,c,u);
function selectMachine(id){
 if(!machineMap[id])return;selected=id;
 if(factory){twinFactoryKey='';applyTwinFrame(rows());}else updateInspector(rows());
 document.querySelector('#live-message').textContent='Equipamento selecionado: '+machineMap[id].name;
}
function factoryStates(rs){let states={};for(let m of D.machines){if(mode==='scenario'){let c=visualFrame?.cells[m.machine_id];states[m.machine_id]=!scenarioResult.valid?'unavailable':c?.running?'normal':c?.workers?'attention':'unavailable';continue;}let records=rs.filter(r=>r.machine_id===m.machine_id).sort((a,b)=>a.month.localeCompare(b.month));states[m.machine_id]=records.length?records.at(-1).status:'unavailable';}return states;}
function updateInspector(rs){
 let m=machineMap[selected];$('asset-title').textContent=m.name;
 if(mode==='scenario'){let f=visualFrame,c=f?.cells[selected],state=c?.running?'Em movimento':c?.workers?'Aguardando':'Sem operação';$('asset-details').innerHTML='<div class="asset-code"><strong>'+esc(m.machine_id)+' · '+esc(m.line)+'</strong></div><div class="asset-metrics">'+[['Estado ilustrativo',state],['Operadores no posto',fmt(c?.workers||0)],['Jornada',scenarioResult.inputs.weekly_hours+' h/sem'],['Dia / turno',dayNames[twinDay]+(f.on?' / '+(twinShift+1):' / sem turno')],['Capacidade nominal histórica',fmt(m.ideal_rate_uph)+' un./h'],['Capacidade semanal alocada',fmt(c?.projectedCapacity)+' un.'],['Produção boa acumulada (aloc.)',fmt(c?.good)+' un.']].map(([k,v])=>'<div class="asset-metric"><span>'+k+'</span><strong>'+v+'</strong></div>').join('')+'</div><p class="asset-note">Quadro conceitual proporcional do cenário agregado. Capacidade e produção são parcelas ilustrativas do total, não previsão individual de máquina, risco ou custo. Abra sensores para consultar os registros sintéticos históricos.</p>';return;}
 let subset=rs.filter(r=>r.machine_id===selected).sort((a,b)=>a.month.localeCompare(b.month)),latest=subset.at(-1),a=aggregate(subset),stat=latest?.status||'unavailable';const color=stateColor[stat]||C.gray;
 $('asset-details').innerHTML='<div class="asset-code"><strong>'+esc(m.machine_id)+' · '+esc(m.line)+'</strong><span class="badge" style="color:'+color+';border-color:'+color+'">'+STATUS[stat]+'</span></div><div class="asset-metrics">'+[
  ['Disponibilidade',pc(subset.length?a.availability_pct:null)],['OEE',pc(subset.length?a.oee_pct:null)],['Produção boa',compact(a.good_units)],['Falhas',fmt(a.failures)],['MTBF',a.mtbf==null?'—':fmt(a.mtbf,1)+' h'],['MTTR',a.mttr==null?'—':fmt(a.mttr,1)+' h'],['Temperatura',a.temperature_c==null?'—':fmt(a.temperature_c,1)+' °C'],['Vibração',a.vibration_mm_s==null?'—':fmt(a.vibration_mm_s,2)+' mm/s']].map(([k,v])=>'<div class="asset-metric"><span>'+k+'</span><strong>'+v+'</strong></div>').join('')+'</div><div class="asset-cost">'+[
  ['Custo total',brl(a.cost_brl)],['Manutenção',brl(a.maintenance_cost_brl)],['Margem',pc(a.margin_pct)],['Capacidade nominal',fmt(m.ideal_rate_uph)+' un./h']].map(([k,v])=>'<span>'+k+'<b>'+v+'</b></span>').join('')+'</div><p class="asset-note">'+(mode==='scenario'?'A cor representa a condição agregada do cenário. Os valores deste quadro são exclusivamente históricos. Não há probabilidade de falha por máquina.':'Estado mensal do último mês selecionado: '+currentMonthLabel(latest?.month)+'. Indicadores acumulados no recorte; benchmark não associado ao ativo.')+'</p>';
}
function updateScope(rs){
 $('scope-info').textContent=active==='executive'&&mode==='scenario'?'Filtros de histórico não alteram o cenário da fábrica inteira. ':''; $('scope-info').textContent+=rs.length+' registros mês × ativo · '+currentMonthLabel(filters.start)+' – '+currentMonthLabel(filters.end);
}
function updateExecutive(rs){
 visualFrame=makeVisualFrame();syncTwinControls();
 let a=aggregate(rs),ts=series(rs),ars=byAsset(rs),g=grouped(rs,r=>machineMap[r.machine_id].line);
 let states=factoryStates(rs);let counts=Object.values(states).reduce((s,k)=>(s[k]=(s[k]||0)+1,s),{});let activeCount=Object.values(states).filter(x=>x!=='unavailable').length;
 let op=[[mode==='scenario'?'ESTADO DO CENÁRIO':'ATENDIMENTO DO RECORTE',mode==='scenario'?STATUS[scenarioResult.state]:(a.fulfillment_pct==null?'SEM DADOS':a.fulfillment_pct<95?'DEMANDA NÃO ATENDIDA':'DEMANDA COBERTA'),mode==='scenario'?stateColor[scenarioResult.state]:a.fulfillment_pct==null?C.gray:a.fulfillment_pct<95?C.amber:C.green],[mode==='scenario'?'ATIVOS NO QUADRO':'ATIVOS NO RECORTE',(mode==='scenario'?visualFrame.running:activeCount)+' / '+D.machines.length,C.blue],['ATENÇÃO · '+(mode==='scenario'?'CENÁRIO':'MÊS FINAL'),String(counts.attention||0),C.amber],[mode==='scenario'?'FALHAS NÃO MODELADAS':'CRÍTICOS · MÊS FINAL',mode==='scenario'?'—':String(counts.critical||0),C.red],['JANELA ANALÍTICA',mode==='scenario'?'Semana hipotética':currentMonthLabel(filters.end),C.violet]];
 $('operation-strip').innerHTML=op.map(([k,v,c])=>'<div class="op" style="--c:'+c+'"><i class="op-dot"></i><div><strong>'+v+'</strong><small>'+k+'</small></div></div>').join('');
 $('kpis-executive').innerHTML=[
 kpi('Produção boa',compact(a.good_units),fmt(a.good_units)+' unidades acumuladas',C.blue,ts.map(x=>x.good_units)),
 kpi('OEE',pc(a.oee_pct),'Disponibilidade × desempenho × qualidade',C.green,ts.map(x=>x.oee_pct)),
 kpi('Atendimento',pc(a.fulfillment_pct),'Unidades boas ÷ demanda',a.fulfillment_pct>=95?C.green:C.amber,ts.map(x=>x.fulfillment_pct??0)),
 kpi('Margem operacional',pc(a.margin_pct),'Receitas − custos sintéticos',a.margin_pct>=0?C.green:C.red,ts.map(x=>x.margin_pct??0)),
 kpi('Custo unitário',brl(a.unit_cost,2),'Custo total por unidade boa',C.violet,ts.map(x=>x.unit_cost??0))].join('');
 if(mode==='scenario'){
   let sc=scenarioResult,scenarioFmt=(v,f)=>sc.valid?f(v):'—';
   $('kpis-executive').innerHTML=[
    kpi('Cenário · produção boa',scenarioFmt(sc.good_units,compact),'Fábrica inteira · unidades/semana',C.violet),
    kpi('Cenário · OEE',scenarioFmt(sc.oee_pct,pc),'Hipótese semanal',C.violet),
    kpi('Cenário · atendimento',scenarioFmt(sc.fulfillment_pct,pc),'Unidades boas ÷ demanda',sc.valid&&sc.fulfillment_pct>=95?C.green:C.amber),
    kpi('Cenário · margem',scenarioFmt(sc.margin_pct,pc),'Resultado hipotético semanal',sc.valid&&sc.margin_pct>=0?C.green:C.red),
    kpi('Cenário · custo unitário',scenarioFmt(sc.unit_cost,v=>brl(v,2)),sc.valid?'Hipótese · não é histórico':'Premissas inválidas; rever jornadas',C.violet)
   ].join('');
 }

 if(!factory){factory=new FactoryTwin(D.machines,selectMachine,name=>selectSector(name,false));if(window.innerWidth<720)factory.set2D(true);}
 applyTwinFrame(rs);
 if(mode==='scenario'){
 $('exec-analysis-title').textContent='Comparação de jornadas';$('exec-analysis-subtitle').textContent='Mesma equipe e premissas · simulação semanal';$('exec-trend-title').textContent='Demanda e produção por jornada';$('exec-oee-title').textContent='Custo e resultado operacional';
 let rr=[44,42,40].map(h=>S.calculate({...scenario,weekly_hours:h})),xx=['6×1 · 44h','Transição · 42h','5×2 · 40h'];
 return [plot('exec-trend',[bar(xx,rr.map(r=>r.valid?r.good_units:null),'Unidades boas',C.green),line(xx,rr.map(r=>r.planned_units),'Demanda',C.amber,'un.')],{yaxis:{title:'Unidades/semana'}}),plot('exec-oee',[bar(xx,rr.map(r=>r.valid?r.total_cost:null),'Custo',C.amber,'R$'),bar(xx,rr.map(r=>r.valid?r.operating_profit:null),'Resultado',C.green,'R$')],{barmode:'group',yaxis:{title:'R$/semana'}})];
 }
 $('exec-analysis-title').textContent='Desempenho histórico';$('exec-analysis-subtitle').textContent='Indicadores calculados no recorte ativo';$('exec-trend-title').textContent='Demanda, produção e unidades boas';$('exec-oee-title').textContent='Eficiência por linha';
 return [plot('exec-trend',[amountLine(ts,'demand_units','Demanda',C.amber),amountLine(ts,'produced_units','Produção',C.blue),amountLine(ts,'good_units','Unidades boas',C.green)],{yaxis:{title:'Unidades'}}),plot('exec-oee',[bar(g.map(x=>x.key),g.map(x=>x.oee_pct),'OEE',C.green,'%')],{yaxis:{title:'OEE (%)',range:[0,100]},showlegend:false})];
}
function updateProduction(rs){
 let a=aggregate(rs),ts=series(rs),ars=byAsset(rs).sort((a,b)=>a.fulfillment_pct-b.fulfillment_pct);
 $('kpis-production').innerHTML=[kpi('Produção realizada',compact(a.produced_units),'Unidades totais',C.blue,ts.map(x=>x.produced_units)),kpi('Demanda',compact(a.demand_units),'Unidades planejadas pela demanda',C.amber,ts.map(x=>x.demand_units)),kpi('Horas operacionais',compact(a.run_hours),'Horas de máquina em operação',C.green),kpi('Déficit de unidades boas',compact(a.deficit_units),'Demanda − produção boa (mín. zero)',C.red,ts.map(x=>x.deficit_units))].join('');
 table('production-table',['Ativo','Linha','Demanda','Unidades boas','Atendimento','Horas planejadas','Horas de operação'],ars.map(r=>[r.key,machineMap[r.key].line,fmt(r.demand_units),fmt(r.good_units),pc(r.fulfillment_pct),fmt(r.planned_hours,1),fmt(r.run_hours,1)]));
 return [plot('production-trend',[amountLine(ts,'planned_units','Plano de produção',C.violet),amountLine(ts,'demand_units','Demanda',C.amber),amountLine(ts,'produced_units','Realizada',C.blue),amountLine(ts,'good_units','Boas',C.green)],{yaxis:{title:'Unidades'}}),plot('production-ranking',[barAsset(ars,'fulfillment_pct','Atendimento',ars.map(r=>r.fulfillment_pct<80?C.red:r.fulfillment_pct<95?C.amber:C.green),'%')],{yaxis:{title:'Atendimento (%)'},showlegend:false}),plot('production-hours',[barAsset(ars,'run_hours','Em operação',C.green,'h'),barAsset(ars,'idle_hours','Não operacionais',C.amber,'h')],{barmode:'stack',yaxis:{title:'Horas'}})];
}
function sensorTraces(ds,metric,name,unit){let ids=[...new Set(ds.map(r=>r.machine_id))],palette=[C.blue,C.green,C.amber,C.violet,C.red,'#80e2c6','#ffe0a0','#b8c9ef','#f69cc1','#67a7d9','#bcd447','#e5a88b'];return ids.map((id,i)=>{let a=ds.filter(r=>r.machine_id===id).sort((a,b)=>a.date.localeCompare(b.date)),tr=line(a.map(r=>r.date),a.map(r=>r[metric]),id,palette[i%palette.length],unit);tr.visible=ids.length>4&&i>=4?'legendonly':true;return tr;});}
function updateSensors(){
 let ds=sensors(),a=aggregate(ds),ts=grouped(ds,r=>r.date);
 $('kpis-sensors').innerHTML=[kpi('Registros',fmt(ds.length),'Máquina × dia',C.blue),kpi('Temperatura média',a.temperature_c==null?'—':fmt(a.temperature_c,1)+' °C','Média no recorte',C.amber,ts.map(x=>x.temperature_c??0)),kpi('Vibração média',a.vibration_mm_s==null?'—':fmt(a.vibration_mm_s,2),'mm/s · média no recorte',C.violet,ts.map(x=>x.vibration_mm_s??0)),kpi('Potência média',a.power_kw==null?'—':fmt(a.power_kw,2)+' kW','Média no recorte',C.green,ts.map(x=>x.power_kw??0))].join('');
 return [plot('sensor-temperature',sensorTraces(ds,'temperature_c','Temperatura','°C'),{yaxis:{title:'°C'}}),plot('sensor-vibration',sensorTraces(ds,'vibration_mm_s','Vibração','mm/s'),{yaxis:{title:'mm/s'}}),plot('sensor-power',sensorTraces(ds,'power_kw','Potência','kW'),{yaxis:{title:'kW'}}),plot('sensor-scatter',[{type:'scatter',mode:'markers',x:ds.map(r=>r.temperature_c),y:ds.map(r=>r.vibration_mm_s),text:ds.map(r=>r.machine_id+' · '+r.date),name:'Observação sintética',marker:{color:C.blue,size:6,opacity:.55},hovertemplate:'%{text}<br>Temperatura %{x:.1f} °C<br>Vibração %{y:.2f} mm/s<extra></extra>'}],{xaxis:{title:'Temperatura (°C)'},yaxis:{title:'Vibração (mm/s)'}})];
}
function updateMaintenance(rs){
 let a=aggregate(rs),ts=series(rs),ars=byAsset(rs);
 $('kpis-maintenance').innerHTML=[kpi('Falhas',fmt(a.failures),'Eventos sintéticos',C.red,ts.map(x=>x.failures)),kpi('MTBF',a.mtbf==null?'—':fmt(a.mtbf,1)+' h','Horas em operação ÷ falhas',C.green,ts.map(x=>x.mtbf??0)),kpi('MTTR',a.mttr==null?'—':fmt(a.mttr,1)+' h','Horas de reparo ÷ falhas',C.amber,ts.map(x=>x.mttr??0)),kpi('Custo de manutenção',brl(a.maintenance_cost_brl),'Total no recorte',C.violet,ts.map(x=>x.maintenance_cost_brl))].join('');
 let ai=B?.ai4i,na=B?.nasa,modelRows=[];
 if(ai?.models){for(let [k,o] of Object.entries(ai.models)){let v=o.holdout||{};modelRows.push(['UCI AI4I',k,k===ai.selected_model?'Selecionado':'Comparação',fmt(v.precision,3),fmt(v.recall,3),fmt(v.f1,3),'—','—']);}}
 if(na?.models){for(let [k,o] of Object.entries(na.models)){let v=o.holdout||{};modelRows.push(['NASA C-MAPSS',k,k===na.selected_model?'Selecionado':'Comparação','—','—','—',fmt(v.mae,2),fmt(v.rmse,2)]);}}
 $('benchmark-info').innerHTML='<div class="notice"><b>Resultados de teste independente.</b> UCI AI4I é um benchmark de classificação de falhas (dados sintéticos públicos), C-MAPSS é simulação aeronáutica para RUL. Métricas de classificação e regressão não são comparáveis entre si. Nenhuma delas representa as máquinas da Asterion. Esta área é independente dos filtros industriais.</div><div class="asset-metrics">'+[
 ['AI4I · modelo selecionado',ai?.selected_model||'Indisponível'],['F1 no teste',fmt(ai?.models?.[ai.selected_model]?.holdout?.f1,3)],['C-MAPSS · modelo selecionado',na?.selected_model||'Indisponível'],['MAE no teste (ciclos)',fmt(na?.models?.[na.selected_model]?.holdout?.mae,2)]].map(([k,v])=>'<div class="asset-metric"><span>'+esc(k)+'</span><strong>'+esc(v)+'</strong></div>').join('')+'</div>';
 table('benchmark-table',['Dataset','Modelo','Papel','Precision','Recall','F1','MAE (ciclos)','RMSE (ciclos)'],modelRows);
 let nkeys=Object.keys(na?.models||{}),nm=['mae','rmse'].map((k,i)=>bar(nkeys,nkeys.map(key=>na.models[key].holdout[k]),k.toUpperCase(),[C.blue,C.violet][i],'ciclos'));let akeys=Object.keys(ai?.models||{}),bm=['precision','recall','f1'].map((k,i)=>bar(akeys,akeys.map(key=>ai.models[key].holdout[k]*100),k,[C.blue,C.green,C.violet][i],'%'));
 return [plot('maintenance-failures',[amountLine(ts,'failures','Falhas',C.red,'eventos'),{...amountLine(ts,'repair_hours','Horas de reparo',C.amber,'h'),yaxis:'y2'}],{yaxis:{title:'Falhas'},yaxis2:{title:'Reparo (h)',overlaying:'y',side:'right',showgrid:false},margin:{l:48,r:58,b:48,t:27}}),plot('maintenance-times',[barAsset(ars,'mtbf','MTBF',C.green,'h'),{...barAsset(ars,'mttr','MTTR',C.amber,'h'),yaxis:'y2'}],{barmode:'group',yaxis:{title:'MTBF (h)'},yaxis2:{title:'MTTR (h)',overlaying:'y',side:'right',showgrid:false},margin:{l:53,r:53,b:48,t:27}}),plot('benchmark-metrics',bm,{barmode:'group',yaxis:{title:'Métrica UCI AI4I (%)',range:[0,100]}}),plot('benchmark-rul',nm,{barmode:'group',yaxis:{title:'Erro NASA C-MAPSS (ciclos)'}})];
}
function updateQuality(rs){
 let a=aggregate(rs),ts=series(rs),ars=byAsset(rs).sort((a,b)=>(b.rejection_pct||0)-(a.rejection_pct||0));
 $('kpis-quality').innerHTML=[kpi('Disponibilidade',pc(a.availability_pct),'Operação ÷ planejado',C.green,ts.map(x=>x.availability_pct)),kpi('Desempenho',pc(a.performance_pct),'Horas ideais ÷ operação',C.blue,ts.map(x=>x.performance_pct)),kpi('Qualidade',pc(a.quality_pct),'Boas ÷ produzidas',C.green,ts.map(x=>x.quality_pct)),kpi('Taxa de rejeição',pc(a.rejection_pct),fmt(a.rejected_units)+' peças rejeitadas',C.red,ts.map(x=>x.rejection_pct??0))].join('');
 let yy=[...new Set(ts.map(x=>x.key.slice(0,4)))],xx=['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'];let z=yy.map(y=>xx.map((x,i)=>ts.find(t=>t.key===y+'-'+String(i+1).padStart(2,'0'))?.rejection_pct??null));
 return [plot('quality-oee',[amountLine(ts,'availability_pct','Disponibilidade',C.green,'%'),amountLine(ts,'performance_pct','Desempenho',C.blue,'%'),amountLine(ts,'quality_pct','Qualidade',C.amber,'%'),amountLine(ts,'oee_pct','OEE',C.violet,'%')],{yaxis:{title:'%',range:[0,100]}}),plot('quality-reject',[barAsset(ars,'rejection_pct','Rejeição',C.red,'%')],{yaxis:{title:'Rejeição (%)'},showlegend:false}),plot('quality-heat',[{type:'heatmap',x:xx,y:yy,z,colorscale:[[0,'#113347'],[.45,'#326e87'],[.75,'#e0ad49'],[1,'#ef4444']],hoverongaps:false,colorbar:{title:'%',tickfont:{color:'#ccdcec'}},hovertemplate:'%{y} · %{x}<br>Rejeição: %{z:.2f}%<extra></extra>'}],{margin:{l:52,r:48,t:20,b:40}})];
}
const controlSpecs=[
 ['weekly_hours','Jornada (h)','select',[44,42,40],['44h · histórico 6×1','42h · transição com ACT/CCT','40h · 5×2']],
 ['collective_agreement','Hipótese ACT/CCT para 42h','checkbox'],
 ['employees','Funcionários','number',0,500,1],['shifts','Turnos fixos','number',1,3,1],['production_share','Peso operação','range',0,100,1,'%'],['maintenance_share','Peso manutenção','range',0,100,1,'%'],['quality_share','Peso qualidade','range',0,100,1,'%'],['logistics_share','Peso logística','range',0,100,1,'%'],['demand_units','Demanda semanal (un.)','number',0,250000,100],['units_per_hour','Capacidade nominal / célula (un./h)','number',0,1000,.01],['absenteeism_pct','Absenteísmo','range',0,100,.1,'%'],['availability_pct','Disponibilidade','range',0,100,.1,'%'],['automation_pct','Automação','range',0,100,1,'%'],['productivity_change_pct','Mudança de produtividade','range',-100,100,1,'%'],['hire_count','Novas contratações','number',0,500,1],['overtime_hours','Hora extra/funcionário/semana','range',0,12,.5,' h']
];
const economicSpecs=[['salary_monthly','Salário mensal preservado (R$)','number',0,100000,10],['hire_cost','Custo de contratação (R$)','number',0,100000,10],['overtime_multiplier','Multiplicador hora extra','number',1.5,10,.1],['price_per_unit','Preço unitário (R$)','number',0,100000,.01],['material_per_unit','Material por peça (R$)','number',0,100000,.01],['fixed_cost_week','Custo fixo semanal (R$)','number',0,10000000,100],['rejection_pct','Taxa de rejeição','range',0,100,.1,'%'],...controlSpecs.filter(x=>['weekly_hours','employees','demand_units','automation_pct','productivity_change_pct','availability_pct','hire_count','overtime_hours'].includes(x[0]))];
function makeControls(target,prefix,specs){
 const node=$(target);node.replaceChildren();
 for(let spec of specs){
  let [k,label,type,a,b,step,unit]=spec,wrap=document.createElement('div'),l=document.createElement('label'),input=type==='select'?document.createElement('select'):document.createElement('input');wrap.className='scenario-input';input.id=prefix+k;l.htmlFor=input.id;l.textContent=label;wrap.appendChild(l);
  if(type==='select'){setOptions(input,a.map(String),b,String(scenario[k]));}
  else {input.type=type;if(type==='checkbox'){input.checked=!!scenario[k];input.style.alignSelf='start';input.style.width='22px';input.style.height='22px';}else{input.min=a;input.max=b;input.step=step;input.value=scenario[k];}}
  wrap.appendChild(input);if(type==='range'){let out=document.createElement('output');out.className='input-value';out.htmlFor=input.id;out.id=input.id+'-value';out.textContent=fmt(Number(scenario[k]),Number.isInteger(scenario[k])?0:1)+(unit||'');wrap.appendChild(out);}
  node.appendChild(wrap);const event=type==='range'||type==='number'?'input':'change';input.addEventListener(event,()=>{let v=type==='checkbox'?input.checked:Number(input.value);if(type!=='checkbox'&&(input.value===''||!Number.isFinite(v)))return;scenario[k]=v;scenario=S.inputs(scenario);scenarioResult=S.calculate(scenario);visualFrame=makeVisualFrame();syncControls();render();});
 }
}
function syncControls(){for(let prefix of ['scenario-','economics-'])for(let [k,v] of Object.entries(scenario)){let input=$(prefix+k);if(!input)continue;if(input.type==='checkbox')input.checked=!!v;else input.value=v;let out=$(prefix+k+'-value');if(out)out.textContent=fmt(Number(v),Number.isInteger(v)?0:1)+(k==='overtime_hours'?' h':'%');}}
function validValue(result,v,fmtter){return result.valid?fmtter(v):'—';}
function updateWorkforce(){
 let sc=scenarioResult,compare=S.compare(scenario),regimes=[44,42,40].map(h=>S.calculate({...scenario,weekly_hours:h})),roles=Object.keys(sc.workers_by_role),roleNames={production:'Operação',maintenance:'Manutenção',quality:'Qualidade',logistics:'Logística'};
 $('scenario-validity').textContent=(sc.valid?'Hipótese utilizável: ':'Cenário inválido / não homologado: ')+sc.reason+' Os pesos são normalizados para distribuir o quadro; considera turnos fixos e não cria escalas individuais. O custo e a produção indicados são agregados, não recomendação.';
 $('scenario-validity').style.color=sc.valid?'#b7cfe2':C.red;
 $('workforce-summary').innerHTML=[
 result('Unidades boas',validValue(sc,sc.good_units,v=>fmt(v)),fmt(sc.planned_units)+' demanda/semana',C.green),
 result('Cobertura de postos',validValue(sc,sc.coverage_pct,pc),'Disponibilidade de pessoas por função',C.blue),
 result('Horas produtivas',validValue(sc,sc.productive_hours,v=>fmt(v,1)+' h'),'Máquina × hora',C.violet),
 result('Atendimento',validValue(sc,sc.fulfillment_pct,pc),'Unidades boas ÷ demanda',sc.fulfillment_pct>=95?C.green:C.amber),
 result('Capacidade ociosa',validValue(sc,sc.idle_capacity_units,v=>fmt(v)),'Unidades potenciais',C.amber),
 result('OEE do cenário',validValue(sc,sc.oee_pct,pc),'Hipótese semanal',C.violet)].join('');
 table('workforce-roles',['Função','Pessoas','Postos','Cobertura'],roles.map(k=>[roleNames[k]||k,sc.workers_by_role[k],sc.positions_required[k],pc(sc.role_coverage_pct[k])]));
 return [plot('workforce-coverage',[bar(roles.map(k=>roleNames[k]),roles.map(k=>sc.valid?sc.workers_by_role[k]:null),'Pessoas',C.blue,'pessoas'),bar(roles.map(k=>roleNames[k]),roles.map(k=>sc.valid?sc.positions_required[k]:null),'Postos',C.amber,'postos')],{barmode:'group',yaxis:{title:'Pessoas / postos'}}),plot('workforce-regimes',[bar(regimes.map(x=>x.inputs.weekly_hours+'h'),regimes.map(x=>x.valid?x.good_units:null),'Unidades boas',C.green),line(regimes.map(x=>x.inputs.weekly_hours+'h'),regimes.map(x=>x.planned_units),'Demanda',C.amber,'un.')],{yaxis:{title:'Unidades/semana'}}),plot('workforce-compare',[bar(compare.map(x=>x.label),compare.map(x=>x.valid?x.good_units:null),'Produção boa',C.green),line(compare.map(x=>x.label),compare.map(x=>x.planned_units),'Demanda',C.amber,'un.')],{xaxis:{tickangle:-12},yaxis:{title:'Unidades/semana'}})];
}
function updateEconomic(rs){
 let sc=scenarioResult,compare=S.compare(scenario),a=aggregate(rs),sensitivity=[-10,-5,0,5,10].map(p=>({p,...S.calculate({...scenario,productivity_change_pct:p})}));
 $('economics-summary').innerHTML=[result('Custo total semanal',validValue(sc,sc.total_cost,brl),'Folha, contratação, extras, material e custos fixos',C.amber),result('Custo unitário',validValue(sc,sc.unit_cost,v=>brl(v,2)),'Por unidade boa',C.blue),result('Margem operacional',validValue(sc,sc.margin_pct,pc),'Receita menos custo',sc.margin_pct>=0?C.green:C.red),result('Resultado operacional',validValue(sc,sc.operating_profit,brl),'Semana hipotética',sc.operating_profit>=0?C.green:C.red)].join('');
 return [plot('econ-sensitivity',[line(sensitivity.map(x=>x.p+'%'),sensitivity.map(x=>x.valid?x.operating_profit:null),'Resultado',C.violet,'R$')],{xaxis:{title:'Mudança na produtividade'},yaxis:{title:'Resultado (R$)'}}),plot('econ-comparison',[bar(compare.map(x=>x.label),compare.map(x=>x.valid?x.total_cost:null),'Custo semanal',C.amber,'R$'),bar(compare.map(x=>x.label),compare.map(x=>x.valid?x.revenue:null),'Receita',C.green,'R$')],{barmode:'group',xaxis:{tickangle:-12},yaxis:{title:'R$/semana'}}),plot('econ-costs',[{type:'pie',labels:['Pessoal','Material','Energia','Manutenção','Custos gerais'],values:[a.labor_cost_brl,a.material_cost_brl,a.energy_cost_brl,a.maintenance_cost_brl,a.overhead_cost_brl],hole:.54,marker:{colors:[C.blue,C.violet,C.amber,C.red,C.gray]},textinfo:'percent',hovertemplate:'%{label}<br>R$ %{value:,.2f}<br>%{percent}<extra></extra>'}],{legend:{orientation:'h',x:0,y:-.05},margin:{l:8,r:8,b:45,t:12}})];
}
function updateGovernance(){
 let q=D.quality;
 $('kpis-governance').innerHTML=[kpi('Bronze',fmt(q.bronze_rows),'Linhas brutas de equipamento-dia',C.blue),kpi('Silver',fmt(q.silver_rows),'Registros limpos',C.green),kpi('Gold',fmt(q.gold_rows),'Registros equipamento-mês',C.violet),kpi('Rejeitados',fmt(q.rejected_rows),'Inconsistências retidas para auditoria',C.amber)].join('');
 $('governance-meta').innerHTML='<p class="notice"><b>'+esc(D.meta.company)+'</b> é uma indústria fictícia. Semente '+D.meta.seed+' · '+D.meta.start_date+' a '+D.meta.end_date+'. '+esc(D.meta.scope)+'</p><p>Bronze preserva a origem sintética; Silver trata duplicidades, nulos e integridade; Gold contém as agregações mensais. Banco SQLite: '+esc(q.sqlite_integrity)+'.</p><div class="table-wrap" id="gov-table"></div><p class="note">Exportação CSV do recorte contém apenas os agregados mensais. O pacote completo inclui banco, SQL, scripts e fontes documentadas. Experimentos separados com SimPy e OR-Tools CP-SAT estão documentados no pacote; não equivalem a escalas individuais legalmente homologadas.</p>';
 table('gov-table',['Controle SQL','Violações'],(q.sql_checks||[]).map(r=>[r.check_name,fmt(r.violations)]));return [];
}
function render(){
 let rs=rows();updateScope(rs);let promises=[];
 if(active==='executive')promises=updateExecutive(rs);
 if(active==='workforce')promises=updateWorkforce();
 if(active==='production')promises=updateProduction(rs);
 if(active==='sensors')promises=updateSensors();
 if(active==='maintenance')promises=updateMaintenance(rs);
 if(active==='quality')promises=updateQuality(rs);
 if(active==='economics')promises=updateEconomic(rs);
 if(active==='governance')promises=updateGovernance();
 pending=Promise.all(promises).then(()=>{document.documentElement.dataset.ready='true';return true;});return pending;
}
function setView(v){if(!TITLES[v])return;if(v!=='executive')stopTwin();active=v;document.documentElement.dataset.activeView=v;document.querySelectorAll('[data-panel]').forEach(p=>p.hidden=p.dataset.panel!==v);document.querySelectorAll('[data-view]').forEach(b=>{if(b.dataset.view===v)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});$('page-title').textContent=TITLES[v][0];$('page-subtitle').textContent=TITLES[v][1];return render();}
function fillAssets(){let valid=D.machines.filter(m=>filters.line==='ALL'||m.line===filters.line);if(!valid.some(m=>m.machine_id===filters.machine))filters.machine='ALL';setOptions($('asset-filter'),['ALL',...valid.map(m=>m.machine_id)],['Todos os ativos',...valid.map(m=>m.machine_id+' · '+m.name)],filters.machine);}
function resetFilters(){filters={start:months[0],end:months.at(-1),line:'ALL',machine:'ALL'}; // Default latest complete year fragment (2026 Jan–Nov) for executive.
 filters.start=months.find(m=>m.startsWith(months.at(-1).slice(0,4)))||months[0];$('start-month').value=filters.start;$('end-month').value=filters.end;$('line-filter').value='ALL';fillAssets();selected=D.machines[0].machine_id;return render();}
function changeFilters(){
 filters.start=$('start-month').value;filters.end=$('end-month').value;if(filters.start>filters.end){if(document.activeElement===$('start-month')){filters.end=filters.start;$('end-month').value=filters.end}else{filters.start=filters.end;$('start-month').value=filters.start}}
 filters.line=$('line-filter').value;filters.machine=$('asset-filter').value;fillAssets();if(filters.machine!=='ALL')selected=filters.machine;else if(filters.line!=='ALL'&&machineMap[selected].line!==filters.line)selected=D.machines.find(m=>m.line===filters.line).machine_id;
 if(factory)factory.update(factoryStates(rows()),selected,mode);render();
}
function download(name,content,mime){let u=URL.createObjectURL(new Blob([content],{type:mime})),a=document.createElement('a');a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5000);}
function exportCSV(){let rs=rows(),headers=Object.keys(D.monthly[0]||{}),cell=v=>'"'+String(v??'').replace(/"/g,'""')+'"';download('industrial-recorte-'+filters.start+'_'+filters.end+'.csv','\uFEFF'+headers.join(',')+'\n'+rs.map(r=>headers.map(k=>cell(r[k])).join(',')).join('\n'),'text/csv;charset=utf-8');}
function setMode(m){if(m==='history')stopTwin();mode=m;$('mode-history').classList.toggle('active',m==='history');$('mode-scenario').classList.toggle('active',m==='scenario');$('mode-history').setAttribute('aria-pressed',String(m==='history'));$('mode-scenario').setAttribute('aria-pressed',String(m==='scenario'));render();}
setOptions($('start-month'),months,months.map(currentMonthLabel),months[0]);setOptions($('end-month'),months,months.map(currentMonthLabel),months.at(-1));setOptions($('line-filter'),['ALL',...lines],['Todas as linhas',...lines],'ALL');
for(let k of ['start-month','end-month','line-filter','asset-filter'])$(k).addEventListener('change',changeFilters);
$('reset-filter').addEventListener('click',resetFilters);$('export-csv').addEventListener('click',exportCSV);
document.querySelectorAll('[data-view]').forEach(b=>{b.title=TITLES[b.dataset.view][0];b.addEventListener('click',()=>{setView(b.dataset.view);window.scrollTo({top:0,behavior:'instant'});});});
function syncSidebar(){let shell=document.querySelector('.app-shell'),autoCompact=matchMedia('(max-width:1400px)').matches,closed=autoCompact?!shell.classList.contains('expanded'):shell.classList.contains('collapsed');$('sidebar-toggle').setAttribute('aria-expanded',String(!closed));$('sidebar-toggle').setAttribute('aria-label',closed?'Expandir menu':'Recolher menu');$('sidebar-toggle').title=closed?'Expandir menu':'Recolher menu';$('sidebar-toggle').querySelector('span').textContent=closed?'Expandir menu':'Recolher menu';}
$('sidebar-toggle').addEventListener('click',()=>{let shell=document.querySelector('.app-shell');if(matchMedia('(max-width:1400px)').matches){shell.classList.remove('collapsed');shell.classList.toggle('expanded');}else{shell.classList.remove('expanded');shell.classList.toggle('collapsed');}syncSidebar();setTimeout(()=>{if(factory)factory.render();document.querySelectorAll('.view:not([hidden]) .plot').forEach(p=>{if(p.data)Plotly.Plots.resize(p)});},170)});matchMedia('(max-width:1400px)').addEventListener('change',syncSidebar);syncSidebar();
for(let [id,preset] of [['cam-orbit','iso'],['cam-top','top'],['cam-detail','detail']])$(id).addEventListener('click',()=>factory?.cameraPreset(preset));
$('toggle-2d').addEventListener('click',()=>factory?.set2D(!factory.is2D));
document.querySelectorAll('[data-regime]').forEach(b=>b.addEventListener('click',()=>setTwinRegime(Number(b.dataset.regime))));
$('twin-day').addEventListener('change',e=>selectTwinPeriod(Number(e.target.value),0));
$('twin-shift').addEventListener('change',e=>selectTwinPeriod(twinDay,Number(e.target.value)));
$('twin-days').addEventListener('click',e=>{let b=e.target.closest('[data-day]');if(b)selectTwinPeriod(Number(b.dataset.day),0);});
$('twin-play').addEventListener('click',toggleTwinPlay);
$('twin-motion').addEventListener('click',toggleTwinPlay);
$('twin-next').addEventListener('click',()=>{if(mode!=='scenario')setMode('scenario');advanceTwin();});
$('twin-reset').addEventListener('click',()=>seekTwin(0));
$('twin-time').addEventListener('input',e=>seekTwin(Number(e.target.value)));
$('twin-speed').addEventListener('change',e=>{twinSpeed=[1,2,5,10].includes(+e.target.value)?+e.target.value:1;twinLast=performance.now();refreshTwinOnly();});
$('twin-sector').addEventListener('change',e=>selectSector(e.target.value));
document.addEventListener('visibilitychange',()=>{if(document.hidden&&twinTimer!==null){stopTwin();refreshTwinOnly();}});
$('mode-history').addEventListener('click',()=>setMode('history'));$('mode-scenario').addEventListener('click',()=>setMode('scenario'));
$('open-sensors').addEventListener('click',()=>{filters.line='ALL';$('line-filter').value='ALL';fillAssets();$('asset-filter').value=selected;filters.machine=selected;setView('sensors');window.scrollTo({top:0,behavior:'instant'});});
makeControls('workforce-controls','scenario-',controlSpecs);makeControls('economics-controls','economics-',economicSpecs);
$('reset-scenario').addEventListener('click',()=>{scenario={...S.defaults};scenarioResult=S.calculate(scenario);visualFrame=makeVisualFrame();syncControls();render();});
$('optimize-btn').addEventListener('click',()=>{let opt=S.optimize(scenario),r=opt.recommended;$('optimize-result').textContent=opt.reason+' '+opt.candidates+' combinações. '+(r.valid?'Sugestão: '+r.inputs.hire_count+' contratações · '+fmt(r.inputs.automation_pct,1)+'% automação · '+fmt(r.inputs.overtime_hours,1)+'h extras · '+brl(r.total_cost)+' / semana.':'Não há cenário válido para as premissas.');});
$('export-scenario').addEventListener('click',()=>download('industrial-cenario.json',JSON.stringify({educational:true,model:'weekly hypothetical workforce',inputs:scenario,result:scenarioResult,strategies:S.compare(scenario)},null,2),'application/json'));
global.IndustrialApp={
 getVisualFrame:()=>JSON.parse(JSON.stringify(visualFrame)),seek:seekTwin,getSimulation:()=>{const m=getTemporal();return JSON.parse(JSON.stringify({calendar:m.calendar,projected:m.projected,minute:twinMinute,speed:twinSpeed,playing:twinTimer!==null,virtualMinutesPerSecond:VM_PER_SECOND*twinSpeed}));},selectSector,getRows:()=>rows().map(x=>({...x})),getSummary:()=>aggregate(rows()),getScenario:()=>JSON.parse(JSON.stringify(scenarioResult)),getState:()=>({view:active,filters:{...filters},selected,mode,factory:factory?.getState()}),selectMachine,setView,whenReady:()=>pending,
 getFactoryDiagnostics:()=>{if(!factory)return null;let s=factory.getState();const points={};if(factory.renderer){let bounds=factory.renderer.domElement.getBoundingClientRect();for(let m of D.machines){let p=new THREE.Vector3(m.x,2,m.z).project(factory.camera);points[m.machine_id]={x:bounds.left+(p.x+1)*bounds.width/2,y:bounds.top+(1-p.y)*bounds.height/2,state:factory.objects[m.machine_id].group.userData.state};}}return {...s,points};}
};
document.documentElement.dataset.activeView='executive';resetFilters();
})(globalThis);
