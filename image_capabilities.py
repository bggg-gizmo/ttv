"""Declared capabilities of the installed TTV image execution paths."""
import json
from pathlib import Path


def describe(identifier, folder=None):
    from studio_models import MODELS
    item=MODELS.get(identifier,{})
    family=item.get('family','sd15')
    if folder and (Path(folder)/'flux-model.json').is_file():
        card=json.loads((Path(folder)/'flux-model.json').read_text(encoding='utf-8'))
        identifier=card['id'];family='flux2-klein-4b';item=MODELS.get(identifier,{})
    elif folder and (Path(folder)/'model_index.json').is_file():
        config=json.loads((Path(folder)/'model_index.json').read_text(encoding='utf-8'))
        if config.get('_class_name')=='StableDiffusionInstructPix2PixPipeline':family='pix2pix'
        elif not item and (Path(folder)/'unet/config.json').is_file():
            dimension=json.loads((Path(folder)/'unet/config.json').read_text(encoding='utf-8')).get('cross_attention_dim')
            family='sd15' if dimension==768 else ('sd2' if dimension==1024 else 'unsupported')
    flux=family=='flux2-klein-4b';distilled=identifier=='flux-klein-4b-q4'
    return dict(id=identifier,family=family,name=item.get('name','Custom local pipeline'),
        revision=item.get('revision','local import; revision not recorded'),
        quantization='Q4_0 diffusion / Q4 encoder' if flux else 'float32 CPU execution',
        backend='stable-diffusion.cpp CPU' if flux else 'Diffusers / PyTorch CPU',
        mask=family=='sd15',lora=family=='sd15',embeddings=family=='sd15',
        strength=not flux and family!='pix2pix',image_guidance=family=='pix2pix',
        steps=not distilled,guidance=not flux,scheduler=not flux,
        step_min=8 if flux and not distilled else (1 if family=='sd2-turbo' else 4),
        step_max=30 if flux and not distilled else (4 if family=='sd2-turbo' else 60))
