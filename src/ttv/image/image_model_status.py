"""Explain execution roles and evidence without equating installation to inference."""
from pathlib import Path
import json

REFERENCE_CPU={'dreamshaper-8','sd15-inpainting','instruct-pix2pix','sd-turbo',
               'epic-realism','absolute-reality','anime-mix','flux-klein-4b-q4'}


def role(item):
    family=item.get('family','')
    if item.get('kind')=='lora':return 'Conditioning / LoRA — needs a compatible base'
    if item.get('kind')!='image':return 'Chat / language model'
    if family in ('mage-flow-edit','longcat-image-edit','flux1-kontext','pix2pix','flux2-klein-4b'):
        return 'Instruction / reference editors'
    if family.endswith('inpaint'):return 'Masked inpainting models'
    return 'Conventional image-to-image / generation'


def status(item):
    if not item.get('installed'):return 'Not installed'
    identifier=item.get('id')
    if identifier in REFERENCE_CPU:return 'Installed · reference CPU verified'
    from ttv.image.instruction_edit_backend import IDS,model_dir
    if identifier in IDS:
        try:
            card=json.loads((model_dir(identifier)/'edit-model.json').read_text(encoding='utf-8'))
            if card.get('runtime_validation',{}).get('cpu_execution_verified'):
                return 'Installed · CPU execution verified'
        except (OSError,ValueError):pass
    return 'Installed · inference unverified'
