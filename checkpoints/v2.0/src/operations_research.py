"""Supplemental operational research: fixed role allocation and discrete events.
Independent educational examples, not real staffing schedules or telemetry.
"""
from pathlib import Path
import json,math
import simpy
from ortools.sat.python import cp_model
from src.scenario import calculate,DEFAULTS,ROLES,MACHINES
ROOT=Path(__file__).resolve().parents[1]

def allocate_fixed_shifts(case):
    """Assign anonymized headcounts per fixed shift and role; penalize vacancies.
    No person-specific roster, rest interval, collective-law, or vacation certification.
    """
    if not case['valid']:
        return {'eligible':False,'reason':case['reason']}
    s=case['inputs']['shifts']; roles=list(ROLES)
    m=cp_model.CpModel()
    vars={}; missing={}; targets={}
    for role in roles:
        n=case['workers_by_role'][role]; needs=case['positions_required'][role]
        q,r=divmod(needs,s)
        for shift in range(s):
            requested=q+(shift<r)
            targets[role,shift]=requested
            a=m.NewIntVar(0,n,f'{role}_{shift}')
            d=m.NewIntVar(0,requested,f'short_{role}_{shift}')
            m.Add(d>=requested-a)
            vars[role,shift]=a;missing[role,shift]=d
        m.Add(sum(vars[role,i] for i in range(s))==n)
    # Minimize uncovered posts first, then deviations from balanced headcounts.
    imbalance=[]
    for role in roles:
        for shift in range(1,s):
            n=case['workers_by_role'][role]
            z=m.NewIntVar(0,n,f'imb_{role}_{shift}')
            m.AddAbsEquality(z,vars[role,shift]-vars[role,0]);imbalance.append(z)
    m.Minimize(10000*sum(missing.values())+sum(imbalance))
    solver=cp_model.CpSolver();solver.parameters.num_search_workers=1;solver.parameters.random_seed=42
    solver.parameters.max_time_in_seconds=5
    status=solver.Solve(m)
    if status not in [cp_model.OPTIMAL,cp_model.FEASIBLE]:
        return {'eligible':False,'status':solver.StatusName(status)}
    results=[{'role':r,'shift':i+1,'assigned':solver.Value(vars[r,i]),'required':targets[r,i],
              'vacancies':max(0,targets[r,i]-solver.Value(vars[r,i]))} for r in roles for i in range(s)]
    return {'eligible':True,'status':solver.StatusName(status),'total_assigned':sum(x['assigned'] for x in results),
            'total_required':sum(x['required'] for x in results),'vacancies':sum(x['vacancies'] for x in results),
            'assignments':results,'limitation':'Headcount allocation by fixed role/shift before absence; no individual roster or legal compliance certification.'}

def discrete_event(case):
    """Deterministic parallel-machine queue under a virtual staffed operating window.
    The aggregate model supplies effective machine-hours and rate. Units enter a shared
    queue at hour zero; each cell runs one item at a time. No calendar/shift timestamp
    or benchmark score is attached to the simulated event stream.
    """
    if not case['valid']:
        return {'eligible':False,'reason':case['reason']}
    x=case['inputs']; horizon=case['machine_hours_available']/MACHINES
    demand=x['demand_units']; rejection=x['rejection_pct']/100
    jobs=math.ceil(demand/(1-rejection)) if rejection<1 else 0
    from src.scenario import BASE_SPEED_FACTOR
    rate=x['units_per_hour']*(1+.15*x['automation_pct']/100)*min(1,BASE_SPEED_FACTOR*(1+x['productivity_change_pct']/100))
    if horizon<=0 or rate<=0 or jobs<=0:
        return {'eligible':True,'units_requested':jobs,'completed':0,'good_units':0,'uncompleted':jobs,
                'mean_completion_virtual_hours':None,'effective_hours_per_cell':horizon,'cells':MACHINES}
    env=simpy.Environment()
    # A shared FIFO queue is represented by the next unclaimed sequence number to
    # avoid generating unnecessary Python objects for hundreds of thousands of jobs.
    queue={'next':0};complete=[]
    def machine():
        while queue['next']<jobs:
            idx=queue['next'];queue['next']+=1
            if env.now+1/rate>horizon+1e-9: return
            yield env.timeout(1/rate)
            complete.append((idx,env.now))
    for _ in range(MACHINES):env.process(machine())
    env.run()
    n=len(complete);good=math.floor(n*(1-rejection)+1e-9)
    return {'eligible':True,'units_requested':jobs,'completed':n,'good_units':good,
            'uncompleted':jobs-n,'mean_completion_virtual_hours':sum(t for _,t in complete)/n if n else None,
            'effective_hours_per_cell':horizon,'cells':MACHINES,
            'limitation':'One FIFO, identical effective rate, all jobs released at start; no physical dispatch, shifts or random failure events. Difference from aggregate reflects whole-unit rounding per cell.'}

def generate():
    scenarios=[]
    for h in [44,42,40]:
        case=calculate({**DEFAULTS,'weekly_hours':h})
        scenarios.append({'weekly_hours':h,'aggregate_good':case['good_units'],'aggregate_gross':case['production_units'],
                          'allocation_cpsat':allocate_fixed_shifts(case),'queue_simpy':discrete_event(case)})
    out={'purpose':'Supplemental hypothetical operational research; not source of factory telemetry or interactive scenario KPIs.','scenarios':scenarios}
    (ROOT/'data/gold/operations_research.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    return out
if __name__=='__main__':
    print(json.dumps(generate(),ensure_ascii=False,indent=2))
