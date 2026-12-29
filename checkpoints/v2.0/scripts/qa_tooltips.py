"""Actual mouse/touch interactions with Plotly on the frozen offline HTML."""
import json,hashlib
from playwright.sync_api import sync_playwright
from qa_independent import ROOT,BINARY,LAUNCH_ARGS
checks=[]
def inspect(interaction,width,height):
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=BINARY,args=LAUNCH_ARGS)
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=interaction=='touch',is_mobile=interaction=='touch',device_scale_factor=1)
        page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((ROOT/'index.html').as_uri(),wait_until='load');page.wait_for_function('window.IndustrialApp && document.querySelector("#exec-trend").data')
        chart=page.locator('#exec-trend');chart.scroll_into_view_if_needed();page.wait_for_timeout(350)
        xy=page.evaluate("""()=>{const g=document.querySelector('#exec-trend'),r=g.getBoundingClientRect(),x=g._fullLayout.xaxis,y=g._fullLayout.yaxis,t=g.data[1],i=3;return [r.left+x._offset+x.d2p(t.x[i]),r.top+y._offset+y.d2p(t.y[i])]}""")
        if interaction=='touch': page.touchscreen.tap(*xy)
        else: page.mouse.move(*xy)
        page.wait_for_timeout(450)
        tooltip=chart.locator('.hoverlayer').text_content()
        ok='Produção' in tooltip and not errors
        checks.append({'name':interaction+' real trace tooltip','pass':ok,'tooltip':tooltip,'errors':errors})
        print(interaction,ok,tooltip,errors,flush=True);browser.close()
if __name__=='__main__':
    for args in [('mouse',1920,1080),('touch',390,844)]:
        try:inspect(*args)
        except Exception as e:checks.append({'name':args[0],'pass':False,'error':str(e)});print(args[0],False,e,flush=True)
    report={'html_sha256':hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest(),'checks':checks,'passed':sum(x['pass'] for x in checks),'failed':sum(not x['pass'] for x in checks)}
    (ROOT/'docs/qa_tooltips.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    raise SystemExit(bool(report['failed']))
