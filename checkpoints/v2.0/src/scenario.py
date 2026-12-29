"""Weekly planning simulation for a fictitious parallel-cell factory, not a legal roster."""
from __future__ import annotations
import json, math
from pathlib import Path
from typing import Mapping

ROOT=Path(__file__).resolve().parents[1]
MACHINES=12
ROLES=("production","maintenance","quality","logistics")
# Derived from the fictitious historical SQLite totals, not real industry parameters.
BASE_SPEED_FACTOR=29.314459745353226/(404/12)
DEFAULTS={
    "weekly_hours":42,"employees":60,"shifts":2,"production_share":80,
    "maintenance_share":10,"quality_share":10,"logistics_share":0,
    "demand_units":34217,"units_per_hour":404/12,"absenteeism_pct":5.056396556841791,
    "salary_monthly":3120,"hire_cost":1400,"overtime_multiplier":1.5,
    "availability_pct":94.65211959175701,"automation_pct":0,"productivity_change_pct":0,
    "price_per_unit":25.477085562374402,"material_per_unit":11.347893806755074,"fixed_cost_week":35556.00249795918,
    "rejection_pct":1.8155991721901216,"hire_count":0,"overtime_hours":0,
    "collective_agreement":True,
}
LIMITS={"weekly_hours":(40,44),"employees":(0,500),"shifts":(1,3),
        "production_share":(0,100),"maintenance_share":(0,100),"quality_share":(0,100),"logistics_share":(0,100),
        "demand_units":(0,250000),"units_per_hour":(0,1000),"absenteeism_pct":(0,100),
        "salary_monthly":(0,100000),"hire_cost":(0,100000),"overtime_multiplier":(1.5,10),
        "availability_pct":(0,100),"automation_pct":(0,100),"productivity_change_pct":(-100,100),
        "price_per_unit":(0,100000),"material_per_unit":(0,100000),"fixed_cost_week":(0,10000000),
        "rejection_pct":(0,100),"hire_count":(0,500),"overtime_hours":(0,12)}
INTEGER={"weekly_hours","employees","shifts","demand_units","hire_count"}
def inputs(values:Mapping|None=None):
    values=values or {}
    x={}
    for k,(lo,hi) in LIMITS.items():
        raw=values.get(k,DEFAULTS[k])
        try: val=float(raw)
        except (TypeError,ValueError): val=float(DEFAULTS[k])
        if not math.isfinite(val): val=float(DEFAULTS[k])
        val=max(lo,min(hi,val))
        x[k]=int(math.floor(val+0.5)) if k in INTEGER else val
    # Display invalid incoming arbitrary hours as nearest defined historical/transition/final setting.
    x["weekly_hours"]=min((40,42,44),key=lambda h:abs(h-x["weekly_hours"]))
    x["collective_agreement"]=bool(values.get("collective_agreement",DEFAULTS["collective_agreement"]))
    return x

def distribute(n,weights):
    denom=sum(weights)
    if denom<=0: return [0,0,0,0]
    exact=[n*w/denom for w in weights]
    result=[math.floor(v) for v in exact]
    order=sorted(range(4),key=lambda i:(-(exact[i]-result[i]),i))
    for i in order[:n-sum(result)]:result[i]+=1
    return result

def overtime_limit(h,shifts):
    # Conservative <=2h overtime and <=10 total net work hours/day; check shift daily window.
    normal_days=[8]*5+[4] if h==44 else [h/5]*5
    return sum(max(0,min(2,10-d,24/shifts-d)) for d in normal_days)

def calculate(values=None):
    """Return deterministic capacity, quality, demand and weekly economics; all rates hypothetical."""
    x=inputs(values); h=x['weekly_hours']; shifts=x['shifts']; days=6 if h==44 else 5
    regimes={44:"6×1 histórico · 44 h",42:"Transição · 42 h (5×2 com ACT/CCT)",40:"5×2 · 40 h"}
    reasons=[]
    if h==42 and not x['collective_agreement']:
        reasons.append("42 h em 5 dias exigem hipótese de compensação por ACT/CCT; utilize 40 h se ausente.")
    if h*shifts>24*days or (h==42 and shifts*8.4>24):
        reasons.append("A janela de turnos excede o calendário físico; reduza os turnos.")
    # Overtime is per employee per week; pessimistically bound by daily limits and available machine opening times.
    overtime=min(x['overtime_hours'],overtime_limit(h,shifts))
    if overtime+1e-9<x['overtime_hours']:
        reasons.append("Horas extras excedem o limite conservador do cenário ou a janela física; valor efetivo limitado.")
    if sum(x[r+"_share"] for r in ROLES)<=0:
        reasons.append("Distribua ao menos uma função.")
    valid=not reasons
    employed=int(x['employees']+x['hire_count'])
    assigned=distribute(employed,[x[r+"_share"] for r in ROLES])
    # Automation reduces staffing requirement by no more than 35%, and increases throughput by no more than 15%.
    automation=x['automation_pct']/100
    operators_per_cell=2*(1-.35*automation)
    required=[math.ceil(MACHINES*operators_per_cell*shifts),3*shifts,3*shifts,shifts if x['logistics_share']>0 else 0]
    absent=x['absenteeism_pct']/100
    # Ratio measured over operating staff hours; overtime is not a permanent substitute for noncovered shifts.
    present=[a*(1-absent) for a in assigned]
    ratios=[min(1,p/r) if r else 1 for p,r in zip(present,required)]
    coverage=min(ratios)
    machine_window=MACHINES*shifts*(h+overtime)
    availability=x['availability_pct']/100
    machine_hours=machine_window*coverage*availability
    ideal_rate=x['units_per_hour']*(1+.15*automation)
    rate=ideal_rate*min(1,BASE_SPEED_FACTOR*(1+x['productivity_change_pct']/100))
    rejection=x['rejection_pct']/100
    rated_capacity=max(0,math.floor(machine_hours*rate+1e-9))
    planned_gross=math.ceil(x['demand_units']/(1-rejection)) if rejection<1 else 0
    gross=min(rated_capacity,planned_gross)
    good=math.floor(gross*(1-rejection)+1e-9)
    used_hours=gross/rate if rate else 0
    performance=gross/(machine_hours*ideal_rate) if machine_hours and ideal_rate else 0
    # OEE proxy is A * P * Q, A includes uncovered schedule as unavailable; P captures rate loss and idle demand hours relative to rated output.
    effective_availability=coverage*availability
    quality=good/gross if gross else 0
    oee=100*effective_availability*performance*quality
    salary_week=x['salary_monthly']*12/52
    overtime_cost=employed*(salary_week/h)*x['overtime_multiplier']*overtime
    payroll=employed*salary_week
    hiring_cost=x['hire_count']*x['hire_cost']
    automation_cost=automation*5000  # educational weekly operating / amortization assumption
    total=payroll+overtime_cost+hiring_cost+automation_cost+x['fixed_cost_week']+gross*x['material_per_unit']
    revenue=good*x['price_per_unit']
    margin=100*(revenue-total)/revenue if revenue else None
    fulfill=good/x['demand_units'] if x['demand_units'] else 1
    # state is scenario stress, a fictitious capacity condition, not failure prediction.
    state="critical" if not valid or coverage<.8 or availability<.75 or fulfill<.8 else ("attention" if min(coverage,availability,fulfill)<.95 else "normal")
    return {"inputs":x,"regime":regimes[h],"valid":valid,"reason":" ".join(reasons) if reasons else "Hipótese agregada; não equivale a escala individual legal.",
            "production_units":gross,"good_units":good,"planned_units":x['demand_units'],
            "productive_hours":used_hours,"machine_hours_available":machine_hours,"idle_capacity_units":max(0,rated_capacity-gross),
            "coverage_pct":100*coverage,"capacity_units":rated_capacity,"unit_cost":total/good if good else None,"margin_pct":margin,
            "operating_profit":revenue-total,"total_cost":total,"revenue":revenue,
            "rejection_pct":100*(1-quality) if gross else None,"availability_pct":100*availability,
            "effective_availability_pct":100*effective_availability,"oee_pct":oee,"performance_pct":100*performance,"quality_pct":100*quality,
            "workers_by_role":dict(zip(ROLES,assigned)),"positions_required":dict(zip(ROLES,required)),
            "role_coverage_pct":dict(zip(ROLES,[100*r for r in ratios])),
            "payroll_week":payroll,"overtime_cost":overtime_cost,"overtime_effective_hours":overtime,
            "hiring_cost":hiring_cost,"automation_cost":automation_cost,"fulfillment_pct":100*fulfill,
            "state":state}

def compare(values=None):
    x=inputs(values)
    base={**x,"hire_count":0}
    needed=max(0,math.ceil(x['employees']*44/x['weekly_hours'])-x['employees'])
    current=calculate(base)
    required=current["positions_required"];total_req=sum(required.values())
    redistribution={**base,**{r+"_share":100*required[r]/total_req for r in ROLES}}
    redistributed=calculate(redistribution)
    redistribution_label="Redistribuição por postos" if redistributed["workers_by_role"]!=current["workers_by_role"] else "Redistribuição (quadro já alinhado)"
    cases=[("quadro_atual","Quadro atual",base),
           ("contratacao","Contratação adicional",{**base,"hire_count":needed}),
           ("redistribuicao",redistribution_label,redistribution),
           ("automacao","Automação +15 p.p.",{**base,"automation_pct":min(100,x['automation_pct']+15)})]
    return [{"key":key,"label":label,**calculate(case)} for key,label,case in cases]

def optimize(values=None):
    """Exhaustively search 41 hiring options × 3 automation levels × three overtime values, bounded.
    Minimize modeled total weekly cost among valid scenarios delivering full demand and >=95% coverage.
    """
    x=inputs(values); best=None; fallback=None; n=0
    for hires in range(41):
        for auto in sorted(set([x['automation_pct'],min(100,x['automation_pct']+15),min(100,x['automation_pct']+30)])):
            for overtime in sorted(set([0,x['overtime_hours'],min(4,overtime_limit(x['weekly_hours'],x['shifts']))])):
                if overtime<0:continue
                candidate=calculate({**x,"hire_count":hires,"automation_pct":auto,"overtime_hours":overtime});n+=1
                if not candidate['valid']: continue
                rank=(-candidate['fulfillment_pct'],-candidate['coverage_pct'],candidate['total_cost'])
                if fallback is None or rank < fallback[0]:fallback=(rank,candidate)
                if candidate['good_units']>=x['demand_units'] and candidate['coverage_pct']>=95:
                    key=(candidate['total_cost'],hires,auto,overtime)
                    if best is None or key<best[0]:best=(key,candidate)
    return {"feasible":best is not None,"recommended":best[1] if best else fallback[1] if fallback else calculate(x),
            "candidates":n,"reason":"Busca enumerada: menor custo semanal com demanda e cobertura ≥95%." if best else "Nenhuma alternativa admissível atingiu as duas metas; mostra maior atendimento válido (se houver)."}

def main():
    comparisons=compare(DEFAULTS)
    report={"basis":"simulação semanal educacional, não escala jurídica individual","calibration":{"historical_workdays":1225,"demand_per_week_basis":"6 × média diária histórica","logistics":"contratada/área conceitual não inclusa no quadro histórico; participação >0 ativa um posto por turno","base_speed_factor":BASE_SPEED_FACTOR,"cost":"reais; salário mensal fictício convertido 12/52; outros preços derivados de razões históricas agregadas"},"defaults":DEFAULTS,
            "regimes":[calculate({**DEFAULTS,"weekly_hours":h}) for h in (44,42,40)],"comparison":comparisons,
            "optimization":optimize(DEFAULTS)}
    path=ROOT/"data/gold/workforce_scenarios.json";path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print(f"Cenários escritos: {path.relative_to(ROOT)}, {report['optimization']['candidates']} alternativas")
if __name__=="__main__": main()
