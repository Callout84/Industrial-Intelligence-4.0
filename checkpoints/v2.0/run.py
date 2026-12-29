"""Rebuild the educational Industrial Intelligence release from local sources."""
from pathlib import Path
import argparse
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def step(*args):
    command=[sys.executable, *args]
    print("→", " ".join(command), flush=True)
    subprocess.run(command,cwd=ROOT,check=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-only",action="store_true",help="Reuse data and ML checkpoints; rebuild the standalone HTML only")
    options=parser.parse_args()
    if not options.frontend_only:
        step("src/data_engine.py")
        step("-m","src.models")
        step("-m","src.scenario")
        step("scripts/executive_report.py")
        step("-m","src.operations_research")
    step("scripts/build_dashboard.py")
    artifact=ROOT/"index.html"
    if not artifact.is_file():
        raise FileNotFoundError("Dashboard não foi produzido")
    print(f"Dashboard pronto: {artifact} ({artifact.stat().st_size:,} bytes)")

if __name__=="__main__":
    main()
