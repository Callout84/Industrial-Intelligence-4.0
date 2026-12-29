"""Create educational editorial cover using actual independently validated dashboard screenshot."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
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
# Industrial emblem formed by three stepped stacks and three vertical rooflines.
d.line([(92,129),(92,108),(103,99),(103,108),(114,99),(114,108),(125,99),(125,129),(92,129)],fill=blue,width=3)
for x in (99,110,121):d.line((x,115,x,122),fill=green,width=3)
t(166,75,'FUTURE INTELLIGENCE',29,blue,True);t(167,113,'TITANIUM INDUSTRIAL  /  V2.0',16,muted,True)
d.line((80,164,1520,164),fill=edge,width=2)
t(79,210,'INDUSTRIAL',68,white,True)
t(79,293,'INTELLIGENCE',62,white,True)
t(79,375,'4.0',91,blue,True)
t(82,484,'Digital Twin & Workforce Intelligence',21,white,True)
t(82,526,'Manutenção preditiva • Produção • Jornadas',15,muted)
t(82,559,'Dados sintéticos reproduzíveis',20,muted)
chamfer((83,607,608,658),8,panel,green,1)
t(100,620,'FÁBRICA FICTÍCIA  |  SIMULAÇÃO EDUCACIONAL',14,green,True)
t(82,720,'HEWERSON FRANCELINO',22,white,True)
t(82,757,'Estudante de Data Science na Alura',16,muted)
t(82,781,'Desenvolvimento assistido por IA',16,muted)
scr=Image.open(ROOT/'assets/qa-desktop.png').convert('RGB');scr.thumbnail((850,480),Image.Resampling.LANCZOS)
x,y=660,243
chamfer((x-12,y-12,x+854,y+scr.height+12),12,panel,edge,2);im.paste(scr,(x+(842-scr.width)//2,y))
t(x,197,'CENTRAL EXECUTIVA  /  INTERFACE INTERATIVA',18,blue,True)
t(x,y+scr.height+30,'12 equipamentos  •  8 módulos  •  Cenários de jornada',18,white,True)
t(x,y+scr.height+59,'Maquete conceitual; não representa telemetria real.',15,muted)
d.line((80,814,1520,814),fill=edge,width=1)
t(80,825,'INDUSTRIAL INTELLIGENCE 4.0',14,muted,True);t(1290,825,'V2.0 • EDUCACIONAL',14,muted,True)
im.save(ROOT/'assets/cover.png',optimize=True)
