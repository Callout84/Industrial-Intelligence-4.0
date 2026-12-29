"""Build offline, portable Titanium Industrial HTML from validated data and vendor assets."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def source(rel): return (ROOT/rel).read_text(encoding="utf-8")
def safe_script(s): return s.replace("</script","<\\/script").replace("</SCRIPT","<\\/SCRIPT")
def json_source(rel): return safe_script(json.dumps(json.loads(source(rel)),ensure_ascii=False,separators=(",",":"))).replace("\u2028","\\u2028").replace("\u2029","\\u2029")
def build():
    text=source("frontend/index.template.html")
    markers={
        "STYLES":source("frontend/style.css"),"PLOTLY":safe_script(source("vendor/plotly.min.js")),"THREE":safe_script(source("vendor/three.min.js")),
        "DATA":json_source("data/dashboard_data.json"),"BENCHMARK":json_source("data/gold/maintenance_benchmark.json"),
        "SCENARIO":safe_script(source("frontend/scenario.js")),"FACTORY":safe_script(source("frontend/factory.js")),"APP":safe_script(source("frontend/app.js"))
    }
    for k,v in markers.items():
        marker=f"/*__{k}__*/"
        assert text.count(marker)==1,k
        text=text.replace(marker,v)
    path=ROOT/"index.html";path.write_text(text,encoding="utf-8")
    print(f"{path.name}: {path.stat().st_size:,} bytes, self-contained offline")
    return path
if __name__=="__main__":build()
