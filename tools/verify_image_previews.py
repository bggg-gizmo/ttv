"""Real CPU denoising previews, final-frame consistency and worker RAM evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from PIL import Image
import numpy as np
from ttv.image.image_engine import generate_image
from ttv.models.studio_models import model_path

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--destination',type=Path,required=True)
args=parser.parse_args();root=args.destination;root.mkdir(parents=True,exist_ok=True);resources=[];started=time.monotonic()
def progress(fraction,message):
    if message.startswith('TTV_RESOURCE '):resources.append(json.loads(message[len('TTV_RESOURCE '):]))
    print(message.encode('ascii','replace').decode(),flush=True)
generate_image(None,root/'preview-test.png','A small red ceramic teapot on a plain white table, studio photograph','',.5,4,7.,42,256,
    progress,lambda:False,model_dir=model_path('dreamshaper-8'),width=256,height=256,cpu_threads=4,preview_interval=1,save_intermediates=True)
frames=sorted((root/'preview-test-intermediates').glob('*.png'))
digests=[hashlib.sha256(path.read_bytes()).hexdigest() for path in frames]
with Image.open(frames[-1]) as image:last=np.array(image.convert('RGB')).astype(float)
with Image.open(root/'preview-test.png') as image:final=np.array(image.convert('RGB')).astype(float)
report=dict(model='dreamshaper-8',steps=4,seed=42,width=256,height=256,cpu_threads=4,seconds=round(time.monotonic()-started,1),
    preview_frames=len(frames),distinct_preview_frames=len(set(digests)),final_frame_mean_error=float(np.abs(last-final).mean()),
    json_metadata_written=(root/'preview-test.json').exists(),resources=resources)
(root/'preview-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
raise SystemExit(0 if len(frames)==4 and len(set(digests))>1 and report['final_frame_mean_error']<=1 and not report['json_metadata_written'] else 1)
