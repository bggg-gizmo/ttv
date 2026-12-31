"""Install both FAT32-safe FLUX 4B CPU model variants into a selected engine root."""
import argparse
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
parser=argparse.ArgumentParser()
parser.add_argument("--engines",type=Path,required=True)
args=parser.parse_args()
root=args.engines.resolve(strict=True)
if not root.is_dir():raise NotADirectoryError(root)
os.environ["TTV_ENGINE_ROOT"]=str(root)
from ttv.image.flux_backend import install,installed

started=time.monotonic()
def progress(fraction,message):
    elapsed=int(time.monotonic()-started)
    print(f"{fraction*100:5.1f}% {elapsed//60}:{elapsed%60:02d} {message}",flush=True)

for identifier in ("flux-klein-4b-q4","flux-klein-base-4b-q4"):
    install(identifier,progress)
    if not installed(identifier):raise RuntimeError(identifier+" was not installed")
    print("VERIFIED",identifier,flush=True)
