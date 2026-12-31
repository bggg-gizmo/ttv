"""Actual CPU canvas extension with exact source-preservation checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from PIL import Image
import numpy as np
from ttv.image.image_engine import generate_image,image_home
from ttv.models.studio_models import model_path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--destination',type=Path,required=True)
parser.add_argument('--engines',type=Path,required=True)
args=parser.parse_args();root=args.destination;root.mkdir(parents=True,exist_ok=True)
os.environ['TTV_ENGINE_ROOT']=str(args.engines.resolve())
output=root/'outpaint.png';before=hashlib.sha256(args.source.read_bytes()).hexdigest();started=time.monotonic()
generate_image(args.source,output,'A red ceramic teapot on a white table, studio photograph','',.95,4,1.5,42,256,
    lambda _,message:print(message.encode('ascii','replace').decode(),flush=True),lambda:False,
    model_dir=model_path('dreamshaper-8'),width=256,height=256,cpu_threads=4,
    lora=image_home()/'lora/lcm-sd15.safetensors',scheduler='lcm',
    outpaint=dict(left=32,top=0,right=32,bottom=0),mask_blur=0)
with Image.open(args.source) as image:source=np.array(image.convert('RGB'))
with Image.open(output) as image:result=np.array(image.convert('RGB'));dimensions=image.size
report=dict(model='dreamshaper-8',adapter='lcm-sd15.safetensors',steps=4,seed=42,cpu_threads=4,
            seconds=round(time.monotonic()-started,1),dimensions=dimensions,
            source_unchanged=before==hashlib.sha256(args.source.read_bytes()).hexdigest(),
            center_preserved_exact=bool(np.array_equal(source,result[:,32:288])),
            extension_changed=bool(np.any(result[:,:32]!=127) and np.any(result[:,288:]!=127)),
            metadata_written=output.with_suffix('.json').exists(),
            output_bytes=output.stat().st_size,output_sha256=hashlib.sha256(output.read_bytes()).hexdigest())
report['ok']=dimensions==(320,256) and report['source_unchanged'] and report['center_preserved_exact'] and report['extension_changed'] and not report['metadata_written']
(root/'outpaint-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
raise SystemExit(0 if report['ok'] else 1)
