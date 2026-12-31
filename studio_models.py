"""CPU model installs with pinned revisions, size checks and verified downloads.

Model weights and runtime executables stay outside Git. Portable distributions
set TTV_ENGINE_ROOT; normal installations use the current user's AppData.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import urllib.request
import zipfile

GIB = 1024 ** 3
MODELS = {
    "flux-klein-4b-q4": dict(name="FLUX.2 Klein 4B Q4 · CPU generation/editing", kind="image",
        family="flux2-klein-4b", gib=4.83, repo="leejet/FLUX.2-klein-4B-GGUF",
        revision="3b1f5a9dc3abb32238b053aeb3d823c30afdacbd", license="Apache-2.0"),
    "flux-klein-base-4b-q4": dict(name="FLUX.2 Klein Base 4B Q4 · CPU detailed editing", kind="image",
        family="flux2-klein-4b", gib=4.83, repo="leejet/FLUX.2-klein-base-4B-GGUF",
        revision="d12671125306ca6b5f6db1b33ed4c80c8511a53f", license="Apache-2.0"),
    "coder-7b-unrestricted": dict(name="Qwen Coder 7B Q4 · uncensored coding",kind="chat",family="gguf",gib=4.37,
        repo="mradermacher/Qwen2.5-Coder-7B-Instruct-abliterated-GGUF",revision="5fcbd793067483708b79fb9847677cd7120cca61",
        file="Qwen2.5-Coder-7B-Instruct-abliterated.Q4_K_M.gguf",unrestricted=True,capabilities=["code"],priority=30),
    "coder-3b": dict(name="Qwen Coder 3B Q4 · fast coding",kind="chat",family="gguf",gib=1.8,
        repo="bartowski/Qwen2.5-Coder-3B-Instruct-GGUF",revision="7c137640ef0332dfedb229f2504c58d83ed4307a",
        file="Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf",capabilities=["code"],priority=20),
    "dolphin-3b": dict(name="Dolphin 3.0 3B Q4 · uncensored GGUF", kind="chat", family="gguf", gib=1.89,
        repo="bartowski/Dolphin3.0-Llama3.2-3B-GGUF", revision="ac6b1ee98e3864ebd5998216f800a07d74b166b5",
        file="Dolphin3.0-Llama3.2-3B-Q4_K_M.gguf", unrestricted=True,capabilities=["chat","roleplay"],priority=20),
    "dolphin-3b-q3": dict(name="Dolphin 3.0 3B Q3 · smaller GGUF", kind="chat", family="gguf", gib=1.57,
        repo="bartowski/Dolphin3.0-Llama3.2-3B-GGUF", revision="ac6b1ee98e3864ebd5998216f800a07d74b166b5",
        file="Dolphin3.0-Llama3.2-3B-Q3_K_M.gguf", unrestricted=True,capabilities=["chat","roleplay"],priority=10),
    "epic-realism": dict(name="epiCRealism · unfiltered SD 1.5", kind="image", family="sd15", gib=3.98,
        repo="emilianJR/epiCRealism", revision="6522cf856b8c8e14638a0aaa7bd89b1b098aed17", unrestricted=True),
    "dreamshaper-8": dict(name="DreamShaper 8", kind="image", family="sd15", gib=2.,
        repo="Lykon/dreamshaper-8", revision="a7e52b98680b1ba8ff7bce97c7f9f2e2e5337917"),
    "sd15-inpainting": dict(name="SD 1.5 Inpainting · masked edits / canvas expansion",kind="image",family="sd15-inpaint",gib=1.99,
        repo="stable-diffusion-v1-5/stable-diffusion-inpainting",revision="8a4288a76071f7280aedbdb3253bdb9e9d5d84bb",license="CreativeML OpenRAIL-M"),
    "instruct-pix2pix": dict(name="InstructPix2Pix · instruction image editing", kind="image", family="pix2pix", gib=2.,
        repo="timbrooks/instruct-pix2pix", revision="31519b5cb02a7fd89b906d88731cd4d6a7bbf88d"),
    "sd-turbo": dict(name="SD Turbo · fast 1–4 step generation", kind="image", family="sd2-turbo", gib=2.5,
        repo="stabilityai/sd-turbo", revision="b261bac6fd2cf515557d5d0707481eafa0485ec2"),
    "absolute-reality": dict(name="Absolute Reality 1.81 · photography", kind="image", family="sd15", gib=2.,
        repo="Lykon/absolute-reality-1.81", revision="569d201654dca1426f1e090fca3953acc7db2c30"),
    "anime-mix": dict(name="AAM AnyLoRA AnimeMix · illustration", kind="image", family="sd15", gib=4.,
        repo="Lykon/AAM_Anylora_AnimeMix", revision="2aac4e8fa7d29af5cb47818adb8134c96bdeae6f"),
    "qwen-05b": dict(name="Qwen 2.5 0.5B · fastest chat", kind="chat", family="gguf", gib=.46,
        repo="Qwen/Qwen2.5-0.5B-Instruct-GGUF", revision="9217f5db79a29953eb74d5343926648285ec7e67",
        file="qwen2.5-0.5b-instruct-q4_k_m.gguf"),
    "qwen-15b": dict(name="Qwen 2.5 1.5B · better personas", kind="chat", family="gguf", gib=1.05,
        repo="Qwen/Qwen2.5-1.5B-Instruct-GGUF", revision="91cad51170dc346986eccefdc2dd33a9da36ead9",
        file="qwen2.5-1.5b-instruct-q4_k_m.gguf"),
    "hyper-sd15": dict(name="Hyper SD 1.5 · 4-step LoRA", kind="lora", family="sd15", gib=.251,
        repo="ByteDance/Hyper-SD", revision="bc08d970a87c74c71209491d64e3525845698863",
        file="Hyper-SD15-4steps-lora.safetensors"),
}
from instruction_edit_backend import entries as instruction_edit_entries
MODELS.update(instruction_edit_entries())
from video_backend import manifest as temporal_manifest
_temporal=temporal_manifest()
MODELS[_temporal['id']]=dict(name=_temporal['name'],kind='video',family='animatediff',gib=_temporal['size']/GIB,
    repo=_temporal['repo'],revision=_temporal['revision'],file=_temporal['file'],license=_temporal['license'])
_qwen=json.loads((Path(getattr(__import__('sys'),'_MEIPASS',Path(__file__).resolve().parent))/'assets/model_manifests/qwen35-27b.json').read_text(encoding='utf-8'))
MODELS[_qwen['id']]=dict(name=_qwen['name'],kind='chat',family='gguf',gib=_qwen['size']/GIB,
    repo=_qwen['repo'],revision=_qwen['revision'],file=_qwen['file'],license=_qwen['license'],
    capabilities=['code','chat'],priority=10,hardware_status=_qwen['hardware_status'],verified_shards_required=True,source_sha256=_qwen['sha256'])
_uncensored=json.loads((Path(getattr(__import__('sys'),'_MEIPASS',Path(__file__).resolve().parent))/'assets/model_manifests/qwen35-27b-uncensored.json').read_text(encoding='utf-8'))
MODELS[_uncensored['id']]=dict(name=_uncensored['name'],kind='chat',family='gguf',gib=_uncensored['size']/GIB,
    repo=_uncensored['repo'],revision=_uncensored['revision'],file=_uncensored['file'],license=_uncensored['license'],unrestricted=True,
    capabilities=['code','chat'],priority=10,hardware_status=_uncensored['hardware_status'],verified_shards_required=True,source_sha256=_uncensored['sha256'])

LLAMA_TAG = "b13595"
LLAMA_SHA = "0694c67b00dde53f8db856474cae4b45ae7619bb25dbec16a10dabc540c98a7f"


def engines() -> Path:
    from optional_engines import engine_home
    return engine_home()


def model_path(identifier: str) -> Path:
    item = MODELS[identifier]
    if item['family']=='animatediff':
        from video_backend import home
        return home()/item['file']
    from instruction_edit_backend import IDS, model_dir as edit_model_dir
    if identifier in IDS:return edit_model_dir(identifier)
    if item["family"] == "flux2-klein-4b":
        from flux_backend import model_dir
        return model_dir(identifier)
    if identifier == "dreamshaper-8":
        return engines() / "image-studio/model"
    if item["kind"] == "chat":
        path = engines() / "gguf/models" / item["file"]
        if not path.exists():
            shards = sorted(path.parent.glob(path.stem + "-00001-of-*.gguf"))
            if shards:
                return shards[0]
        return path
    if item["kind"] == "lora":
        return engines() / "image-studio/lora" / item["file"]
    return engines() / "image-studio/models" / identifier


def installed(identifier: str) -> bool:
    if MODELS[identifier].get('verified_shards_required'):
        marker=engines()/'model-cards'/identifier/'native-shard-integrity.json'
        try:
            verification=json.loads(marker.read_text(encoding='utf-8'))
            if not verification.get('ok') or verification.get('source_sha256')!=MODELS[identifier]['source_sha256']:return False
        except (OSError,ValueError):return False
    if MODELS[identifier]['family']=='animatediff':
        from video_backend import installed as temporal_installed
        return temporal_installed()
    from instruction_edit_backend import IDS, installed as edit_installed
    if identifier in IDS:return edit_installed(identifier)
    if MODELS[identifier]["family"] == "flux2-klein-4b":
        from flux_backend import installed as flux_installed
        return flux_installed(identifier)
    p = model_path(identifier)
    if MODELS[identifier]["kind"] == "image":
        return ((p / "model_index.json").is_file() and
                any((p / "unet").glob("*.safetensors")) and
                any((p / "text_encoder").glob("*.safetensors")) and
                any((p / "vae").glob("*.safetensors")))
    if "-00001-of-" in p.name:
        import re
        match = re.fullmatch(r"(.+)-00001-of-(\d{5})\.gguf", p.name)
        if not match:
            return False
        count = int(match[2])
        return count > 0 and all((p.parent / f"{match[1]}-{index:05d}-of-{count:05d}.gguf").is_file() for index in range(1,count+1))
    return p.is_file() and p.stat().st_size > 1_000_000


def catalogue() -> list[dict]:
    return [dict(id=k, **v, installed=installed(k)) for k,v in MODELS.items()]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def json_url(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"TTV-model-manager"}), timeout=60) as r:
        return json.load(r)


def download(url, target, size=0, sha=None, progress=lambda *_:None, cancelled=lambda:False):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and (not size or target.stat().st_size == size) and (not sha or digest(target) == sha):
        return
    partial = target.with_name(target.name + ".download")
    start = partial.stat().st_size if partial.exists() else 0
    req = urllib.request.Request(url, headers={"User-Agent":"TTV-model-manager", **({"Range":f"bytes={start}-"} if start else {})})
    with urllib.request.urlopen(req, timeout=120) as response:
        if response.status != 206:
            start = 0
        total = size or start + int(response.headers.get("Content-Length",0))
        with partial.open("ab" if start else "wb") as output:
            done = start
            for block in iter(lambda: response.read(1024 * 1024), b""):
                if cancelled():
                    raise InterruptedError("Model download cancelled; retry resumes it")
                output.write(block)
                done += len(block)
                progress(done / max(1,total), f"{target.name}: {done / GIB:.2f}/{total / GIB:.2f} GiB")
    if size and partial.stat().st_size != size:
        raise RuntimeError("Incomplete model download; retry to resume")
    if sha and digest(partial) != sha:
        partial.unlink()
        raise RuntimeError("Model checksum did not match the publisher's manifest")
    partial.replace(target)


def install(identifier, progress=lambda *_:None, cancelled=lambda:False):
    item = MODELS[identifier]
    if item['family']=='animatediff':
        from video_backend import install as temporal_install
        return temporal_install(progress,cancelled)
    from instruction_edit_backend import IDS, install as install_edit
    if identifier in IDS:return install_edit(identifier,progress,cancelled)
    if item["family"] == "flux2-klein-4b":
        from flux_backend import install as install_flux
        return install_flux(identifier,progress,cancelled)
    if installed(identifier):
        progress(1.,item["name"]+" is already installed")
        return model_path(identifier)
    target = model_path(identifier)
    parent = target if item["kind"] == "image" else target.parent
    parent.mkdir(parents=True, exist_ok=True)
    data = json_url(f"https://huggingface.co/api/models/{item['repo']}/revision/{item['revision']}?blobs=true")
    files = data["siblings"]
    if item.get("file"):
        files = [f for f in files if f["rfilename"] == item["file"]]
    else:
        names = {f["rfilename"] for f in files}
        wanted = {"model_index.json", "README.md", "LICENSE", "LICENSE.md"}
        for folder,stem in (("unet","diffusion_pytorch_model"),("vae","diffusion_pytorch_model"),("text_encoder","model")):
            preferred = f"{folder}/{stem}.fp16.safetensors"
            wanted.add(preferred if preferred in names else f"{folder}/{stem}.safetensors")
        files = [f for f in files if f["rfilename"] in wanted or
                 (f["rfilename"].split("/")[0] in ("tokenizer","scheduler","unet","vae","text_encoder")
                  and f["rfilename"].endswith((".json",".txt")))]
    needed = sum(f.get("size",0) for f in files if not (target if item.get("file") else target/f["rfilename"]).exists())
    if shutil.disk_usage(parent).free < needed + 2 * GIB:
        raise RuntimeError(f"Free {(needed / GIB + 2):.1f} GiB on this drive before installing {item['name']}; 2 GiB is reserved for outputs.")
    for index,f in enumerate(files):
        path = target if item.get("file") else target / f["rfilename"]
        url = f"https://huggingface.co/{item['repo']}/resolve/{item['revision']}/{f['rfilename']}"
        if item["kind"]=="chat" and f.get("size",0)>=4*GIB:
            import tempfile
            # A raw large GGUF cannot be downloaded to FAT32. The distributed
            # portable build already contains shards; this is an optional install.
            scratch=Path.home()/"AppData/Local/Temp" if os.name=="nt" else Path(tempfile.gettempdir())
            scratch.mkdir(parents=True,exist_ok=True)
            source_sha=f.get('lfs',{}).get('sha256')
            staging=scratch/'ttv-gguf-downloads'/(source_sha[:16] if source_sha else identifier)
            staging.mkdir(parents=True,exist_ok=True);raw=staging/item['file'];partial=raw.with_name(raw.name+'.download')
            present=raw.stat().st_size if raw.is_file() else partial.stat().st_size if partial.is_file() else 0
            if shutil.disk_usage(scratch).free<max(0,f['size']-present)+GIB:
                raise OSError('Keep enough temporary local space for the remaining source download plus 1 GiB; partial download is preserved for resume')
            from edit_asset_lock import installation_slot
            with installation_slot(target.parent):
                download(url,raw,f["size"],f.get("lfs",{}).get("sha256"),progress,cancelled)
                install_chat_runtime(progress,cancelled)
                from model_library import split_gguf,verify_gguf_shards
                if not list(target.parent.glob(Path(item['file']).stem+'-00001-of-*.gguf')):
                    split_gguf(raw,target.parent,progress,cancelled)
                verification=verify_gguf_shards(raw,model_path(identifier),progress)
                card=engines()/'model-cards'/identifier;card.mkdir(parents=True,exist_ok=True)
                (card/'native-shard-integrity.json').write_text(json.dumps(dict(verification,source_sha256=source_sha,repo=item['repo'],revision=item['revision']),indent=2),encoding='utf-8')
                # Delete only our temporary source after tensor-level verification.
                raw.unlink()
            continue
        download(url,path,f.get("size",0),f.get("lfs",{}).get("sha256"),
                 lambda fraction,message:progress((index+fraction)/max(1,len(files)),message),cancelled)
    if not installed(identifier):
        raise RuntimeError("Model files are incomplete")
    if item["kind"] == "image":
        (target / ".ttv-model.json").write_text(json.dumps(dict(id=identifier,**item)),encoding="utf-8")
    progress(1.,item["name"] + " installed")
    install_model_card(identifier, cancelled)
    return target


def install_model_card(identifier, cancelled=lambda:False):
    """Keep publisher documentation separately, including for single-file GGUFs."""
    item = MODELS[identifier]
    root = engines() / "model-cards" / identifier
    root.mkdir(parents=True, exist_ok=True)
    data = json_url(f"https://huggingface.co/api/models/{item['repo']}/revision/{item['revision']}?blobs=true")
    records = []
    for entry in data["siblings"]:
        name = entry["rfilename"]
        # Repository text only; never repository code or arbitrary external links.
        if "/" in name or not (name.lower().startswith(("license", "licence", "notice", "use_policy", "acceptable_use")) or name.lower() == "readme.md"):
            continue
        if entry.get("size", 0) > 2 * 1024**2:
            continue
        path = root / name
        download(f"https://huggingface.co/{item['repo']}/resolve/{item['revision']}/{name}", path,
                 entry.get("size", 0), entry.get("lfs", {}).get("sha256"), cancelled=cancelled)
        records.append(dict(file=name, sha256=digest(path)))
    if identifier=='sd15-inpainting':
        # The model card links the base model's license instead of shipping a file.
        url='https://raw.githubusercontent.com/CompVis/stable-diffusion/21f890f9da3cfbeaba8e2ac3c425ee9e998d5229/LICENSE'
        path=root/'CreativeML-OpenRAIL-M-LICENSE.txt'
        download(url,path,14385,'be351ebe7ac01bcdbb018639aadcfd38f136b7dc3f2a3d4d3a24db51d1b210ef',cancelled=cancelled)
        records.append(dict(file=path.name,sha256=digest(path),source=url))
    if identifier in ("dolphin-3b","dolphin-3b-q3"):
        # The quantizer's repository links to its base license instead of shipping it.
        upstream=json_url("https://api.github.com/repos/meta-llama/llama-models/commits/main")["sha"]
        for name in ("LICENSE", "USE_POLICY.md"):
            path=root/("Llama-3.2-"+name)
            url=f"https://raw.githubusercontent.com/meta-llama/llama-models/{upstream}/models/llama3_2/{name}"
            download(url,path,cancelled=cancelled)
            records.append(dict(file=path.name,sha256=digest(path),source=url))
        (root/"Notice.txt").write_text("Built with Llama\nLlama 3.2 is licensed under the Llama 3.2 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.\n",encoding="utf-8")
    (root / "publisher.json").write_text(json.dumps(dict(id=identifier, repo=item["repo"], revision=item["revision"],
            source=f"https://huggingface.co/{item['repo']}/tree/{item['revision']}", card_data=data.get("cardData", {}), files=records), indent=2), encoding="utf-8")
    return root


def llama_server() -> Path:
    return engines() / "gguf/runtime/llama-server.exe"


def install_chat_runtime(progress=lambda *_:None,cancelled=lambda:False):
    if llama_server().is_file():
        return
    root = llama_server().parent
    root.mkdir(parents=True,exist_ok=True)
    package = root.parent / "llama-cpu.zip"
    download(f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}/llama-{LLAMA_TAG}-bin-win-cpu-x64.zip",
             package,27749718,LLAMA_SHA,progress,cancelled)
    with zipfile.ZipFile(package) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            destination = root / Path(info.filename).name
            if destination.suffix.lower() in (".exe",".dll",".txt",".md"):
                with archive.open(info) as source, destination.open("wb") as output:
                    shutil.copyfileobj(source,output)
    if not llama_server().is_file():
        raise RuntimeError("The CPU runtime did not contain llama-server.exe")
    package.unlink()


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("models",nargs="*")
    args=parser.parse_args()
    for name in args.models:
        install(name,lambda _,s:print(s,flush=True))
    if any(MODELS[n]["kind"] == "chat" for n in args.models):
        install_chat_runtime(lambda _,s:print(s,flush=True))
