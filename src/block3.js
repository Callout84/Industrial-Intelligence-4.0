/* Deterministic fictional weekly scenario. Python parity: src/scenario.py */
(function(global){
"use strict";
const ROLES=["production","maintenance","quality","logistics"],MACHINES=12,BASE_SPEED_FACTOR=29.314459745353226/(404/12);
const defaults={weekly_hours:42,employees:60,shifts:2,production_share:80,maintenance_share:10,quality_share:10,logistics_share:0,demand_units:34217,units_per_hour:404/12,absenteeism_pct:5.056396556841791,salary_monthly:3120,hire_cost:1400,overtime_multiplier:1.5,availability_pct:94.65211959175701,automation_pct:0,productivity_change_pct:0,price_per_unit:25.477085562374402,material_per_unit:11.347893806755074,fixed_cost_week:35556.00249795918,rejection_pct:1.8155991721901216,hire_count:0,overtime_hours:0,collective_agreement:true};
const limits={weekly_hours:[40,44],employees:[0,500],shifts:[1,3],production_share:[0,100],maintenance_share:[0,100],quality_share:[0,100],logistics_share:[0,100],demand_units:[0,250000],units_per_hour:[0,1000],absenteeism_pct:[0,100],salary_monthly:[0,100000],hire_cost:[0,100000],overtime_multiplier:[1.5,10],availability_pct:[0,100],automation_pct:[0,100],productivity_change_pct:[-100,100],price_per_unit:[0,100000],material_per_unit:[0,100000],fixed_cost_week:[0,10000000],rejection_pct:[0,100],hire_count:[0,500],overtime_hours:[0,12]};
const integer=new Set(["weekly_hours","employees","shifts","demand_units","hire_count"]);
function inputs(values={}){
 const x={}; for(const [k,[lo,hi]] of Object.entries(limits)){
  let val=values[k]===undefined||values[k]===null||values[k]===""?defaults[k]:Number(values[k]);if(!Number.isFinite(val))val=defaults[k];
  val=Math.max(lo,Math.min(hi,val));x[k]=integer.has(k)?Math.floor(val+.5):val;
 }
 x.weekly_hours=[40,42,44].reduce((a,h)=>Math.abs(h-x.weekly_hours)<Math.abs(a-x.weekly_hours)?h:a,40);
 x.collective_agreement=values.collective_agreement===undefined?defaults.collective_agreement:Boolean(values.collective_agreement);return x;
}
function distribute(n,weights){
 const sum=weights.reduce((a,b)=>a+b,0);if(sum<=0)return [0,0,0,0];
 const exact=weights.map(w=>n*w/sum),res=exact.map(Math.floor);
 const order=[0,1,2,3].sort((a,b)=>(exact[b]-res[b])-(exact[a]-res[a])||a-b);
 order.slice(0,n-res.reduce((a,b)=>a+b,0)).forEach(i=>res[i]++);return res;
}
const dict=a=>Object.fromEntries(ROLES.map((r,i)=>[r,a[i]]));
function overtimeLimit(h,shifts){const ds=h===44?[8,8,8,8,8,4]:Array(5).fill(h/5);return ds.reduce((s,d)=>s+Math.max(0,Math.min(2,10-d,24/shifts-d)),0);}
function calculate(values={}){
 const x=inputs(values),h=x.weekly_hours,shifts=x.shifts,days=h===44?6:5;
 const regimes={44:"6×1 histórico · 44 h",42:"Transição · 42 h (5×2 com ACT/CCT)",40:"5×2 · 40 h"};
 const reasons=[];
 if(h===42&&!x.collective_agreement)reasons.push("42 h em 5 dias exigem hipótese de compensação por ACT/CCT; utilize 40 h se ausente.");
 if(h*shifts>24*days||(h===42&&shifts*8.4>24))reasons.push("A janela de turnos excede o calendário físico; reduza os turnos.");
 const overtime=Math.min(x.overtime_hours,overtimeLimit(h,shifts));
 if(overtime+1e-9<x.overtime_hours)reasons.push("Horas extras excedem o limite conservador do cenário ou a janela física; valor efetivo limitado.");
 if(ROLES.reduce((s,r)=>s+x[r+"_share"],0)<=0)reasons.push("Distribua ao menos uma função.");
 const valid=reasons.length===0,employed=x.employees+x.hire_count,assigned=distribute(employed,ROLES.map(r=>x[r+"_share"]));
 const automation=x.automation_pct/100,operators_per_cell=2*(1-.35*automation);
 const required=[Math.ceil(MACHINES*operators_per_cell*shifts),3*shifts,3*shifts,x.logistics_share>0?shifts:0];
 const absent=x.absenteeism_pct/100,present=assigned.map(a=>a*(1-absent));
 const ratios=present.map((p,i)=>required[i]?Math.min(1,p/required[i]):1),coverage=Math.min(...ratios);
 const machine_window=MACHINES*shifts*(h+overtime),availability=x.availability_pct/100,machine_hours=machine_window*coverage*availability;
 const ideal_rate=x.units_per_hour*(1+.15*automation),rate=ideal_rate*Math.min(1,BASE_SPEED_FACTOR*(1+x.productivity_change_pct/100)),rejection=x.rejection_pct/100;
 const rated_capacity=Math.max(0,Math.floor(machine_hours*rate+1e-9)),planned_gross=rejection<1?Math.ceil(x.demand_units/(1-rejection)):0;
 const gross=Math.min(rated_capacity,planned_gross),good=Math.floor(gross*(1-rejection)+1e-9);
 const used_hours=rate?gross/rate:0,performance=machine_hours&&ideal_rate?gross/(machine_hours*ideal_rate):0;
 const effective_availability=coverage*availability,quality=gross?good/gross:0,oee=100*effective_availability*performance*quality;
 const salary_week=x.salary_monthly*12/52,overtime_cost=employed*salary_week/h*x.overtime_multiplier*overtime,payroll=employed*salary_week,hiring_cost=x.hire_count*x.hire_cost,automation_cost=automation*5000;
 const total=payroll+overtime_cost+hiring_cost+automation_cost+x.fixed_cost_week+gross*x.material_per_unit,revenue=good*x.price_per_unit,margin=revenue?100*(revenue-total)/revenue:null;
 const fulfill=x.demand_units?good/x.demand_units:1;
 const state=!valid||coverage<.8||availability<.75||fulfill<.8?"critical":Math.min(coverage,availability,fulfill)<.95?"attention":"normal";
 return {inputs:x,regime:regimes[h],valid,reason:reasons.length?reasons.join(" "):"Hipótese agregada; não equivale a escala individual legal.",
 production_units:gross,good_units:good,planned_units:x.demand_units,productive_hours:used_hours,machine_hours_available:machine_hours,idle_capacity_units:Math.max(0,rated_capacity-gross),
 coverage_pct:100*coverage,capacity_units:rated_capacity,unit_cost:good?total/good:null,margin_pct:margin,operating_profit:revenue-total,total_cost:total,revenue,
 rejection_pct:gross?100*(1-quality):null,availability_pct:100*availability,effective_availability_pct:100*effective_availability,oee_pct:oee,performance_pct:100*performance,quality_pct:100*quality,
 workers_by_role:dict(assigned),positions_required:dict(required),role_coverage_pct:dict(ratios.map(r=>100*r)),
 payroll_week:payroll,overtime_cost,overtime_effective_hours:overtime,hiring_cost,automation_cost,fulfillment_pct:100*fulfill,state};
}
function compare(values={}){
 const x=inputs(values),base={...x,hire_count:0},needed=Math.max(0,Math.ceil(x.employees*44/x.weekly_hours)-x.employees);
 const current=calculate(base),required=current.positions_required,total_req=Object.values(required).reduce((a,b)=>a+b,0);
 const redistribution={...base,...Object.fromEntries(ROLES.map(r=>[r+"_share",100*required[r]/total_req]))};
 const redistributed=calculate(redistribution),redistribution_label=JSON.stringify(redistributed.workers_by_role)!==JSON.stringify(current.workers_by_role)?"Redistribuição por postos":"Redistribuição (quadro já alinhado)";
 const cases=[["quadro_atual","Quadro atual",base],["contratacao","Contratação adicional",{...base,hire_count:needed}],["redistribuicao",redistribution_label,redistribution],["automacao","Automação +15 p.p.",{...base,automation_pct:Math.min(100,x.automation_pct+15)}]];
 return cases.map(([key,label,c])=>({key,label,...calculate(c)}));
}
function smaller(a,b){for(let i=0;i<a.length;i++){if(a[i]<b[i])return true;if(a[i]>b[i])return false;}return false;}
function optimize(values={}){
 const x=inputs(values);let best=null,fallback=null,n=0;
 const autos=[...new Set([x.automation_pct,Math.min(100,x.automation_pct+15),Math.min(100,x.automation_pct+30)])].sort((a,b)=>a-b);
 const ots=[...new Set([0,x.overtime_hours,Math.min(4,overtimeLimit(x.weekly_hours,x.shifts))])].sort((a,b)=>a-b);
 for(let hires=0;hires<=40;hires++)for(const auto of autos)for(const overtime of ots){
  if(overtime<0)continue; const candidate=calculate({...x,hire_count:hires,automation_pct:auto,overtime_hours:overtime});n++;
  if(!candidate.valid)continue;
  const rank=[-candidate.fulfillment_pct,-candidate.coverage_pct,candidate.total_cost];
  if(!fallback||smaller(rank,fallback[0]))fallback=[rank,candidate];
  if(candidate.good_units>=x.demand_units&&candidate.coverage_pct>=95){
   const key=[candidate.total_cost,hires,auto,overtime];
   if(!best||smaller(key,best[0]))best=[key,candidate];
  }
 }
 return {feasible:!!best,recommended:best?best[1]:fallback?fallback[1]:calculate(x),candidates:n,reason:best?"Busca enumerada: menor custo semanal com demanda e cobertura ≥95%.":"Nenhuma alternativa admissível atingiu as duas metas; mostra maior atendimento válido (se houver)."};
}
const API={defaults:Object.freeze({...defaults}),inputs,calculate,compare,optimize,overtimeLimit};
global.IndustrialScenario=API;if(typeof module!=="undefined"&&module.exports)module.exports=API;
})(typeof globalThis!=="undefined"?globalThis:this);
