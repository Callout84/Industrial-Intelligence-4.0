"""Render authentic demo from local dashboard interactions: 1920×1080 at 12 fps."""
import argparse, json, os, subprocess, tempfile, hashlib
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from qa_independent import ROOT, BINARY, LAUNCH_ARGS
W,H,FPS=1920,1080,12
def make_demo(binary):
    with tempfile.TemporaryDirectory(prefix='titanium-demo-') as work:
        folder=Path(work);count=0; errors=[];requests=[]
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=binary,args=LAUNCH_ARGS)
            ctx=b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,reduced_motion='reduce',accept_downloads=True)
            ctx.route('**/*',lambda route:(requests.append(route.request.url),route.abort())[-1] if route.request.url.startswith(('http://','https://')) else route.continue_())
            page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((ROOT/'index.html').as_uri(),wait_until='load',timeout=120000);page.wait_for_function('window.IndustrialApp && document.querySelector("#exec-trend").data',timeout=120000)
            def settle(extra=350):
                page.evaluate('IndustrialApp.whenReady()');page.wait_for_timeout(extra)
            settle(700)
            assert page.locator('#factory3d canvas').is_visible()
            page.evaluate("""()=>{const c=document.createElement('div');c.id='demo-pointer';c.style='position:fixed;width:18px;height:18px;border:2px solid #fff;box-shadow:0 0 0 4px #38BDF866;background:#38BDF844;border-radius:50%;z-index:99999;pointer-events:none;left:30px;top:40px;transform:translate(-50%,-50%);display:none';document.body.appendChild(c)}""")
            xy=[40,40]
            def capture(hold=1):
                nonlocal count
                name=folder/f'{count:04}.png';page.screenshot(path=str(name),animations='disabled');count+=1
                for _ in range(hold-1):os.link(name,folder/f'{count:04}.png');count+=1
            def move(selector,frames=3):
                target=page.locator(selector).first;target.scroll_into_view_if_needed();box=target.bounding_box();assert box,selector
                tx,ty=box['x']+box['width']/2,box['y']+box['height']/2
                for i in range(1,frames+1):
                    x=xy[0]+(tx-xy[0])*i/frames;y=xy[1]+(ty-xy[1])*i/frames
                    page.mouse.move(x,y)
                    page.evaluate("([x,y])=>{const c=document.getElementById('demo-pointer');c.style.display='block';c.style.left=x+'px';c.style.top=y+'px'}",[x,y]);capture()
                xy[:]=[tx,ty];return target
            def click(s,hold=12,extra=350):move(s).click();settle(extra);capture(hold)
            capture(20)
            click('#cam-top',12,600)
            click('#cam-orbit',9,600)
            click('#toggle-2d',9)
            click('#factory2d .machine-tile[data-machine="M05"]',14)
            click('#toggle-2d',10)
            click('[data-view="workforce"]',10)
            target=move('#scenario-employees'); before=page.evaluate('IndustrialApp.getScenario().good_units');target.fill('16');target.press('Tab');settle();after=page.evaluate('IndustrialApp.getScenario().good_units');assert before!=after
            capture(13)
            click('[data-view="executive"]',8)
            click('#mode-scenario',max(12,156-count-3),600)
            assert page.evaluate('IndustrialApp.getScenario().state')=='critical'
            assert not errors and not requests,(errors,requests)
            b.close()
        assert 120<=count<=180,count
        target=ROOT/'assets/demo.gif'
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(FPS),'-i',str(folder/'%04d.png'),'-filter_complex','[0:v]split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle','-loop','0',str(target)],check=True)
        with Image.open(target) as gif:
            dur=0
            for i in range(gif.n_frames):gif.seek(i);dur+=gif.info.get('duration',0)
            meta={'width':gif.width,'height':gif.height,'fps':FPS,'frames':gif.n_frames,'duration_ms':dur,'bytes':target.stat().st_size,'html_sha256':hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest(),'source':'actual offline Chromium dashboard interactions, not mockup','external_requests':requests,'page_errors':errors}
            assert gif.size==(W,H) and 10000<=dur<=15000
        (ROOT/'docs/demo_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
        print(json.dumps(meta,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--chromium',default=BINARY);make_demo(p.parse_args().chromium)
