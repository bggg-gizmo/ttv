"""Verify bundled LCM discovery and real adapter execution using the image Python.

Run with the installed CPU image runtime. Only QA destination files are written;
the specified engines and all user settings are left unchanged.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--engines', type=Path, required=True)
parser.add_argument('--destination', type=Path, required=True)
parser.add_argument('--extra-adapter', type=Path)
parser.add_argument('--primary-weight', type=float, default=1.)
parser.add_argument('--extra-weight', type=float, default=.3)
args = parser.parse_args()
os.environ['TTV_ENGINE_ROOT'] = str(args.engines.resolve())
from PIL import Image, ImageStat
from ttv.models.studio_models import model_path
from ttv.image.image_worker import load_pipeline, render, report_memory

destination = args.destination
destination.mkdir(parents=True, exist_ok=True)
output = destination / 'lcm.png'
adapter = args.engines / 'image-studio/lora/lcm-sd15.safetensors'
if not adapter.is_file():
    raise FileNotFoundError(adapter)
started = time.monotonic()
pipe = load_pipeline(model_path('dreamshaper-8'), editing=False, threads=4)
render(dict(model_dir=str(model_path('dreamshaper-8')), output=str(output),
            prompt='A small red ceramic teapot on a white table, studio photograph',
            negative='', photo=True, width=256, height=256, steps=4, seed=42,
            guidance=1.5, scheduler='lcm', lora=str(adapter), lora_scale=args.primary_weight,
            adapters=[dict(file=str(args.extra_adapter.resolve()),scale=args.extra_weight)] if args.extra_adapter else [],
            cpu_threads=4, save_metadata=False), pipe)
active = pipe.get_active_adapters()
expected = dict(local=args.primary_weight)
if args.extra_adapter:expected['local_1']=args.extra_weight
effective_weights = {name: sorted(set(round(float(module.scaling[name]) /
                        (float(module.lora_alpha[name])/int(module.r[name])), 6)
                        for module in pipe.unet.modules()
                        if hasattr(module,'scaling') and name in module.scaling)) for name in expected}
scales = [float(module.scaling['local']) for module in pipe.unet.modules()
          if hasattr(module, 'scaling') and 'local' in module.scaling]
with Image.open(output) as opened:
    dimensions = opened.size
    variation = max(ImageStat.Stat(opened.convert('RGB')).stddev)
buffer = io.StringIO()
with contextlib.redirect_stdout(buffer):
    report_memory()
memory = json.loads(buffer.getvalue().split('TTV_RESOURCE ', 1)[1])
report = dict(model='dreamshaper-8', adapter=adapter.name,
              adapter_sha256=hashlib.sha256(adapter.read_bytes()).hexdigest(),
              active_adapters=active, active_unet_layer_count=len(scales),
              requested_weights=expected, effective_weights=effective_weights,
              unet_scaling_values=sorted(set(scales)),
              scheduler=type(pipe.scheduler).__name__, steps=4, seed=42,
              guidance=1.5, cpu_threads=4, dimensions=dimensions,
              seconds=round(time.monotonic()-started, 1), resources=memory,
              pixel_stddev=variation, image_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
              image_bytes=output.stat().st_size,
              metadata_written=output.with_suffix('.json').exists())
report['ok'] = (active == list(expected) and bool(scales) and dimensions == (256, 256)
                and all(effective_weights[name] == [weight] for name,weight in expected.items())
                and report['scheduler'] == 'LCMScheduler' and variation > 1
                and not report['metadata_written'])
(destination/'lcm-verification.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2), flush=True)
raise SystemExit(0 if report['ok'] else 1)
