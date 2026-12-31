"""Create multipart USB archives and upload them to a draft GitHub release.

Credentials come from git's configured helper and are never printed or saved.
Only explicit public application components are archived, never user data.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPO = "bggg-gizmo/ttv"
PART_BYTES = 1750 * 1024 * 1024


class SplitWriter:
    """An unseekable ZIP sink: no intermediate file exceeds FAT32's limit."""
    def __init__(self, archive):
        self.archive=archive; self.parts=[]; self.stream=None; self.position=0; self.part_bytes=0
        self.digest=hashlib.sha256()
    def tell(self): return self.position
    def seek(self, *args): raise OSError("Multipart ZIP is streamed")
    def flush(self):
        if self.stream: self.stream.flush()
    def write(self, data):
        view=memoryview(data); count=len(data)
        while view:
            if self.stream is None or self.part_bytes==PART_BYTES:
                if self.stream: self.stream.close()
                target=self.archive.with_name(self.archive.name+f".part{len(self.parts)+1:02d}")
                self.parts.append(target); self.stream=target.open('wb'); self.part_bytes=0
            size=min(len(view),PART_BYTES-self.part_bytes); block=view[:size]
            self.stream.write(block); self.digest.update(block)
            self.position+=size; self.part_bytes+=size; view=view[size:]
        return count
    def close(self):
        if self.stream: self.stream.close(); self.stream=None


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4*1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare(root, name, sources, exclude=(), force=False):
    release = root / "release-files"
    release.mkdir(exist_ok=True)
    archive = release / (name+".zip")
    manifest_path = release / (name+".json")
    if force:
        if manifest_path.exists():
            old=json.loads(manifest_path.read_text())
            for part in old.get("parts",[]):
                previous=release/part["name"]
                if previous.parent==release and previous.name.startswith(name+".zip"):
                    previous.unlink(missing_ok=True)
            manifest_path.unlink()
        archive.unlink(missing_ok=True)
    if manifest_path.exists():
        cached=json.loads(manifest_path.read_text())
        if all((release/p['name']).is_file() and (release/p['name']).stat().st_size==p['bytes'] and sha(release/p['name'])==p['sha256'] for p in cached['parts']):
            print("Reused verified component",name,flush=True)
            return [*[release/p['name'] for p in cached['parts']],manifest_path]
    if not archive.exists():
        writer=SplitWriter(archive)
        try:
            with zipfile.ZipFile(writer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True, strict_timestamps=False) as zipped:
                for source in sources:
                    paths = sorted(source.rglob("*")) if source.is_dir() else [source]
                    for path in paths:
                        rel = path.relative_to(root)
                        if not path.is_file() or any(str(rel).replace("\\", "/").startswith(prefix) for prefix in exclude): continue
                        if any(p in {"__pycache__", "jobs", "logs", ".cache"} for p in rel.parts) or path.suffix in {".pyc", ".pyo"}: continue
                        if path.name.endswith((".copying", ".download", ".importing")): continue
                        zipped.write(path, str(rel).replace("\\", "/"))
        finally:
            writer.close()
        manifest = {"name":name, "archive":archive.name, "archive_sha256":writer.digest.hexdigest(),
                    "parts":[{"name":p.name,"bytes":p.stat().st_size,"sha256":sha(p)} for p in writer.parts]}
        manifest_path.write_text(json.dumps(manifest,indent=2))
        print("Prepared",name,writer.position,"bytes",len(writer.parts),"part(s)",flush=True)
        return [*writer.parts,manifest_path]
    parts = []
    if archive.stat().st_size > PART_BYTES:
        with archive.open("rb") as source:
            number = 1
            while True:
                first = source.read(min(4*1024*1024, PART_BYTES))
                if not first:
                    break
                target = archive.with_name(archive.name+f".part{number:02d}")
                with target.open("wb") as destination:
                    destination.write(first)
                    remaining = PART_BYTES-len(first)
                    while remaining:
                        block = source.read(min(4*1024*1024, remaining))
                        if not block:
                            break
                        destination.write(block)
                        remaining -= len(block)
                parts.append(target)
                number += 1
    else:
        parts.append(archive)
    manifest = {"name": name, "archive": archive.name, "archive_sha256": sha(archive),
                "parts": [{"name": p.name, "bytes": p.stat().st_size, "sha256": sha(p)} for p in parts]}
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print("Prepared", name, archive.stat().st_size, "bytes", len(parts), "part(s)", flush=True)
    return [*parts, manifest_path]


class Publisher:
    def __init__(self, root, commit):
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
        result = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True, env=env, check=True)
        credential = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        self.token = credential.get("password")
        if not self.token:
            raise RuntimeError("GitHub credential helper did not return a credential")
        self.state_path = root / "_build/release-state.json"
        self.state_path.parent.mkdir(exist_ok=True)
        if self.state_path.exists():
            self.release = json.loads(self.state_path.read_text())
        else:
            tag = "ttv-usb-cpu-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")
            self.release = self.api("POST", f"/repos/{REPO}/releases", {
                "tag_name": tag, "target_commitish": commit, "name": "TTV Text to Various · CPU USB edition", "draft": True,
                "body": "Portable Windows CPU application, embedded local backend, offline voice engines and model/runtime packs. Extract all components into the same folder with Restore-TTV.ps1. No system Python or CUDA required. Private phone access needs the owner's own Tailscale pairing. See the included verification report for actual baseline-PC checks; mobile-data access is owner-verified. GitHub Actions remain disabled."})
            self.state_path.write_text(json.dumps(self.release, indent=2))
        print("Draft release:", self.release["html_url"], flush=True)

    def api(self, method, path, data=None):
        request = urllib.request.Request("https://api.github.com"+path,
                    json.dumps(data).encode() if data is not None else None, method=method,
                    headers={"Authorization": "Bearer "+self.token, "Accept": "application/vnd.github+json", "Content-Type": "application/json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "TTV-portable-publisher"})
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                if response.status == 204:
                    return None
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"GitHub API HTTP {error.code}: "+error.read().decode(errors="replace")[:1200]) from None

    def upload(self, path):
        assets = self.api("GET", f"/repos/{REPO}/releases/{self.release['id']}/assets?per_page=100")
        existing = next((item for item in assets if item["name"] == path.name), None)
        if existing:
            if (existing["size"] == path.stat().st_size and existing.get("state") == "uploaded"
                    and existing.get("digest") == "sha256:"+sha(path)):
                print("Already uploaded", path.name, flush=True)
                return
            self.api("DELETE", f"/repos/{REPO}/releases/assets/{existing['id']}")
        size = path.stat().st_size
        for attempt in range(3):
            try:
                connection = http.client.HTTPSConnection("uploads.github.com", timeout=300, blocksize=1024*1024)
                with path.open("rb") as stream:
                    connection.request("POST", f"/repos/{REPO}/releases/{self.release['id']}/assets?name="+urllib.parse.quote(path.name), stream,
                      {"Authorization": "Bearer "+self.token, "Content-Type": "application/octet-stream", "Content-Length": str(size), "User-Agent": "TTV-portable-publisher"})
                    response = connection.getresponse()
                    payload = response.read()
                    if response.status != 201:
                        raise RuntimeError(f"Asset upload HTTP {response.status}: "+payload.decode(errors="replace")[:300])
                    item = json.loads(payload)
                    if item["size"] != size:
                        raise RuntimeError("Uploaded asset size mismatch")
                    remote = item.get("digest")
                    if remote and remote != "sha256:"+sha(path):
                        raise RuntimeError("Uploaded asset checksum mismatch")
                print("Uploaded", path.name, size, "bytes", flush=True)
                return
            except Exception as error:
                if attempt == 2:
                    raise
                print("Retrying upload:", path.name, type(error).__name__, flush=True)
                time.sleep(2)
            finally:
                connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--component", choices=("native", "image-backend", "avatar-backend", "gguf", "image-model", "model-cards", "application"), required=True)
    parser.add_argument("--model")
    parser.add_argument("--upload", action="store_true")
    parser.add_argument("--force", action="store_true", help="Rebuild a component after its source changed")
    args = parser.parse_args()
    root = args.root.resolve()
    exclude = ()
    if args.component == "native":
        sources = [root/"app/_internal"]
        exclude = ("app/_internal/webstudio", "app/_internal/image_worker.py", "app/_internal/ttv")
    elif args.component == "image-backend":
        sources = [root/"app/engines/image-studio/python", root/"app/engines/image-studio/.ready-v1"]
    elif args.component == "avatar-backend":
        sources = [root/"app/engines/sadtalker"]
    elif args.component == "gguf":
        sources = [root/"app/engines/gguf"]
    elif args.component == "model-cards":
        sources = [root/"app/engines/model-cards"]
    elif args.component == "image-model":
        if args.model == "dreamshaper-8":
            sources = [root/"app/engines/image-studio/model", root/"app/engines/image-studio/lora"]
        else:
            sources = [root/"app/engines/image-studio/models"/args.model]
    else:
        external = root/"app/_internal/ttv"
        if not external.is_dir():
            external = root/"app/_internal/image_worker.py"  # preserved pre-package distributions
        sources = [root/"app/BGGremlin-TTV.exe", root/"app/build-manifest.json", root/"app/_internal/webstudio", external, root/"Start-TTV.cmd", root/"Setup-Phone.cmd", root/"Install-TTV.ps1", root/"Uninstall-TTV.ps1", root/"READ-ME.txt", root/"installers", root/"android"]
    if any(not source.exists() for source in sources):
        raise FileNotFoundError("A component is not fully staged")
    name = "TTV-"+args.component+("-"+args.model if args.model else "")
    files = prepare(root, name, sources, exclude, args.force)
    if args.upload:
        publisher = Publisher(root, args.commit)
        for file in files:
            publisher.upload(file)
