"""Desktop entry points for the same browser studios used by a paired phone."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import webbrowser
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,QFileDialog,QMessageBox


class SetupTask(QThread):
    done=Signal(str)
    failed=Signal(str)
    def __init__(self,action):
        super().__init__();self.action=action
    def run(self):
        try:self.done.emit(str(self.action()))
        except Exception as error:self.failed.emit(str(error))


class WebStudioPanel(QWidget):
    def __init__(self,owner):
        super().__init__(owner);self.owner=owner;self.task=None
        layout=QVBoxLayout(self);layout.setContentsMargins(26,24,26,24)
        title=QLabel("Text to Various · Web Studio");title.setObjectName("heading");layout.addWidget(title)
        note=QLabel("The desktop and your paired phone use the same local backend, models, jobs and outputs. Models run on this PC; your phone is the remote control.")
        note.setWordWrap(True);layout.addWidget(note)
        for name,page in (("Images · batches of 1–6","images"),("Image → persona → GGUF chat","personas"),
                          ("Meme maker","meme"),("GIF maker","gif"),("Voiceover · MP3 / WAV","voice"),
                          ("Narrated MP4 / Avatar","avatar"),("Models and downloads","models"),("Perchance online","online")):
            button=QPushButton(name);button.clicked.connect(lambda _,page=page:self.open(page));layout.addWidget(button)
        self.status=QLabel("Studios are off until opened. Each installation creates its own access settings.")
        self.status.setWordWrap(True);layout.addWidget(self.status)
        self.phrase=QLineEdit();self.phrase.setReadOnly(True);self.phrase.setPlaceholderText("First-run access phrase appears here once")
        layout.addWidget(self.phrase)
        copy=QPushButton("Copy access phrase");copy.clicked.connect(lambda:QGuiApplication.clipboard().setText(self.phrase.text()));layout.addWidget(copy)
        remote=QPushButton("Enable private phone link through Tailscale")
        remote.clicked.connect(self.remote);layout.addWidget(remote)
        settings=QPushButton("Existing Meshnet / phone settings…")
        settings.clicked.connect(owner._open_phone_access);layout.addWidget(settings)
        row=QHBoxLayout()
        gguf=QPushButton("Import local GGUF…");gguf.clicked.connect(self.import_gguf);row.addWidget(gguf)
        image=QPushButton("Import Diffusers model folder…");image.clicked.connect(self.import_image);row.addWidget(image)
        layout.addLayout(row);layout.addStretch()

    def ensure_local(self):
        if not self.owner.phone.has_passphrase:
            from phone_server import new_passphrase
            phrase=new_passphrase(20);self.owner.phone.set_passphrase(phrase);self.phrase.setText(phrase)
        ok,url=self.owner.phone.start_local()
        if not ok:raise RuntimeError(url)
        self.status.setText("Studio: "+url+" · enter your access phrase in the browser")
        self.owner._refresh_phone_status()
        return url

    def open(self,page="images",image=None):
        try:
            url=self.ensure_local()
            query=""
            if image:
                source=Path(image)
                service=self.owner.phone.door.service
                asset=service.upload(source.read_bytes(),source.name)
                query="?image="+asset["id"]
            webbrowser.open(url+"/#"+page+query)
        except Exception as error:QMessageBox.warning(self,"Studio",str(error))

    def run_setup(self,action):
        if self.task is not None:return
        self.task=SetupTask(action)
        self.task.done.connect(self.status.setText);self.task.failed.connect(lambda error:QMessageBox.warning(self,"Setup",error))
        self.task.finished.connect(self.release);self.task.start()

    def release(self):
        task,self.task=self.task,None
        if task:task.deleteLater()

    def remote(self):
        try:self.ensure_local()
        except Exception as error:QMessageBox.warning(self,"Phone access",str(error));return
        def enable():
            binary=shutil.which("tailscale")
            if not binary:
                candidate=Path(os.environ.get("ProgramFiles","C:/Program Files"))/"Tailscale/tailscale.exe"
                if candidate.is_file():binary=str(candidate)
            if not binary:
                raise RuntimeError("Install Tailscale from tailscale.com on this PC and your phone, sign both into your own account, then press this button again. No router ports are needed.")
            result=subprocess.run([binary,"status","--json"],capture_output=True,text=True,timeout=20,
                                  creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if result.returncode:raise RuntimeError("Open Tailscale and sign in on this PC first.")
            status=json.loads(result.stdout)
            dns=status.get("Self",{}).get("DNSName","").rstrip(".")
            if not dns:raise RuntimeError("Finish Tailscale sign-in on this PC first.")
            door=self.owner.phone.door
            if door.tls:raise RuntimeError("Turn the existing Meshnet phone door off, then open the Web Studio locally before enabling Tailscale.")
            serve=subprocess.run([binary,"serve","--bg",f"http://127.0.0.1:{door.port}"],capture_output=True,text=True,timeout=30,
                                  creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if serve.returncode:raise RuntimeError(serve.stderr.strip() or serve.stdout.strip() or "Allow HTTPS Serve in the Tailscale window, then retry.")
            url="https://"+dns
            self.owner.phone.update(phone_url=url)
            return "Private phone link: "+url+" · connect your phone to the same Tailscale account; enter your TTV phrase."
        self.run_setup(enable)

    def import_gguf(self):
        selected,_=QFileDialog.getOpenFileName(self,"Import GGUF","","GGUF models (*.gguf)")
        if not selected:return
        def install():
            from studio_models import engines
            source=Path(selected)
            with source.open("rb") as stream:
                if stream.read(4)!=b"GGUF":raise ValueError("This file is not GGUF")
            if source.stat().st_size>6*1024**3:raise ValueError("Choose a GGUF smaller than 6 GiB for the baseline CPU/RAM target")
            target=engines()/"gguf/models"/source.name
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():raise FileExistsError("A model with this filename is already installed")
            if shutil.disk_usage(target.parent).free<source.stat().st_size+2*1024**3:raise OSError("Free enough disk space for this model plus 2 GiB")
            shutil.copy2(source,target)
            return "GGUF imported. Refresh Models in the Web Studio."
        self.run_setup(install)

    def import_image(self):
        selected=QFileDialog.getExistingDirectory(self,"Import Diffusers model folder")
        if not selected:return
        def install():
            from studio_models import engines
            source=Path(selected)
            if not (source/"model_index.json").is_file():raise ValueError("Choose a Diffusers folder containing model_index.json")
            files=[p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in (".json",".txt",".safetensors")]
            size=sum(p.stat().st_size for p in files)
            target=engines()/"image-studio/models"/source.name
            if target.exists():raise FileExistsError("A model with this folder name is already installed")
            target.parent.mkdir(parents=True,exist_ok=True)
            if shutil.disk_usage(target.parent).free<size+2*1024**3:raise OSError("Free enough space for this model plus 2 GiB")
            for path in files:
                destination=target/path.relative_to(source);destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,destination)
            return "Image model imported. Refresh Models in the Web Studio."
        self.run_setup(install)
