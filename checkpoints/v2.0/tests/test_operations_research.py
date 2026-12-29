from src.scenario import calculate,DEFAULTS
from src.operations_research import allocate_fixed_shifts,discrete_event
import pytest

@pytest.mark.parametrize('hours',[44,42,40])
def test_fixed_role_allocation(hours):
    case=calculate({**DEFAULTS,'weekly_hours':hours})
    a=allocate_fixed_shifts(case)
    assert a['eligible']
    assert a['status']=='OPTIMAL'
    assert a['total_assigned']==sum(case['workers_by_role'].values())
    assert a['total_required']==sum(case['positions_required'].values())
    assert all(row['assigned']>=0 and row['vacancies']==max(0,row['required']-row['assigned']) for row in a['assignments'])

@pytest.mark.parametrize('hours',[44,42,40])
def test_discrete_event_flow(hours):
    case=calculate({**DEFAULTS,'weekly_hours':hours})
    result=discrete_event(case)
    assert result['eligible']
    assert result['completed']+result['uncompleted']==result['units_requested']
    assert 0<=result['good_units']<=result['completed']
    assert result['completed']<=case['capacity_units']
    # Each cell rounds a fractional final job down; difference <= number of cells.
    assert 0<=case['production_units']-result['completed']<=result['cells']
    assert result['mean_completion_virtual_hours']<=result['effective_hours_per_cell']

def test_invalid_transition_does_not_claim_roster():
    case=calculate({**DEFAULTS,'weekly_hours':42,'collective_agreement':False})
    assert not allocate_fixed_shifts(case)['eligible']
    assert not discrete_event(case)['eligible']

def test_discrete_event_speed_cap():
    case=calculate({**DEFAULTS,'weekly_hours':40,'productivity_change_pct':100})
    d=discrete_event(case)
    assert d['completed']<=case['production_units']
    assert case['production_units']-d['completed']<=d['cells']
