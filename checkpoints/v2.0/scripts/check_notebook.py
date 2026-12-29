"""Execute notebook cells in local project context without network installs.
Plotly figures are serialized instead of opening a UI. The remote Colab
runtime and its file-upload widget are not exercised by this local test.
"""
import json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
nb=json.loads((ROOT/"notebooks/Industrial_Intelligence_Colab.ipynb").read_text())
import plotly.graph_objects as go
figure_count=0
def validate_figure(self,*args,**kwargs):
    global figure_count
    spec=self.to_plotly_json()
    assert spec.get('data'), 'empty chart'
    figure_count+=1
go.Figure.show=validate_figure
scope={"__name__":"__main__"}
run=[]
for cell in nb['cells']:
    if cell['cell_type']!='code': continue
    source=''.join(cell['source'])
    if "'pip','install'" in source:
        print('SKIP installation (dependencies available locally)');continue
    print('CELL',cell['id'],flush=True)
    exec(compile(source,f"notebook:{cell['id']}",'exec'),scope)
    run.append(cell['id'])
print(f"NOTEBOOK: {len(run)} code cells executed; {figure_count} Plotly figures serialized.")
