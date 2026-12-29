"""Capture genuine local dashboard interaction frames, not a fabricated animation.
The GIF is a shorter edit; the MP4 shows the historical 6×1→5×2 comparison.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.sync_api import sync_playwright
from qa_living import ROOT,BIN,LAUNCH_ARGS,setup_page,settle,frame,scenario,diag,SHA
import argparse, os, subprocess, tempfile, json, time, hashlib
W,H,FPS=1600,900,12

def cover(screen,out):
 im=Image.new('RGB',(1600,900),'#080D14');d=ImageDraw.Draw(im)
 bg,panel,edge,blue,green,white,muted='#080D14','#131D2B','#34465C','#38BDF8','#10B981','#EAF2FF','#9AABC2'
 def font(n,b=False):
  p=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')
  return ImageFont.truetype(str(p),n) if p.exists() else ImageFont.load_default(size=n)
 def t(x,y,s,n,c=white,b=False):d.text((x,y),s,font=font(n,b),fill=c)
 def chamfer(box,cut,fill,outline,width=2):
  x,y,X,Y=box;poly=[(x+cut,y),(X-cut,y),(X,y+cut),(X,Y-cut),(X-cut,Y),(x+cut,Y),(x,Y-cut),(x,y+cut)]
  d.polygon(poly,fill=fill);d.line(poly+[poly[0]],fill=outline,width=width,joint='curve')
 for x in range(0,1600,54):d.line((x,0,x,900),fill='#131D2B')
 for y in range(0,900,54):d.line((0,y,1600,y),fill='#131D2B')
 chamfer((46,42,1554,858),24,bg,edge)
 chamfer((80,76,148,144),12,panel,blue)
 d.line([(92,129),(92,108),(103,99),(103,108),(114,99),(114,108),(125,99),(125,129),(92,129)],fill=blue,width=3)
 for x in (99,110,121):d.line((x,115,x,122),fill=green,width=3)
 t(166,75,'FUTURE INTELLIGENCE',29,blue,True);t(167,113,'TITANIUM INDUSTRIAL / V2.2',16,muted,True)
 d.line((80,164,1520,164),fill=edge,width=2)
 t(79,203,'INDUSTRIAL',68,white,True);t(79,285,'INTELLIGENCE',62,white,True)
 t(79,369,'4.0',81,blue,True);t(82,468,'LIVING FACTORY',32,blue,True)
 t(82,527,'Gêmeo digital · Simulação semanal',20,white,True)
 t(82,561,'Escalas 6×1 · 42h · 5×2',19,muted)
 chamfer((83,608,608,658),8,panel,green,1)
 t(100,620,'FÁBRICA FICTÍCIA  |  SIMULAÇÃO EDUCACIONAL',14,green,True)
 t(82,720,'HEWERSON FRANCELINO',22,white,True)
 t(82,757,'Estudante de Data Science na Alura',16,muted)
 t(82,781,'Desenvolvimento assistido por IA',16,muted)
 scr=Image.open(screen).convert('RGB');scr.thumbnail((850,480),Image.Resampling.LANCZOS)
 x,y=660,243;chamfer((x-12,y-12,x+854,y+scr.height+12),12,panel,edge,2);im.paste(scr,(x+(842-scr.width)//2,y))
 t(x,197,'PLANTA VIVA  /  CAPTURA REAL DA INTERFACE',18,blue,True)
 t(x,y+scr.height+30,'12 ativos · Relógio virtual · Cenários sincronizados',18,white,True)
 t(x,y+scr.height+59,'Maquete conceitual, sem telemetria industrial real.',15,muted)
 d.line((80,814,1520,814),fill=edge,width=1);t(80,825,'INDUSTRIAL INTELLIGENCE 4.0',14,muted,True);t(1290,825,'V2.2 • EDUCACIONAL',14,muted,True)
 im.save(out,optimize=True)

def ffmpeg(args):
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args],check=True)

def record(path):
 h=SHA(path.read_bytes())
 logs=[];count=0;moving=[];errors=[];requests=[]
 with tempfile.TemporaryDirectory(prefix='living-frames-') as td:
  folder=Path(td)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=BIN if Path(BIN).exists() else None,args=LAUNCH_ARGS)
   ctx,page,requests,errors,console=setup_page(browser,path,W,H)
   def shot(hold=1):
    nonlocal count
    name=folder/f'{count:05d}.jpg';page.screenshot(path=str(name),type='jpeg',quality=90,animations='disabled');count+=1
    for i in range(hold-1):os.link(name,folder/f'{count:05d}.jpg');count+=1
   def action(sel,hold=8):
    page.locator(sel).click();settle(page,100);shot(hold)
   def select(sel,val,hold=0):
    page.locator(sel).select_option(str(val));settle(page,100)
    if hold:shot(hold)
   def note(label):
    f=frame(page);logs.append({'segment':label,'frame_index':count,'clock':f['virtualMinute'],'phase':f['phase'],'running':f['running'],'present':f['present'],'regime':scenario(page)['inputs']['weekly_hours'],'good_acc':f['accumulated']['good'],'good_week':scenario(page)['good_units']})
   def capture_motion(duration=2.4,limit=40):
    # Real screenshot frames during unmodified playback. The screenshot loop itself
    # may be slower than 12 fps on software WebGL; the MP4 is a captured time-compressed edit.
    start=time.monotonic();n=0
    while time.monotonic()-start<duration and n<limit:
     f=frame(page);before=diag(page);shot();after=diag(page)
     moving.append({'frame':count-1,'minute':f['virtualMinute'],'phase':f['phase'],'running':f['running'],'actors':before.get('actors'),'animationCount':after.get('animationCount'),'motionSample':after.get('motionSample')})
     n+=1
     elapsed=time.monotonic()-start
     if n/FPS>elapsed:time.sleep(min(.08,n/FPS-elapsed))
   # 6×1 at Monday during actual active shift. Show weekly comparison first.
   page.locator('[data-regime="44"]').click();settle(page)
   select('#twin-day',0);select('#twin-shift',0);select('#twin-speed',1)
   page.evaluate('window.scrollTo(0,0)')
   note('6x1 projected week');shot(18)
   # Real stage expansion keeps the scene, clock and synchronized play control visible.
   page.locator('#twin-fullscreen').click();settle(page,400);note('6x1 fullscreen plant')
   page.screenshot(path=str(ROOT/'assets/cover_source.png'),animations='disabled')
   shot(10)
   page.locator('#twin-motion').click();settle(page,20);note('6x1 playback start')
   capture_motion(3.0,45)
   # Pause through the same stage transport, select Saturday in fullscreen.
   if frame(page)['playing']:page.locator('#twin-motion').click();settle(page,150)
   shot(6)
   select('#twin-stage-day',5)
   note('6x1 Saturday work in fullscreen');shot(16)
   if not frame(page)['playing']:page.locator('#twin-motion').click();settle(page,20)
   capture_motion(1.6,24)
   if frame(page)['playing']:page.locator('#twin-motion').click();settle(page,90)
   # The actual regime transition is performed by the fullscreen selector.
   select('#twin-stage-day',5)
   note('6x1 Saturday immediately before switching');shot(15)
   select('#twin-stage-regime',40)
   note('5x2 selected, same Saturday');shot(20)
   assert frame(page)['day']==5 and not frame(page)['on'] and frame(page)['running']==0 and frame(page)['present']==0
   if not frame(page)['playing']:page.locator('#twin-motion').click();settle(page,20)
   capture_motion(1.5,24)
   if frame(page)['playing']:page.locator('#twin-motion').click();settle(page,100)
   shot(8)
   select('#twin-stage-day',0)
   note('5x2 Monday operations resume');shot(8)
   if not frame(page)['playing']:page.locator('#twin-motion').click();settle(page,20)
   capture_motion(2.8,38)
   if frame(page)['playing']:page.locator('#twin-motion').click();settle(page,80)
   shot(12)
   page.locator('#twin-fullscreen').click();settle(page,350)
   page.evaluate('window.scrollTo(0,0)');note('5x2 weekly projection');shot(16)
   assert not errors and not requests,(errors,requests)
   browser.close()
  # Capture verification: moving scene must contain multiple different actual frames,
  # and both regimes are recorded with identical Saturday (active vs rest) context.
  assert any(m['running']>0 for m in moving) and any(m['running']==0 for m in moving),moving
  assert len({m['animationCount'] for m in moving if m['running']>0})>=3,moving
  variation={k:len({m['motionSample'].get(k) for m in moving if m['running']>0 and m.get('motionSample')}) for k in ['forkliftZ','worker','walkingWorker','robot','conveyor']}
  assert all(variation[k]>=2 for k in ['forkliftZ','worker','robot','conveyor']),variation
  # All frames came from the actual browser. Encode full MP4 and a shorter GIF edit.
  mp4=ROOT/'assets/Living_Factory_transition_6x1_5x2.mp4';gif=ROOT/'assets/Living_Factory_Demo.gif'
  ffmpeg(['-framerate',str(FPS),'-i',str(folder/'%05d.jpg'),'-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','19','-movflags','+faststart',str(mp4)])
  # Short 12 fps GIF: preserve the genuine captured sequence but shorten dwell/holds.
  ffmpeg(['-i',str(mp4),'-filter_complex','[0:v]setpts=0.7*PTS,fps=12,scale=960:540:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle','-loop','0',str(gif)])
  # Decode every GIF frame and inspect timing.
  with Image.open(gif) as im:
   gif_dur=0
   for i in range(im.n_frames):im.seek(i);im.load();gif_dur+=im.info.get('duration',0)
   gif_info={'width':im.width,'height':im.height,'frames':im.n_frames,'duration_ms':gif_dur,'bytes':gif.stat().st_size,'sha256':SHA(gif.read_bytes())}
  ffm=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp4)]))
  st=ffm['streams'][0];mp4_info={'width':st['width'],'height':st['height'],'frames':int(st['nb_frames']),'duration_seconds':float(ffm['format']['duration']),'fps':FPS,'bytes':mp4.stat().st_size,'sha256':SHA(mp4.read_bytes())}
  assert mp4_info['frames']==count and mp4_info['width']==1280 and gif_info['frames']>36
  # Decoded MP4 montage frames for independent visual inspection.
  ffmpeg(['-i',str(mp4),'-vf','fps=1/3,scale=480:270,tile=4x3','-frames:v','1',str(ROOT/'assets/video_contact.png')])
  cover(ROOT/'assets/cover_source.png',ROOT/'assets/Living_Factory_Capa.png')
  assert h==SHA(path.read_bytes())
  meta={'html_sha256':h,'source':'Actual offline Chromium viewport frames (not synthetic video), edited at 12 fps.', 'gif':gif_info,'video':mp4_info,'cover_sha256':SHA((ROOT/'assets/Living_Factory_Capa.png').read_bytes()),'segments':logs,'animated_frames_captured':len(moving),'animated_frames_running':sum(x['running']>0 for x in moving),'motion_diagnostics_distinct_samples':variation,'page_errors':errors,'external_requests':requests}
  (ROOT/'docs/media_metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(json.dumps(meta,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('html',nargs='?',default=str(ROOT/'Industrial_Intelligence_Living_Factory_v2.2.html'));a=ap.parse_args();record(Path(a.html).resolve())
