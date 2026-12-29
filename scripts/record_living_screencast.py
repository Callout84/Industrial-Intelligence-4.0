"""Second-pass compositor recording: more genuine motion and a Montagem close-up."""
from pathlib import Path
from PIL import Image,ImageOps
from playwright.sync_api import sync_playwright
from qa_living import ROOT,BIN,LAUNCH_ARGS,setup_page,settle,frame,scenario,diag,SHA
from record_living import cover,ffmpeg
import base64,bisect,os,subprocess,tempfile,json,time,io
FPS,W,H=12,1280,720
def make(path,out):
 out.mkdir(parents=True,exist_ok=True); h=SHA(path.read_bytes()); count=0;logs=[];diagnostics=[];unique_live=0
 with tempfile.TemporaryDirectory(prefix='living-cdp-') as d:
  folder=Path(d); normalized_cache={}
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path=BIN,args=LAUNCH_ARGS)
   ctx,pg,req,errors,console=setup_page(b,path,W,H)
   cdp=ctx.new_cdp_session(pg);capture=[]
   def received(ev):
    capture.append((ev['metadata'].get('timestamp',time.time()),base64.b64decode(ev['data'])))
    cdp.send('Page.screencastFrameAck',{'sessionId':ev['sessionId']})
   cdp.on('Page.screencastFrame',received)
   def append(data,n=1):
    nonlocal count
    # Chromium's compositor occasionally emits reduced-resolution JPEG frames.
    # Normalize every genuine captured image to the exact video canvas before muxing.
    key=SHA(data); normalized=normalized_cache.get(key)
    if normalized is None:
     with Image.open(io.BytesIO(data)) as im:
      if im.size!=(W,H):
       im=im.convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
       buffer=io.BytesIO();im.save(buffer,format='JPEG',quality=94);normalized=buffer.getvalue()
      else:normalized=data
     normalized_cache[key]=normalized
    a=folder/f'{count:05d}.jpg';a.write_bytes(normalized);count+=1
    for _ in range(n-1):os.link(a,folder/f'{count:05d}.jpg');count+=1
   def hold(sec):append(pg.screenshot(type='jpeg',quality=94,animations='disabled'),round(sec*FPS))
   def select(id,value):pg.locator(id).select_option(str(value));settle(pg,200)
   def click(id,delay=150):pg.locator(id).click();settle(pg,delay)
   def note(label):
    f=frame(pg);logs.append({'segment':label,'frame_index':count,'clock':f['virtualMinute'],'phase':f['phase'],'running':f['running'],'present':f['present'],'regime':scenario(pg)['inputs']['weekly_hours'],'good_acc':f['accumulated']['good'],'good_week':scenario(pg)['good_units']})
   def play_segment(sec,label):
    nonlocal unique_live
    assert not frame(pg)['playing']
    click('#twin-motion',0);capture.clear()
    cdp.send('Page.startScreencast',{'format':'jpeg','quality':90,'maxWidth':W,'maxHeight':H,'everyNthFrame':1})
    start=time.monotonic(); samples=[]
    while time.monotonic()-start<sec:
     pg.wait_for_timeout(180);dg=diag(pg);f=frame(pg)
     samples.append({'minute':f['virtualMinute'],'running':f['running'],'phase':f['phase'],'motion':dg.get('motionSample'),'animationCount':dg.get('animationCount')})
    cdp.send('Page.stopScreencast')
    captures=list(capture)
    if frame(pg)['playing']:click('#twin-motion',100)
    assert captures,label
    timestamps=[q[0]-captures[0][0] for q in captures]
    # Real compositor frames, resampled to video FPS according to captured timestamps.
    for i in range(round(sec*FPS)):
     j=max(0,bisect.bisect_right(timestamps,i/FPS)-1)
     append(captures[min(j,len(captures)-1)][1])
    unique_live+=len({SHA(v) for _,v in captures})
    diagnostics.append({'segment':label,'source_frames':len(captures),'unique_source_frames':len({SHA(v) for _,v in captures}),'actual_capture_seconds':timestamps[-1],'video_seconds':sec,'samples':samples})
   click('[data-regime="44"]');select('#twin-day',0);select('#twin-shift',0);select('#twin-speed',1);pg.evaluate('window.scrollTo(0,0)')
   note('6x1 projected week');hold(1.5)
   click('#twin-fullscreen',350);note('6x1 whole factory on Monday')
   pg.screenshot(path=str(out/'cover_source.png'),animations='disabled')
   hold(.6);play_segment(3,'6x1 whole factory motion')
   select('#twin-stage-day',0);select('#twin-sector','Montagem');r=pg.locator('#factory3d canvas').bounding_box();pg.mouse.move(r['x']+r['width']/2,r['y']+r['height']/2);pg.mouse.wheel(0,-480);settle(pg,250);note('Montagem close-up / operating robot and workers')
   hold(.6);play_segment(4.2,'6x1 Montagem close-up active playback')
   select('#twin-sector','all');select('#twin-stage-day',5);note('6x1 Saturday operating')
   hold(.8);play_segment(1.6,'6x1 Saturday actual playback')
   select('#twin-stage-day',5);note('6x1 Saturday same clock before scale change');hold(1.2)
   select('#twin-stage-regime',40);note('5x2 same Saturday rest')
   assert frame(pg)['day']==5 and frame(pg)['running']==0 and frame(pg)['present']==0
   hold(1.2);play_segment(1.8,'5x2 Saturday actual rest playback')
   select('#twin-stage-day',0);note('5x2 Monday resumes');hold(.6);play_segment(3,'5x2 Monday motion')
   click('#twin-fullscreen',350);pg.evaluate('window.scrollTo(0,0)');note('5x2 projected week');hold(1.7)
   assert not errors and not req,(errors,req);b.close()
  mp4=out/'Living_Factory_transition_6x1_5x2.mp4';gif=out/'Living_Factory_Demo.gif'
  ffmpeg(['-framerate',str(FPS),'-i',str(folder/'%05d.jpg'),'-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','19','-movflags','+faststart',str(mp4)])
  # Shorter GIF retaining the sector close-up and true shift change.
  ffmpeg(['-i',str(mp4),'-filter_complex','[0:v]setpts=0.57*PTS,fps=12,scale=960:540:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle','-loop','0',str(gif)])
  with Image.open(gif) as im:
   dur=0
   for i in range(im.n_frames):im.seek(i);im.load();dur+=im.info.get('duration',0)
   g={'width':im.width,'height':im.height,'frames':im.n_frames,'duration_ms':dur,'bytes':gif.stat().st_size,'sha256':SHA(gif.read_bytes())}
  pr=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp4)]));st=pr['streams'][0]
  v={'width':st['width'],'height':st['height'],'frames':int(st['nb_frames']),'duration_seconds':float(pr['format']['duration']),'fps':FPS,'bytes':mp4.stat().st_size,'sha256':SHA(mp4.read_bytes())}
  ffmpeg(['-i',str(mp4),'-vf','fps=1/2,scale=480:270,tile=4x3','-frames:v','1',str(out/'video_contact.png')])
  cover(out/'cover_source.png',out/'Living_Factory_Capa.png')
  real_active=[s for x in diagnostics for s in x['samples'] if s['running']>0 and s.get('motion')]
  variation={k:len({s['motion'].get(k) for s in real_active}) for k in ['forkliftZ','worker','walkingWorker','robot','conveyor']}
  assert all(variation[k]>=3 for k in ['forkliftZ','worker','robot','conveyor']),variation
  assert diagnostics[1]['unique_source_frames']>=8 and unique_live>=35
  assert 18<=v['duration_seconds']<=25 and v['frames']==count and h==SHA(path.read_bytes())
  result={'html_sha256':h,'source':'Actual offline Chromium compositor frames at their captured timing, resized proportionally to 1280×720 and resampled to 12fps; authentic interactions, close-up and fullscreen controls.','gif':g,'video':v,'cover_sha256':SHA((out/'Living_Factory_Capa.png').read_bytes()),'segments':logs,'animated_frames_captured':sum(x['source_frames'] for x in diagnostics),'unique_compositor_frames':unique_live,'motion_diagnostics_distinct_samples':variation,'playback_segments':diagnostics,'page_errors':errors,'external_requests':req}
  (out/'media_metadata.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['playback_segments']},ensure_ascii=False,indent=2))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--output',default='/tmp/living_cdp_candidate');p.add_argument('--html',default=str(ROOT/'Industrial_Intelligence_Living_Factory_v2.2.html'));a=p.parse_args()
 make(Path(a.html).resolve(),Path(a.output))
