"""Patch the exact v2.1 source, retaining original libraries, data and analytical functions."""
from pathlib import Path
import hashlib,re,json
ROOT=Path(__file__).resolve().parents[1]
ORIG=ROOT/'backup_v2.1.html'
EXPECTED='309d1c4f38d5a49e2c5ba6eb22381853187848e3cea459219993c212ad22de4e'
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,old,new):
    if s.count(old)!=1:raise ValueError(f'expected one marker, found {s.count(old)}: {old[:80]}')
    return s.replace(old,new,1)
def script(src):return '<script>'+src.replace('</script','<\\/script')+'</script>'
def build():
    b=ORIG.read_bytes();assert sha(b)==EXPECTED
    original=b.decode('utf-8');s=original
    # Patch only explicit human-interface text; no data or existing analytics mutation.
    s=once(s,'<title>Industrial Intelligence 4.0 | Titanium Industrial</title>','<title>Industrial Intelligence 4.0 | Living Factory 2.2</title>')
    s=once(s,'FUTURE INTELLIGENCE · V2.1','FUTURE INTELLIGENCE · V2.2')
    s=once(s,'<h2>Simulador de jornadas</h2><p>Fábrica fictícia · comparação semanal com a mesma equipe e premissas.</p>','<h2>Living Factory · simulação da semana</h2><p>Relógio virtual acelerado · gêmeo digital conceitual, sem telemetria. Pressione Reproduzir para mover a planta e os resultados.</p>')
    s=once(s,'<label>Calendário acelerado</label>','<label>Reprodução sincronizada</label>')
    control='''<div class="twin-control"><label for="twin-speed">Velocidade</label><select id="twin-speed"><option value="1" selected>1×</option><option value="2">2×</option><option value="5">5×</option><option value="10">10×</option></select></div><div class="twin-control"><label>Reiniciar</label><button type="button" id="twin-reset" class="secondary">↺ Início</button></div>'''
    s=once(s,'  </div>\n  <div class="twin-days" id="twin-days"',control+'\n  </div>\n  <div class="twin-days" id="twin-days"')
    clock='''<div class="living-clock-row"><div class="clock-readout"><small>RELÓGIO VIRTUAL · SEMANA CONCEITUAL</small><strong id="twin-clock">Segunda · 00:00</strong><small id="twin-week-status">Pausada · selecione Reproduzir</small></div><div class="living-time-range"><label for="twin-time">Selecione o minuto da semana · 0–10.080</label><input id="twin-time" type="range" min="0" max="10080" step="1" value="0"><div class="living-time-ticks"><span>Seg 00h</span><span>Qua</span><span>Sex</span><span>Dom · fim</span></div></div></div>
    <div class="living-results-heading"><span>ACUMULADO ATÉ O RELÓGIO VIRTUAL</span><span class="living-tag">SIMULAÇÃO · NÃO HISTÓRICO</span></div>
    <div id="twin-accumulated" class="living-accumulated"></div>
    <div class="living-results-heading"><span>PROJEÇÃO SEMANAL COMPLETA</span><span class="living-tag">MODELO PRESERVADO</span></div>'''
    # Keep transport/clock near the plant; move detailed cards below it so the
    # whole 3D view remains visible at useful desktop resolutions.
    clock,details=clock.split('    <div class="living-results-heading">',1)
    details='    <div class="living-results-heading">'+details
    s=once(s,'  <div id="twin-comparison" class="twin-comparison" aria-live="polite"></div>',clock)
    result_panel='<section class="panel living-results-panel" aria-label="Resultados temporais da semana">'+details+'<div id="twin-comparison" class="twin-comparison" aria-live="polite"></div></section>'
    s=once(s,'<div class="section-header"><h2 id="exec-analysis-title">',result_panel+'\n<div class="section-header"><h2 id="exec-analysis-title">')
    s=once(s,'<h2>Planta industrial</h2>','<h2>Planta industrial animada</h2>')
    s=once(s,'<button id="twin-motion" type="button" aria-pressed="true" title="Pausar ou ativar animação visual">❚❚ Pausar movimento</button>','''<button id="twin-motion" type="button" aria-pressed="false" title="Reproduzir ou pausar semana e movimento">▶ Reproduzir semana</button>
       <select id="twin-sector" aria-label="Aproximar por setor"><option value="all">Todos os setores</option><option>Usinagem</option><option>Montagem</option><option>Embalagem</option><option>Manutenção</option><option>Qualidade</option><option>Almoxarifado</option><option>Estoque</option><option>Doca de expedição</option><option>Recepção</option></select>
       <button id="twin-fullscreen" type="button" aria-pressed="false">⛶ Tela cheia</button>
       <select class="fullscreen-control" id="twin-stage-regime" aria-label="Jornada em tela cheia"><option value="44">6×1 · 44 h</option><option value="42">Transição · 42 h</option><option value="40">5×2 · 40 h</option></select>
       <select class="fullscreen-control" id="twin-stage-speed" aria-label="Velocidade em tela cheia"><option value="1">1×</option><option value="2">2×</option><option value="5">5×</option><option value="10">10×</option></select>
       <select class="fullscreen-control" id="twin-stage-day" aria-label="Dia em tela cheia"><option value="0">Seg</option><option value="1">Ter</option><option value="2">Qua</option><option value="3">Qui</option><option value="4">Sex</option><option value="5">Sáb</option><option value="6">Dom</option></select>
       <button class="fullscreen-control" id="twin-stage-reset" type="button" title="Reiniciar semana">↺ Início</button>''')
    s=once(s,'<div class="stage-scale" id="stage-info">','<div class="stage-virtual-clock" id="twin-stage-clock">Segunda · 00:00</div><div class="stage-metrics" id="twin-stage-metrics" aria-label="Acumulado e presença da simulação"></div><div class="stage-scale" id="stage-info">')
    s=once(s,'<div id="asset-details"></div><div class="inspector-actions">','<div id="asset-details"></div><div id="twin-sector-context"></div><div class="inspector-actions">')
    s=once(s,'</style></head>','</style><style>\n'+(ROOT/'src/living.css').read_text()+'\n</style></head>')
    # Keep byte-exact source for Plotly, Three.js, dataset/benchmarks and scenario engine.
    blocks=list(re.finditer(r'<script\b[^>]*>(.*?)</script>',s,re.S));assert len(blocks)==6
    source=lambda name:(ROOT/'src'/name).read_text()
    replacement={4:script(source('block4.js')),5:script(source('temporal.js'))+'\n'+script(source('block5.js'))+'\n'+script(source('living_layout.js'))}
    for i in (5,4):
        m=blocks[i];s=s[:m.start()]+replacement[i]+s[m.end():]
    old_scripts=[m.group(1) for m in re.finditer(r'<script\b[^>]*>(.*?)</script>',original,re.S)]
    new_scripts=[m.group(1) for m in re.finditer(r'<script\b[^>]*>(.*?)</script>',s,re.S)]
    assert old_scripts[:4]==new_scripts[:4]
    dest=ROOT/'Industrial_Intelligence_Living_Factory_v2.2.html';dest.write_text(s)
    manifest={'backup_sha256':sha(b),'html_sha256':sha(dest.read_bytes()),'html_bytes':dest.stat().st_size,'protected_scripts':[{ 'index':i,'sha256':sha(old_scripts[i].encode())} for i in range(4)],'protected_original':'Plotly, Three.js, embedded analytical data+benchmark, scenario model unchanged byte-for-byte'}
    (ROOT/'docs/build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':build()
