"""Shared local backend for desktop and phone: bounded jobs and managed assets."""
from __future__ import annotations

import importlib
import json
import mimetypes
import os
from pathlib import Path
import queue
import re
import shutil
import threading
import time
import urllib.request
import uuid
from copy import deepcopy
from ttv.chat.persona_chat import PersonaLibrary

ASSET_ID=re.compile(r"^[a-f0-9]{32}$")
MEDIA={".png",".jpg",".jpeg",".webp",".bmp",".gif",".mp4",".mov",".webm",".wav",".mp3",".m4a",".flac",".ogg"}


class StudioService:
    def __init__(self,root,export_root=None):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.uploads=self.root/"uploads";self.outputs=self.root/"outputs"
        self.uploads.mkdir(exist_ok=True);self.outputs.mkdir(exist_ok=True)
        self.library=PersonaLibrary(self.root/"personas")
        self.assets={};self.jobs={};self.lock=threading.RLock();self.tasks=queue.Queue()
        self.stop_event=threading.Event();self.thread=None
        self.export_root=export_root
        try:self.assets=json.loads((self.root/"assets.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):pass
        # Recover earlier web-only exports into the visible output tree.
        for old_id,item in list(self.assets.items()):
            if item.get("output_kind") or not str(item.get("file","")).startswith("outputs"):continue
            path=(self.root/item["file"]).resolve()
            if path.parent==self.outputs.resolve() and path.is_file():
                migrated=self.register(path,**{k:v for k,v in item.items() if k not in ("id","file","name")})
                value=self.assets.pop(migrated["id"]);value["id"]=old_id;self.assets[old_id]=value
        if self.assets:
            (self.root/"assets.json").write_text(json.dumps(self.assets,ensure_ascii=False),encoding="utf-8")

    def _output_folder(self,kind):
        from ttv.core.output_paths import output_dir
        from ttv.voice.ttv_core import read_settings
        return output_dir(kind,self.export_root or read_settings().get("output_root"))

    def public_asset(self,identifier):
        item=self.assets[identifier]
        return {**{k:v for k,v in item.items() if k not in ("file","export_file")},"url":"/api/files/"+identifier}

    def register(self,path,**meta):
        path=Path(path).resolve()
        if not path.is_relative_to(self.root.resolve()):raise ValueError("Asset is outside the studio")
        identifier=uuid.uuid4().hex
        item={"id":identifier,"file":str(path.relative_to(self.root.resolve())),"name":path.name,**meta}
        if path.parent==self.outputs.resolve():
            category={"avatar":"video","voice":"voice","meme":"meme","gif":"gif","unremember":"gif"}.get(meta.get("kind"),"image")
            folder=self._output_folder(category)
            from datetime import datetime
            filename=f"TTV-{meta.get('kind','image')}-{datetime.now():%Y%m%d-%H%M%S}-{identifier[:8]}{path.suffix}"
            target=folder/filename
            if target.exists():raise FileExistsError(target)
            sidecar=path.with_suffix(".json")
            shutil.move(str(path),str(target))
            if sidecar.is_file() and sidecar!=path:shutil.move(str(sidecar),str(target.with_suffix(".json")))
            item.update(output_kind=category,export_file=filename,name=filename)
        with self.lock:
            self.assets[identifier]=item
            temp=self.root/"assets.partial"
            temp.write_text(json.dumps(self.assets,ensure_ascii=False),encoding="utf-8")
            temp.replace(self.root/"assets.json")
        return self.public_asset(identifier)

    def resolve(self,identifier):
        if not ASSET_ID.fullmatch(str(identifier)):raise ValueError("Invalid asset ID")
        with self.lock:item=self.assets.get(identifier)
        if not item:raise FileNotFoundError("Asset not found")
        if item.get("output_kind"):
            base=self._output_folder(item["output_kind"]).resolve()
            filename=item.get("export_file","")
            if Path(filename).name!=filename:raise FileNotFoundError("Invalid output name")
            path=(base/filename).resolve()
        else:
            base=self.root.resolve();path=(base/item["file"]).resolve()
        if not path.is_relative_to(base) or not path.is_file():raise FileNotFoundError("Asset not found")
        return path

    def upload(self,data,name):
        suffix=Path(name).suffix.lower()
        if suffix not in MEDIA:raise ValueError("Choose an image, audio recording, or video")
        if not data or len(data)>128*1024*1024:raise ValueError("Uploads must be 1 byte–128 MiB")
        path=self.uploads/(uuid.uuid4().hex+suffix)
        path.write_bytes(data)
        try:
            if suffix in {".png",".jpg",".jpeg",".webp",".bmp",".gif"}:
                from PIL import Image
                with Image.open(path) as image:
                    if image.width*image.height>60_000_000:raise ValueError("Image exceeds 60 million pixels")
                    image.verify()
        except Exception:
            path.unlink(missing_ok=True);raise
        return self.register(path,original_name=Path(name).name)

    def gallery(self):
        with self.lock:
            return [self.public_asset(k) for k,v in reversed(list(self.assets.items())) if v.get("output_kind") or v["file"].startswith("outputs")][:200]

    def import_file(self,path,progress=lambda *_:None,cancelled=lambda:False):
        """Desktop-only explicit selection; copy into managed media without an HTTP listener."""
        path=Path(path)
        if path.suffix.lower() not in MEDIA:raise ValueError("Choose an image, audio recording or video")
        if not path.is_file():raise FileNotFoundError(path)
        target=self.uploads/(uuid.uuid4().hex+path.suffix.lower())
        size=path.stat().st_size
        if shutil.disk_usage(self.root).free<size+128*1024**2:raise OSError("Insufficient space for the selected media")
        try:
            done=0
            with path.open("rb") as source,target.open("xb") as destination:
                for block in iter(lambda:source.read(4*1024**2),b""):
                    if cancelled():raise InterruptedError("Import cancelled")
                    destination.write(block);done+=len(block);progress(done/max(1,size),"Importing "+path.name)
            if path.suffix.lower() in {".png",".jpg",".jpeg",".bmp",".webp",".gif"}:
                from ttv.media.media_studio import open_image
                open_image(target)
            return self.register(target,original_name=path.name)
        except Exception:
            target.unlink(missing_ok=True);raise

    def templates(self):
        """Original layout templates generated locally; no third-party requests."""
        if hasattr(self,"_templates"):return list(self._templates.values())
        from PIL import Image,ImageDraw
        import io
        definitions=[("blank","Blank square",600,600,1),("two-panel","Two panels",600,600,2),
                     ("four-panel","Four panels",600,600,4),("portrait","Portrait poster",600,800,1),
                     ("comparison","Side-by-side comparison",800,500,3),("caption-bar","Caption strip",700,600,5)]
        self._templates={}
        for identifier,name,width,height,layout in definitions:
            image=Image.new("RGB",(width,height),"white");draw=ImageDraw.Draw(image)
            if layout==2:
                draw.rectangle((0,height//2,width,height),fill="#e5e8ed");draw.line((0,height//2,width,height//2),fill="#888888",width=3)
            elif layout==4:
                for x,y,color in ((0,0,"#eeeeee"),(width//2,0,"#dce8f2"),(0,height//2,"#f3e6db"),(width//2,height//2,"#e2ecdc")):
                    draw.rectangle((x,y,x+width//2,y+height//2),fill=color)
                draw.line((width//2,0,width//2,height),fill="#888888",width=3);draw.line((0,height//2,width,height//2),fill="#888888",width=3)
            elif layout==3:
                draw.rectangle((width//2,0,width,height),fill="#dce8f2");draw.line((width//2,0,width//2,height),fill="#888888",width=3)
            elif layout==5:draw.rectangle((0,height//5,width,height),fill="#e5e8ed")
            stream=io.BytesIO();image.save(stream,"PNG")
            asset=self.upload(stream.getvalue(),identifier+".png")
            self._templates[identifier]=dict(id=identifier,name=name,url=asset["url"],asset=asset)
        return list(self._templates.values())

    def template(self,identifier):
        self.templates()
        item=self._templates.get(str(identifier))
        if not item:raise ValueError("Choose a local template from the list")
        return item["asset"]

    def catalogue(self):
        import ttv.image.style_library as styles
        import ttv.models.studio_models as studio_models
        from ttv.voice.ttv_core import CATALOGUE, imported_voice_catalogue
        groups={k:[dict(name=i.name,suffix=i.suffix) for i in getattr(styles,k)] for k in
                ("ART_STYLES","MIX_STYLES","SHOT_TYPES","COLORS","EFFECTS","PHOTO_STYLES","CAMERAS","FILM_STOCKS","LIGHTING")}
        models=studio_models.catalogue()
        gguf=studio_models.engines()/"gguf/models"
        known={m.get("file") for m in models}
        if gguf.is_dir():
            for path in gguf.glob("*.gguf"):
                if "-of-" in path.stem:
                    import re
                    match=re.fullmatch(r"(.+)-00001-of-(\d{5})",path.stem)
                    if not match:continue
                    count=int(match[2])
                    if count<1 or any(not path.with_name(f"{match[1]}-{i:05d}-of-{count:05d}.gguf").is_file() for i in range(1,count+1)):continue
                    if any(studio_models.model_path(m["id"])==path for m in models if m["id"] in studio_models.MODELS and m["kind"]=="chat"):continue
                if path.name not in known:
                    from ttv.models.gguf_resources import model_files
                    try:files=model_files(path)
                    except (ValueError,OSError):continue
                    models.append(dict(id="gguf:"+path.name,name=path.stem,kind="chat",family="gguf",installed=True,gib=round(sum(p.stat().st_size for p in files)/2**30,2),shards=len(files),hardware_status='CPU/RAM suitability requires actual inference'))
        # Custom GGUF and Diffusers models stay inside a selected local model library;
        # remote requests use IDs and never arbitrary filesystem paths.
        custom=studio_models.engines()/"image-studio/models"
        if custom.is_dir():
            for path in custom.iterdir():
                if path.name not in studio_models.MODELS and (path/"model_index.json").is_file():
                    models.append(dict(id="custom:"+path.name,name=path.name,kind="image",family="sd15",installed=True,gib=0))
        from ttv.training.model_training import trained_models
        models.extend(trained_models(self.root))
        return dict(models=models,styles=groups,shapes=styles.SHAPES,
                    personas=self.library.list(),gallery=self.gallery(),
                    voices=[dict(id=v.key,name=v.name,engine=v.engine) for v in CATALOGUE+imported_voice_catalogue()],
                    free_gib=round(shutil.disk_usage(self.root).free/2**30,2),threads=os.cpu_count(),
                    chat_runtime=studio_models.llama_server().is_file())

    def submit(self,request):
        allowed={"image","persona","chat","meme","gif","install","voice","avatar","unremember"}
        if request.get("kind") not in allowed:raise ValueError("Unknown studio task")
        with self.lock:
            if sum(j["status"] in ("queued","running") for j in self.jobs.values())>=12:
                raise ValueError("The queue is full; wait for a task to finish")
            identifier=uuid.uuid4().hex
            self.jobs[identifier]=dict(id=identifier,kind=request["kind"],status="queued",progress=0.,message="Queued",result=None,cancel=False,created=time.time(),events=[],stream_text="")
            self.tasks.put((identifier,deepcopy(request)))
            if self.thread is None or not self.thread.is_alive():
                self.thread=threading.Thread(target=self._work,daemon=True,name="ttv-studio-jobs");self.thread.start()
            return dict(self.jobs[identifier])

    def job(self,identifier):
        with self.lock:
            if identifier not in self.jobs:raise FileNotFoundError("Job not found")
            return dict(self.jobs[identifier],events=list(self.jobs[identifier]['events']))

    def cancel(self,identifier):
        with self.lock:
            if identifier not in self.jobs:raise FileNotFoundError("Job not found")
            self.jobs[identifier]["cancel"]=True

    def close(self):
        self.stop_event.set()
        with self.lock:
            for job in self.jobs.values():job["cancel"]=True
        if self.thread is not None and self.thread is not threading.current_thread():
            self.thread.join(timeout=15)

    def _work(self):
        while not self.stop_event.is_set():
            try:identifier,request=self.tasks.get(timeout=.3)
            except queue.Empty:continue
            def cancelled():return self.stop_event.is_set() or self.jobs[identifier]["cancel"]
            def progress(fraction,message):
                with self.lock:
                    self.jobs[identifier].update(progress=max(0.,min(1.,float(fraction))),message=message)
                    self.jobs[identifier]["events"].append([time.time(),fraction,str(message)])
            def stream(chunk):
                with self.lock:self.jobs[identifier]["stream_text"]+=str(chunk)
            def reasoning(chunk):
                with self.lock:
                    job=self.jobs[identifier];job['stream_reasoning']=job.get('stream_reasoning','')+str(chunk)
            stream.reasoning=reasoning
            def memory_stream(kind,batch,chunk):
                with self.lock:
                    job=self.jobs[identifier]
                    job['memory_stream']=(job.get('memory_stream','')+f'\n[Memory batch {batch} {kind}] '+str(chunk))[-65536:]
            stream.memory=memory_stream
            try:
                if cancelled():raise InterruptedError("Cancelled")
                with self.lock:self.jobs[identifier].update(status="running",started=time.time())
                result=self._execute(identifier,request,progress,cancelled,stream)
                with self.lock:self.jobs[identifier].update(status="complete",progress=1.,message="Saved",result=result)
            except InterruptedError as error:
                partial=self._partial_images(identifier,request)
                with self.lock:self.jobs[identifier].update(status="cancelled",message=str(error),result=partial)
            except Exception as error:
                partial=self._partial_images(identifier,request)
                with self.lock:self.jobs[identifier].update(status="failed",message=f"{type(error).__name__}: {error}",result=partial)
            finally:self.tasks.task_done()

    def _partial_images(self,identifier,request):
        if request.get("kind")!="image":return None
        assets=[]
        for path in sorted(self.outputs.glob(identifier+"*.png")):
            if path.with_suffix(".json").is_file():assets.append(self.register(path,kind="image",prompt=request.get("prompt","")))
        return dict(assets=assets) if assets else None

    def _model(self,identifier):
        import ttv.models.studio_models as studio_models
        if identifier.startswith("custom:"):
            name=identifier.removeprefix("custom:")
            if not re.fullmatch(r"[A-Za-z0-9_. -]{1,100}",name):raise ValueError("Invalid model ID")
            path=studio_models.engines()/"image-studio/models"/name
        else:
            if identifier not in studio_models.MODELS or studio_models.MODELS[identifier]["kind"]!="image":raise ValueError("Choose an image model")
            path=studio_models.model_path(identifier)
        from ttv.image.flux_backend import is_flux_model
        if not (path/"model_index.json").is_file() and not is_flux_model(path):
            raise ValueError("Install the selected model first")
        return path

    def _execute(self,identifier,request,progress,cancelled,stream=None):
        kind=request["kind"]
        stem=self.outputs/identifier
        assets=[]
        if kind=="install":
            import ttv.models.studio_models as studio_models
            model=str(request["model"])
            studio_models.install(model,progress,cancelled)
            if studio_models.MODELS[model]["kind"]=="chat":studio_models.install_chat_runtime(progress,cancelled)
            return dict(models=studio_models.catalogue())
        if kind=="persona":
            context=str(request.get("context",""))
            asset=request.get("image","")
            if asset:
                path=self.resolve(asset)
                sidecar=path.with_suffix(".json")
                if sidecar.is_file():context=json.loads(sidecar.read_text(encoding="utf-8")).get("prompt",context)
            return self.library.generate(context,str(request.get("instructions","")),request.get("model","qwen-15b"),progress,cancelled,asset)
        if kind=="chat":
            return self.library.chat(request["persona"],str(request.get("text","")),request.get("model","qwen-15b"),progress,cancelled,request.get("role","user"),on_chunk=stream,continuation=bool(request.get('continuation',False)),on_reasoning=getattr(stream,'reasoning',None),on_memory=getattr(stream,'memory',None))
        if kind in ("image","unremember"):
            from ttv.image.image_engine import generate_image,unremember_image
            from ttv.image.style_library import compose,ART_STYLES
            selections=request.get("styles",{})
            prompt=compose(str(request.get("prompt","")),*[selections.get(k,"") for k in
                ("style","mix","shot","color","effect","photo","camera","film","light")])
            model=str(request.get("model","dreamshaper-8"))
            lora=None
            from ttv.models.studio_models import engines,model_path
            adapter=str(request.get("lora", ""))
            if adapter:
                if not model.startswith("custom:") and importlib.import_module('ttv.models.studio_models').MODELS.get(model,{}).get("family")!="sd15":
                    raise ValueError("SD 1.5 LoRAs need an SD 1.5 model, not an instruction editor or SD Turbo")
                if adapter=="lcm":lora=engines()/"image-studio/lora/lcm-sd15.safetensors"
                elif adapter=="hyper-sd15":lora=model_path(adapter)
                else:raise ValueError("Unknown adapter")
            chosen=next((s for s in ART_STYLES if s.name==selections.get("style")),None)
            photo=bool(chosen and "photo" in chosen.tags)
            shared=dict(source=self.resolve(request["source"]) if request.get("source") else None,
                        prompt=prompt,negative=str(request.get("negative","")),strength=float(request.get("strength",.6)),
                        steps=int(request.get("steps",20)),guidance=float(request.get("guidance",7)),seed=int(request.get("seed",-1)),
                        max_edge=int(request.get("edge",512)),progress=progress,cancelled=cancelled,
                        model_dir=self._model(model),lora=lora,lora_scale=float(request.get("lora_scale",1)),
                        width=int(request["width"]) if request.get("width") else None,height=int(request["height"]) if request.get("height") else None,
                        scheduler=request.get("scheduler","dpmpp2m"),photo=photo)
            if model=="sd-turbo":shared.update(guidance=1.,scheduler="euler",steps=max(4,shared["steps"]))
            from ttv.image.instruction_edit_backend import IDS,manifest
            if model in IDS:
                item=manifest()['models'][model];defaults=item.get('defaults',item.get('trial_defaults'))
                shared.update(steps=int(request.get('steps',defaults['steps'])),
                    guidance=float(request.get('guidance',defaults.get('guidance',defaults['cfg']))),scheduler='euler')
            if adapter in ("lcm","hyper-sd15"):shared.update(scheduler="lcm",guidance=1.5)
            if kind=="unremember":
                target=stem.with_suffix(".gif")
                unremember_image(**shared,gif=target,fps=int(request.get("fps",4)),method=request.get("method","capture"))
                assets.append(self.register(target,kind=kind))
            else:
                count=int(request.get("count",1));target=stem.with_suffix(".png")
                generate_image(**shared,output=target,count=count,image_guidance=float(request.get("image_guidance",1.5)),save_metadata=bool(request.get("save_metadata",False)),
                    preserve_subject=bool(request.get('preserve_subject',True)),cpu_threads=int(request['cpu_threads']) if request.get('cpu_threads') else None)
                for i in range(count):assets.append(self.register(target if i==0 else target.with_name(f"{target.stem}-{i+1:02d}.png"),kind=kind,prompt=prompt))
            return dict(assets=assets)
        if kind=="meme":
            from ttv.media.media_studio import render_meme
            settings=request.get("settings",{})
            target=stem.with_suffix(".jpg" if request.get("format")=="jpg" else ".png")
            render_meme(self.resolve(request["source"]),target,settings,self.resolve)
            assets.append(self.register(target,kind=kind))
        elif kind=="gif":
            from ttv.media.media_studio import render_gif
            target=stem.with_suffix(".gif")
            render_gif([self.resolve(s) for s in request.get("sources",[])],target,request.get("settings",{}),self.resolve,progress,cancelled)
            assets.append(self.register(target,kind=kind))
        elif kind=="voice":
            from ttv.voice.ttv_core import VOICE_BY_KEY,default_voice_directory,synthesize,export_audio,imported_voice_catalogue
            text=str(request.get("text",""))
            if not text.strip() or len(text)>500000:raise ValueError("Enter up to 500,000 characters of narration")
            selected=request.get("voice","bf_emma");target=stem.with_suffix(".wav")
            speed=float(request.get("speed",1))
            if not .5<=speed<=2:raise ValueError("Speech speed must be 0.5–2")
            if selected in ("chatterbox","openvoice"):
                from ttv.core.optional_engines import run_engine
                base=None
                if selected=="openvoice":
                    base=stem.with_name(stem.name+"-base.wav")
                    synthesize(VOICE_BY_KEY["bf_emma"],default_voice_directory(),text,speed,base,None,progress,cancelled)
                run_engine(selected,text,self.resolve(request["reference"]),target,speed,progress,cancelled,base_audio=base,
                           reference_start=float(request.get("reference_start",0)),reference_duration=float(request.get("reference_duration",15)))
            else:
                voices = {**VOICE_BY_KEY, **{v.key: v for v in imported_voice_catalogue()}}
                if selected not in voices:raise ValueError("Select an installed voice")
                synthesize(voices[selected],default_voice_directory(),text,speed,target,None,progress,cancelled)
            mp3=stem.with_suffix(".mp3");export_audio(target,mp3)
            assets=[self.register(target,kind=kind),self.register(mp3,kind=kind)]
        elif kind=="avatar":
            from ttv.media.avatar_studio import render_avatar
            target=stem.with_suffix(".mp4")
            render_avatar(self.resolve(request["image"]),self.resolve(request["audio"]),target,
                          style=request.get("style","still"),resolution=int(request.get("resolution",512)),
                          fps=int(request.get("fps",15)),progress=progress,cancelled=cancelled)
            assets.append(self.register(target,kind=kind))
        return dict(assets=assets)
