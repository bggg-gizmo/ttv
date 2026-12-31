"""Stage a portable release using a previously verified PyInstaller runtime.

No user settings, references, chats, certificates or media are copied. This
retains the known working native DLLs and embedded voices, updates all project
modules, and converts the one-file archive into a directory distribution.
Run with the project's Python 3.11: --base old.exe --out destination [--engines source].
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
import marshal
import os
from pathlib import Path
import shutil
import struct
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.archive.writers import CArchiveWriter
from PyInstaller.utils.win32.winutils import compute_exe_pe_checksum
import pefile

ROOT = Path(__file__).resolve().parents[1]


def copy_tree(source, destination, *, verify_content=False):
    source, destination = Path(source), Path(destination)
    if not source.is_dir():
        raise FileNotFoundError(source)
    pending = []
    excluded = {"__pycache__", ".git", ".cache", "logs", "jobs", "scripts", "test", "tests", "idlelib", "turtledemo", "ensurepip", "include", "libs", "tcl"}
    for directory, folders, files in os.walk(source):
        folders[:] = [name for name in folders if name.lower() not in excluded]
        for filename in files:
            path = Path(directory) / filename
            if path.suffix in {".pyc", ".pyo"}:
                continue
            pending.append((path, destination / path.relative_to(source)))
    def copy(pair):
        path, target = pair
        if target.exists() and target.stat().st_size == path.stat().st_size:
            if not verify_content or hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256(path.read_bytes()).digest():return
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    print(f"Checking/copying {len(pending)} runtime/model files from {source.name}", flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for index, _ in enumerate(pool.map(copy, pending), 1):
            if index % 1000 == 0:
                print(f"Copied {index}/{len(pending)} files", flush=True)


def stage(base, out, engines=None, reuse_runtime=False):
    if sys.version_info[:2] != (3, 11):
        raise RuntimeError("The verified archive requires Python 3.11")
    out.mkdir(parents=True, exist_ok=True)
    internal = out / "_internal"
    internal.mkdir(exist_ok=True)
    reader = CArchiveReader(str(base))
    for index, (name, entry) in enumerate(reader.toc.items()):
        if reuse_runtime:
            break
        if entry[-1] not in ("b", "x"):
            continue
        relative = Path(name.replace("\\", "/"))
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Unsafe archive path")
        target = internal / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.stat().st_size != entry[2]:
            target.write_bytes(reader.extract(name))
        if index % 500 == 0:
            print(f"Extracting verified runtime {index}/{len(reader.toc)}", flush=True)

    pyz_name = next(k for k, v in reader.toc.items() if v[-1] == "z")
    original = reader.extract(pyz_name)
    offset = struct.unpack("!i", original[8:12])[0]
    toc = dict(marshal.loads(original[offset:]))
    pyz = bytearray(original[:offset])

    def module(name, path, package=False):
        code = compile(path.read_bytes(), name.replace(".", "/") + ".py", "exec", optimize=0)
        data = zlib.compress(marshal.dumps(code), 6)
        toc[name] = (int(package), len(pyz), len(data))
        pyz.extend(data)

    # Include stdlib modules newly reached by HTTP, TLS and asynchronous SSH.
    stdlib = Path(sys.base_prefix) / "Lib"
    for path in stdlib.rglob("*.py"):
        rel = path.relative_to(stdlib)
        if any(p in {"site-packages", "test", "tests", "idlelib", "turtledemo", "ensurepip", "venv"} for p in rel.parts):
            continue
        parts = list(rel.with_suffix("").parts)
        package = parts[-1] == "__init__"
        if package:
            parts.pop()
        module(".".join(parts), path, package)

    for path in ROOT.glob("*.py"):
        if path.stem != "main":
            module(path.stem, path)
    site = Path(sys.prefix) / "Lib/site-packages"
    for name in ("asyncssh", "cryptography", "cffi", "bcrypt", "pycparser", "pypdf"):
        folder = site / name
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(site)
            if path.suffix == ".py":
                parts = list(rel.with_suffix("").parts)
                package = parts[-1] == "__init__"
                if package:
                    parts.pop()
                module(".".join(parts), path, package)
            elif path.suffix not in {".pyc", ".pyo"}:
                target = internal / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
        try:
            dist = importlib.metadata.distribution(name)
            for item in dist.files or []:
                if ".dist-info" in str(item) and ".." not in item.parts:
                    target = internal / item
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dist.locate_file(item), target)
        except importlib.metadata.PackageNotFoundError:
            pass
    for path in site.glob("_cffi_backend*.pyd"):
        shutil.copy2(path, internal / path.name)
    for path in (Path(sys.base_prefix) / "DLLs").iterdir():
        if path.suffix in {".pyd", ".dll"} and not (internal / path.name).exists():
            shutil.copy2(path, internal / path.name)
    copy_tree(ROOT / "webstudio", internal / "webstudio")
    copy_tree(ROOT / "assets/model_manifests", internal / "assets/model_manifests",verify_content=True)
    copy_tree(ROOT / "assets/model_notices", internal / "assets/model_notices",verify_content=True)
    shutil.copy2(ROOT / "image_worker.py", internal / "image_worker.py")
    shutil.copy2(ROOT / "training_worker.py", internal / "training_worker.py")
    shutil.copy2(ROOT / "video_worker.py", internal / "video_worker.py")
    for name in ('browser_worker.py','harness_browser_hands.py','harness_browser_registry.py'):
        shutil.copy2(ROOT/name,internal/name)

    toc_offset = len(pyz)
    pyz.extend(marshal.dumps(list(toc.items())))
    struct.pack_into("!i", pyz, 8, toc_offset)
    archive_toc = [(0, 0, 0, 0, "o", "pyi-contents-directory _internal")]
    exe = out / "BGGremlin-TTV.exe"
    # Preserve application resources and the matching bootloader from the base.
    with base.open("rb") as src, exe.open("wb") as dst:
        dst.write(src.read(reader._start_offset))
        archive_start = dst.tell()
        for name, entry in reader.toc.items():
            kind = entry[-1]
            if kind not in {"s", "m", "M", "z"}:
                continue
            if name == "main":
                data = marshal.dumps(compile((ROOT / "main.py").read_bytes(), "main.py", "exec"))
            elif name == pyz_name:
                data = bytes(pyz)
            else:
                data = reader.extract(name)
            compressed = 0 if kind == "z" else 1
            packed = zlib.compress(data, 6) if compressed else data
            archive_toc.append((dst.tell()-archive_start, len(packed), len(data), compressed, kind, name))
            dst.write(packed)
        toc_offset = dst.tell()-archive_start
        table = CArchiveWriter._serialize_toc(archive_toc)
        dst.write(table)
        with base.open("rb") as src:
            src.seek(reader._end_offset-reader._COOKIE_LENGTH)
            cookie = list(struct.unpack(reader._COOKIE_FORMAT, src.read(reader._COOKIE_LENGTH)))
        cookie[1:4] = [toc_offset+len(table)+reader._COOKIE_LENGTH, toc_offset, len(table)]
        dst.write(struct.pack(reader._COOKIE_FORMAT, *cookie))
    with pefile.PE(str(exe), fast_load=True) as pe:
        checksum_offset = pe.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum")
    checksum = compute_exe_pe_checksum(str(exe))
    with exe.open("r+b") as stream:
        stream.seek(checksum_offset)
        stream.write(struct.pack("<I", checksum))
    print("Updated portable executable", exe, flush=True)

    if engines:
        portable = out / "engines"
        for name, version in (("image-studio", "3.11"), ("sadtalker", "3.8")):
            print("Copying portable CPU backend:", name, flush=True)
            target = portable / name
            target.mkdir(parents=True, exist_ok=True)
            python = engines / f"tools/python/cpython-{version}-windows-x86_64-none"
            copy_tree(python, target / "python")
            copy_tree(engines / name / "venv/Lib/site-packages", target / "python/Lib/site-packages")
            for item in (engines / name).iterdir():
                if item.name in {"venv", "jobs", "logs", "python", ".cache"}:
                    continue
                if item.is_dir():
                    copy_tree(item, target / item.name)
                elif item.is_file() and item.name.startswith(".ready"):
                    shutil.copy2(item, target / item.name)
            # Isolated and relocatable: never pick up this builder's Python paths.
            tag = version.replace(".", "")
            (target / "python" / f"python{tag}._pth").write_text(".\nLib\nLib/site-packages\nDLLs\nimport site\n")
        print("Copying local GGUF models and CPU backend", flush=True)
        copy_tree(engines / "gguf", portable / "gguf")
    manifest = {"format": "TTV portable directory", "python": "3.11", "cpu_only": True,
                "executable_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
                "modules_updated": sorted(p.stem for p in ROOT.glob("*.py")),
                "private_user_data_included": False, "verified": False}
    (out / "build-manifest.json").write_text(json.dumps(manifest, indent=2))
    print("STAGED. Run packaged verification before calling this a release.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--engines", type=Path)
    parser.add_argument("--reuse-runtime", action="store_true", help="Reuse a previously extracted native runtime; refresh code and external backends")
    args = parser.parse_args()
    stage(args.base.resolve(), args.out.resolve(), args.engines.resolve() if args.engines else None, args.reuse_runtime)
