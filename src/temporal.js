/* Living Factory — temporal allocation of the validated aggregate scenario.
 * No simulated asset-specific measurement, individual roster or failure event.
 * The same inputs always yield identical time windows, production and cost curves.
 */
(function(global){
"use strict";
const WEEK_MINUTES=7*24*60,DAY_MINUTES=24*60;
const roles=['production','maintenance','quality','logistics'];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const sum=xs=>xs.reduce((a,b)=>a+b,0);
// Largest-remainder allocation preserves integer weekly totals.
function allocate(n,weights){
 n=Math.max(0,Math.floor(n));const w=sum(weights);if(!w)return weights.map(()=>0);
 const q=weights.map(x=>n*x/w),out=q.map(Math.floor),remainder=n-sum(out);
 const order=q.map((_,i)=>i).sort((a,b)=>(q[b]-out[b])-(q[a]-out[a])||a-b);
 for(let i=0;i<remainder;i++)out[order[i]]++;
 return out;
}
function build(sc,machines){
 const x=sc.inputs,n=machines.length,ids=machines.map(m=>m.machine_id),shifts=x.shifts;
 const days=x.weekly_hours===44?[8,8,8,8,8,4,0]:Array.from({length:7},(_,i)=>i<5?x.weekly_hours/5:0);
 // Allocate effective overtime without exceeding the same conservative daily caps
 // used by IndustrialScenario. Shift timings are illustrative and not individual.
 const caps=days.map(h=>h?Math.max(0,Math.min(2,10-h,24/shifts-h)):0);
 const capTotal=sum(caps),ot=clamp(sc.overtime_effective_hours||0,0,capTotal);
 const overtimeDays=caps.map(c=>capTotal?c*ot/capTotal:0);
 const workDays=days.map((h,i)=>h+overtimeDays[i]);
 const calendar=workDays.map((hours,day)=>{
   const duration=hours*60;
   // Prefer a daytime 06:00 start. Longer windows start earlier to fit
   // within the calendar day without overlap or overnight transfer.
   const start=clamp(360,0,Math.max(0,DAY_MINUTES-duration*shifts));
   return {day,contractHours:days[day],overtimeHours:overtimeDays[day],hours,intervals:hours&&sc.valid?Array.from({length:shifts},(_,shift)=>({day,shift,start:day*DAY_MINUTES+start+shift*duration,end:day*DAY_MINUTES+start+(shift+1)*duration,duration})):[]};
 });
 const intervals=calendar.flatMap(d=>d.intervals),plannedMinutes=sum(intervals.map(s=>s.duration));
 const projected={production:sc.production_units,good:sc.good_units,cost:sc.total_cost,revenue:sc.revenue,productive_hours:sc.productive_hours,capacity:sc.capacity_units,profit:sc.operating_profit};
 const valid=!!sc.valid;
 const usedMinutes=valid?Math.min(plannedMinutes,Math.max(0,(sc.productive_hours||0)*60/n)):0;
 const duty=plannedMinutes?clamp(usedMinutes/plannedMinutes,0,1):0;
 const gross=allocate(valid?sc.production_units:0,ids.map(()=>1));
 const good=allocate(valid?sc.good_units:0,gross);
 const capacity=allocate(valid?sc.capacity_units-sc.production_units:0,ids.map(()=>1)).map((v,i)=>v+gross[i]);
 // Machine-time slices: each cell receives the same aggregate allocation
 // and staggered deterministic windows. These are NOT asset predictions.
 // When utilization permits, preserve entry/exit space in the illustrative shift.
 const windows=ids.map((id,i)=>intervals.flatMap(s=>{
   const duration=s.duration,run=duration*duty;
   const edge=Math.min(30,duration/6,Math.max(0,(duration-run)/2));
   s.edge=edge;
   if(run<=1e-9)return [];
   const interior=duration-2*edge,begin=s.start+edge;
   if(run>=interior-1e-8)return [{start:begin,end:begin+interior}];
   const start=((i/n+((s.day*3+s.shift*5)%n)/n)%1)*interior,end=start+run;
   if(end<=interior+1e-9)return [{start:begin+start,end:begin+Math.min(interior,end)}];
   return [{start:begin,end:begin+end-interior},{start:begin+start,end:begin+interior}];
 }));
 const runTotals=windows.map(w=>sum(w.map(x=>x.end-x.start)));
 const weeklyNonMaterial=valid?sc.total_cost-sc.production_units*x.material_per_unit:0;
 const within=(m,a,b)=>m>=a&&m<b;
 function frame(value){
   const minute=clamp(Number.isFinite(+value)?+value:0,0,WEEK_MINUTES);
   const complete=minute>=WEEK_MINUTES,day=Math.min(6,Math.floor(minute/DAY_MINUTES)),clockMinute=complete?DAY_MINUTES:minute-day*DAY_MINUTES;
   const d=calendar[day],iv=d.intervals.find(s=>within(minute,s.start,s.end));
   const shift=iv?iv.shift:(d.intervals.find(s=>minute<s.start)?.shift??Math.max(0,d.intervals.length-1));
   const on=valid&&!complete&&!!iv,sp=on?clamp((minute-iv.start)/iv.duration,0,1):0;
   const transition=on?(iv.edge||0):0;
   let phase=!valid?'invalid':complete?'complete':!d.hours?'rest':!on?'idle':transition>0&&minute-iv.start<transition?'entry':transition>0&&iv.end-minute<=transition?'exit':'work';
   const phaseProgress=phase==='entry'?(minute-iv.start)/transition:phase==='exit'?1-(iv.end-minute)/transition:phase==='work'?sp:0;
   const elapsedPlanned=valid?sum(intervals.map(s=>clamp(minute-s.start,0,s.duration))):0,plannedFraction=plannedMinutes?clamp(elapsedPlanned/plannedMinutes,0,1):0;
   const cells={}; let running=0;
   ids.forEach((id,i)=>{
     const runTime=complete?runTotals[i]:sum(windows[i].map(w=>clamp(minute-w.start,0,w.end-w.start)));
     const fraction=runTotals[i]?clamp(runTime/runTotals[i],0,1):0;
     const production=complete?gross[i]:Math.floor(gross[i]*fraction+1e-7);
     const accepted=complete?good[i]:(gross[i]?Math.floor(good[i]*production/gross[i]+1e-7):0);
     const active=on&&windows[i].some(w=>within(minute,w.start,w.end));
     if(active)running++;
     cells[id]={running:active,workers:0,production,good:accepted,
       capacity:Math.max(production,complete?capacity[i]:Math.floor(capacity[i]*plannedFraction+1e-7)),
       productive_hours:runTime/60,projectedProduction:gross[i],projectedGood:good[i],projectedCapacity:capacity[i]};
   });
   // The aggregate model uses fractional expected presence. UI actors are
   // whole, anonymous representative slots (rounded up), not named staff.
   const expectedByRole=Object.fromEntries(roles.map(k=>[k,on?sc.workers_by_role[k]*(1-x.absenteeism_pct/100)/shifts:0]));
   const perShiftRequired=Object.fromEntries(roles.map(k=>[k,Math.ceil(sc.positions_required[k]/shifts)]));
   const presentByRole=Object.fromEntries(roles.map(k=>[k,Math.ceil(expectedByRole[k]-1e-10)]));
   const occupied=Object.fromEntries(roles.map(k=>[k,Math.max(0,Math.min(perShiftRequired[k],presentByRole[k]))]));
   // Prefer active cells, one operator each before assigning a second.
   // Any surplus workers (beyond modeled posts) are not drawn as individual actors.
   const order=ids.slice().sort((a,b)=>Number(cells[b].running)-Number(cells[a].running)||ids.indexOf(a)-ids.indexOf(b));
   let left=occupied.production;
   for(let k=0;k<2;k++)for(const id of order)if(left>0){cells[id].workers++;left--;}
   const operatorCount=sum(ids.map(id=>cells[id].workers));
   const support={maintenance:occupied.maintenance,quality:occupied.quality,logistics:occupied.logistics};
   const positionsOccupied=operatorCount+sum(Object.values(support)),positionsTotal=sum(Object.values(perShiftRequired));
   const production=sum(ids.map(id=>cells[id].production)),accepted=sum(ids.map(id=>cells[id].good));
   const cost=valid?(complete?sc.total_cost:weeklyNonMaterial*minute/WEEK_MINUTES+production*x.material_per_unit):0;
   const revenue=valid?(complete?sc.revenue:accepted*x.price_per_unit):0;
   const acc={production,good:accepted,cost,revenue,
     productive_hours:valid?(complete?sc.productive_hours:sum(ids.map(id=>cells[id].productive_hours))):0,
     capacity:sum(ids.map(id=>cells[id].capacity)),profit:valid?(complete?sc.operating_profit:revenue-cost):0};
   const rate=valid&&sc.productive_hours?sc.production_units/sc.productive_hours:0;
   const flow={active:on&&running>0,material_rate:running*rate,goods_rate:sc.production_units?running*rate*sc.good_units/sc.production_units:0,material_units:acc.production,finished_units:acc.good};
   return {valid,virtualMinute:minute,minute,clockMinute,day,shift,days:days.slice(),workDays:workDays.slice(),planned:days[day],
     on,running,support,cells,operatorCount,present:sum(Object.values(presentByRole)),presentExpected:sum(Object.values(expectedByRole)),
     presentByRole,positionsOccupied,positionsEmpty:Math.max(0,positionsTotal-positionsOccupied),positionsTotal,
     phase,phaseProgress:clamp(phaseProgress,0,1),progress:sp,shiftProgress:sp,weekProgress:minute/WEEK_MINUTES,
     usedFraction:duty,accumulated:acc,projected:{...projected},flow,
     alerts:!valid?['Premissas inválidas']:on?[...(positionsOccupied<positionsTotal?['Postos não ocupados']:[]),...(running<n?['Máquinas em espera ilustrativa']:[]),...(sc.fulfillment_pct<95?['Demanda projetada não atendida']:[])]:[]};
 }
 function seekPeriod(day,shift=0){day=clamp(Math.round(+day||0),0,6);const a=calendar[day].intervals;const v=a[clamp(Math.round(+shift||0),0,Math.max(0,a.length-1))];return v?(v.start+v.end)/2:day*DAY_MINUTES+720;}
 return {valid,calendar,intervals,projected,frame,seekPeriod,plannedMinutes,usedMinutes,duty};
}
const API={build,weekMinutes:WEEK_MINUTES,dayMinutes:DAY_MINUTES};
global.IndustrialTemporal=API;if(typeof module!=='undefined'&&module.exports)module.exports=API;
})(typeof globalThis!=='undefined'?globalThis:this);
