"""Genuine temporal diffusion, sharing existing CPU SD 1.5 bases and runtime."""

from ttv.core.paths import resource_root, worker_path
import hashlib,json,shutil,sys,uuid
from pathlib import Path
from ttv.core.render_guard import serialized

def manifest():
    return json.loads((resource_root()/'assets/model_manifests/animatediff-lightning.json').read_text(encoding='utf-8'))
def home():
    from ttv.models.studio_models import engines
    return engines()/'text-video'
def installed():
    m=manifest();p=home()/m['file'];marker=home()/'verified.json'
    if not marker.is_file() or not p.is_file() or p.stat().st_size!=m['size']:return False
    try:return json.loads(marker.read_text(encoding='utf-8')).get('sha256')==m['sha256']
    except (ValueError,OSError):return False
def install(progress=lambda *_:None,cancelled=lambda:False):
    from ttv.core.acquisition import download, digest
    from ttv.core.edit_asset_lock import installation_slot
    m=manifest();folder=home();folder.mkdir(parents=True,exist_ok=True)
    with installation_slot(folder):
        if installed():return folder/m['file']
        partial=folder/(m['file']+'.download');remaining=m['size']-(partial.stat().st_size if partial.is_file() else 0)
        if shutil.disk_usage(folder).free<remaining+2*1024**3:raise OSError('Keep 2 GiB free for video outputs; existing models preserved')
        base=f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/"
        download(base+m['file'],folder/m['file'],m['size'],m['sha256'],progress,cancelled)
        license=folder/m['license_file'];download(base+m['license_file'],license,m['license_size'],cancelled=cancelled)
        content=license.read_bytes();blob=hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content,usedforsecurity=False).hexdigest()
        if blob!=m['license_git_blob']:raise ValueError('Publisher license integrity mismatch')
        (folder/'verified.json').write_text(json.dumps(dict(m,weights_verified=True,inference_verified=False),indent=2),encoding='utf-8')
    return folder/m['file']
def validate(options):
    options=dict(options);prompt=str(options.get('prompt','')).strip()
    if not prompt:raise ValueError('Enter a video prompt')
    width=int(options.get('width',256));height=int(options.get('height',256));frames=int(options.get('frames',8));fps=int(options.get('fps',4))
    if any(n<128 or n>512 or n%64 for n in (width,height)):raise ValueError('Width and height must be multiples of 64, from 128 to 512')
    if not 4<=frames<=16 or width*height*frames>256*256*16:raise ValueError('CPU video budget: 4–16 frames, up to 256×256×16 total frame pixels; reduce dimensions or frames')
    if not 1<=fps<=30:raise ValueError('Choose 1–30 frames per second')
    return dict(options,prompt=prompt,width=width,height=height,frames=frames,fps=fps,seed=int(options.get('seed',42)))
@serialized
def generate(options,output,progress=lambda *_:None,cancelled=lambda:False):
    from ttv.image.image_engine import image_python,_environment,image_ready
    from ttv.models.studio_models import MODELS,model_path
    from ttv.core.optional_engines import _run
    options=validate(options);identifier=options.get('base','dreamshaper-8')
    if identifier not in MODELS or MODELS[identifier]['family']!='sd15' or not image_ready(model_path(identifier)):raise ValueError('Select an installed compatible SD 1.5 base; no model substitution is made')
    if not installed():raise ValueError('Install the pinned AnimateDiff motion adapter first')
    output=Path(output)
    if output.exists():raise FileExistsError('Choose a new video output filename')
    if output.suffix.lower()!='.mp4':raise ValueError('Choose an MP4 output')
    output.parent.mkdir(parents=True,exist_ok=True);job=home()/'jobs'/uuid.uuid4().hex;job.mkdir(parents=True)
    from imageio_ffmpeg import get_ffmpeg_exe
    request=dict(options,base_path=str(model_path(identifier)),motion=str(home()/manifest()['file']),output=str(output),report=str(job/'result.json'),ffmpeg=get_ffmpeg_exe())
    (job/'request.json').write_text(json.dumps(request),encoding='utf-8')
    script=worker_path("video")
    env=_environment();env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    resources={}
    def observed(fraction,message):
        if message.startswith('TTV_RESOURCE '):resources.update(json.loads(message.removeprefix('TTV_RESOURCE ')))
        progress(fraction,message)
    _run([str(image_python()),'-u',str(script),str(job/'request.json')],observed,cancelled,env,timeout=14400,resource_report=True)
    report=json.loads((job/'result.json').read_text(encoding='utf-8'));report['resources']=dict(resources,scope='temporal diffusion process')
    if not output.is_file() or output.stat().st_size<100:raise RuntimeError('Temporal pipeline produced no MP4')
    # User prompt metadata remains opt-in; this internal private receipt is not a sidecar.
    (job/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8');progress(1.,'Temporal diffusion MP4 saved')
    return report
