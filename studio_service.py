"""Shared local backend for desktop and phone: bounded jobs and managed assets."""
from __future__ import annotations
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
from persona_chat import PersonaLibrary

ASSET_ID=re.compile(r"^[a-f0-9]{32}$")
MEDIA={".png",".jpg",".jpeg",".webp",".bmp",".gif",".mp4",".mov",".webm",".wav",".mp3",".m4a",".flac",".ogg"}


class StudioService:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.uploads=self.root/"uploads";self.outputs=self.root/"outputs"
        self.uploads.mkdir(exist_ok=True);self.outputs.mkdir(exist_ok=True)
        self.library=PersonaLibrary(self.root/"personas")
        self.assets={};self.jobs={};self.lock=threading.RLock();self.tasks=queue.Queue()
        self.stop_event=threading.Event();self.thread=None
        try:self.assets=json.loads((self.root/"assets.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):pass

    def register(self,path,**meta):
        path=Path(path).resolve()
        if not path.is_relative_to(self.root.resolve()):raise ValueError("Asset is outside the studio")
        identifier=uuid.uuid4().hex
        with self.lock:
            self.assets[identifier]={"id":identifier,"file":str(path.relative_to(self.root.resolve())),"name":path.name,**meta}
            temp=self.root/"assets.partial"
            temp.write_text(json.dumps(self.assets,ensure_ascii=False),encoding="utf-8")
            temp.replace(self.root/"assets.json")
        return dict(self.assets[identifier],url="/api/files/"+identifier)

    def resolve(self,identifier):
        if not ASSET_ID.fullmatch(str(identifier)):raise ValueError("Invalid asset ID")
        with self.lock:item=self.assets.get(identifier)
        if not item:raise FileNotFoundError("Asset not found")
        path=(self.root/item["file"]).resolve()
        if not path.is_relative_to(self.root.resolve()) or not path.is_file():raise FileNotFoundError("Asset not found")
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
            return [dict(v,url="/api/files/"+k) for k,v in reversed(list(self.assets.items())) if v["file"].startswith("outputs")][:200]

    def templates(self):
        with urllib.request.urlopen("https://api.imgflip.com/get_memes",timeout=25) as response:
            result=json.load(response)
        items=[dict(id=m["id"],name=m["name"],url=m["url"]) for m in result["data"]["memes"][:60]
               if m["url"].startswith("https://i.imgflip.com/")]
        self._templates={m["id"]:m for m in items}
        return items

    def template(self,identifier):
        if not hasattr(self,"_templates"):self.templates()
        item=self._templates.get(str(identifier))
        if not item:raise ValueError("Choose a template from the list")
        with urllib.request.urlopen(item["url"],timeout=25) as response:data=response.read(16*1024*1024+1)
        if len(data)>16*1024*1024:raise ValueError("Template exceeds 16 MiB")
        return self.upload(data,str(identifier)+Path(item["url"]).suffix)

    def catalogue(self):
        import style_library as styles
        import studio_models
        from ttv_core import CATALOGUE, imported_voice_catalogue
        groups={k:[dict(name=i.name,suffix=i.suffix) for i in getattr(styles,k)] for k in
                ("ART_STYLES","MIX_STYLES","SHOT_TYPES","COLORS","EFFECTS","PHOTO_STYLES","CAMERAS","FILM_STOCKS","LIGHTING")}
        models=studio_models.catalogue()
        gguf=studio_models.engines()/"gguf/models"
        known={m.get("file") for m in models}
        if gguf.is_dir():
            for path in gguf.glob("*.gguf"):
                if path.name not in known:
                    models.append(dict(id="gguf:"+path.name,name=path.stem,kind="chat",family="gguf",installed=True,gib=round(path.stat().st_size/2**30,2)))
        # Custom GGUF and Diffusers models stay inside a selected local model library;
        # remote requests use IDs and never arbitrary filesystem paths.
        custom=studio_models.engines()/"image-studio/models"
        if custom.is_dir():
            for path in custom.iterdir():
                if path.name not in studio_models.MODELS and (path/"model_index.json").is_file():
                    models.append(dict(id="custom:"+path.name,name=path.name,kind="image",family="sd15",installed=True,gib=0))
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
            self.jobs[identifier]=dict(id=identifier,kind=request["kind"],status="queued",progress=0.,message="Queued",result=None,cancel=False)
            self.tasks.put((identifier,dict(request)))
            if self.thread is None or not self.thread.is_alive():
                self.thread=threading.Thread(target=self._work,daemon=True,name="ttv-studio-jobs");self.thread.start()
            return dict(self.jobs[identifier])

    def job(self,identifier):
        with self.lock:
            if identifier not in self.jobs:raise FileNotFoundError("Job not found")
            return dict(self.jobs[identifier])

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
                with self.lock:self.jobs[identifier].update(progress=max(0.,min(1.,float(fraction))),message=message)
            try:
                if cancelled():raise InterruptedError("Cancelled")
                with self.lock:self.jobs[identifier]["status"]="running"
                result=self._execute(identifier,request,progress,cancelled)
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
        import studio_models
        if identifier.startswith("custom:"):
            name=identifier.removeprefix("custom:")
            if not re.fullmatch(r"[A-Za-z0-9_. -]{1,100}",name):raise ValueError("Invalid model ID")
            path=studio_models.engines()/"image-studio/models"/name
        else:
            if identifier not in studio_models.MODELS or studio_models.MODELS[identifier]["kind"]!="image":raise ValueError("Choose an image model")
            path=studio_models.model_path(identifier)
        if not (path/"model_index.json").is_file():raise ValueError("Install the selected model first")
        return path

    def _execute(self,identifier,request,progress,cancelled):
        kind=request["kind"]
        stem=self.outputs/identifier
        assets=[]
        if kind=="install":
            import studio_models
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
            return self.library.chat(request["persona"],str(request.get("text","")),request.get("model","qwen-15b"),progress,cancelled,request.get("role","user"))
        if kind in ("image","unremember"):
            from image_engine import generate_image,unremember_image
            from style_library import compose,ART_STYLES
            selections=request.get("styles",{})
            prompt=compose(str(request.get("prompt","")),*[selections.get(k,"") for k in
                ("style","mix","shot","color","effect","photo","camera","film","light")])
            model=str(request.get("model","dreamshaper-8"))
            lora=None
            from studio_models import engines,model_path
            adapter=str(request.get("lora", ""))
            if adapter:
                if model!="dreamshaper-8" and not model.startswith("custom:"):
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
            if adapter in ("lcm","hyper-sd15"):shared.update(scheduler="lcm",guidance=1.5)
            if kind=="unremember":
                target=stem.with_suffix(".gif")
                unremember_image(**shared,gif=target,fps=int(request.get("fps",4)),method=request.get("method","capture"))
                assets.append(self.register(target,kind=kind))
            else:
                count=int(request.get("count",1));target=stem.with_suffix(".png")
                generate_image(**shared,output=target,count=count,image_guidance=float(request.get("image_guidance",1.5)))
                for i in range(count):assets.append(self.register(target if i==0 else target.with_name(f"{target.stem}-{i+1:02d}.png"),kind=kind,prompt=prompt))
            return dict(assets=assets)
        if kind=="meme":
            from media_studio import render_meme
            settings=request.get("settings",{})
            target=stem.with_suffix(".jpg" if request.get("format")=="jpg" else ".png")
            render_meme(self.resolve(request["source"]),target,settings,self.resolve)
            assets.append(self.register(target,kind=kind))
        elif kind=="gif":
            from media_studio import render_gif
            target=stem.with_suffix(".gif")
            render_gif([self.resolve(s) for s in request.get("sources",[])],target,request.get("settings",{}),self.resolve,progress,cancelled)
            assets.append(self.register(target,kind=kind))
        elif kind=="voice":
            from ttv_core import VOICE_BY_KEY,default_voice_directory,synthesize,export_audio,imported_voice_catalogue
            text=str(request.get("text",""))
            if not text.strip() or len(text)>500000:raise ValueError("Enter up to 500,000 characters of narration")
            selected=request.get("voice","bf_emma");target=stem.with_suffix(".wav")
            speed=float(request.get("speed",1))
            if not .5<=speed<=2:raise ValueError("Speech speed must be 0.5–2")
            if selected in ("chatterbox","openvoice"):
                from optional_engines import run_engine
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
            from avatar_studio import render_avatar
            target=stem.with_suffix(".mp4")
            render_avatar(self.resolve(request["image"]),self.resolve(request["audio"]),target,
                          style=request.get("style","still"),resolution=int(request.get("resolution",512)),
                          fps=int(request.get("fps",15)),progress=progress,cancelled=cancelled)
            assets.append(self.register(target,kind=kind))
        return dict(assets=assets)
