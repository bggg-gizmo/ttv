"""Pinned, source-conditioned instruction editors on the portable CPU runtime.

Installed means complete verified assets, not owner acceptance of image quality.
Each render is a short-lived native process, serialized with other local inference.
"""
from __future__ import annotations

from ttv.core.paths import resource_root
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys

from ttv.core.render_guard import serialized

IDS = ('mage-flow-edit-turbo-q6', 'longcat-image-edit-q4', 'flux1-kontext-dev-q2')
FAMILIES = ('mage-flow-edit', 'longcat-image-edit', 'flux1-kontext')


@lru_cache(maxsize=1)
def manifest():
    root = resource_root()
    return json.loads((root/'assets/model_manifests/image-edit-candidates.json').read_text(encoding='utf-8'))


def entries():
    data=manifest(); result={}
    for identifier, item in data['models'].items():
        diffusion=next(data['components'][k] for k in item['components'] if data['components'][k]['role']=='diffusion')
        result[identifier]=dict(name=item['name']+' · experimental CPU edit',kind='image',
            family=item['family'],license=item['license'],repo=diffusion['repo'],revision=diffusion['revision'],
            gib=round(sum(data['components'][k]['size'] for k in item['components'])/2**30,2),
            experimental=True,unfiltered_status=item['unfiltered_status'])
    return result


def home():
    from ttv.models.studio_models import engines
    return engines()/'image-studio/edit-models'


def component(key):
    return home()/manifest()['components'][key]['local_file']


def model_dir(identifier):
    item=manifest()['models'][identifier]
    key=next(k for k in item['components'] if manifest()['components'][k]['role']=='diffusion')
    return component(key).parent


def identify(folder):
    if folder is None:return None
    path=Path(folder).resolve()
    return next((identifier for identifier in IDS if path==model_dir(identifier).resolve()),None)


def installed(identifier):
    if identifier not in IDS:return False
    from ttv.image.flux_backend import cli
    if not cli().is_file():return False
    try:
        card=json.loads((model_dir(identifier)/'edit-model.json').read_text(encoding='utf-8'))
        if card.get('id')!=identifier or card.get('runtime_revision')!=manifest()['runtime']['revision']:return False
        for key in manifest()['models'][identifier]['components']:
            spec=manifest()['components'][key];path=component(key)
            if not path.is_file() or path.stat().st_size!=spec['size'] or card['components'].get(key)!=spec['sha256']:return False
        return True
    except (OSError,ValueError,KeyError,TypeError):return False


def register_assets(identifier, *, verify=True, asset_root=None):
    """Create an asset-integrity card only after every required file is complete."""
    from ttv.core.acquisition import digest
    item=manifest()['models'][identifier]; records={}
    resolve=lambda key:Path(asset_root or home())/manifest()['components'][key]['local_file']
    for key in item['components']:
        spec=manifest()['components'][key];path=resolve(key)
        if not path.is_file() or path.stat().st_size!=spec['size']:
            raise RuntimeError('Incomplete selected editing component: '+key)
        if verify and digest(path)!=spec['sha256']:
            raise RuntimeError('Editing component failed publisher SHA-256: '+key)
        records[key]=spec['sha256']
    card=dict(id=identifier,family=item['family'],components=records,
              runtime_revision=manifest()['runtime']['revision'],inference_verified=False,
              unfiltered_status='UNVERIFIED',license=item['license'])
    diffusion=next(k for k in item['components'] if manifest()['components'][k]['role']=='diffusion')
    path=resolve(diffusion).parent/'edit-model.json'; temporary=path.with_suffix('.json.tmp')
    try:
        previous=json.loads(path.read_text(encoding='utf-8'))
        if previous.get('components')==records and previous.get('runtime_revision')==card['runtime_revision'] and previous.get('runtime_validation'):
            card['runtime_validation']=previous['runtime_validation'];card['inference_verified']=True
    except (OSError,ValueError):pass
    temporary.write_text(json.dumps(card,indent=2)+'\n',encoding='utf-8');temporary.replace(path)
    return path.parent


def record_runtime_validation(identifier,width,height,steps):
    path=model_dir(identifier)/'edit-model.json';card=json.loads(path.read_text(encoding='utf-8'))
    card.update(inference_verified=True,runtime_validation=dict(cpu_execution_verified=True,
        dimensions=[int(width),int(height)],steps=int(steps),runtime_revision=manifest()['runtime']['revision']))
    temporary=path.with_suffix('.json.tmp');temporary.write_text(json.dumps(card,indent=2)+'\n',encoding='utf-8');temporary.replace(path)


def retain_notices(identifier, cancelled=lambda:False, asset_root=None):
    from ttv.core.acquisition import download, digest
    root=Path(asset_root or home());data=manifest();item=data['models'][identifier]
    resources=resource_root()/'assets/model_notices'
    retained=[]
    for notice in json.loads((resources/'SOURCES.json').read_text(encoding='utf-8')):
        filename=notice['file']
        if Path(filename).name!=filename:raise ValueError('Invalid bundled notice filename')
        source=resources/filename;target=root/'model-cards/common'/filename
        if digest(source)!=notice['sha256']:raise RuntimeError('Bundled notice failed integrity check')
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and digest(target)!=notice['sha256']:raise RuntimeError('Existing license differs; preserved')
        if not target.exists():shutil.copy2(source,target)
        retained.append(dict(file=str(target.relative_to(root)),sha256=notice['sha256'],source=notice['source']))
    repos={data['components'][k]['repo'] for k in item['components']}
    if 'flux1-vae' in item['components']:repos.add('black-forest-labs/FLUX.1-schnell')
    if 'longcat-edit-q4' in item['components']:repos.add('meituan-longcat/LongCat-Image-Edit')
    for source in data['sources']:
        if source['repo'] not in repos:continue
        for doc in source['docs']:
            target=root/'model-cards'/source['repo'].replace('/','--')/doc['file']
            url=f"https://huggingface.co/{source['repo']}/resolve/{source['revision']}/{doc['file']}"
            download(url,target,doc['size'],cancelled=cancelled)
            content=target.read_bytes()
            if hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content,usedforsecurity=False).hexdigest()!=doc['git_blob']:
                raise RuntimeError('Publisher model card mismatch')
            retained.append(dict(file=str(target.relative_to(root)),sha256=digest(target),source=url))
    receipt=root/'model-cards'/f'{identifier}-SOURCES.json'
    receipt.write_text(json.dumps(dict(id=identifier,declared_license=item['license'],notices=retained),indent=2)+'\n',encoding='utf-8')
    return receipt


def install(identifier, progress=lambda *_:None, cancelled=lambda:False):
    from ttv.core.edit_asset_lock import installation_slot
    with installation_slot(home()):return _install(identifier,progress,cancelled)


def _install(identifier, progress, cancelled):
    from ttv.core.acquisition import download; from ttv.models.studio_models import GIB
    from ttv.image.flux_backend import cli
    if not cli().is_file():
        raise RuntimeError('Install the shared FLUX CPU runtime first; existing runtime/model files will be preserved')
    data=manifest();item=data['models'][identifier];home().mkdir(parents=True,exist_ok=True)
    needed=sum(data['components'][k]['size'] for k in item['components'] if not component(k).exists())
    if shutil.disk_usage(home()).free<needed+2*GIB:raise OSError('Free space for this complete stack plus a 2 GiB output reserve')
    total=sum(data['components'][k]['size'] for k in item['components']);done=0
    for key in item['components']:
        spec=data['components'][key]
        if spec['size']>=2**32:raise ValueError('Editing component exceeds the FAT32 file limit')
        url=f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{spec['file']}"
        download(url,component(key),spec['size'],spec['sha256'],
            lambda fraction,message,done=done,spec=spec:progress(.95*(done+fraction*spec['size'])/total,message),cancelled)
        done+=spec['size']
    retain_notices(identifier,cancelled)
    path=register_assets(identifier,verify=False)
    progress(1.,item['name']+' assets verified; experimental CPU editor; quality/unfiltered review pending')
    return path


def command(identifier, source, output, prompt, negative, steps, guidance, seed, width, height, cpu_threads=None):
    """Architecture-specific component flags. No SD img2img fallback or CUDA."""
    from ttv.image.flux_backend import cli
    data=manifest();item=data['models'][identifier]
    cmd=[str(cli()),'--backend','cpu','--mmap','--offload-to-cpu','--diffusion-fa']
    for key in item['components']:
        spec=data['components'][key]
        flag={'diffusion':'--diffusion-model','vision_projector':'--llm_vision','vae':'--vae'}.get(spec['role'])
        if spec['role']=='text_encoder':
            flag='--clip_l' if key=='clip-l' else ('--t5xxl' if key=='t5-xxl-q4' else '--llm')
        cmd.extend([flag,str(component(key))])
    # Reference, not an img2img initialization: both the vision encoder and
    # diffusion transformer receive this image when the architecture needs it.
    cmd.extend(['-r',str(source),'-p',prompt,'-n',negative,'--steps',str(steps),
                '--cfg-scale',str(guidance),'--sampling-method','euler','--seed',str(seed),
                '-W',str(width),'-H',str(height),'-o',str(output),'-v'])
    if identifier=='mage-flow-edit-turbo-q6':
        if steps!=4 or guidance!=1:raise ValueError('Mage Edit Turbo requires 4 steps and CFG 1')
    elif identifier=='longcat-image-edit-q4':cmd.extend(['--flow-shift','3'])
    elif identifier=='flux1-kontext-dev-q2':
        cmd[cmd.index('--cfg-scale')+1]='1'
        cmd.extend(['--guidance',str(guidance)])
    if cpu_threads is not None:
        if not 1<=int(cpu_threads)<=max(1,os.cpu_count() or 1):raise ValueError('Invalid CPU thread count')
        cmd.extend(['--threads',str(int(cpu_threads))])
    return cmd


@serialized
def generate(source,output,prompt,negative,steps,guidance,seed,width,height,count,progress,cancelled,
             *,model_dir_path,save_metadata=False,cpu_threads=None,mask=None,mask_blur=0,focus_mask=False):
    from datetime import datetime
    from PIL import Image
    from ttv.image.image_engine import progress_tee
    from ttv.core.optional_engines import _run
    from ttv.image.image_worker import _available_memory_gib
    identifier=identify(model_dir_path)
    if not identifier or not installed(identifier):raise RuntimeError('The exact selected instruction editor has incomplete or unverified assets')
    if focus_mask and (identifier!='mage-flow-edit-turbo-q6' or not mask):raise ValueError('Focused editing requires Mage and an edit-area mask')
    source=Path(source);output=Path(output)
    if not source.is_file():raise ValueError('Choose an existing source image')
    if mask and not Path(mask).is_file():raise ValueError('Choose an existing edit-area mask')
    if mask:
        if not 0<=float(mask_blur)<=32:raise ValueError('Mask feather must be 0–32 pixels')
        with Image.open(source) as original,Image.open(mask) as selected:
            if original.size!=selected.size:raise ValueError('Edit mask must match source dimensions')
            if selected.convert('L').getbbox() is None:raise ValueError('Paint white over the area to change before rendering')
    if not prompt.strip():raise ValueError('Describe the requested image edit')
    available=_available_memory_gib()
    if available and available<3:raise RuntimeError('Less than 3 GiB RAM is available; close other model tasks before this CPU edit')
    if not 1<=count<=6:raise ValueError('Choose a batch of 1–6')
    if any(v<64 or v>1024 or v%16 for v in (width,height)) or width*height>786432:
        raise ValueError('CPU edit dimensions must be multiples of 16, at most 1024 and 786,432 pixels')
    if not 1<=steps<=60 or not 1<=guidance<=15:raise ValueError('Invalid instruction-editor steps or guidance')
    if seed < -1 or seed>2**31-1:raise ValueError('Invalid seed')
    if negative.strip() and identifier in ('mage-flow-edit-turbo-q6','flux1-kontext-dev-q2'):
        raise ValueError('This distilled editor does not apply a negative prompt; clear it or choose a compatible editor')
    if output.suffix.lower()!='.png':raise ValueError('Save instruction edits as PNG')
    targets=[output if i==0 else output.with_name(f'{output.stem}-{i+1:02d}.png') for i in range(count)]
    if any(p.resolve()==source.resolve() or p.exists() or p.with_suffix('.json').exists() for p in targets):
        raise FileExistsError('Choose new output filenames; the source and existing outputs are protected')
    output.parent.mkdir(parents=True,exist_ok=True)
    seed=secrets.randbelow(2**31-count) if seed<0 else seed
    emit=progress_tee(home()/'logs'/f'edit-{datetime.now():%Y%m%d}.log',progress)
    for i,target in enumerate(targets):
        if cancelled():raise InterruptedError('Instruction edit cancelled')
        partial=target.with_name(target.stem+'.partial.png')
        if partial.exists():raise FileExistsError('Previous partial output exists')
        emit(i/count,f'{identifier}: image {i+1}/{count}; source-conditioned reference edit on CPU; {steps} steps')
        emit(i/count,'TTV_IMAGE_INFO '+json.dumps(dict(seed=seed+i,output=str(target))))
        measured=[0.]
        def report(_,message):
            message=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',message)
            match=re.search(r'\b(\d+)\s*/\s*(\d+)\s*-\s*[\d.]+(?:s/it|it/s)\b',message)
            if match:measured[0]=max(measured[0],min(.95,int(match[1])/max(1,int(match[2]))*.95))
            emit((i+measured[0])/count,message)
        temporary=None
        try:
            reference=source;expected=(width,height);box=None
            if focus_mask:
                import tempfile
                from ttv.image.image_edit_operations import focused_reference
                crop,box=focused_reference(source,mask)
                temporary=tempfile.TemporaryDirectory(prefix='.ttv-focus-',dir=output.parent)
                assert Path(temporary.name).resolve().is_relative_to(output.parent.resolve())
                reference=Path(temporary.name)/'reference.png';crop.save(reference);expected=crop.size
                emit(i/count,f'Focused selected-area reference: {crop.width}x{crop.height}; return to original canvas {width}x{height}')
            cmd=command(identifier,reference,partial,prompt,negative,steps,guidance,seed+i,*expected,cpu_threads)
            _run(cmd,report,cancelled,timeout=14400,resource_report=True)
            if not partial.is_file():raise RuntimeError('Selected editing backend returned without an image')
            with Image.open(partial) as image:
                image.load()
                if image.size!=expected:raise RuntimeError('Editing backend returned unexpected dimensions')
                # sd.cpp can attach prompts/paths to PNGs. Save pixels only;
                # prompt JSON is explicitly opt-in in the desktop workflow.
                clean=image.convert('RGB');clean.info.clear();clean.save(partial,format='PNG')
            if box:
                from ttv.image.image_edit_operations import restore_focused_proposal
                restore_focused_proposal(source,partial,box,(width,height)).save(partial,format='PNG')
            if mask:
                from ttv.image.image_edit_operations import protected_composite
                protected,_=protected_composite(source,partial,mask,mask_blur);protected.save(partial,format='PNG')
            partial.replace(target)
            if save_metadata:
                target.with_suffix('.json').write_text(json.dumps(dict(model=identifier,seed=seed+i,
                    prompt=prompt,negative=negative,width=width,height=height,steps=steps,guidance=guidance,
                    runtime_revision=manifest()['runtime']['revision']),indent=2),encoding='utf-8')
            emit((i+1)/count,'Saved: '+str(target))
        finally:
            partial.unlink(missing_ok=True)
            if temporary:temporary.cleanup()
    try:record_runtime_validation(identifier,width,height,steps)
    except OSError:emit(1.,'Image saved; the read-only model library could not retain its execution badge')
