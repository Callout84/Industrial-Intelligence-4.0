"""Independent public HTTPS / browser validation for the unchanged release."""
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
import os,time,json,hashlib,urllib.request,urllib.parse,io,csv,re,traceback
ROOT=Path(__file__).resolve().parents[1]
BASE='https://callout84.github.io/Industrial-Intelligence-4.0/'
REPO='https://raw.githubusercontent.com/Callout84/Industrial-Intelligence-4.0/main/'
BIN=os.environ.get('LIVING_CHROMIUM')
PROXY=os.environ.get('HTTPS_PROXY')
EXPECTED='677c34adcdfd0c84f7112ccce9be35d8e7232193966c793794301e70e63607b3'
checks=[]
def sha(x):return hashlib.sha256(x).hexdigest()
def check(name,ok,detail=None):
    checks.append({'name':name,'pass':bool(ok),'detail':detail});print(name,bool(ok),detail,flush=True)
    if not ok:raise AssertionError(name)
def fetch(url):
    url+=('&' if '?' in url else '?')+'verify='+str(time.time_ns())
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'LivingFactory-public-validation','Cache-Control':'no-cache'}),timeout=60) as r:return r.status,r.read()
def main():
    status,html=fetch(BASE)
    check('Public Pages HTTPS 200, exact release SHA-256',status==200 and sha(html)==EXPECTED,{'bytes':len(html),'sha256':sha(html)})
    for rel in ['Industrial_Intelligence_Living_Factory_v2.2.html','assets/Living_Factory_Capa.png','assets/Living_Factory_Demo.gif','assets/Living_Factory_transition_6x1_5x2.mp4']:
        s,b=fetch(BASE+rel);check('Public file exact: '+rel,s==200 and sha(b)==sha((ROOT/rel).read_bytes()),len(b))
        if rel.endswith(('.png','.gif')):
            with Image.open(io.BytesIO(b)) as im:im.seek(getattr(im,'n_frames',1)-1);im.load()
    s,b=fetch(REPO+'README.md');readme=b.decode();check('Published README author draft matches reviewed local README',s==200 and b==(ROOT/'README.md').read_bytes())
    links=[x for x in re.findall(r'\[[^\]]*\]\(([^)]+)\)',readme) if not x.startswith(('https://','http://','#'))]
    for rel in links:
        path=(ROOT/urllib.parse.unquote(rel)).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(),rel
    check('README internal links resolve to committed files',len(links)>5,links)
    with sync_playwright() as p:
        args=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-gpu-sandbox','--single-process']
        browser=p.chromium.launch(executable_path=BIN,args=args,**({'proxy':{'server':PROXY}} if PROXY else {}))
        ctx=browser.new_context(viewport={'width':1920,'height':1080},accept_downloads=True,ignore_https_errors=bool(PROXY))
        check('New Chromium context has no authentication cookies',ctx.cookies()==[])
        page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        response=page.goto(BASE,wait_until='load',timeout=120000);page.wait_for_function('window.IndustrialApp && document.querySelector("#factory3d canvas")',timeout=120000)
        def settle(ms=180):page.evaluate('IndustrialApp.whenReady()');page.wait_for_timeout(ms)
        def click(s,ms=180):page.locator(s).click();settle(ms)
        def select(s,v):page.locator(s).select_option(str(v));settle()
        def frame():return page.evaluate('IndustrialApp.getVisualFrame()')
        def diag():return page.evaluate('IndustrialApp.getFactoryDiagnostics()')
        settle(400)
        check('Public WebGL render has 12 conceptual machines',response.status==200 and diag()['webgl'] and diag()['machineCount']==12 and page.locator('#factory3d canvas').is_visible())
        click('[data-regime="44"]');select('#twin-day',0);select('#twin-shift',0)
        before=frame();move0=page.locator('#factory3d canvas').evaluate('(c)=>c.toDataURL()')
        click('#twin-play',0);page.wait_for_timeout(450);after=frame();move1=page.locator('#factory3d canvas').evaluate('(c)=>c.toDataURL()')
        check('Public Play advances virtual clock and rendered geometry',after['virtualMinute']>before['virtualMinute'] and move1!=move0 and after['playing'],{'before':before['virtualMinute'],'after':after['virtualMinute']})
        click('#twin-play',200);stopped=frame();frozen=page.locator('#factory3d canvas').evaluate('(c)=>c.toDataURL()');page.wait_for_timeout(350)
        check('Public Pause freezes clock and scene',frame()['virtualMinute']==stopped['virtualMinute'] and frozen==page.locator('#factory3d canvas').evaluate('(c)=>c.toDataURL()'))
        click('#twin-fullscreen',350);select('#twin-stage-day',5);a=frame();select('#twin-stage-regime',40);z=frame()
        check('Fullscreen Saturday 44h to 40h switches actual plant state',a['day']==z['day']==5 and a['running']==12 and z['running']==0 and not z['on'] and diag()['actors']['visible']==0,{'44h':a['running'],'40h':z['running']})
        select('#twin-stage-speed',5);check('Fullscreen speed synchronized',page.locator('#twin-speed').input_value()=='5');click('#twin-fullscreen',350)
        select('#twin-day',0);select('#twin-shift',0);select('#twin-sector','Montagem');check('Sector camera and context work',diag()['sector']=='Montagem' and 'Montagem' in page.locator('#twin-sector-context').inner_text())
        click('#toggle-2d');check('2D fallback has twelve selectable assets',page.locator('#factory2d .machine-tile').count()==12 and page.locator('#factory2d').is_visible())
        click('#mode-history');select('#start-month','2024-01');select('#end-month','2024-03');select('#line-filter','Usinagem')
        rows=page.evaluate('IndustrialApp.getRows()');check('Public historical filter returns exact twelve matching month×machine rows',len(rows)==12)
        select('#asset-filter','M03');rows=page.evaluate('IndustrialApp.getRows()')
        with page.expect_download(timeout=30000) as ev:page.locator('#export-csv').click()
        csvrows=list(csv.DictReader(io.StringIO(Path(ev.value.path()).read_text(encoding='utf-8-sig'))));check('Public CSV exports three selected records',len(rows)==len(csvrows)==3 and all(r['machine_id']=='M03' for r in csvrows))
        for view in ['workforce','production','sensors','maintenance','quality','economics','governance']:
            click('[data-view="'+view+'"]');assert page.locator('#view-'+view).is_visible(),view
        check('All eight analytical views navigated with zero JS page errors',not errors,errors)
        ctx.close();browser.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print(traceback.format_exc(),flush=True)
        if not checks or checks[-1]['pass']:checks.append({'name':'Suite completed','pass':False,'detail':str(e)})
    report={'url':BASE,'html_sha256':EXPECTED,'passed':sum(x['pass'] for x in checks),'failed':sum(not x['pass'] for x in checks),'checks':checks}
    (ROOT/'docs/public_pages_qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(report['passed'],'passed',report['failed'],'failed')
    raise SystemExit(bool(report['failed']))
