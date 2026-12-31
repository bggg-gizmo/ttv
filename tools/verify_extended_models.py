"""Real sequential CPU image checks; writes incremental evidence, never mocks inference."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engines', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('models', nargs='*', default=['sd-turbo', 'absolute-reality', 'anime-mix', 'epic-realism'])
    args = parser.parse_args()
    os.environ.update(TTV_ENGINE_ROOT=str(args.engines.resolve()), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    from ttv.image.image_engine import generate_image
    from ttv.models.studio_models import model_path
    from PIL import Image, ImageStat
    args.out.mkdir(parents=True, exist_ok=True)
    report_path = args.out/'extended-model-verification.json'
    report = json.loads(report_path.read_text()) if report_path.exists() else {'ok': False, 'checks': []}
    for identifier in args.models:
        if any(item['id']==identifier and item.get('ok') for item in report['checks']): continue
        start = time.monotonic()
        check = dict(id=identifier, ok=False)
        try:
            target = args.out/(identifier+'.png')
            target.unlink(missing_ok=True); target.with_suffix('.json').unlink(missing_ok=True)
            turbo = identifier=='sd-turbo'
            lora = None if turbo else args.engines/'image-studio/lora/Hyper-SD15-4steps-lora.safetensors'
            generate_image(None, target, 'a lighthouse on a rocky coastline at sunset, detailed landscape', '', .7,
                4, 1., 4401, 256, lambda fraction,text: print(f'{identifier}: {fraction:.2f} {text}', flush=True), lambda:False,
                model_dir=model_path(identifier), lora=lora, width=256, height=256, scheduler='euler' if turbo else 'lcm')
            with Image.open(target) as image:
                assert image.size==(256,256)
                assert max(ImageStat.Stat(image.convert('RGB')).stddev)>5, 'Output lacks image variation'
            check.update(ok=True, file=target.name, bytes=target.stat().st_size)
        except Exception:
            check['error']=traceback.format_exc()
        check['seconds']=round(time.monotonic()-start,2)
        report['checks']=[c for c in report['checks'] if c['id']!=identifier]+[check]
        report['ok']=all(c['ok'] for c in report['checks']) and all(any(c['id']==m for c in report['checks']) for m in args.models)
        report_path.write_text(json.dumps(report,indent=2))
        print(json.dumps(check), flush=True)
    return 0 if report['ok'] else 1

if __name__=='__main__': sys.exit(main())
