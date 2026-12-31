"""Provision and actually render the initial offline CPU temporal video workflow."""
import argparse,json,os,sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import ttv.media.video_backend as video_backend
from imageio_ffmpeg import count_frames_and_secs
parser=argparse.ArgumentParser();parser.add_argument('destination',type=Path);args=parser.parse_args()
args.destination.mkdir(parents=True,exist_ok=True)
def progress(f,m):print(m,flush=True)
video_backend.install(progress)
prompt='A small red sailboat rocking gently on a calm lake, soft sunset light, steady camera, natural subtle motion'
options=dict(prompt=prompt,base='dreamshaper-8',width=256,height=256,frames=8,fps=4,seed=42)
result=video_backend.generate(options,args.destination/'sailboat.mp4',progress)
frames,seconds=count_frames_and_secs(result['output']);assert frames==8 and seconds>0
assert result['temporal_diffusion'] and result['distinct_generated_frames']>1
report=dict(ok=True,method='Actual offline CPU AnimateDiff temporal diffusion followed by independent encoded-frame count',prompt=prompt,settings=options,result=result,encoded_frames=frames,encoded_seconds=seconds,quality_acceptance_claimed=False)
(args.destination/'text-video-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
