"""Native and CLI installation of the same pinned, portable trainable base."""

from ttv.core.paths import resource_root
import hashlib,json,shutil,sys
from pathlib import Path
from ttv.core.acquisition import download, digest
from ttv.core.edit_asset_lock import installation_slot

def provision(root,progress=lambda *_:None,cancelled=lambda:False):
    source=resource_root()/'assets/model_manifests/training-base.json'
    manifest=json.loads(source.read_text(encoding='utf-8'));root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True)
    with installation_slot(root):
        required=sum(f['size'] for f in manifest['files'] if not (root/f['file']).exists())
        if shutil.disk_usage(root).free<required+2*1024**3:raise OSError('Keep 2 GiB free beyond the trainable base')
        checks={};total=sum(f['size'] for f in manifest['files']);finished=0
        for item in manifest['files']:
            target=(root/item['file']).resolve()
            if not target.is_relative_to(root) or item['size']>2**32-1:raise ValueError('Invalid or non-FAT32 file')
            download(f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{item['file']}",target,item['size'],item.get('sha256'),
                lambda fraction,message:progress((finished+fraction*item['size'])/total,message),cancelled)
            if item.get('git_blob'):
                data=target.read_bytes()
                if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=item['git_blob']:raise ValueError('Pinned source differs: '+item['file'])
            checks[item['file']]=digest(target);finished+=item['size']
        marker=dict(manifest,verified_assets=checks,training_verified=False)
        from ttv.agents.local_agents import atomic
        atomic(root/'base-model.json',marker);progress(1.,'Complete trainable base verified; no weight training claimed by installation')
        return marker
