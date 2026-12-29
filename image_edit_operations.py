"""Local protected-region editing and explicit prompt export helpers."""
import json
import math
from pathlib import Path
from PIL import Image,ImageFilter,ImageOps


def protected_composite(source,proposal,mask,blur=0):
    """Apply a source-conditioned proposal only within the user's edit region."""
    if not 0<=float(blur)<=32:raise ValueError('Mask feather must be 0–32 pixels')
    with Image.open(source) as image:original=ImageOps.exif_transpose(image).convert('RGB')
    with Image.open(proposal) as image:edited=image.convert('RGB')
    with Image.open(mask) as image:alpha=image.convert('L')
    if alpha.size!=original.size:raise ValueError('Edit mask must match the source image dimensions')
    original=original.resize(edited.size,Image.Resampling.LANCZOS)
    alpha=alpha.resize(edited.size,Image.Resampling.LANCZOS)
    if blur:alpha=alpha.filter(ImageFilter.GaussianBlur(float(blur)))
    result=Image.composite(edited,original,alpha);result.info.clear()
    return result,alpha


def export_prompt(path,prompt,negative='',parameters=None):
    """User-invoked JSON export, independent of generation metadata defaults."""
    path=Path(path)
    if path.suffix.lower()!='.json':raise ValueError('Save prompt exports as .json')
    if not str(prompt).strip():raise ValueError('Enter a prompt before saving it')
    path.parent.mkdir(parents=True,exist_ok=True)
    data=dict(schema=1,prompt=str(prompt),negative=str(negative),parameters=dict(parameters or {}))
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return path


def source_dimensions(source):
    """Keep source proportions, bounded by the documented CPU image-area limit."""
    with Image.open(source) as image:width,height=ImageOps.exif_transpose(image).size
    scale=min(1.,1024/max(width,height),math.sqrt(786432/(width*height)))
    width=max(64,int(width*scale)//16*16);height=max(64,int(height*scale)//16*16)
    if width*height>786432:raise ValueError('Matched image dimensions exceed CPU limits')
    return width,height
