"""Actual CPU masked-image inference and untouched-region/source checks."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from PIL import Image,ImageDraw
import numpy as np
from studio_models import model_path
from image_engine import generate_image

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--destination',type=Path,required=True)
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--model',default='dreamshaper-8')
args=parser.parse_args();root=args.destination;root.mkdir(parents=True,exist_ok=True)
before=hashlib.sha256(args.source.read_bytes()).hexdigest()
mask=Image.new('L',(256,256));ImageDraw.Draw(mask).rectangle((0,0,111,255),fill=255);mask.save(root/'mask.png')
started=time.monotonic()
generate_image(args.source,root/'masked.png','A blue ceramic teapot, studio photograph','',.8,4,7.,42,256,
    lambda f,m:print(m.encode('ascii','replace').decode(),flush=True),lambda:False,
    model_dir=model_path(args.model),width=256,height=256,mask=root/'mask.png',cpu_threads=4)
with Image.open(args.source) as image:source=np.array(image.convert('RGB'))
with Image.open(root/'masked.png') as image:output=np.array(image.convert('RGB'))
difference=np.abs(source.astype(float)-output.astype(float));selection=np.array(mask)>0
report=dict(model=args.model,seconds=round(time.monotonic()-started,1),source_unchanged=before==hashlib.sha256(args.source.read_bytes()).hexdigest(),
    preserved_region_exact=bool(np.array_equal(source[~selection],output[~selection])),
    edited_region_mean_change=float(difference[selection].mean()),json_metadata_written=(root/'masked.json').exists(),
    output_bytes=(root/'masked.png').stat().st_size,output_sha256=hashlib.sha256((root/'masked.png').read_bytes()).hexdigest())
(root/'mask-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
raise SystemExit(0 if report['source_unchanged'] and report['preserved_region_exact'] and report['edited_region_mean_change']>.1 and not report['json_metadata_written'] else 1)
