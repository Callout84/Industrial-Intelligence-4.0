"""Independent checks on the exact offline Living Factory v2.2 HTML.
Executable in ordinary Playwright Chromium or portable Chromium + software WebGL.
"""
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from PIL import Image
from datetime import datetime, timezone
import argparse, csv, hashlib, io, json, math, os, re, sys, traceback
ROOT=Path(__file__).resolve().parents[1]
BIN=os.environ.get('INDUSTRIAL_CHROMIUM','/tmp/industrial_chromium/chromium')
LAUNCH_ARGS=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-gpu-sandbox','--single-process']
if Path(BIN).exists():
 os.environ.setdefault('HOME',str(Path(BIN).parent))
 os.environ.setdefault('XDG_CACHE_HOME',str(Path(BIN).parent/'cache'))
 os.environ['LD_LIBRARY_PATH']=str(Path(BIN).parent)+(':'+os.environ['LD_LIBRARY_PATH'] if 'LD_LIBRARY_PATH' in os.environ else '')
VIEWS=('executive','workforce','production','sensors','maintenance','quality','economics','governance')
SHA=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
def check(name, passed, detail=None):
 checks.append({'name':name,'pass':bool(passed),'detail':detail})
 print(('PASS' if passed else 'FAIL')+' '+name+((' '+str(detail)[:400]) if detail is not None else ''),flush=True)
 return passed
def close(a,b,tol=1e-7):return a is not None and b is not None and math.isclose(a,b,rel_tol=tol,abs_tol=tol)
def blocks(path):
 return [m.group(1) for m in re.finditer(rb'<script\b[^>]*>(.*?)</script>',path.read_bytes(),re.S)]
def base_checks(path):
 base=ROOT/'backup_v2.1.html'
 bs=blocks(base); ns=blocks(path)
 check('Exact v2.1 backup retained',SHA(base.read_bytes())=='309d1c4f38d5a49e2c5ba6eb22381853187848e3cea459219993c212ad22de4e',SHA(base.read_bytes()))
 for i,label in enumerate(('Plotly','Three.js','embedded data + benchmarks','weekly calculator')):
  check('Preserved original '+label+' byte-for-byte',bs[i] in ns,SHA(bs[i]))
 baseline=bs[2].decode()
 a,b=baseline.split('const INDUSTRIAL_BENCHMARK = ',1)
 data=json.loads(a.split('const INDUSTRIAL_DATA = ',1)[1].strip().rstrip(';'))
 bench=json.loads(b.strip().rstrip(';'))
 check('Original 564 month×machine rows and 12 machine IDs retained',len(data['monthly'])==564 and len(data['machines'])==12)
 check('Original two independent benchmarks retained',all(k in bench for k in ['ai4i','nasa']))
 from html.parser import HTMLParser
 class P(HTMLParser):
  def __init__(self):super().__init__();self.ids=[];self.panels=[];self.remote=[]
  def handle_starttag(self,t,attrs):
   a=dict(attrs)
   if 'id' in a:self.ids.append(a['id'])
   if 'data-panel' in a:self.panels.append(a['data-panel'])
   if t in ['script','img','link','iframe'] and any(str(a.get(k,'')).startswith(('https:','http:')) for k in ['src','href']):self.remote.append(a)
 p=P();p.feed(path.read_text())
 check('All eight analytics modules retained with unique DOM ids',set(p.panels)==set(VIEWS) and len(p.ids)==len(set(p.ids)),{'views':p.panels,'duplicate_ids':len(p.ids)-len(set(p.ids))})
 check('No remote embedded assets',not p.remote,p.remote)
 return data
def setup_page(browser,path,width=1920,height=1080,mobile=False):
 ctx=browser.new_context(viewport={'width':width,'height':height},device_scale_factor=1,accept_downloads=True,has_touch=mobile,is_mobile=mobile,reduced_motion='no-preference')
 page=ctx.new_page()
 net=[];errors=[];console=[]
 ctx.route('**/*',lambda route: (net.append(route.request.url),route.abort())[-1] if urlsplit(route.request.url).scheme in ('http','https') else route.continue_())
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda m:console.append(m.text) if m.type=='error' else None)
 page.goto(path.as_uri(),wait_until='load',timeout=120000)
 page.wait_for_function('window.IndustrialApp && document.querySelector("#exec-trend").data',timeout=120000)
 return ctx,page,net,errors,console
def settle(page,wait=120):
 page.evaluate('IndustrialApp.whenReady()');page.wait_for_timeout(wait)
def state(page):return page.evaluate('IndustrialApp.getState()')
def scenario(page):return page.evaluate('IndustrialApp.getScenario()')
def frame(page):return page.evaluate('IndustrialApp.getVisualFrame()')
def diag(page):return page.evaluate('IndustrialApp.getFactoryDiagnostics()')
def view(page,name):
 page.locator('[data-view="'+name+'"]').click();settle(page)
 assert page.locator('#view-'+name).is_visible(),name
def select(page,s,v):page.locator(s).select_option(str(v));settle(page)
def change(page,key,value,prefix='scenario-'):
 el=page.locator('#'+prefix+key)
 if el.evaluate('el=>el.tagName')=='SELECT':el.select_option(str(value))
 elif el.get_attribute('type')=='checkbox':el.set_checked(bool(value))
 else:el.fill(str(value));el.press('Tab')
 settle(page)
def press(page,selector,wait=120):
 page.locator(selector).click();settle(page,wait)
def canvas_bytes(page):
 return page.locator('#factory3d canvas').evaluate('(c)=>c.toDataURL("image/png")')
def assert_unchanged(a,b):return a==b
def analytics(page,expected):
 press(page,'#mode-history'); page.locator('#reset-filter').click();settle(page)
 by={(r['month'],r['machine_id']):r for r in expected['monthly']}
 rows=page.evaluate('IndustrialApp.getRows()');summ=page.evaluate('IndustrialApp.getSummary()')
 wanted=[r for r in expected['monthly'] if r['month'].startswith('2026-')]
 check('Default historical filter exact original records',rows==wanted,len(rows))
 keys=['good_units','produced_units','run_hours','planned_hours','ideal_hours','revenue_brl','cost_brl']
 ag={k:sum(r[k] for r in wanted) for k in keys}
 check('Historical executive aggregates reconcile independently',all(close(summ[k],ag[k]) for k in keys) and close(summ['oee_pct'],100*ag['run_hours']/ag['planned_hours']*ag['ideal_hours']/ag['run_hours']*ag['good_units']/ag['produced_units']),{'rows':len(rows),'good_units':summ['good_units'],'OEE':summ['oee_pct']})
 hist=diag(page);latest={r['machine_id']:r['status'] for r in sorted(rows,key=lambda r:r['month'])}
 check('Actual 3D states remain equal to historical monthly status',hist['states']==latest)
 x=canvas_bytes(page);page.wait_for_timeout(350)
 check('Historical view remains completely static',x==canvas_bytes(page))
 select(page,'#start-month','2024-01');select(page,'#end-month','2024-03');select(page,'#line-filter','Usinagem')
 rows=page.evaluate('IndustrialApp.getRows()')
 check('Date + line filters exact original 12 records',len(rows)==12 and all(by[(r['month'],r['machine_id'])]==r for r in rows),len(rows))
 select(page,'#asset-filter','M03')
 rows=page.evaluate('IndustrialApp.getRows()')
 check('Asset filter exact three months',len(rows)==3 and all(r['machine_id']=='M03' for r in rows))
 with page.expect_download(timeout=30000) as d:page.locator('#export-csv').click()
 parsed=list(csv.DictReader(io.StringIO(Path(d.value.path()).read_text(encoding='utf-8-sig'))))
 check('Real CSV export exact selected rows',len(parsed)==3 and all(r['machine_id']=='M03' for r in parsed),{'rows':len(parsed),'cols':len(parsed[0]) if parsed else 0})
 page.locator('#reset-filter').click();settle(page)
 for name in VIEWS:
  try:
   view(page,name)
   chart_count=page.locator('#view-'+name+' .js-plotly-plot').count()
   check('Navigation and charts: '+name,page.locator('.view:visible').count()==1 and (name=='governance' or chart_count>0),chart_count)
  except Exception as e:check('Navigation '+name,False,str(e))
 view(page,'workforce');press(page,'#reset-scenario')
 base=scenario(page);change(page,'employees',12);low=scenario(page)
 check('Existing workforce controls recalculate original model',low['coverage_pct']<base['coverage_pct'] and low['good_units']<base['good_units'])
 press(page,'#reset-scenario')
 view(page,'economics');press(page,'#optimize-btn')
 check('Existing optimization continues to return results',len(page.locator('#optimize-result').inner_text())>20)
 with page.expect_download(timeout=30000) as d:page.locator('#export-scenario').click()
 export=json.loads(Path(d.value.path()).read_text())
 check('Existing scenario JSON export works',export['result']['good_units']==scenario(page)['good_units'])
 view(page,'executive')
 # Actual chart legend and download, no synthetic DOM calls.
 page.locator('#exec-trend').scroll_into_view_if_needed();legend=page.locator('#exec-trend .legendtoggle').first
 before=page.evaluate('document.querySelector("#exec-trend").data.map(t=>t.visible??true)')
 legend.click();page.wait_for_timeout(350);hidden=page.evaluate('document.querySelector("#exec-trend").data.map(t=>t.visible??true)')
 legend.click();page.wait_for_timeout(350);after=page.evaluate('document.querySelector("#exec-trend").data.map(t=>t.visible??true)')
 check('Chart legend hides and restores actual trace',before!=hidden and before==after)
 chart=page.locator('#exec-trend');chart.hover()
 png=chart.locator('.modebar-btn[data-title*="PNG"],.modebar-btn[data-title*="png"]').first
 with page.expect_download(timeout=30000) as d:png.click()
 with Image.open(d.value.path()) as im:check('Actual Plotly PNG export decodes',im.width>100 and im.height>100,im.size)
 page.evaluate('window.scrollTo(0,0)')
 press(page,'#mode-scenario')
def camera_and_controls(page):
 can=page.locator('#factory3d canvas')
 check('Actual WebGL canvas available offline',can.is_visible() and can.evaluate('(c)=>c.width>250&&c.height>180&&!!(c.getContext("webgl2")||c.getContext("webgl"))'))
 a=diag(page)['camera'];press(page,'#cam-top');b=diag(page)['camera'];press(page,'#cam-detail');c=diag(page)['camera'];press(page,'#cam-orbit')
 check('Top, detail and iso camera controls',a!=b and b!=c)
 can.scroll_into_view_if_needed();r=can.bounding_box()
 page.mouse.move(r['x']+r['width']*.45,r['y']+r['height']*.5);page.mouse.down();page.mouse.move(r['x']+r['width']*.62,r['y']+r['height']*.38,steps=5);page.mouse.up();page.wait_for_timeout(300)
 drag=diag(page)['camera'];check('Actual pointer drag rotates camera',drag!=a)
 page.mouse.wheel(0,-150);page.wait_for_timeout(300);check('Actual wheel zoom changes camera',diag(page)['camera']['distance']!=drag['distance'])
 press(page,'#cam-orbit')
 press(page,'#toggle-2d');check('2D fallback presents all 12 tiles',page.locator('#factory2d').is_visible() and page.locator('#factory2d .machine-tile').count()==12)
 press(page,'#factory2d .machine-tile[data-machine="M03"]')
 check('2D actual pointer selects machine context','Fresadora' in page.locator('#asset-title').inner_text())
 press(page,'#toggle-2d')
 # Current pixel projection is diagnostic only; real event verifies raycast.
 can.scroll_into_view_if_needed();pt=diag(page)['points']['M09']
 page.mouse.click(pt['x'],pt['y']);settle(page)
 check('Actual WebGL pick updates contextual machine',state(page)['selected']=='M09' and 'Dosadora' in page.locator('#asset-title').inner_text(),state(page)['selected'])
def schedule(page):
 return page.evaluate('IndustrialApp.getSimulation()')
def set_regime(page,h):
 press(page,'[data-regime="'+str(h)+'"]')
 assert scenario(page)['inputs']['weekly_hours']==h
def seek_ui(page,minute):
 # Native range inputs use an actual input and change event; script is only to reach
 # an exact minute while the visible control remains the same end-user entry point.
 page.locator('#twin-time').evaluate('''(el,value)=>{el.value=String(value);el.dispatchEvent(new Event("input",{bubbles:true}));el.dispatchEvent(new Event("change",{bubbles:true}));}''',minute)
 settle(page)
def schedule_checks(page):
 keys={'production':'production_units','good':'good_units','cost':'total_cost','revenue':'revenue','productive_hours':'productive_hours','capacity':'capacity_units'}
 for h in (44,42,40):
  set_regime(page,h)
  press(page,'#twin-reset')
  sc=scenario(page); f=frame(page); projected=f['projected']
  check(f'{h}h scenario is valid and projected totals equal original model',sc['valid'] and all(close(projected[a],sc[b]) for a,b in keys.items()),{'good':sc['good_units'],'cost':sc['total_cost']})
  check(f'{h}h calendar hours and rest days match weekly assumptions',close(sum(f['days']),h) and sum(x>0 for x in f['days'])==(6 if h==44 else 5),f['days'])
  check(f'{h}h initial production accumulator is zero',f['accumulated']['good']==0 and f['accumulated']['production']==0)
  accum=[];bounds=True;rest=True
  # Read exact snapshots across the entire week through the public simulation API.
  samples=page.evaluate('''()=>{const model=IndustrialTemporal.build(IndustrialApp.getScenario(),INDUSTRIAL_DATA.machines);return [0,360,480,720,1080,1439,1440,2880,4320,5760,7200,7500,8000,8639,8640,9000,10080].map(m=>model.frame(m))}''')
  for f in samples:
   a=f['accumulated'];accum.append(a)
   bounds &= 0<=a['good']<=sc['good_units'] and 0<=a['production']<=sc['production_units'] and a['good']<=a['production'] and 0<=f['running']<=12
   # No plant operation during explicit off-hours; max capacity tied to presence.
   if not f['on']:rest &= f['running']==0 and f['present']==0 and all(not v['running'] and not v['workers'] for v in f['cells'].values())
  diffs=[key for key in ('good','production','cost','revenue','productive_hours','capacity') if any(a[key]>b[key]+1e-7 for a,b in zip(accum,accum[1:]))]
  check(f'{h}h accumulated quantities monotonic and physically bounded',bounds and not diffs,diffs)
  check(f'{h}h nonworking periods have zero operating equipment and presence',rest)
  page.evaluate('IndustrialApp.seek(10080)');settle(page);f=frame(page)
  check(f'{h}h end-of-week exact reconciliation for six measures',f['virtualMinute']==10080 and all(close(f['accumulated'][a],sc[b]) for a,b in keys.items()),{'actual':f['accumulated'],'weekly_good':sc['good_units']})
  check(f'{h}h end-of-week plant stopped',f['running']==0 and f['present']==0 and not f['on'])
 # Day controls prove the practical difference using the very same conceptual time.
 set_regime(page,44);select(page,'#twin-day',5);sat44=frame(page)
 set_regime(page,40);select(page,'#twin-day',5);sat40=frame(page)
 check('Saturday operates in historical 6×1 and rests in 5×2 at same day',sat44['day']==5 and sat44['on'] and sat44['running']>0 and sat40['day']==5 and not sat40['on'] and sat40['running']==0,{'6x1':sat44['running'],'5x2':sat40['running']})
 check('Weekly comparison changes projected production but not salary',scenario(page)['good_units']==24830 and scenario(page)['payroll_week']==page.evaluate('IndustrialScenario.calculate({...IndustrialApp.getScenario().inputs,weekly_hours:44}).payroll_week'))
 select(page,'#twin-day',1);select(page,'#twin-shift',1)
 f=frame(page);check('Day and shift manual selection moves clock to second shift Tuesday',f['day']==1 and f['shift']==1 and f['on'])
 # Actual keyboard Home/End controls and both independent totals in UI.
 page.locator('#twin-time').press('End');settle(page)
 check('Manual keyboard End reaches exact week completion',frame(page)['virtualMinute']==10080 and frame(page)['accumulated']['good']==scenario(page)['good_units'])
 press(page,'#twin-reset')
 check('Restart resets clock and accumulator',frame(page)['virtualMinute']==0 and frame(page)['accumulated']['good']==0)
 check('Separate projected/accumulated UI labels',page.locator('#twin-comparison').is_visible() and page.locator('#twin-accumulated').is_visible() and 'acumul' in page.locator('#twin-accumulated').inner_text().lower())
def playback_checks(page):
 set_regime(page,44);select(page,'#twin-day',0);select(page,'#twin-shift',0)
 select(page,'#twin-speed',1)
 # A valid midshift paused snapshot provides a known active visual state.
 f0=frame(page);c0=canvas_bytes(page);page.wait_for_timeout(450)
 check('Before playback both virtual clock and rendered mechanisms are frozen',frame(page)['virtualMinute']==f0['virtualMinute'] and canvas_bytes(page)==c0)
 press(page,'#twin-play',0);start=frame(page);first=canvas_bytes(page);page.wait_for_timeout(450);after=frame(page);second=canvas_bytes(page)
 check('Play advances actual virtual clock and canvas geometry',after['virtualMinute']>start['virtualMinute'] and first!=second and after['playing'],{'first':start['virtualMinute'],'after':after['virtualMinute']})
 page.locator('#twin-play').click();page.wait_for_timeout(200);stopped=frame(page);freeze=canvas_bytes(page);page.wait_for_timeout(450)
 check('Pause freezes clock and every rendered actor',frame(page)['virtualMinute']==stopped['virtualMinute'] and canvas_bytes(page)==freeze and not frame(page)['playing'])
 # Both controls must operate the same synchronized timer.
 press(page,'#twin-motion');page.wait_for_timeout(300)
 check('Stage play control starts same timer',frame(page)['playing'])
 press(page,'#twin-play');check('Week pause stops stage animation',not frame(page)['playing'])
 # Speed choices and actual advancement; use same manually selected point.
 speeds={}
 for speed in (1,2,5,10):
  select(page,'#twin-day',0);select(page,'#twin-shift',0);select(page,'#twin-speed',speed)
  page.locator('#twin-play').click();a=frame(page);page.wait_for_timeout(550);b=frame(page);page.locator('#twin-play').click();settle(page)
  speeds[speed]=b['virtualMinute']-a['virtualMinute']
  check(f'Playback speed {speed}x advances with recorded factor',b['speed']==speed and speeds[speed]>0,{'minutes':speeds[speed]})
 check('10x advances materially faster than 1x',speeds[10]>2*speeds[1],speeds)
 # Actual weekly playback rest: on Saturday when 5x2, clock advances but the scene stays frozen.
 set_regime(page,40);select(page,'#twin-day',5);select(page,'#twin-speed',1)
 press(page,'#twin-play',0);page.wait_for_timeout(120);a=frame(page);c=canvas_bytes(page);page.wait_for_timeout(400);b=frame(page)
 check('Rest playback advances clock while production and meshes stay idle',a['virtualMinute']<b['virtualMinute'] and a['running']==b['running']==0 and a['accumulated']['good']==b['accumulated']['good'] and c==canvas_bytes(page))
 press(page,'#twin-play')
 select(page,'#twin-day',0);select(page,'#twin-shift',0);press(page,'#twin-play')
 press(page,'#mode-history');check('Selecting historical view stops shared timer',not frame(page)['playing'])
 press(page,'#mode-scenario')
 # Invalid 42h ACT/CCT and impossible 42h x3 both must not start playback.
 view(page,'workforce');change(page,'weekly_hours',42);change(page,'collective_agreement',False)
 view(page,'executive');f=frame(page);btn=page.locator('#twin-play')
 if btn.is_enabled():press(page,'#twin-play')
 check('Invalid 42h without agreement cannot play or operate machines',not scenario(page)['valid'] and not frame(page)['playing'] and f['running']==0)
 view(page,'workforce');change(page,'collective_agreement',True);change(page,'shifts',3)
 view(page,'executive');check('Impossible 42h × 3 shifts blocked',not scenario(page)['valid'] and frame(page)['running']==0 and not frame(page)['playing'])
 view(page,'workforce');press(page,'#reset-scenario');view(page,'executive')
def scene_checks(page):
 set_regime(page,44);select(page,'#twin-day',0);select(page,'#twin-shift',0)
 d=diag(page);f=frame(page)
 check('Factory and simulation expose same 12 cells and calculated state mapping',d['machineCount']==12 and len(f['cells'])==12 and all(d['states'][k]==('normal' if v['running'] else 'attention' if v['workers'] else 'unavailable') for k,v in f['cells'].items()))
 check('Rendered scene includes visible actors and goods during work',d.get('actors',{}).get('visible',0)>0 and sum(d['actors'].get('belts',[]))>0,d.get('actors'))
 before=d['camera'];select(page,'#twin-sector','Montagem');d=diag(page)
 check('Sector focus changes camera and contextual metrics',d.get('sector')=='Montagem' and d['camera']!=before and 'Montagem' in page.locator('#twin-sector-context').inner_text(),d.get('sector'))
 select(page,'#twin-sector','all')
 press(page,'#twin-fullscreen',350)
 check('Fullscreen button actually expands the factory panel',page.locator('#twin-fullscreen').get_attribute('aria-pressed')=='true' and page.locator('.factory-panel').bounding_box()['width']>=page.evaluate('innerWidth')*.9)
 select(page,'#twin-stage-day',5);select(page,'#twin-stage-regime',44);a=frame(page)
 select(page,'#twin-stage-regime',40);z=frame(page)
 check('Fullscreen regime/day controls synchronize same Saturday 6x1→5x2',a['day']==z['day']==5 and a['on'] and a['running']>0 and not z['on'] and z['running']==0 and page.locator('#twin-day').input_value()=='5',{'44':a['running'],'40':z['running']})
 select(page,'#twin-stage-speed',5)
 check('Fullscreen speed selector synchronizes main player',frame(page)['speed']==5 and page.locator('#twin-speed').input_value()=='5')
 select(page,'#twin-stage-speed',1)
 select(page,'#twin-stage-regime',44)
 press(page,'#twin-fullscreen',350)
 check('Fullscreen restore retains the factory and all controls',page.locator('#twin-fullscreen').get_attribute('aria-pressed')=='false' and page.locator('#factory3d canvas').is_visible())
 select(page,'#twin-day',5);sat=diag(page)
 set_regime(page,40);select(page,'#twin-day',5);rest=diag(page)
 check('Rest status removes workers, moving goods and operating forklifts',sat['actors']['visible']>0 and rest['actors']['visible']==0 and not rest['actors']['forklift'] and sum(rest['actors']['belts'])==0,{'6x1':sat['actors'],'5x2':rest['actors']})
 set_regime(page,44);select(page,'#twin-day',0);select(page,'#twin-shift',0)
 page.evaluate('window.scrollTo(0,0)')
 page.screenshot(path=str(ROOT/'assets/qa-desktop.png'),animations='disabled')
def browser_checks(path,expected):
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=BIN if Path(BIN).exists() else None,args=LAUNCH_ARGS)
  ctx,page,net,errors,console=setup_page(b,path)
  check('Offline initial executive panel ready and educational banner visible','fictícia' in page.locator('#banner').inner_text().lower() and 'Sem telemetria' in page.locator('.header-meta').inner_text())
  check('Titanium palette preserved',page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg').trim().toLowerCase()")== '#080d14')
  for fn,args in [(analytics,(page,expected)),(camera_and_controls,(page,)),(schedule_checks,(page,)),(playback_checks,(page,)),(scene_checks,(page,))]:
   try:fn(*args)
   except Exception as e:check(fn.__name__+' suite completed',False,traceback.format_exc())
  check('Desktop zero page errors, console errors and external HTTP requests',not errors and not console and not net,{'errors':errors,'console':console,'external':net})
  press(page,'#twin-reset')
  for w,h in [(1280,720),(768,1024),(390,844)]:
   page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(750)
   d=page.evaluate('({scroll:document.documentElement.scrollWidth,width:innerWidth})')
   check(f'Responsive viewport {w} no body overflow',d['scroll']<=d['width']+1,d)
   page.screenshot(path=str(ROOT/f'assets/qa-{w}.png'),animations='disabled')
  b.close()
  # Real WebGL unavailable, physical mobile touch selects asset and changes regime.
  b=p.chromium.launch(executable_path=BIN if Path(BIN).exists() else None,args=LAUNCH_ARGS+['--disable-webgl'])
  ctx,page,net,errors,console=setup_page(b,path,390,844,True)
  check('Automatic WebGL-less 2D fallback on mobile',page.locator('#factory2d').is_visible() and page.locator('#factory2d .machine-tile').count()==12)
  page.locator('#factory2d .machine-tile[data-machine="M08"]').tap();settle(page)
  check('Physical touchscreen selects actual 2D machine','união' in page.locator('#asset-title').inner_text().lower(),page.locator('#asset-title').inner_text())
  page.locator('[data-regime="40"]').tap();settle(page)
  check('Physical touchscreen switches regime and week model',scenario(page)['inputs']['weekly_hours']==40)
  page.locator('[data-view="sensors"]').tap();settle(page)
  check('Sensor module charts still render without WebGL',page.locator('#view-sensors .js-plotly-plot').count()>0)
  # Expected WebGL context error may be generated by renderer constructor in explicit
  # no-WebGL launch; do not count as unhandled page exception.
  check('Mobile zero unhandled JavaScript exceptions and remote requests',not errors and not net,{'errors':errors,'external':net,'console':console})
  b.close()
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('html',nargs='?',default=str(ROOT/'Industrial_Intelligence_Living_Factory_v2.2.html'));a=ap.parse_args();path=Path(a.html).resolve()
 initial=SHA(path.read_bytes())
 data=base_checks(path)
 try:browser_checks(path,data)
 except Exception:check('browser_checks suite completed',False,traceback.format_exc())
 check('Exact final HTML hash unchanged during QA',SHA(path.read_bytes())==initial,initial)
 result={'date':datetime.now(timezone.utc).isoformat(),'html_sha256':initial,'passed':sum(x['pass'] for x in checks),'failed':sum(not x['pass'] for x in checks),'checks':checks}
 (ROOT/'docs/qa_living.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print(f'{result["passed"]} passed / {result["failed"]} failed',flush=True)
 sys.exit(bool(result['failed']))
