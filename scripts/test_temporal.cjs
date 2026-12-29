const assert=require('node:assert/strict');
const S=require('../src/block3.js'),T=require('../src/temporal.js');
const ms=Array.from({length:12},(_,i)=>({machine_id:'M'+String(i+1).padStart(2,'0')}));
const close=(a,b)=>Math.abs(a-b)<=Math.max(1e-7,Math.abs(b)*1e-10);
let scenarios=0,frames=0,invalid=0;
for(const weekly_hours of [40,42,44])for(const shifts of [1,2,3])for(const employees of [0,1,2,4,6,12,24,60,100,500])for(const automation_pct of [0,50,100])for(const absenteeism_pct of [0,5,30,99,100])for(const overtime_hours of [0,2]){
  let sc=S.calculate({weekly_hours,shifts,employees,automation_pct,absenteeism_pct,overtime_hours});
  let m=T.build(sc,ms);
  if(!sc.valid){invalid++;assert.equal(m.frame(500).phase,'invalid');assert.equal(m.frame(500).running,0);assert.equal(m.frame(10080).accumulated.production,0);continue;}
  scenarios++;const fin=m.frame(T.weekMinutes),ac=fin.accumulated;
  for(const [key,v] of Object.entries({production:sc.production_units,good:sc.good_units,cost:sc.total_cost,revenue:sc.revenue,capacity:sc.capacity_units,productive_hours:sc.productive_hours,profit:sc.operating_profit}))assert(close(ac[key],v),`week mismatch ${key}: ${ac[key]}/${v}`);
  assert.equal(fin.running,0);assert.equal(fin.present,0);assert.equal(fin.phase,'complete');
  assert(close(m.plannedMinutes/60,(weekly_hours+sc.overtime_effective_hours)*shifts));
  assert(m.intervals.every((x,i)=>x.duration>=0&&x.end<=((x.day+1)*1440)+1e-7&&(!i||x.start>=m.intervals[i-1].end-1e-7)));
  let last=m.frame(0);assert.equal(last.accumulated.production,0);
  const sample=new Set([0,10080,...m.intervals.flatMap(i=>[i.start,i.start+0.1,(i.start+i.end)/2,i.end-0.1,i.end]),...Array.from({length:72},(_,i)=>i*140)]);
  for(let t of [...sample].sort((a,b)=>a-b)){
    let f=m.frame(t),cells=Object.values(f.cells);frames++;
    assert(cells.every(c=>!c.running||c.workers>0),'active cell without operator sample');
    assert.equal(cells.filter(c=>c.running).length,f.running);
    assert.equal(cells.reduce((s,c)=>s+c.workers,0),f.operatorCount);
    assert(f.positionsOccupied<=f.positionsTotal);
    if(['rest','idle','complete','entry','exit'].includes(f.phase))assert.equal(f.running,0,`unexpected running ${f.phase}`);
    if(!f.on){assert.equal(f.present,0);assert.equal(f.positionsOccupied,0);}
    assert(f.accumulated.good<=f.accumulated.production);
    assert(f.accumulated.production<=f.accumulated.capacity);
    for(const k of ['production','good','capacity','cost','revenue','productive_hours'])assert(f.accumulated[k]>=last.accumulated[k]-1e-7,`nonmonotone ${k}`);
    last=f;
  }
}
const rec=S.calculate({weekly_hours:42,collective_agreement:false});assert.equal(T.build(rec,ms).frame(720).phase,'invalid');
const report={scenarios,frames,invalid,cases:'40/42/44h; 1–3 shifts; staffing/automation/absence/overtime extremes',assertions:'Exact weekly totals, shift window constraints, monotonic accumulations, rest/entry/exit paused material flow, staffed active cells, invalid cases disabled.'};
console.log(JSON.stringify(report,null,2));
