"""Declared capabilities of the installed TTV image execution paths."""
import json
from pathlib import Path


def describe(identifier, folder=None):
    from ttv.models.studio_models import MODELS
    item=MODELS.get(identifier,{})
    family=item.get('family','sd15')
    from ttv.image.instruction_edit_backend import identify, manifest
    edit_id=identifier if identifier in manifest()['models'] else identify(folder)
    if edit_id:
        item=MODELS.get(edit_id,{})
        spec=manifest()['models'][edit_id];mage=edit_id=='mage-flow-edit-turbo-q6'
        return dict(id=edit_id,family=spec['family'],name=spec['name'],revision=item.get('revision','pinned acquisition manifest'),
            quantization={'mage-flow-edit':'Q6_K / Q4 VL encoder','longcat-image-edit':'Q4_K_M / Q3 VL encoder','flux1-kontext':'Q2_K / Q4 T5 encoder'}[spec['family']],
            backend='stable-diffusion.cpp CPU · experimental instruction editing',
            mask=True,outpaint=False,mask_method='Reference-conditioned proposal with protected-region compositing',lora=False,embeddings=False,text=False,edit=True,strength=False,image_guidance=False,
            steps=not mage,guidance=not mage,scheduler=False,step_min=4 if mage else 1,step_max=4 if mage else 60,
            native_edit=True,negative=spec['family']=='longcat-image-edit',previews=False)
    if folder and (Path(folder)/'flux-model.json').is_file():
        card=json.loads((Path(folder)/'flux-model.json').read_text(encoding='utf-8'))
        identifier=card['id'];family='flux2-klein-4b';item=MODELS.get(identifier,{})
    elif folder and (Path(folder)/'model_index.json').is_file():
        config=json.loads((Path(folder)/'model_index.json').read_text(encoding='utf-8'))
        if config.get('_class_name')=='StableDiffusionInstructPix2PixPipeline':family='pix2pix'
        elif config.get('_class_name')=='StableDiffusionInpaintPipeline':
            unet=Path(folder)/'unet/config.json'
            dimension=json.loads(unet.read_text(encoding='utf-8')).get('cross_attention_dim') if unet.is_file() else 768
            family='sd15-inpaint' if dimension==768 else 'unsupported'
        elif not item and (Path(folder)/'unet/config.json').is_file():
            dimension=json.loads((Path(folder)/'unet/config.json').read_text(encoding='utf-8')).get('cross_attention_dim')
            family='sd15' if dimension==768 else ('sd2' if dimension==1024 else 'unsupported')
    flux=family=='flux2-klein-4b';distilled=identifier=='flux-klein-4b-q4'
    return dict(id=identifier,family=family,name=item.get('name','Custom local pipeline'),
        revision=item.get('revision','local import; revision not recorded'),
        quantization='Q4_0 diffusion / Q4 encoder' if flux else 'float32 CPU execution',
        backend='stable-diffusion.cpp CPU' if flux else 'Diffusers / PyTorch CPU',
        mask=family in ('sd15','sd15-inpaint'),lora=family in ('sd15','sd15-inpaint'),embeddings=family in ('sd15','sd15-inpaint'),
        text=family!='sd15-inpaint',edit=family!='sd15-inpaint',
        strength=not flux and family!='pix2pix',image_guidance=family=='pix2pix',
        steps=not distilled,guidance=not flux,scheduler=not flux,
        step_min=8 if flux and not distilled else (1 if family=='sd2-turbo' else 4),
        step_max=30 if flux and not distilled else (4 if family=='sd2-turbo' else 60))
