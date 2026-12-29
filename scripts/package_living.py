"""Save private v2.2 checkpoint with original v2.1 HTML and tested release assets."""
from pathlib import Path
import argparse,hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def package(dest):
    dest=Path(dest).resolve();assert not dest.is_relative_to(ROOT)
    html=ROOT/'Industrial_Intelligence_Living_Factory_v2.2.html'
    h=sha(html.read_bytes())
    qa=json.loads((ROOT/'docs/qa_living.json').read_text())
    media=json.loads((ROOT/'docs/media_metadata.json').read_text())
    assert qa['html_sha256']==h and qa['failed']==0
    assert media['html_sha256']==h and not media.get('page_errors') and not media.get('external_requests')
    assert sha((ROOT/'backup_v2.1.html').read_bytes())=='309d1c4f38d5a49e2c5ba6eb22381853187848e3cea459219993c212ad22de4e'
    for p in ['assets/Living_Factory_Capa.png','assets/Living_Factory_Demo.gif','assets/Living_Factory_transition_6x1_5x2.mp4']:
        assert (ROOT/p).stat().st_size>10000
    files=sorted(p for p in ROOT.rglob('*') if p.is_file() and not any(x in ('__pycache__','.git','.pytest_cache','.env') for x in p.relative_to(ROOT).parts) and p.suffix!='.pyc' and p.name!='SHA256SUMS.txt')
    sums=ROOT/'SHA256SUMS.txt';sums.write_text(''.join(f'{sha(p.read_bytes())}  {p.relative_to(ROOT).as_posix()}\n' for p in files));files.append(sums)
    dest.parent.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files:z.write(p,p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)
        for p in files:assert sha(z.read(p.relative_to(ROOT).as_posix()))==sha(p.read_bytes())
    print(f'{len(files)} verified files; {dest.stat().st_size} bytes; SHA256 {sha(dest.read_bytes())}')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True)
    package(p.parse_args().output)
