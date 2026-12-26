"""Meme composition and video/image GIF export, using local Pillow and FFmpeg."""
from __future__ import annotations
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time
from PIL import Image, ImageDraw, ImageFont, ImageOps


def open_image(path,alpha=False):
    with Image.open(path) as im:
        if im.width*im.height>60_000_000:raise ValueError("Image exceeds 60 million pixels")
        return ImageOps.exif_transpose(im).convert("RGBA" if alpha else "RGB")


def font(name,size):
    windows=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    options={"impact":[windows/"impact.ttf","DejaVuSans-Bold.ttf"],
             "arial":[windows/"arial.ttf","DejaVuSans.ttf"],
             "serif":[windows/"timesbd.ttf","DejaVuSerif-Bold.ttf"]}
    for path in options.get(name,options["impact"]):
        try:return ImageFont.truetype(str(path),max(8,min(200,int(size))))
        except OSError:pass
    return ImageFont.load_default(size=max(8,min(200,int(size))))


def edit_frame(image,settings,resolve=None,at=0.):
    image=image.copy()
    crop=settings.get("crop")
    if crop:
        x,y,w,h=[float(crop.get(k,d)) for k,d in (("x",0),("y",0),("w",1),("h",1))]
        if not (0<=x<1 and 0<=y<1 and 0<w<=1 and 0<h<=1 and x+w<=1.001 and y+h<=1.001):
            raise ValueError("Invalid crop rectangle")
        image=image.crop((round(x*image.width),round(y*image.height),round((x+w)*image.width),round((y+h)*image.height)))
    if settings.get("flip"):image=ImageOps.mirror(image)
    if settings.get("flip_vertical"):image=ImageOps.flip(image)
    rotation=int(settings.get("rotate",0))
    if rotation not in (0,90,180,270):raise ValueError("Rotation must be 0, 90, 180 or 270")
    if rotation:image=image.rotate(-rotation,expand=True)
    if settings.get("grayscale"):image=ImageOps.grayscale(image).convert("RGB")
    width=int(settings.get("width") or image.width)
    if not 64<=width<=2000:raise ValueError("Width must be 64–2000 pixels")
    height=max(1,round(image.height*width/image.width))
    if width*height>4_000_000:raise ValueError("Output exceeds four million pixels")
    image=image.resize((width,height),Image.Resampling.LANCZOS).convert("RGBA")
    for layer in settings.get("images",[])[:20]:
        if not resolve:continue
        overlay=open_image(resolve(layer["asset"]),alpha=True)
        w=max(1,round(float(layer.get("w",.25))*width));h=max(1,round(float(layer.get("h",.25))*height))
        overlay=ImageOps.contain(overlay,(w,h))
        image.alpha_composite(overlay,(round(float(layer.get("x",0))*width),round(float(layer.get("y",0))*height)))
    draw=ImageDraw.Draw(image)
    for layer in settings.get("texts",[])[:30]:
        if not float(layer.get("start",0))<=at<=float(layer.get("end",1e9)):continue
        text=str(layer.get("text",""))[:2000]
        if layer.get("uppercase",True):text=text.upper()
        face=font(layer.get("font","impact"),float(layer.get("size",48))*width/600)
        max_width=max(20,int(float(layer.get("w",.94))*width))
        lines=[]
        for paragraph in text.split("\n"):
            line=""
            for word in paragraph.split():
                candidate=(line+" "+word).strip()
                if draw.textlength(candidate,font=face)>max_width and line:lines.append(line);line=word
                else:line=candidate
            lines.append(line)
        content="\n".join(lines)
        x=float(layer.get("x",.5))*width;y=float(layer.get("y",.05))*height
        spacing=max(0,min(80,int(layer.get("spacing",4))))
        align=layer.get("align","center")
        if align not in ("left","center","right"):align="center"
        bbox=draw.multiline_textbbox((0,0),content,font=face,spacing=spacing,stroke_width=0)
        if layer.get("anchor")=="bottom":y-=bbox[3]-bbox[1]+8
        try:
            left=x-max_width/2
            text_x=left if align=="left" else left+max_width-(bbox[2]-bbox[0]) if align=="right" else x-(bbox[2]-bbox[0])/2
            draw.multiline_text((text_x,y),content,font=face,align=align,spacing=spacing,
                     fill=layer.get("color","white"),stroke_width=max(0,min(12,int(layer.get("stroke",3)))),
                     stroke_fill=layer.get("outline","black"))
        except ValueError as error:raise ValueError("Choose valid text/outline colours") from error
    for stroke in settings.get("drawings",[])[:500]:
        points=[(float(p[0])*width,float(p[1])*height) for p in stroke.get("points",[])[:2000]]
        if len(points)>1:draw.line(points,fill=stroke.get("color","red"),width=max(1,min(40,int(stroke.get("size",4)))),joint="curve")
    return image.convert("RGB")


def render_meme(source,output,settings,resolve=None):
    output=Path(output)
    if output.exists():raise FileExistsError("Output already exists")
    result=edit_frame(open_image(source),settings,resolve)
    partial=output.with_name(output.name+".partial")
    try:
        result.save(partial,format="JPEG" if output.suffix.lower() in (".jpg",".jpeg") else "PNG",quality=95)
        partial.replace(output)
    finally:partial.unlink(missing_ok=True)
    return output


def render_gif(sources,output,settings,resolve=None,progress=lambda *_:None,cancelled=lambda:False):
    output=Path(output)
    if output.exists():raise FileExistsError("Output already exists")
    width=int(settings.get("width",480))
    fps=int(settings.get("fps",12));speed=float(settings.get("speed",1));loops=int(settings.get("loop",0))
    if not 64<=width<=960 or not 1<=fps<=30 or not .1<=speed<=4 or not 0<=loops<=65535:
        raise ValueError("GIF settings are outside the supported range")
    frames=[];durations=[]
    with tempfile.TemporaryDirectory(prefix="ttv-gif-",dir=output.parent) as temporary:
        root=Path(temporary)
        if settings.get("source_mode")=="video":
            if len(sources)!=1:raise ValueError("Choose one video")
            start=float(settings.get("start",0));end=float(settings.get("end",5))
            if not 0<=start<end or end-start>120:raise ValueError("Select up to 120 seconds of video")
            import imageio_ffmpeg
            command=[imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-nostdin","-y",
                     "-ss",str(start),"-i",str(sources[0]),"-t",str(end-start),"-an",
                     "-vf",f"fps={fps},scale={width}:-2:flags=lanczos","-frames:v","600",str(root/"frame-%05d.png")]
            log=root/"ffmpeg.log"
            with log.open("wb") as handle:
                process=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=handle,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                try:
                    while process.poll() is None:
                        if cancelled():raise InterruptedError("GIF cancelled")
                        time.sleep(.1)
                    if process.returncode:raise ValueError("Video decode failed: "+log.read_text(errors="replace")[-1000:])
                finally:
                    if process.poll() is None:process.kill();process.wait(timeout=10)
            sources=sorted(root.glob("frame-*.png"))
            delays=[1000/fps]*len(sources)
        else:
            if not 2<=len(sources)<=120:raise ValueError("Choose 2–120 images")
            delays=settings.get("delays") or [int(settings.get("delay",200))]*len(sources)
            if len(delays)!=len(sources):raise ValueError("Each image needs a frame duration")
        if not sources:raise ValueError("No frames could be decoded")
        for index,(source,delay) in enumerate(zip(sources,delays)):
            if cancelled():raise InterruptedError("GIF cancelled")
            frame=edit_frame(open_image(source),dict(settings,width=width),resolve,at=sum(durations)/1000.)
            if frame.width*frame.height>1_000_000:raise ValueError("GIF frame exceeds one million pixels")
            if frames:frame=ImageOps.pad(frame,frames[0].size,color=settings.get("background","black"))
            if frame.width*frame.height*len(sources)>150_000_000:
                raise ValueError("Reduce GIF width or frame count to keep CPU memory below the baseline limit")
            frames.append(frame)
            durations.append(max(20,min(10000,round(float(delay)/speed/10)*10)))
            progress(.1+.8*(index+1)/len(sources),f"Preparing GIF frame {index+1}/{len(sources)}")
        dither=Image.Dither.FLOYDSTEINBERG if settings.get("dither",True) else Image.Dither.NONE
        if settings.get("global_palette",True):
            mosaic=Image.new("RGB",(8*64,math.ceil(len(frames)/8)*64))
            for index,frame in enumerate(frames):mosaic.paste(ImageOps.fit(frame,(64,64)),((index%8)*64,(index//8)*64))
            palette=mosaic.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
            frames=[frame.quantize(palette=palette,dither=dither) for frame in frames]
        else:frames=[frame.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=dither) for frame in frames]
        if settings.get("reverse"):frames.reverse();durations.reverse()
        if settings.get("pingpong") and len(frames)>2:
            frames+=frames[-2:0:-1];durations+=durations[-2:0:-1]
        partial=output.with_name(output.name+".partial")
        try:
            frames[0].save(partial,format="GIF",save_all=True,append_images=frames[1:],duration=durations,
                           loop=loops,optimize=False,disposal=2)
            if cancelled():raise InterruptedError("GIF cancelled")
            partial.replace(output)
        finally:partial.unlink(missing_ok=True)
    progress(1.,"GIF saved")
    return output
