import json, math, random, shutil, subprocess, unittest
from pathlib import Path
from src.scenario import DEFAULTS,BASE_SPEED_FACTOR, calculate,compare,optimize
from src.models import FEATURES, TARGET, sha, classifier_metrics
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
class ScenarioTests(unittest.TestCase):
    def test_default_reconciliation(self):
        s=calculate()
        d=DEFAULTS
        coverage=(1-d['absenteeism_pct']/100)
        machine_hours=12*d['shifts']*d['weekly_hours']*coverage*d['availability_pct']/100
        gross=math.floor(machine_hours*d['units_per_hour']*BASE_SPEED_FACTOR+1e-9)
        good=math.floor(gross*(1-d['rejection_pct']/100)+1e-9)
        cost=60*3120*12/52+gross*d["material_per_unit"]+d["fixed_cost_week"]
        self.assertEqual((gross,good),(26554,26071))
        self.assertEqual(s["production_units"],gross);self.assertEqual(s["good_units"],good)
        self.assertAlmostEqual(s["total_cost"],cost)
        self.assertAlmostEqual(s["revenue"],good*d["price_per_unit"])
        self.assertAlmostEqual(s["operating_profit"],s["revenue"]-s["total_cost"])
        self.assertAlmostEqual(s["unit_cost"],cost/good)
        self.assertAlmostEqual(s["oee_pct"],100*(coverage*d['availability_pct']/100)*gross/(machine_hours*d['units_per_hour'])*good/gross)
    def test_regime_no_salary_reduction(self):
        a,b,c=[calculate({"weekly_hours":h}) for h in [44,42,40]]
        self.assertEqual(a['payroll_week'],b['payroll_week'])
        self.assertEqual(b['payroll_week'],c['payroll_week'])
        self.assertGreater(a['production_units'],b['production_units']);self.assertGreater(b['production_units'],c['production_units'])
        self.assertEqual(a["inputs"]["weekly_hours"],44);self.assertIn("histórico",a["regime"])
    def test_transition_collective_and_physical_limit(self):
        self.assertFalse(calculate({"weekly_hours":42,"collective_agreement":False})["valid"])
        self.assertFalse(calculate({"weekly_hours":42,"shifts":3})["valid"])
        self.assertTrue(calculate({"weekly_hours":40,"shifts":3})["valid"])
        self.assertFalse(calculate({"weekly_hours":40,"shifts":3,"overtime_hours":4})["valid"])
        self.assertEqual(calculate({"weekly_hours":40,"shifts":3,"overtime_hours":4})["overtime_effective_hours"],0)
        self.assertAlmostEqual(calculate({"weekly_hours":42,"shifts":2,"overtime_hours":10})["overtime_effective_hours"],8)
        self.assertEqual(calculate({"weekly_hours":44,"shifts":3,"overtime_hours":4})["overtime_effective_hours"],2)
    def test_staff_roles_and_optional_auxiliary(self):
        s=calculate({"logistics_share":5})
        self.assertEqual(sum(s["workers_by_role"].values()),60)
        self.assertEqual(s["positions_required"]["logistics"],2)
        self.assertGreater(s["workers_by_role"]["logistics"],0)
        zero=calculate({"production_share":0,"maintenance_share":0,"quality_share":0,"logistics_share":0})
        self.assertFalse(zero["valid"])
        self.assertEqual(zero["good_units"],0)
        self.assertIsNone(zero["unit_cost"])
    def test_zero_demand_and_zero_availability(self):
        self.assertEqual(calculate({"demand_units":0})["good_units"],0)
        s=calculate({"availability_pct":0})
        self.assertEqual(s["good_units"],0);self.assertIsNone(s["margin_pct"]);self.assertEqual(s["state"],"critical")
    def test_hires_and_automation_costs(self):
        x=calculate({"hire_count":5,"hire_cost":1000,"automation_pct":20})
        self.assertEqual(sum(x["workers_by_role"].values()),65);self.assertEqual(x["hiring_cost"],5000)
        self.assertEqual(x["automation_cost"],1000);self.assertEqual(x["payroll_week"],65*720)
    def test_comparison_and_optimizer(self):
        self.assertEqual(len(compare()),4);self.assertIn("já alinhado",compare()[2]["label"])
        cases=compare({"production_share":90,"maintenance_share":5,"quality_share":5})
        self.assertNotEqual(cases[0]["workers_by_role"],cases[2]["workers_by_role"])
        self.assertFalse(optimize()["feasible"])
        result=optimize({"demand_units":20000})
        self.assertTrue(result["feasible"]);self.assertTrue(result["recommended"]["valid"])
        self.assertGreaterEqual(result["recommended"]["good_units"],20000)
        self.assertGreaterEqual(result["recommended"]["coverage_pct"],95)
    def test_history_never_exceeds_capacity(self):
        rng=random.Random(42)
        for _ in range(100):
            v={"employees":rng.randrange(0,130),"weekly_hours":rng.choice([40,42,44]),"shifts":rng.choice([1,2,3]),"automation_pct":rng.random()*100,"demand_units":rng.randrange(0,50000),"absenteeism_pct":rng.random()*50}
            s=calculate(v)
            self.assertTrue(0<=s["good_units"]<=s["production_units"]<=s["capacity_units"])
            self.assertLessEqual(s["good_units"],v["demand_units"])
            self.assertTrue(0<=s["coverage_pct"]<=100);self.assertTrue(0<=s["oee_pct"]<=100.000000001)
    @unittest.skipUnless(shutil.which("node"),"Node required for parity")
    def test_javascript_parity(self):
        r=random.Random(42)
        examples=[{},{"demand_units":0},{"availability_pct":0},{"weekly_hours":42,"collective_agreement":False},{"weekly_hours":40,"shifts":3,"overtime_hours":4}]
        for i in range(75):
            examples.append({"weekly_hours":r.choice([40,42,44]),"shifts":r.choice([1,2,3]),"employees":r.randrange(1,200),"hire_count":r.randrange(0,30),"demand_units":r.randrange(0,50000),"absenteeism_pct":r.uniform(0,50),"automation_pct":r.uniform(0,100),"productivity_change_pct":r.uniform(-90,100),"production_share":r.uniform(10,100),"maintenance_share":r.uniform(0,40),"quality_share":r.uniform(0,40),"logistics_share":r.uniform(0,20),"overtime_hours":r.uniform(0,12)})
        js=subprocess.run(["node","-e","const fs=require('fs');const m=require('./frontend/scenario.js');const x=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(x.map(i=>({calc:m.calculate(i),cmp:m.compare(i),opt:m.optimize(i)}))));"],input=json.dumps(examples),text=True,cwd=ROOT,check=True,capture_output=True)
        results=json.loads(js.stdout)
        def cmp(a,b,path='root'):
            if isinstance(a,dict):
                self.assertEqual(set(a),set(b),path)
                for k in a:cmp(a[k],b[k],path+'.'+k)
            elif isinstance(a,list):
                self.assertEqual(len(a),len(b),path)
                for i,(aa,bb) in enumerate(zip(a,b)):cmp(aa,bb,path+f'[{i}]')
            elif isinstance(a,(float,int)) and not isinstance(a,bool):
                self.assertTrue(math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-8),(path,a,b))
            else:self.assertEqual(a,b,path)
        for i,(inp,res) in enumerate(zip(examples,results)):
            with self.subTest(case=i):cmp({"calc":calculate(inp),"cmp":compare(inp),"opt":optimize(inp)},res)
class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=json.loads((ROOT/'data/gold/maintenance_benchmark.json').read_text())
    def test_reference_attribution_and_raw_hash(self):
        a=self.r['ai4i']
        self.assertEqual(a['license'],'CC BY 4.0');self.assertEqual(a['data_rows'],10000)
        self.assertEqual(sha(ROOT/'data/bronze/reference/ai4i2020.csv'),a['sha256'])
        self.assertEqual(set(FEATURES),set(a['features']));self.assertNotIn(TARGET,a['features'])
        self.assertTrue(set(a['excluded']).isdisjoint(FEATURES))
    def test_walk_split_and_selection(self):
        a=self.r['ai4i'];sp=a['splits']
        self.assertEqual(sp['development']['from']-sp['train']['to'],201)
        self.assertEqual(sp['holdout']['from']-sp['development']['to'],201)
        self.assertEqual(sum(v['n'] for v in sp.values())+a['purged_rows'],10000)
        self.assertEqual(max(a['models'],key=lambda k:a['models'][k]['development']['f1']),a['selected_model'])
    def test_ai4i_holdout_metrics_recompute(self):
        d=pd.read_csv(ROOT/'data/gold/reference/ai4i_holdout_predictions.csv')
        a=self.r['ai4i'];m=a['models'][a['selected_model']]['holdout']
        self.assertEqual((len(d),min(d.UDI),max(d.UDI)),(2000,8001,10000))
        n=classifier_metrics(d.actual_failure,d.experimental_score)
        for k in m:
            self.assertAlmostEqual(m[k],n[k],places=8,msg=k)
    def test_nasa_group_split_and_license(self):
        n=self.r['nasa']
        if 'models' not in n:self.skipTest("NASA not evaluated on this installation")
        self.assertTrue(set(n["train_unit_ids"]).isdisjoint(n["development_unit_ids"]))
        self.assertEqual(len(n["train_unit_ids"])+len(n["development_unit_ids"]),100)
        self.assertEqual(n['official_holdout_engines'],100)
        self.assertNotIn("unit",n["features"]);self.assertNotIn("rul",n["features"])
        self.assertEqual(min(n['models'],key=lambda k:n['models'][k]['development']['rmse']),n['selected_model'])
        self.assertTrue(all(v['holdout']['n_engines']==100 for v in n['models'].values()))
        self.assertTrue('Não especificada' in n['license'])
        self.assertFalse(list(ROOT.rglob('train_FD001.txt')))
        self.assertFalse(list(ROOT.rglob('CMAPSSData.zip')))
if __name__=='__main__':unittest.main()
