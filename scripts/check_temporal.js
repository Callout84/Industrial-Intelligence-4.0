/* Independent temporal invariants; no browser or data rewriting. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const ROOT=path.resolve(__dirname,'..');
const T=require(path.join(ROOT,'src/temporal.js')),S=require(path.join(ROOT,'src/block3.js'));
const raw=fs.readFileSync(path.join(ROOT,'src/block2.js'),'utf8');
const a=raw.indexOf('const INDUSTRIAL_DATA = ')+('const INDUSTRIAL_DATA = ').length;
const b=raw.indexOf('; const INDUSTRIAL_BENCHMARK',a);
const data=JSON.parse(raw.slice(a,b));
const equal=(a,b)=>Math.abs(a-b)<=1e-7*Math.max(1,Math.abs(a),Math.abs(b));
let seed=42;const rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/2**32;};
const cases=[{},...([44,42,40].map(weekly_hours=>({weekly_hours}))),{weekly_hours:42,collective_agreement:false},{weekly_hours:42,shifts:3},{weekly_hours:44,shifts:2,overtime_hours:8},{weekly_hours:40,employees:1,shifts:3},{weekly_hours:40,employees:3,shifts:3,production_share:100,maintenance_share:0,quality_share:0},{employees:0},{demand_units:0},{absenteeism_pct:100},{automation_pct:100},{production_share:0,maintenance_share:0,quality_share:0,logistics_share:0}];
for(let i=0;i<45;i++)cases.push({weekly_hours:[44,42,40][Math.floor(rand()*3)],shifts:1+Math.floor(rand()*3),employees:Math.floor(rand()*120),demand_units:Math.floor(rand()*65000),absenteeism_pct:Math.floor(rand()*50),availability_pct:Math.floor(rand()*100),automation_pct:Math.floor(rand()*100),productivity_change_pct:Math.floor(rand()*160)-80,collective_agreement:rand()>.25,overtime_hours:Math.floor(rand()*5)});
let sampled=0,valid=0,invalid=0;
for(const [i,x] of cases.entries()){
 const sc=S.calculate(x),t=T.build(sc,data.machines),again=T.build(sc,data.machines);let prev=t.frame(0),end=t.frame(10080);
 assert.deepEqual(prev,again.frame(0));
 for(let min=0;min<=10080;min+=37){
  const f=t.frame(min),q=f.accumulated;
  if(min===0||min===9990)assert.deepEqual(f,again.frame(min),`deterministic case ${i}`);
  for(const k of ['production','good','cost','revenue','productive_hours','capacity'])assert.ok(q[k]>=prev.accumulated[k]-1e-6,`monotonic ${i} ${min} ${k}`);
  assert.ok(q.good<=q.production&&q.production<=q.capacity,`bounded ${i} ${min}`);
  if(!f.on)assert.ok(!f.running&&!f.present,`stopped ${i} ${min}`);
  assert.ok(Object.values(f.cells).every(c=>c.good<=c.production&&c.production<=c.capacity),`cell bounds ${i} ${min}`);
  assert.ok(Object.values(f.cells).every(c=>!c.running||c.workers>0),`active cell requires visual worker ${i} ${min}`);
  assert.ok(equal(q.production,Object.values(f.cells).reduce((n,c)=>n+c.production,0)));
  assert.ok(equal(q.good,Object.values(f.cells).reduce((n,c)=>n+c.good,0)));
  assert.ok(f.positionsOccupied>=0&&f.positionsOccupied<=f.positionsTotal);
  prev=f;sampled++;
 }
 if(sc.valid){valid++;
  const fields={production:'production_units',good:'good_units',cost:'total_cost',revenue:'revenue',productive_hours:'productive_hours',capacity:'capacity_units',profit:'operating_profit'};
  for(const [k,m] of Object.entries(fields))assert.ok(equal(end.accumulated[k],sc[m]),`end totals ${i} ${k}: ${end.accumulated[k]} vs ${sc[m]}`);
 }else{invalid++;assert.equal(end.accumulated.production,0);}
 assert.equal(end.running,0);assert.equal(end.present,0);
}
const result={passed:true,cases:cases.length,valid,invalid,sampledFrames:sampled,seed:42,checks:'All sampled frames check monotonic/bounded aggregates, exact machine sums, active worker slots, deterministic start, stop states; valid week ends reconcile seven values to unmodified model.'};
fs.writeFileSync(path.join(ROOT,'docs/qa_temporal_math.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result,null,2));
