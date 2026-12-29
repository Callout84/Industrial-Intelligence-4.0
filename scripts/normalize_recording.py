"""Normalize a specific Chromium CDP software-rendering artifact:
some frames contain an entire genuine 640×360 viewport in the top-left of a
1280×720 JPEG with black right/bottom padding. Restore its original aspect
ratio; do not alter, synthesize, or interpolate operational content.
"""
from pathlib import Path
from PIL import Image
import subprocess,sys,json,hashlib,numpy as np,shutil
W,H=1280,720
SHA=lambda b:hashlib.sha256(b).hexdigest()
def run(args):subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args],check=True)
def main(src,out):
 out.mkdir(parents=True,exist_ok=True)
 name='Living_Factory_transition_6x1_5x2.mp4'; old=src/name; new=out/name
 p=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-i',str(old),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
 q=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','12','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','18','-movflags','+faststart',str(new)],stdin=subprocess.PIPE)
 n=cropped=0
 while True:
  buf=p.stdout.read(W*H*3)
  if not buf:break
  assert len(buf)==W*H*3
  a=np.frombuffer(buf,dtype=np.uint8).reshape(H,W,3);mask=a.max(2)>5
  # Actual padding is near-black on both outer right/bottom quarters, while
  # the UI top-left quadrant is non-black. Require content box close to 640×360.
  right=mask[:, W*3//4:].mean();bottom=mask[H*3//4:,:].mean();inside=mask[:H//2,:W//2].mean()
  if right<.002 and bottom<.002 and inside>.5:
   cols=np.flatnonzero(mask.mean(0)>.15);rows=np.flatnonzero(mask.mean(1)>.15)
   x=int(cols[-1])+1;y=int(rows[-1])+1
   assert abs(x-640)<16 and abs(y-360)<16,(x,y)
   im=Image.fromarray(a[:360,:640,:]).resize((W,H),Image.Resampling.LANCZOS)
   q.stdin.write(im.tobytes());cropped+=1
  else:q.stdin.write(buf)
  n+=1
 p.stdout.close();q.stdin.close();assert p.wait()==0 and q.wait()==0
 assert cropped>0 and n>100
 gif=out/'Living_Factory_Demo.gif'
 run(['-i',str(new),'-filter_complex','[0:v]setpts=0.57*PTS,fps=12,scale=960:540:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff:max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle','-loop','0',str(gif)])
 run(['-i',str(new),'-vf','fps=1/2,scale=480:270,tile=4x3','-frames:v','1',str(out/'video_contact.png')])
 for f in ['Living_Factory_Capa.png','cover_source.png']:shutil.copy2(src/f,out/f)
 # Re-decode every frame and assert none retains black padding.
 dec=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-i',str(new),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
 verified=0;bad=[]
 while True:
  buf=dec.stdout.read(W*H*3)
  if not buf:break
  a=np.frombuffer(buf,dtype=np.uint8).reshape(H,W,3);m=a.max(2)>5
  if m[:,W*3//4:].mean()<.002 and m[H*3//4:,:].mean()<.002:bad.append(verified)
  verified+=1
 assert dec.wait()==0 and verified==n and not bad,(verified,n,bad)
 with Image.open(gif) as im:
  dur=0
  for i in range(im.n_frames):im.seek(i);im.load();dur+=im.info.get('duration',0)
  gi={'width':im.width,'height':im.height,'frames':im.n_frames,'duration_ms':dur,'bytes':gif.stat().st_size,'sha256':SHA(gif.read_bytes())}
 meta=json.loads((src/'media_metadata.json').read_text());meta['gif']=gi;meta['video']['bytes']=new.stat().st_size;meta['video']['sha256']=SHA(new.read_bytes())
 meta['source']+=' Chromium CDP half-size viewport artifacts were cropped to their complete authentic content and resized; no actors or results fabricated.'
 meta['normalization']={'frames_verified':verified,'half_size_black_padded_frames_restored':cropped,'remaining_padded_frames':0}
 (out/'media_metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in meta.items() if k in ['html_sha256','gif','video','cover_sha256','normalization','animated_frames_captured','unique_compositor_frames','motion_diagnostics_distinct_samples']},indent=2))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
