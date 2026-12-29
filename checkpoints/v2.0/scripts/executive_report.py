"""Generate the executive summary from read-only SQLite (synthetic history only)."""
from pathlib import Path
import json,sqlite3
ROOT=Path(__file__).resolve().parents[1]
def pct(n,d):return 100*n/d if d else None
def div(n,d):return n/d if d else None
def report():
    c=sqlite3.connect(f'file:{ROOT/"data/industrial.sqlite"}?mode=ro',uri=True)
    c.row_factory=sqlite3.Row
    cols='planned_hours,staffed_hours,run_hours,downtime_hours,ideal_hours,failures,repair_hours,demand_units,planned_units,produced_units,good_units,rejected_units,labor_cost_brl,material_cost_brl,energy_cost_brl,maintenance_cost_brl,overhead_cost_brl,revenue_brl,cost_brl,margin_brl'.split(',')
    select=','.join('SUM('+n+') AS '+n for n in cols)
    def metrics(r):
        r=dict(r)
        a,p,q=pct(r['run_hours'],r['planned_hours']),pct(r['ideal_hours'],r['run_hours']),pct(r['good_units'],r['produced_units'])
        return {**r,'availability_pct':a,'performance_pct':p,'quality_pct':q,'oee_pct':a*p*q/10000 if None not in (a,p,q) else None,'unit_cost':div(r['cost_brl'],r['good_units']),'margin_pct':pct(r['margin_brl'],r['revenue_brl']),'demand_fulfillment_pct':pct(r['good_units'],r['demand_units']),'mtbf_hours':div(r['run_hours'],r['failures']),'mttr_hours':div(r['repair_hours'],r['failures']),'rejection_pct':pct(r['rejected_units'],r['produced_units'])}
    out={'scope':'Histórico sintético, seed 42, sem telemetria; comparativo Jan–Nov de dois anos completos no intervalo.', 'total':metrics(c.execute(f'SELECT {select} FROM fact_machine_day').fetchone()),'periods':{},'lines_2026':[]}
    for y in (2025,2026):
        out['periods'][str(y)]=metrics(c.execute(f'SELECT {select} FROM fact_machine_day WHERE date BETWEEN ? AND ?', (f'{y}-01-01',f'{y}-11-30')).fetchone())
    for r in c.execute(f'SELECT line,{select} FROM fact_machine_day JOIN dim_machine USING(machine_id) WHERE date BETWEEN ? AND ? GROUP BY line ORDER BY line',('2026-01-01','2026-11-30')):
        out['lines_2026'].append(metrics(r))
    c.close()
    (ROOT/'docs').mkdir(parents=True,exist_ok=True)
    (ROOT/'docs/executive_metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    return out
if __name__=='__main__':
    d=report()
    for y,r in d['periods'].items():print(y, {k:round(r[k],3) for k in ('demand_units','good_units','demand_fulfillment_pct','oee_pct','unit_cost','margin_pct','revenue_brl','cost_brl','rejection_pct')})
    for r in d['lines_2026']:print(r['line'], {k:round(r[k],3) for k in ('good_units','demand_fulfillment_pct','oee_pct','unit_cost','margin_pct','rejection_pct')})
