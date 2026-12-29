"""Independent integration QA — reproducible against the delivered SQLite/HTML."""
from pathlib import Path
import argparse, datetime, json, math, sqlite3, csv, io, os, traceback, hashlib
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
REPORT=[]
DB=ROOT/'data'/'industrial.sqlite'
def check(name, predicate, detail=None):
    try:
        result=predicate() if callable(predicate) else predicate
        record={'name':name, 'pass':bool(result)}
        if detail is not None: record['detail']=detail
    except Exception as e:
        record={'name':name,'pass':False,'detail': type(e).__name__+': '+str(e)}
    REPORT.append(record); print(('PASS' if record['pass'] else 'FAIL')+' '+name+((' · '+str(record.get('detail'))) if record.get('detail') is not None else ''),flush=True)
    return record['pass']
def close(a,b,tol=1e-7):
    if a is None or b is None: return a is None and b is None
    return math.isclose(float(a),float(b),rel_tol=tol,abs_tol=tol)
def data_checks():
    with sqlite3.connect(f'file:{DB}?mode=ro',uri=True) as con:
        con.row_factory=sqlite3.Row
        def count(sql,args=()):return con.execute(sql,args).fetchone()[0]
        check('SQLite integrity_check', count('pragma integrity_check')=='ok')
        check('SQLite foreign_key_check', con.execute('pragma foreign_key_check').fetchall()==[])
        check('12 autonomous equipment IDs', count('SELECT count(*) FROM dim_machine')==12)
        check('Historical period before workforce transition', tuple(con.execute('SELECT min(date),max(date) FROM dim_calendar').fetchone())==('2023-01-01','2026-11-30') and tuple(con.execute('SELECT min(date),max(date) FROM fact_machine_day').fetchone())==('2023-01-02','2026-11-30'))
        check('Full workday × machine coverage',count('SELECT count(*) FROM fact_machine_day')==12*count('SELECT sum(is_workday) FROM dim_calendar'))
        check('Unique machine-day keys',count('SELECT count(*) FROM (SELECT machine_id,date,count(*) n FROM fact_machine_day GROUP BY 1,2 HAVING n<>1)')==0)
        check('Every date references calendar and equipment',count('SELECT count(*) FROM fact_machine_day f LEFT JOIN dim_machine m USING(machine_id) LEFT JOIN dim_calendar c USING(date) WHERE m.machine_id IS NULL OR c.date IS NULL')==0)
        check('No weekend outside historical calendar',count('SELECT count(*) FROM fact_machine_day f JOIN dim_calendar c USING(date) WHERE c.is_workday=0')==0)
        check('Full workday × employee coverage',count('SELECT count(*) FROM fact_workforce_day')==count('SELECT count(*) FROM dim_employee')*count('SELECT sum(is_workday) FROM dim_calendar'))
        check('Unique employee-day keys',count('SELECT count(*) FROM (SELECT date,employee_id,count(*) n FROM fact_workforce_day GROUP BY 1,2 HAVING n<>1)')==0)
        check('Nonnegative valid working time and attendance chain',count('SELECT count(*) FROM fact_machine_day WHERE planned_hours<0 OR staffed_hours<0 OR run_hours<0 OR downtime_hours<0 OR staffed_hours-planned_hours>0.001 OR run_hours-staffed_hours>0.001')==0)
        check('Production count identity and nonnegative amounts',count('SELECT count(*) FROM fact_machine_day WHERE produced_units<>good_units+rejected_units OR min(produced_units,good_units,rejected_units,planned_units,demand_units)<0')==0)
        check('Ideal run hours do not exceed actual run hours',count('SELECT count(*) FROM fact_machine_day WHERE ideal_hours-run_hours>0.1 OR ideal_hours<0')==0)
        check('No operating history misrepresented as live', count("SELECT count(*) FROM fact_machine_day WHERE date> '2026-11-30'")==0)
        check('Independent downtime balance',count('SELECT count(*) FROM fact_machine_day WHERE ABS(run_hours+downtime_hours-planned_hours)>.00001')==0)
        check('Independent revenue and material costs',count('SELECT count(*) FROM fact_machine_day f JOIN dim_machine m USING(machine_id) WHERE ABS(f.revenue_brl-f.good_units*m.unit_price_brl)>.011 OR ABS(f.material_cost_brl-f.produced_units*m.unit_material_brl)>.011')==0)
        check('Daily financial reconciliation',count('SELECT count(*) FROM fact_machine_day WHERE ABS(cost_brl-(labor_cost_brl+material_cost_brl+energy_cost_brl+maintenance_cost_brl+overhead_cost_brl))>0.011 OR ABS(margin_brl-(revenue_brl-cost_brl))>0.011')==0)
        check('Employee payroll matches allocated historical costs',close(count('SELECT sum(wage_brl) FROM fact_workforce_day'),count('SELECT sum(labor_cost_brl) FROM fact_machine_day'),1e-5))
        # Compute ratios ourselves; never average percentages over a panel.
        p=con.execute('SELECT sum(planned_hours),sum(staffed_hours),sum(run_hours),sum(ideal_hours),sum(produced_units),sum(good_units),sum(failures),sum(repair_hours),sum(revenue_brl),sum(cost_brl),sum(rejected_units),sum(margin_brl) FROM fact_machine_day').fetchone()
        ph,sh,rh,ih,prod,good,fail,repair,rev,cost,reject,margin=p
        ratios={'availability_pct':100*rh/ph,'performance_pct':100*ih/rh,'quality_pct':100*good/prod,'oee_pct':100*rh/ph*ih/rh*good/prod,'mtbf_hours':rh/fail if fail else None,'mttr_hours':repair/fail if fail else None,'cost_per_good_unit':cost/good,'margin_pct':100*(rev-cost)/rev,'rejection_pct':100*reject/prod,'units_good':good,'planned_hours':ph,'production_units':prod,'revenue':rev,'cost':cost}
        check('Aggregate availability, performance, quality and OEE physically bounded', all(0<=ratios[x]<=100.01 for x in ('availability_pct','performance_pct','quality_pct','oee_pct')),ratios)
        # Compare additive summaries independently with every monthly row in the static payload.
        payload=json.loads((ROOT/'data'/'dashboard_data.json').read_text())
        fields=('planned_hours','staffed_hours','run_hours','downtime_hours','failures','repair_hours','demand_units','planned_units','produced_units','good_units','rejected_units','ideal_hours','labor_cost_brl','material_cost_brl','energy_cost_brl','maintenance_cost_brl','overhead_cost_brl','revenue_brl','cost_brl','margin_brl')
        db_rows=con.execute('SELECT substr(date,1,7) month,machine_id,'+','.join('SUM('+f+') '+f for f in fields)+' FROM fact_machine_day GROUP BY 1,2').fetchall()
        keyed={(r['month'],r['machine_id']):dict(r) for r in db_rows}
        bad=[]
        for r in payload['monthly']:
            k=(r['month'],r['machine_id'])
            for f in fields:
                if k not in keyed or f not in r or not close(r[f],keyed[k][f],1e-6):bad.append((k,f,r.get(f),keyed.get(k,{}).get(f)))
        check('Monthly payload reconciles to SQLite in every additive field',len(payload['monthly'])==len(db_rows) and not bad, {'rows':len(db_rows),'fields':len(fields),'bad':bad[:3]})
        with (ROOT/'data/bronze/machine_day.csv').open() as f:bronze=list(csv.DictReader(f))
        with (ROOT/'data/silver/rejected_machine_day.csv').open() as f:rejected=list(csv.DictReader(f))
        with (ROOT/'data/silver/machine_day.csv').open() as f:silver=list(csv.DictReader(f))
        check('Bronze→Silver record count and five explicit quarantines',len(bronze)==len(silver)+len(rejected) and len(rejected)==5 and len({r['reason'] for r in rejected})==5,{'bronze':len(bronze),'silver':len(silver),'rejected':len(rejected)})
        check('Silver composite keys unique and all essential fields populated',len({(r['date'],r['machine_id']) for r in silver})==len(silver) and all(all(r[k] not in ('','NaN') for k in ('date','machine_id','temperature_c','produced_units')) for r in silver))
        from openpyxl import load_workbook
        book=load_workbook(ROOT/'data/Industrial_Intelligence.xlsx',read_only=True,data_only=True)
        check('Excel report opens with 9 analytical sheets and expected rows',len(book.sheetnames)==9 and book['Producao_mensal'].max_row==len(db_rows)+1 and book['Rejeitados'].max_row==6,book.sheetnames)
        ws=book['Producao_mensal'];items=iter(ws.values);headers=next(items);idx=headers.index('good_units')
        check('Excel monthly good production exactly matches SQLite',sum(r[idx] for r in items)==good)
        book.close()
        return ratios

def scenario_checks():
    j=json.loads((ROOT/'data/gold/workforce_scenarios.json').read_text())
    baseline=j['regimes']; check('Baseline three educational regimes',sorted(r['inputs']['weekly_hours'] for r in baseline)==[40,42,44])
    salaries=[r['payroll_week'] for r in baseline]
    check('Baseline scenario preserves nominal weekly salary',all(close(v,salaries[0]) for v in salaries),salaries)
    errors=[]
    with sqlite3.connect(f'file:{DB}?mode=ro',uri=True) as c:
        speed=c.execute('SELECT SUM(produced_units)/SUM(run_hours) FROM fact_machine_day').fetchone()[0]/c.execute('SELECT AVG(ideal_rate_uph) FROM dim_machine').fetchone()[0]
    check('Scenario speed calibration equals independent historical produced units per run hour / mean nominal rate', close(speed,j['calibration']['base_speed_factor']))
    for r in baseline+j['comparison']+[j['optimization']['recommended']]:
        x=r['inputs']; rate=x['units_per_hour']*(1+.15*x['automation_pct']/100)*min(1,speed*(1+x['productivity_change_pct']/100))
        window=12*x['shifts']*(x['weekly_hours']+r['overtime_effective_hours'])
        hours=window*r['coverage_pct']/100*x['availability_pct']/100
        if not close(hours,r['machine_hours_available']):errors.append('machine_hours')
        if r['production_units']>math.floor(hours*rate+1e-9) or r['capacity_units']!=math.floor(hours*rate+1e-9):errors.append('production/capacity')
        if r['good_units']>r['production_units'] or r['good_units']>x['demand_units']:errors.append('good > gross/demand')
        if sum(r['workers_by_role'].values())!=x['employees']+x['hire_count']:errors.append('headcount')
        wage=(x['employees']+x['hire_count'])*x['salary_monthly']*12/52
        overtime=wage/x['weekly_hours']*x['overtime_multiplier']*r['overtime_effective_hours']
        total=wage+overtime+x['hire_count']*x['hire_cost']+x['automation_pct']*50+x['fixed_cost_week']+r['production_units']*x['material_per_unit']
        if not close(total,r['total_cost']):errors.append('cost')
        revenue=r['good_units']*x['price_per_unit']
        if not close(revenue,r['revenue']) or not close(revenue-total,r['operating_profit']):errors.append('revenue/margin')
        if not close(r['unit_cost'],total/r['good_units'] if r['good_units'] else None):errors.append('unit_cost')
        if not close(r['margin_pct'],100*(revenue-total)/revenue if revenue else None):errors.append('margin_pct')
        if not close(r['oee_pct'],r['effective_availability_pct']*r['performance_pct']*r['quality_pct']/10000):errors.append('OEE')
    check('Independent scenario capacity, headcount and finance formulas',not errors,errors)
    check('Scenario search uses only model-feasible recommendations',not j['optimization']['feasible'] or (j['optimization']['recommended']['coverage_pct']>=95 and j['optimization']['recommended']['good_units']>=j['optimization']['recommended']['inputs']['demand_units']))

def operations_checks():
    data=json.loads((ROOT/'data/gold/operations_research.json').read_text())['scenarios']
    base={r['inputs']['weekly_hours']:r for r in json.loads((ROOT/'data/gold/workforce_scenarios.json').read_text())['regimes']}
    bad=[]
    for run in data:
        scenario=base[run['weekly_hours']]
        a=run['allocation_cpsat'];q=run['queue_simpy']
        if not a['eligible'] or not q['eligible']:bad.append('ineligible');continue
        assignments=a['assignments']
        assigned=sum(x['assigned'] for x in assignments);vacancies=sum(max(0,x['required']-x['assigned']) for x in assignments)
        if assigned!=a['total_assigned'] or assigned!=sum(scenario['workers_by_role'].values()) or vacancies!=a['vacancies']:bad.append('CP-SAT totals')
        for role,expected in scenario['workers_by_role'].items():
            if sum(x['assigned'] for x in assignments if x['role']==role)!=expected:bad.append('CP-SAT role')
        if q['completed']+q['uncompleted']!=q['units_requested'] or q['good_units']>q['completed']:bad.append('SimPy flow balance')
        if q['completed']>run['aggregate_gross'] or run['aggregate_gross']-q['completed']>=12:bad.append('SimPy cell rounding discrepancy')
    check('OR-Tools fixed-shift assignments reconcile and SimPy queue balances in all regimes',len(data)==3 and not bad,bad)

def benchmark_checks():
    j=json.loads((ROOT/'data/gold/maintenance_benchmark.json').read_text())
    ai=j['ai4i']; nasa=j['nasa']
    check('UCI source checksum and CC-BY 4.0 license',ai['license']=='CC BY 4.0' and __import__('hashlib').sha256((ROOT/'data/bronze/reference/ai4i2020.csv').read_bytes()).hexdigest()==ai['sha256'])
    check('UCI classification features exclude identifier and outcome leakage',not set(ai['features']).intersection(set(ai['excluded'])|{ai['target']}))
    sp=ai['splits'];check('UCI purged ordered splits are disjoint',sp['train']['to']<sp['development']['from']<sp['development']['to']<sp['holdout']['from'] and sum(v['n'] for v in sp.values())+ai['purged_rows']==ai['data_rows'])
    check('Model selection matches highest development F1',ai['selected_model']==max(ai['models'],key=lambda k:ai['models'][k]['development']['f1']))
    with (ROOT/'data/gold/reference/ai4i_holdout_predictions.csv').open() as f:pred=list(csv.DictReader(f))
    with (ROOT/'data/bronze/reference/ai4i2020.csv').open(encoding='utf-8-sig') as f:raw={r['UDI']:r['Machine failure'] for r in csv.DictReader(f)}
    m=ai['models'][ai['selected_model']]['holdout']
    check('UCI holdout labels match original benchmark and only claimed interval',len(pred)==m['n'] and all(raw[r['UDI']]==r['actual_failure'] and sp['holdout']['from']<=int(r['UDI'])<=sp['holdout']['to'] for r in pred))
    tn=fp=fn=tp=0
    for row in pred:
        y=int(row['actual_failure']);p=int(float(row['experimental_score'])>=ai['threshold'])
        assert p==int(row['predicted_failure'])
        if y and p:tp+=1
        elif y:fn+=1
        elif p:fp+=1
        else:tn+=1
    precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0;f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0
    check('UCI holdout precision, recall, F1 and confusion matrix independently reproduced',all(close(m[k],v) for k,v in [('tn',tn),('tp',tp),('fn',fn),('fp',fp),('precision',precision),('recall',recall),('f1',f1)]),{'tn':tn,'tp':tp,'fn':fn,'fp':fp,'precision':precision,'recall':recall,'f1':f1})
    check('NASA C-MAPSS development engine IDs do not overlap training',not set(nasa['train_unit_ids']).intersection(nasa['development_unit_ids']) and len(nasa['train_unit_ids'])==nasa['train_engines'] and len(nasa['development_unit_ids'])==nasa['development_engines'])
    check('NASA C-MAPSS model selected on development RMSE, not final holdout',nasa['selected_model']==min(nasa['models'],key=lambda k:nasa['models'][k]['development']['rmse']) and nasa['official_holdout_engines']==100)
    check('NASA unspecified license: no raw engine dataset redistributed',not list((ROOT/'data').rglob('*FD001*')) and 'Não especificada' in nasa['license'])
    check('Benchmark output does not contain Asterion machine IDs',not any('machine_id' in r for r in pred) and 'unit' not in nasa['features'])

BINARY=os.environ.get('INDUSTRIAL_CHROMIUM','/tmp/industrial_chromium/chromium')
LAUNCH_ARGS=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-gpu-sandbox','--single-process']
VIEWS=('executive','workforce','production','sensors','maintenance','quality','economics','governance')
def browser_checks(binary=None):
    path=ROOT/'index.html'
    expected=json.loads((ROOT/'data/dashboard_data.json').read_text())
    monthset=sorted(set(r['month'] for r in expected['monthly']))
    bykey={(r['month'],r['machine_id']):r for r in expected['monthly']}
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=binary or BINARY,args=LAUNCH_ARGS)
        ctx=b.new_context(viewport={'width':1920,'height':1080},device_scale_factor=1,reduced_motion='reduce',accept_downloads=True)
        net=[];console=[];errors=[];ctx.route('**/*',lambda route: (net.append(route.request.url),route.abort())[-1] if urlsplit(route.request.url).scheme in ('http','https') else route.continue_())
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda m:console.append(m.text) if m.type=='error' else None)
        page.goto(path.as_uri(),wait_until='load',timeout=120000)
        page.wait_for_function('window.IndustrialApp && document.querySelector("#exec-trend").data',timeout=120000)
        def settled():
            page.evaluate('IndustrialApp.whenReady()');page.wait_for_timeout(150)
        settled()
        def get_rows():return page.evaluate('IndustrialApp.getRows()')
        def get_state():return page.evaluate('IndustrialApp.getState()')
        def get_scenario():return page.evaluate('IndustrialApp.getScenario()')
        def get_summary():return page.evaluate('IndustrialApp.getSummary()')
        def view(name):
            page.locator('[data-view="'+name+'"]').click();settled()
            assert page.locator('#view-'+name).is_visible(),name
        def set_sel(selector,value):
            page.locator(selector).select_option(value);settled()
        def scenario_set(key,value,prefix='scenario-'):
            target=page.locator('#'+prefix+key)
            if target.evaluate('el=>el.tagName')=='SELECT': target.select_option(str(value))
            elif target.get_attribute('type')=='checkbox': target.set_checked(bool(value))
            else:
                target.fill(str(value));target.press('Tab')
            settled()
        check('Offline file:// HTML initialized',page.locator('#view-executive').is_visible() and page.evaluate('typeof Plotly==="object" && typeof THREE==="object"'))
        check('Educational provenance permanently visible',page.locator('#banner').is_visible() and 'fictícia' in page.locator('#banner').inner_text().lower() and 'Sem telemetria' in page.locator('.header-meta').inner_text())
        check('Titanium dark design palette applied',page.evaluate(r'''()=>{const s=getComputedStyle(document.body);const r=getComputedStyle(document.documentElement);return /rgb\(8, 13, 20\)/.test(s.backgroundColor)||r.getPropertyValue('--bg').trim().toLowerCase()==='#080d14'}'''))
        rows=get_rows(); initial_summary=get_summary()
        check('Initial UI historical data maps to exact SQLite-export rows',len(rows)>0 and all((r['month'],r['machine_id']) in bykey and close(r['good_units'],bykey[(r['month'],r['machine_id'])]['good_units']) for r in rows),{'rows':len(rows),'summary':initial_summary})
        check('3D renderer actual WebGL canvas visible',page.locator('#factory3d canvas').is_visible() and page.evaluate('''()=>{const c=document.querySelector('#factory3d canvas');return c.width>250&&c.height>180&&!!(c.getContext('webgl2')||c.getContext('webgl'))}'''))
        # Capture the default view only after verifying the live 3D canvas.
        page.screenshot(path=str(ROOT/'assets/qa-desktop.png'),animations='disabled')
        wide=page.locator('#sidebar').bounding_box()['width'];page.locator('#sidebar-toggle').click();settled();narrow=page.locator('#sidebar').bounding_box()['width']
        page.locator('#sidebar-toggle').click();settled();restored=page.locator('#sidebar').bounding_box()['width']
        check('Desktop sidebar collapses and expands with focusable controls',narrow<wide and close(restored,wide),{'expanded':wide,'collapsed':narrow,'restored':restored})
        def scene_png():return page.locator('#factory-stage').screenshot(animations='disabled',timeout=30000)
        a=scene_png();page.locator('#cam-top').click();settled();page.wait_for_timeout(600);top=scene_png()
        page.locator('#cam-detail').click();settled();page.wait_for_timeout(600);detail=scene_png()
        page.locator('#cam-orbit').click();settled();page.wait_for_timeout(600);orbit=scene_png()
        check('Camera top/detail/isometric controls change rendered scene',len({a,top,detail,orbit})>=3,{'unique_images':len({a,top,detail,orbit})})
        canvas=page.locator('#factory3d canvas'); rect=canvas.bounding_box()
        if rect:
            page.mouse.move(rect['x']+rect['width']*.45,rect['y']+rect['height']*.55)
            page.mouse.down();page.mouse.move(rect['x']+rect['width']*.65,rect['y']+rect['height']*.45,steps=6);page.mouse.up();page.wait_for_timeout(500)
            rotated=scene_png();check('Actual drag rotates rendered factory',orbit!=rotated)
            page.mouse.wheel(0,-200);page.wait_for_timeout(500);check('Actual wheel zoom changes rendered factory',rotated!=scene_png())
            page.locator('#cam-orbit').click();settled()
        page.locator('#toggle-2d').click();settled()
        check('2D fallback accessible with 12 machine tiles',page.locator('#factory2d').is_visible() and page.locator('#factory2d .machine-tile[data-machine]').count()==12)
        tile=page.locator('#factory2d .machine-tile[data-machine="M03"]');tile.click();settled()
        check('Real 2D machine click changes inspector with historical metrics', 'Fresadora' in page.locator('#asset-title').inner_text() and len(page.locator('#asset-details').inner_text())>80,page.locator('#asset-title').inner_text())
        page.locator('#toggle-2d').click();settled()
        check('3D restored after 2D view',page.locator('#factory3d canvas').is_visible())
        point=page.evaluate("IndustrialApp.getFactoryDiagnostics().points.M09")
        page.mouse.click(point['x'],point['y']);settled()
        check('Real raycast click on projected WebGL machine changes inspector',page.evaluate("IndustrialApp.getFactoryDiagnostics().selected==='M09'") and 'Dosadora' in page.locator('#asset-title').inner_text())
        diag=page.evaluate('IndustrialApp.getFactoryDiagnostics()')
        latest={r['machine_id']:r['status'] for r in sorted(get_rows(),key=lambda r:r['month'])}
        check('Historical 3D machine states equal selected historical payload statuses',diag['states']==latest and all(v['state']==latest[k] for k,v in diag['points'].items()))
        # Independently recompute default 2026 historical KPI ratios from original SQLite facts.
        with sqlite3.connect(f'file:{DB}?mode=ro',uri=True) as c:
            a,planned_h,c0,d,e,f,g=c.execute("SELECT SUM(run_hours), SUM(planned_hours), SUM(ideal_hours), SUM(good_units),SUM(produced_units),SUM(revenue_brl),SUM(cost_brl) FROM fact_machine_day WHERE date BETWEEN '2026-01-01' AND '2026-11-30'").fetchone()
        check('Default UI KPI values independently match Jan–Nov 2026 SQLite facts',close(initial_summary['oee_pct'],100*a/planned_h*c0/a*d/e) and initial_summary['good_units']==d and close(initial_summary['margin_pct'],100*(f-g)/f) and close(initial_summary['unit_cost'],g/d))
        # Plotly legend interaction: hide and restore actual trace.
        page.locator('#exec-trend').scroll_into_view_if_needed()
        legend=page.locator('#exec-trend .legendtoggle').first
        if legend.count():
            before=page.evaluate("document.querySelector('#exec-trend').data.map(t=>t.visible??true)")
            legend.click();page.wait_for_timeout(350);hidden=page.evaluate("document.querySelector('#exec-trend').data.map(t=>t.visible??true)")
            legend.click();page.wait_for_timeout(350);after=page.evaluate("document.querySelector('#exec-trend').data.map(t=>t.visible??true)")
            check('Interactive Plotly legend hides and restores real trace',before!=hidden and before==after)
        else:check('Interactive Plotly legend exists',False)
        chart=page.locator('#exec-trend')
        chart.hover()
        png_control=chart.locator('.modebar-btn[data-title*="PNG"],.modebar-btn[data-title*="png"]').first
        if png_control.count():
            try:
                with page.expect_download(timeout=30000) as evt:png_control.click()
                with __import__('PIL.Image',fromlist=['Image']).open(evt.value.path()) as img:
                    check('Actual Plotly PNG download opens and dimensions are nonzero',img.width>100 and img.height>100,{'width':img.width,'height':img.height})
            except Exception as e:check('Actual Plotly PNG download',False,str(e))
        else:check('Plotly PNG modebar control exists',False)
        page.evaluate('window.scrollTo(0,0)')
        # Exact date/line/month filter reconciliation.
        page.locator('#reset-filter').click();settled()
        set_sel('#start-month','2024-01');set_sel('#end-month','2024-03');set_sel('#line-filter','Usinagem')
        out=get_rows(); wanted=[r for r in expected['monthly'] if '2024-01'<=r['month']<='2024-03' and r['machine_id'] in ('M01','M02','M03','M04')]
        check('Month+line filters select exact 12 historical rows',len(out)==len(wanted)==12 and {(r['month'],r['machine_id']) for r in out}=={(r['month'],r['machine_id']) for r in wanted},len(out))
        set_sel('#asset-filter','M03');out=get_rows()
        check('Asset filter exact three months',len(out)==3 and all(r['machine_id']=='M03' for r in out))
        with page.expect_download(timeout=30000) as evt:page.locator('#export-csv').click()
        raw=Path(evt.value.path()).read_text(encoding='utf-8-sig')
        dialect=csv.Sniffer().sniff(raw.splitlines()[0],delimiters=',;')
        parsed=list(csv.DictReader(io.StringIO(raw),dialect=dialect))
        check('Actual CSV export matches active historical recorte',len(parsed)==3 and all(r.get('machine_id')=='M03' for r in parsed),{'rows':len(parsed),'columns':len(parsed[0]) if parsed else 0})
        # Test all navigation panels and at least one chart in each functional analytical view.
        page.locator('#reset-filter').click();settled()
        for name in VIEWS:
            try:
                view(name)
                active=page.locator('[data-view="'+name+'"]').get_attribute('aria-current')=='page'
                panels=page.locator('.view:visible').count()
                charts=page.locator('#view-'+name+' .js-plotly-plot').count()
                chartok=charts>0 if name!='governance' else True
                check('Navigation module: '+name,active and panels==1 and chartok,{'visible_panels':panels,'charts':charts})
            except Exception as e:check('Navigation module: '+name,False,str(e))
        # Model JS implementation must reconcile with Python independently produced scenarios.
        scenarios=json.loads((ROOT/'data/gold/workforce_scenarios.json').read_text())['regimes']
        keys=('good_units','production_units','capacity_units','coverage_pct','total_cost','margin_pct','payroll_week','oee_pct')
        mismatches=[]
        for baseline in scenarios:
            js=page.evaluate('(x)=>IndustrialScenario.calculate(x)',baseline['inputs'])
            mismatches.extend([k for k in keys if not close(js[k],baseline[k])])
        check('Bundled browser model numerically matches independent regime JSON',not mismatches,mismatches)
        view('workforce'); page.locator('#reset-scenario').click();settled()
        default=get_scenario()
        scenario_set('employees',12);poor=get_scenario()
        check('Live staffing control changes capacity, coverage and calculated scenario',poor['coverage_pct']<default['coverage_pct'] and poor['good_units']<default['good_units'],{'default':default['coverage_pct'],'new':poor['coverage_pct']})
        view('executive');page.locator('#mode-scenario').click();settled()
        check('Factory scenario mode switches visibly to hypothetical state',page.locator('#mode-scenario').evaluate('el=>el.classList.contains("active")') and get_scenario()['state']=='critical')
        diag=page.evaluate('IndustrialApp.getFactoryDiagnostics()')
        check('All 12 3D meshes update to calculated critical state',diag['mode']=='scenario' and all(st=='critical' for st in diag['states'].values()) and all(pt['state']=='critical' for pt in diag['points'].values()))
        sc_label=page.locator('#kpis-executive .kpi-label').first.inner_text()
        sc_num=page.locator('#kpis-executive .kpi-value').first.inner_text()
        expected_num=page.evaluate("Intl.NumberFormat('pt-BR',{notation:'compact',maximumFractionDigits:2}).format(IndustrialApp.getScenario().good_units)")
        check('Scenario executive KPI displays recalculated weekly output with separate label','cenário' in sc_label.lower() and sc_num==expected_num,{'displayed':sc_num,'expected':expected_num})
        page.locator('#toggle-2d').click();settled()
        check('Hypothetical severe understaffing changes factory 2D state', all('Crítico' in (v or '') for v in page.locator('#factory2d .machine-tile').evaluate_all('els=>els.map(e=>e.getAttribute("aria-label"))')))
        page.locator('#toggle-2d').click();settled()
        view('workforce')
        page.locator('#reset-scenario').click();settled();scenario_set('weekly_hours',40);forty=get_scenario()
        scenario_set('weekly_hours',44);fortyfour=get_scenario()
        check('Workforce controls switch 40h and historical 44h, salary preserved',forty['inputs']['weekly_hours']==40 and fortyfour['inputs']['weekly_hours']==44 and close(forty['payroll_week'],fortyfour['payroll_week']))
        scenario_set('weekly_hours',42)
        cba=page.locator('#scenario-collective_agreement')
        if cba.count():
            cba.set_checked(False);settled();invalid=get_scenario()
            check('42h 5x2 without assumed collective agreement flagged invalid',not invalid['valid'] and 'ACT/CCT' in invalid['reason'])
            cba.set_checked(True);settled()
        else:check('Collective agreement scenario control present',False)
        view('economics')
        page.locator('#optimize-btn').click();settled()
        check('Optimization control produces output',len(page.locator('#optimize-result').inner_text())>20,page.locator('#optimize-result').inner_text()[:180])
        with page.expect_download(timeout=30000) as evt:page.locator('#export-scenario').click()
        exported=json.loads(Path(evt.value.path()).read_text())
        check('Actual scenario JSON export is parseable and substantive',bool(exported) and any(k in exported for k in ('inputs','scenario','summary','result')),list(exported)[:10])
        check('Zero JavaScript exceptions or console errors in offline desktop',not errors and not console,{'errors':errors,'console':console})
        check('Zero external network requests in offline desktop',not net,net)
        # Browser/2D fallback at narrow widths; use same context and viewport to retain Chromium.
        page.locator('[data-view="executive"]').click();settled();page.locator('#mode-history').click();settled()
        for width,height in ((1280,720),(768,1024),(390,844)):
            page.set_viewport_size({'width':width,'height':height});page.wait_for_timeout(350)
            check('Responsive viewport '+str(width)+' without horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),page.evaluate('({viewport:innerWidth,scroll:document.documentElement.scrollWidth})'))
            page.screenshot(path=str(ROOT/f'assets/qa-{width}.png'),animations='disabled')
            if width==1280:
                compact_width=page.locator('#sidebar').bounding_box()['width'];page.locator('#sidebar-toggle').click();page.wait_for_timeout(250)
                expanded_width=page.locator('#sidebar').bounding_box()['width']
                transient_scroll=page.evaluate('document.documentElement.scrollWidth');page.wait_for_timeout(450)
                settled_scroll=page.evaluate('document.documentElement.scrollWidth');overflow=settled_scroll>width+1
                page.locator('#sidebar-toggle').click();page.wait_for_timeout(700)
                check('Compact 1280 sidebar can expand without overflow then restore',expanded_width>compact_width and not overflow and close(page.locator('#sidebar').bounding_box()['width'],compact_width),{'compact':compact_width,'expanded':expanded_width,'transient_scroll_250ms':transient_scroll,'settled_scroll_700ms':settled_scroll,'overflow':overflow})
        b.close()
        mobile_browser=p.chromium.launch(executable_path=binary or BINARY,args=LAUNCH_ARGS+['--disable-webgl'])
        mobile=mobile_browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1)
        m=mobile.new_page();merrors=[];m.on('pageerror',lambda e:merrors.append(str(e)))
        m.goto(path.as_uri(),wait_until='load',timeout=120000);m.wait_for_function('window.IndustrialApp && document.querySelector("#exec-trend").data',timeout=120000)
        check('Automatic 2D fallback when WebGL unavailable',m.locator('#factory2d').is_visible() and m.locator('#factory2d .machine-tile[data-machine]').count()==12)
        m.locator('#factory2d .machine-tile[data-machine="M08"]').tap();m.wait_for_timeout(300)
        check('Real mobile touch selects equipment with no exceptions', 'união' in m.locator('#asset-title').inner_text().lower() and not merrors,merrors)
        m.locator('[data-view="sensors"]').tap();m.evaluate('IndustrialApp.whenReady()');m.wait_for_timeout(300)
        check('Sensors visualization remains functional without WebGL',m.locator('#sensor-scatter').is_visible() and m.evaluate("!!document.querySelector('#sensor-scatter').data?.length") and not merrors,merrors)
        mobile_browser.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--chromium',default=None);ap.add_argument('--data-only',action='store_true');args=ap.parse_args()
    tested_hash=hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest() if not args.data_only else None
    for name,fn in [('data',data_checks),('scenario',scenario_checks),('benchmark',benchmark_checks),('operations',operations_checks)]+([] if args.data_only else [('browser',lambda:browser_checks(args.chromium))]):
        try:fn()
        except Exception as e:check(name+' suite did not complete',False,traceback.format_exc())
    if tested_hash is not None:check('HTML bytes unchanged during independently executed QA',hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest()==tested_hash,tested_hash)
    report={'html_sha256':tested_hash,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':sum(x['pass'] for x in REPORT),'failed':sum(not x['pass'] for x in REPORT),'checks':REPORT}
    (ROOT/'docs/qa_independent.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('QA',report['passed'],'passed,',report['failed'],'failed',flush=True)
    raise SystemExit(1 if report['failed'] else 0)
