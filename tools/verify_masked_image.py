"""Actual CPU masked-image inference and untouched-region/source checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from PIL import Image,ImageDraw
import numpy as np
from ttv.models.studio_models import model_path
from ttv.image.image_engine import generate_image

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--destination',type=Path,required=True)
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--model',default='dreamshaper-8')
parser.add_argument('--engines',type=Path)
parser.add_argument('--steps',type=int,default=4)
parser.add_argument('--strength',type=float,default=.8)
parser.add_argument('--feather',type=float,default=0)
parser.add_argument('--mask-box',nargs=4,type=int,default=[0,0,111,255])
parser.add_argument('--size',type=int,default=256)
parser.add_argument('--guidance',type=float,default=7.)
parser.add_argument('--prompt',default='A blue ceramic teapot on a white table, studio photograph')
parser.add_argument('--negative',default='')
args=parser.parse_args();root=args.destination;root.mkdir(parents=True,exist_ok=True)
if args.engines:os.environ['TTV_ENGINE_ROOT']=str(args.engines.resolve())
before=hashlib.sha256(args.source.read_bytes()).hexdigest()
mask=Image.new('L',(args.size,args.size));ImageDraw.Draw(mask).rectangle(tuple(args.mask_box),fill=255);mask.save(root/'mask.png')
started=time.monotonic()
resources=[]
def progress(fraction,message):
    if message.startswith('TTV_RESOURCE '):resources.append(json.loads(message[len('TTV_RESOURCE '):]))
    print(message.encode('ascii','replace').decode(),flush=True)
generate_image(args.source,root/'masked.png',args.prompt,args.negative,args.strength,args.steps,args.guidance,42,args.size,
    progress,lambda:False,
    model_dir=model_path(args.model),width=args.size,height=args.size,mask=root/'mask.png',mask_blur=args.feather,cpu_threads=4)
from ttv.image.image_worker import prepare_source
source=np.array(prepare_source(args.source,args.size,args.size,args.size))
with Image.open(root/'masked.png') as image:output=np.array(image.convert('RGB'))
from PIL import ImageFilter
effective=mask.filter(ImageFilter.GaussianBlur(args.feather)) if args.feather else mask
difference=np.abs(source.astype(float)-output.astype(float));selection=np.array(effective)>0
report=dict(model=args.model,steps=args.steps,strength=args.strength,mask_box=args.mask_box,feather=args.feather,
    size=args.size,guidance=args.guidance,cpu_threads=4,resources=resources,
    seconds=round(time.monotonic()-started,1),source_unchanged=before==hashlib.sha256(args.source.read_bytes()).hexdigest(),
    preserved_region_exact=bool(np.array_equal(source[~selection],output[~selection])),
    edited_region_mean_change=float(difference[selection].mean()),json_metadata_written=(root/'masked.json').exists(),
    output_bytes=(root/'masked.png').stat().st_size,output_sha256=hashlib.sha256((root/'masked.png').read_bytes()).hexdigest())
(root/'mask-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
raise SystemExit(0 if report['source_unchanged'] and report['preserved_region_exact'] and report['edited_region_mean_change']>.1 and not report['json_metadata_written'] else 1)
