"""Existing resumable HTTP acquisition primitives, independent of catalogues.

Relocated unchanged from studio_models; no new protocol or GGUF splitter.
"""
from pathlib import Path
import hashlib
import json
import urllib.request

GIB = 1024**3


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
