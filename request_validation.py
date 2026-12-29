"""Deterministic image request checks; never rewrites user prompts."""
from pathlib import Path


def validate_image_request(*, prompt, mode, source=None, model=None, lora=None,
                           width=512, height=512, count=1, steps=20, ready=True,
                           flux=False, family=None, mask=None):
    findings=[]
    if not str(prompt).strip():findings.append('Enter an image prompt.')
    if mode not in {'generate','text','edit','masked','outpaint','unremember'}:findings.append('Choose a supported image workflow.')
    if mode in ('edit','masked','outpaint') and (not source or not Path(source).is_file()):
        findings.append('Choose an existing source image for editing.')
    if source and not Path(source).is_file():findings.append('The selected source image no longer exists.')
    if not ready:findings.append('Install the selected model and its CPU runtime in Models.')
    if model and not Path(model).is_dir():findings.append('The selected model folder is missing.')
    if lora and not Path(lora).is_file():findings.append('The selected LoRA file is missing.')
    if flux and lora:findings.append('SD 1.5 LoRAs do not match FLUX. Clear the adapter or choose its compatible base model.')
    if mode=='masked' and (not mask or not Path(mask).is_file()):findings.append('Choose an existing white/black edit mask.')
    native_edit=family in ('mage-flow-edit','longcat-image-edit','flux1-kontext')
    if mode=='masked' and ((flux and not native_edit) or family in ('pix2pix','sd2-turbo')):findings.append('Masked editing requires SD inpainting or an instruction editor with protected-region compositing.')
    if mode=='outpaint' and (flux or native_edit or family in ('pix2pix','sd2-turbo')):findings.append('Canvas-margin outpainting requires a compatible SD pipeline; instruction editors can use a camera-pullback edit.')
    if family=='sd15-inpaint' and mode not in ('masked','outpaint'):findings.append('This dedicated inpainting model requires masked editing or canvas expansion.')
    if family in {'sd2-turbo','pix2pix'} and lora:
        findings.append('This workflow does not support the selected SD 1.5 adapter; choose a compatible SD 1.5 base.')
    if flux and mode=='unremember':findings.append('FLUX denoising trace capture is not supported by this backend; select an SD pipeline for Unremembering.')
    if not 1<=int(count)<=6:findings.append('Choose a batch from 1 to 6 images.')
    if not 1<=int(steps)<=100:findings.append('Choose between 1 and 100 denoising steps.')
    multiple=16 if flux else 8
    if any(int(edge)<64 or int(edge)>1024 or int(edge)%multiple for edge in (width,height)):
        findings.append(f'Choose dimensions from 64 to 1024, each divisible by {multiple}.')
    if int(width)*int(height)>786432:
        findings.append('Reduce image area to at most 786,432 pixels for the reference CPU.')
    return list(dict.fromkeys(findings))
