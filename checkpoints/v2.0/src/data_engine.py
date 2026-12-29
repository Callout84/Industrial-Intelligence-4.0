"""Motor de dados exclusivamente sintéticos: determinístico, auditável, sem telemetria."""
from __future__ import annotations
from pathlib import Path
import argparse, hashlib, json, math, sqlite3
import numpy as np
import pandas as pd
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
START = "2023-01-01"
END = "2026-11-30"
COMPANY = "Asterion Componentes Industriais"
MACHINE_NAMES = ["Torno autônomo 01","Centro CNC 02","Fresadora 03","Célula de precisão 04",
                 "Robô de montagem 05","Prensa de montagem 06","Montadora 07","Célula de união 08",
                 "Dosadora 09","Seladora 10","Embaladora 11","Célula de acabamento 12"]
ADDITIVE = ["planned_hours","staffed_hours","run_hours","downtime_hours","failures","repair_hours",
            "demand_units","planned_units","produced_units","good_units","rejected_units","ideal_hours",
            "labor_cost_brl","material_cost_brl","energy_cost_brl","maintenance_cost_brl","overhead_cost_brl",
            "revenue_brl","cost_brl","margin_brl"]
MACHINE_COLS = ["date","machine_id","planned_hours","staffed_hours","run_hours","downtime_hours","failures","repair_hours",
    "demand_units","planned_units","produced_units","good_units","rejected_units","ideal_hours",
    "temperature_c","vibration_mm_s","power_kw","labor_cost_brl","material_cost_brl","energy_cost_brl",
    "maintenance_cost_brl","overhead_cost_brl","revenue_brl","cost_brl","margin_brl","status"]

def dimensions():
    """Three groups of independent workstations; each produces complete units of its own family."""
    machine = []
    for i in range(12):
        g=i//4
        machine.append(dict(machine_id=f"M{i+1:02d}",name=MACHINE_NAMES[i],line=("Usinagem","Montagem","Embalagem")[g],
          product=("Componente metálico","Conjunto mecânico","Kit industrial")[g],x=(-18,-6,6,18)[i%4],z=(-9,2,13)[g],
          ideal_rate_uph=(20,30,42)[g]+2*(i%4),unit_price_brl=(38,27,18)[g],unit_material_brl=(17,12,8)[g],operators_per_shift=2))
    employees=[]
    for s in ("T1","T2"):
        for m in machine:
            for j in range(2):
                employees.append(dict(employee_id=f"E{len(employees)+1:03d}",role="Operação",shift_id=s,machine_id=m["machine_id"],
                  line=m["line"],weekly_salary_brl=720))
        for line in ("Usinagem","Montagem","Embalagem"):
            for role in ("Manutenção","Qualidade"):
                employees.append(dict(employee_id=f"E{len(employees)+1:03d}",role=role,shift_id=s,machine_id=None,
                  line=line,weekly_salary_brl=720))
    dates=pd.date_range(START,END,freq="D")
    calendar=pd.DataFrame([dict(date=d.date().isoformat(),month=d.strftime("%Y-%m"),weekday=d.weekday(),
                             is_workday=int(d.weekday()<6),shift_hours=8 if d.weekday()<5 else 4 if d.weekday()==5 else 0) for d in dates])
    return pd.DataFrame(machine),pd.DataFrame(employees),calendar,pd.DataFrame([dict(shift_id="T1",name="Turno fixo A"),dict(shift_id="T2",name="Turno fixo B")])

def synthesize(seed=SEED):
    rng=np.random.default_rng(seed)
    md,ed,cal,shifts=dimensions()
    machines=md.to_dict("records"); employees=ed.to_dict("records")
    attendance=[]; observations=[]
    for day in cal.itertuples(index=False):
        if not day.is_workday:continue
        h=int(day.shift_hours); scheduled=2*h; month=int(day.month[-2:]); year=int(day.month[:4])
        # Demand and absenteeism shared seasonality; no causal inference.
        season=0.90+0.10*math.cos(2*math.pi*(month-10)/12)+0.035*(year-2023)
        daily={}; wage_cents={}
        absence=float(np.clip(.045+.02*(month in (1,7,12))+rng.normal(0,.012),.015,.12))
        for e in employees:
            hours=h*int(rng.random()>=absence)
            wage=round(e["weekly_salary_brl"]*100*h/44)  # centavos, pay fixed regardless of simulated absence
            daily[e["employee_id"]]=hours; wage_cents[e["employee_id"]]=wage
            attendance.append(dict(date=day.date,employee_id=e["employee_id"],scheduled_hours=h,attended_hours=hours,wage_brl=wage/100))
        for m in machines:
            i=int(m["machine_id"][1:])-1; g=i//4
            operators=[e for e in employees if e["machine_id"]==m["machine_id"]]
            support=[e for e in employees if e["line"]==m["line"] and e["role"]!="Operação"]
            # Shared support distributed without losing centavos.
            sup=sum(wage_cents[e["employee_id"]] for e in support)
            labor_cents=sum(wage_cents[e["employee_id"]] for e in operators)+sup//4+int(i%4<sup%4)
            staffed=sum(daily[e["employee_id"]] for e in operators)/m["operators_per_shift"]
            maintainers=[e for e in support if e["role"]=="Manutenção"]
            q_team=[e for e in support if e["role"]=="Qualidade"]
            maint_coverage=sum(daily[e["employee_id"]] for e in maintainers)/scheduled
            qc_coverage=sum(daily[e["employee_id"]] for e in q_team)/scheduled
            rate=m["ideal_rate_uph"]; ideal_max=scheduled*rate
            demand=max(0,int(round(ideal_max*np.clip(season+rng.normal(.015,.11),.42,1.20))))
            planned=min(demand,ideal_max)
            p_fault=.04+.004*(i%4)+.018*(1-maint_coverage)
            failures=int(staffed>0 and rng.random()<p_fault)
            repair=round(min(staffed,failures*rng.uniform(0.6,2.4)*(1+.7*(1-maint_coverage))),4)
            usable=max(0,staffed-repair-rng.uniform(.18,.75))
            speed=float(np.clip(rng.normal(.90-.018*(i%4),.035),.72,.98))
            run=round(min(usable, planned/(rate*speed) if speed else 0),4)
            produced=min(planned,int(math.floor(run*rate*speed)))
            reject_prob=float(np.clip(.012+.003*(i%4)+.018*failures+.015*(1-qc_coverage)+rng.normal(0,.004),.003,.08))
            rejected=int(rng.binomial(produced,reject_prob)); good=produced-rejected
            temp=round(49+g*3+7*(run/max(staffed,1))+8*failures+rng.normal(0,2.1),2)
            vibration=round(max(.12,1.4+.25*g+.20*(i%4)+1.7*failures+rng.normal(0,.28)),3)
            kw=round(3.5+g*1.2+.12*rate+rng.uniform(-.3,.3),3) if run else 0.0
            material_cents=int(round(produced*m["unit_material_brl"]*100))
            energy_cents=int(round(kw*run*.89*100))
            maintenance_cents=int(round((25+g*7+failures*(85+47*repair))*100))
            overhead_cents=int(round((18+g*6)*scheduled*100))
            revenue_cents=int(round(good*m["unit_price_brl"]*100))
            cost_cents=labor_cents+material_cents+energy_cents+maintenance_cents+overhead_cents
            status="critical" if run/scheduled<.65 or (failures and repair>=1.8) else "attention" if run/scheduled<.83 or failures or temp>=67 or vibration>=3.1 else "normal"
            observations.append(dict(date=day.date,machine_id=m["machine_id"],planned_hours=scheduled,staffed_hours=staffed,
                run_hours=run,downtime_hours=round(scheduled-run,4),failures=failures,repair_hours=repair,
                demand_units=demand,planned_units=planned,produced_units=produced,good_units=good,rejected_units=rejected,
                ideal_hours=round(produced/rate,6),temperature_c=temp,vibration_mm_s=vibration,power_kw=kw,
                labor_cost_brl=labor_cents/100,material_cost_brl=material_cents/100,energy_cost_brl=energy_cents/100,
                maintenance_cost_brl=maintenance_cents/100,overhead_cost_brl=overhead_cents/100,revenue_brl=revenue_cents/100,
                cost_brl=cost_cents/100,margin_brl=(revenue_cents-cost_cents)/100,status=status))
    clean=pd.DataFrame(observations,columns=MACHINE_COLS)
    # Controlled ETL anomalies are appended as separate records: genuine rows retained.
    bad=clean.iloc[:5].copy()
    bad.loc[bad.index[1],"temperature_c"]=np.nan
    bad.loc[bad.index[2],"date"]="2024-02-31"
    bad.loc[bad.index[3],"machine_id"]="M99"
    bad.loc[bad.index[4],"produced_units"]=-1
    raw=pd.concat([clean,bad],ignore_index=True)
    return md,ed,cal,shifts,pd.DataFrame(attendance),raw

def silver_filter(raw,machine,calendar):
    actual_dates=set(calendar.loc[calendar.is_workday==1,"date"])
    actual_machines=set(machine.machine_id)
    reason=pd.Series("",index=raw.index,dtype="object")
    def mark(mask,label): reason.loc[mask & (reason=="")]=label
    mark(~raw.date.isin(actual_dates),"data inválida ou dia sem expediente")
    mark(~raw.machine_id.isin(actual_machines),"equipamento inexistente")
    mark(raw.isna().any(axis=1),"campo obrigatório nulo")
    mark((raw.produced_units<0)|(raw.good_units<0)|(raw.rejected_units<0),"quantidade negativa")
    mark((raw.produced_units!=raw.good_units+raw.rejected_units),"balanço de produção inválido")
    mark((raw.planned_hours<0)|(raw.staffed_hours>raw.planned_hours)|(raw.run_hours>raw.staffed_hours)|(raw.run_hours<0),"horas incompatíveis")
    valid=raw.loc[reason==""]
    mark(valid.duplicated(["date","machine_id"],keep="first").reindex(raw.index,fill_value=False),"chave composta duplicada")
    rejected=raw.loc[reason!=""].copy();rejected["reason"]=reason.loc[reason!=""]
    clean=raw.loc[reason==""].copy().sort_values(["date","machine_id"]).reset_index(drop=True)
    return clean,rejected

def _json_records(df):
    return json.loads(df.to_json(orient="records",force_ascii=False,double_precision=10))

def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def build(root=ROOT,seed=SEED):
    root=Path(root); data=root/"data"; (data/"bronze").mkdir(parents=True,exist_ok=True);(data/"silver").mkdir(exist_ok=True);(data/"gold").mkdir(exist_ok=True)
    machine,employee,calendar,shift,workforce,raw=synthesize(seed)
    for name,df in [("dim_machine",machine),("dim_employee",employee),("dim_calendar",calendar),("dim_shift",shift),("workforce_day",workforce),("machine_day",raw)]:
        df.to_csv(data/"bronze"/(name+".csv"),index=False,lineterminator="\n")
    clean,reject=silver_filter(raw,machine,calendar)
    clean.to_csv(data/"silver"/"machine_day.csv",index=False,lineterminator="\n")
    reject.to_csv(data/"silver"/"rejected_machine_day.csv",index=False,lineterminator="\n")
    workforce.to_csv(data/"silver"/"workforce_day.csv",index=False,lineterminator="\n")
    db=data/"industrial.sqlite"
    if db.exists():db.unlink()
    con=sqlite3.connect(db)
    con.executescript((root/"sql"/"schema.sql").read_text())
    for name,df in [("dim_calendar",calendar),("dim_shift",shift),("dim_machine",machine),("dim_employee",employee),("fact_workforce_day",workforce),("fact_machine_day",clean)]:
        df.to_sql(name,con,if_exists="append",index=False,chunksize=200)
    con.commit()
    checks=pd.read_sql_query((root/"sql"/"quality_checks.sql").read_text(),con)
    assert checks.violations.eq(0).all(),checks
    assert con.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    monthly=pd.read_sql_query("SELECT * FROM v_machine_monthly ORDER BY month,machine_id",con)
    latest=pd.read_sql_query("SELECT * FROM v_machine_latest ORDER BY machine_id",con).drop(columns=["rn"])
    recent_start=(pd.Timestamp(END)-pd.Timedelta(days=89)).date().isoformat()
    sensors=pd.read_sql_query("SELECT * FROM fact_machine_day WHERE date>=? ORDER BY date,machine_id",con,params=[recent_start])
    workforce_monthly=pd.read_sql_query("SELECT * FROM v_workforce_monthly ORDER BY month,role,shift_id",con)
    executive=pd.read_sql_query((root/"sql"/"analytics.sql").read_text(),con)
    kpis=pd.read_sql_query("SELECT * FROM v_machine_kpis ORDER BY month,machine_id",con)
    con.close()
    for name,df in [("machine_monthly",monthly),("machine_kpis",kpis),("executive_monthly",executive),("workforce_monthly",workforce_monthly),("machine_latest",latest),("sensors_recent_90_days",sensors)]:
        df.to_csv(data/"gold"/(name+".csv"),index=False,lineterminator="\n")
    audit={"company":COMPANY,"synthetic":True,"seed":seed,"start_date":START,"end_date":END,
           "machine_count":len(machine),"employees":len(employee),"workdays":int(calendar.is_workday.sum()),
           "months":int(calendar.month.nunique()),"bronze_rows":len(raw),"silver_rows":len(clean),"rejected_rows":len(reject),
           "workforce_rows":len(workforce),"gold_rows":len(monthly),"duplicate_keys_before":int(raw.duplicated(["date","machine_id"]).sum()),
           "reasons":{str(k):int(v) for k,v in reject.reason.value_counts().items()},"sql_checks":_json_records(checks),
           "sqlite_integrity":"ok","missing_silver":int(clean.isna().sum().sum()),"rejected_records_path":"data/silver/rejected_machine_day.csv"}
    (data/"quality_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n")
    payload={"meta":{"company":COMPANY,"start_date":START,"end_date":END,"seed":seed,"synthetic":True,
                     "scope":"Histórico fictício pré-transição: segunda a sábado, dois turnos fixos. Não é telemetria.",
                     "record_grain":"equipamento × dia útil; mês por equipamento","latest_day":END},
             "machines":_json_records(machine),"monthly":_json_records(monthly),"latest":_json_records(latest),
             "sensors":_json_records(sensors),"quality":audit,"workforce":{
               "employees":len(employee),"operators":int(employee.role.eq("Operação").sum()),
               "maintenance":int(employee.role.eq("Manutenção").sum()),"quality":int(employee.role.eq("Qualidade").sum()),
               "shifts":2,"historical_week_hours":44,"loaded_weekly_wage_brl":720,
               "monthly":_json_records(workforce_monthly)}}
    (data/"dashboard_data.json").write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"))+"\n")
    report=data/"Industrial_Intelligence.xlsx"
    with pd.ExcelWriter(report,engine="openpyxl") as writer:
        for name,df in [("Executivo",executive),("Equipamentos",machine),("Producao_mensal",monthly),
                        ("KPIs",kpis),("Forca_trabalho",employee),("Equipes_mensal",workforce_monthly),("Sensores_90dias",sensors),
                        ("Rejeitados",reject),("Controles_SQL",checks)]:
            df.to_excel(writer,sheet_name=name,index=False)
            ws=writer.sheets[name];ws.freeze_panes="B2";ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:c.font=Font(color="FFFFFF",bold=True);c.fill=PatternFill("solid",fgColor="34465C")
            for col in ws.columns:
                samples=list(col)[:75]
                ws.column_dimensions[samples[0].column_letter].width=min(39,max(12,max(len(str(c.value or "")) for c in samples)+2))
    # Manifest excludes itself and benchmark artifacts from other workstreams. Excel ZIP metadata can vary.
    paths=[db,report,data/"dashboard_data.json",data/"quality_audit.json",*sorted((data/"bronze").glob("*.csv")),
           *sorted((data/"silver").glob("*.csv")),*sorted((data/"gold").glob("*.csv"))]
    manifest={"seed":seed,"reproducibility":"CSV, JSON and SQLite logical data repeat with the fixed seed; XLSX container metadata timestamps may vary.",
              "hashes":{str(p.relative_to(root)):_sha(p) for p in paths}}
    (data/"data_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(audit,ensure_ascii=False))
    return audit

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=SEED);p.add_argument("--root",type=Path,default=ROOT)
    args=p.parse_args();build(args.root,args.seed)
