"""Package validated project source and outputs, excluding caches and private files."""
from pathlib import Path
import argparse, hashlib, zipfile
ROOT=Path(__file__).resolve().parents[1]
EXCLUDED={'__pycache__','.pytest_cache','.git','.venv','.env','.ipynb_checkpoints','node_modules'}
def files():
    return sorted(p for p in ROOT.rglob('*') if p.is_file() and not any(x in EXCLUDED for x in p.relative_to(ROOT).parts)
                  and p.suffix not in ('.pyc','.pyo') and not p.name.endswith(('.sqlite-wal','.sqlite-shm')) and p.name!='SHA256SUMS.txt')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def package(output):
    output=Path(output).resolve()
    if output.is_relative_to(ROOT.resolve()):
        raise ValueError('Write ZIP outside the source directory to avoid recursive inclusion.')
    ls=files()
    manifest=ROOT/'SHA256SUMS.txt'
    manifest.write_text(''.join(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in ls))
    ls.append(manifest); output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in ls:z.write(p,p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert set(z.namelist())=={p.relative_to(ROOT).as_posix() for p in ls}
        for p in ls:
            assert hashlib.sha256(z.read(p.relative_to(ROOT).as_posix())).hexdigest()==digest(p)
    print(f'{output.name}: {len(ls)} files, {output.stat().st_size:,} bytes, SHA256 {digest(output)}')
    return output
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',default=str(ROOT.parent/'Industrial_Intelligence_4_0_Titanium_v2.0.zip'))
    package(p.parse_args().output)
