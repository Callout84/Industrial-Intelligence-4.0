import hashlib,json,sqlite3, math
from pathlib import Path
from functools import lru_cache
import pandas as pd,pytest
from src.data_engine import synthesize,silver_filter,SEED
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"data"

@pytest.fixture(scope="module")
def con():
    conn=sqlite3.connect(f"file:{DATA/'industrial.sqlite'}?mode=ro",uri=True)
    yield conn
    conn.close()

def test_integrity(con):
    assert con.execute("PRAGMA integrity_check").fetchone()==("ok",)
    assert con.execute("PRAGMA foreign_key_check").fetchall()==[]

def test_control_sql(con):
    rows=con.execute((ROOT/"sql/quality_checks.sql").read_text()).fetchall()
    assert len(rows)==14
    assert all(value==0 for name,value in rows),rows

@pytest.mark.parametrize("table,count",[("dim_machine",12),("dim_employee",60),("dim_shift",2),
    ("fact_machine_day",14700),("fact_workforce_day",73500),("v_machine_monthly",564),("v_machine_latest",12)])
def test_table_counts(con,table,count):
    assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]==count

def test_census_and_roles(con):
    roles=dict(con.execute("SELECT role,COUNT(*) FROM dim_employee GROUP BY role"))
    assert roles=={"Operação":48,"Manutenção":6,"Qualidade":6}
    assert con.execute("SELECT COUNT(*) FROM dim_calendar WHERE is_workday=1").fetchone()[0]==1225
    assert con.execute("SELECT MIN(date),MAX(date) FROM fact_machine_day").fetchone()==("2023-01-02","2026-11-30")

def test_bronze_reject_and_duplicates():
    b=pd.read_csv(DATA/"bronze/machine_day.csv");s=pd.read_csv(DATA/"silver/machine_day.csv")
    r=pd.read_csv(DATA/"silver/rejected_machine_day.csv")
    assert len(b)==14705 and len(s)==14700 and len(r)==5
    assert set(r.reason)=={"chave composta duplicada","campo obrigatório nulo","data inválida ou dia sem expediente","equipamento inexistente","quantidade negativa"}
    assert not s.duplicated(["date","machine_id"]).any() and not s.isna().any().any()

def test_repeat_seed():
    m,_,cal,_,w,b=synthesize(SEED);clean,reject=silver_filter(b,m,cal)
    existing=pd.read_csv(DATA/"silver/machine_day.csv")
    pd.testing.assert_frame_equal(clean,existing,check_exact=False,rtol=1e-9,atol=1e-9)
    assert len(reject)==5
    pd.testing.assert_frame_equal(w,pd.read_csv(DATA/"silver/workforce_day.csv"),check_exact=False)

def test_view_values(con):
    qry="""SELECT f.machine_id,c.month,SUM(f.run_hours),SUM(f.planned_hours),SUM(f.ideal_hours),SUM(f.good_units),
    SUM(f.produced_units),SUM(f.failures),SUM(f.repair_hours),SUM(f.cost_brl),SUM(f.revenue_brl),SUM(f.margin_brl)
    FROM fact_machine_day f JOIN dim_calendar c USING(date) GROUP BY f.machine_id,c.month"""
    ref={(r[0],r[1]):r[2:] for r in con.execute(qry)}
    for machine,month,a,p,q,oee,mtbf,mttr,cost,margin in con.execute(
       "SELECT machine_id,month,availability,performance,quality,oee,mtbf_hours,mttr_hours,unit_cost_brl,operating_margin FROM v_machine_kpis"):
        run,plan,ideal,good,produced,fail,repair,exp,rev,profit=ref[(machine,month)]
        assert a==pytest.approx(run/plan)
        assert p==pytest.approx(ideal/run,abs=1e-7)
        assert q==pytest.approx(good/produced)
        assert oee==pytest.approx(run/plan*ideal/run*good/produced,abs=1e-7)
        assert mtbf==(None if not fail else pytest.approx(run/fail,abs=1e-7))
        assert mttr==(None if not fail else pytest.approx(repair/fail,abs=1e-7))
        assert cost==pytest.approx(exp/good)
        assert margin==pytest.approx(profit/rev)

def test_dashboard_payload(con):
    d=json.loads((DATA/"dashboard_data.json").read_text())
    assert d["meta"]["synthetic"] is True
    assert d["meta"]["company"]=="Asterion Componentes Industriais"
    assert len(d["machines"])==12 and len(d["monthly"])==564 and len(d["latest"])==12
    assert len(d["sensors"])==con.execute("SELECT COUNT(*) FROM fact_machine_day WHERE date>=date('2026-11-30','-89 day')").fetchone()[0]
    for field in ["produced_units","good_units","rejected_units","failures","planned_hours","run_hours","ideal_hours","cost_brl","revenue_brl","margin_brl"]:
        assert sum(r[field] for r in d["monthly"])==pytest.approx(con.execute(f"SELECT SUM({field}) FROM fact_machine_day").fetchone()[0],abs=.01)
    assert {r["date"] for r in d["latest"]}=={"2026-11-30"}

def test_manifest_and_excel():
    manifest=json.loads((DATA/"data_manifest.json").read_text())
    for file,digest in manifest["hashes"].items():assert hashlib.sha256((ROOT/file).read_bytes()).hexdigest()==digest
    gold=pd.read_csv(DATA/"gold/executive_monthly.csv")
    report=pd.read_excel(DATA/"Industrial_Intelligence.xlsx",sheet_name="Executivo")
    pd.testing.assert_frame_equal(gold,report,check_exact=False,check_dtype=False)
