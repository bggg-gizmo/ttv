"""Provision pinned image-edit candidates; this does not certify inference quality.

Use --plan first. Weights go directly to the chosen portable destination, with
resumable downloads and publisher SHA-256 verification, without a second cache.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.core.acquisition import download, digest

FAT32_MAX = 2**32 - 1
GIB = 1024**3
MANIFEST = PROJECT / "assets/model_manifests/image-edit-candidates.json"


def destination(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or path == root.resolve():
        raise ValueError("Model destination must stay inside the selected root")
    return path


def select(manifest, identifiers):
    keys = []
    for identifier in identifiers:
        if identifier not in manifest["models"]:
            raise ValueError("Unknown edit candidate: " + identifier)
        for key in manifest["models"][identifier]["components"]:
            if key not in keys:
                keys.append(key)
    for key in keys:
        item = manifest["components"][key]
        if not 0 < item["size"] <= FAT32_MAX:
            raise ValueError("Component exceeds FAT32: " + key)
        if len(item["sha256"]) != 64 or len(item["revision"]) != 40:
            raise ValueError("Component has no complete publisher pin: " + key)
    return keys


def blob_sha(content):
    return hashlib.sha1(b"blob " + str(len(content)).encode() + b"\0" + content,
                        usedforsecurity=False).hexdigest()


def provision(root, identifiers, *, plan=False):
    if plan:return _provision(root,identifiers,plan=True)
    from ttv.core.edit_asset_lock import installation_slot
    with installation_slot(root):return _provision(root,identifiers)


def _provision(root, identifiers, *, plan=False):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    keys = select(manifest, identifiers)
    paths = {key: destination(root, manifest["components"][key]["local_file"]) for key in keys}
    needed = 0
    for key, path in paths.items():
        item = manifest["components"][key]
        if path.exists():
            if not path.is_file() or path.stat().st_size != item["size"]:
                raise FileExistsError("Existing asset has unexpected size; preserved: " + str(path))
            if not plan and digest(path) != item["sha256"]:
                raise ValueError("Existing asset failed its hash check; preserved: " + str(path))
        else:
            partial = path.with_name(path.name + ".download")
            resumed = partial.stat().st_size if partial.exists() else 0
            if resumed > item["size"]:
                raise ValueError("Oversized partial download; preserved: " + str(partial))
            needed += item["size"] - resumed
    ancestor = root.resolve()
    while not ancestor.exists():
        ancestor = ancestor.parent
    free = shutil.disk_usage(ancestor).free
    result = dict(models=identifiers, unique_components=len(keys),
                  complete_stack_bytes=sum(manifest["components"][k]["size"] for k in keys),
                  remaining_download_bytes=needed, free_bytes=free, output_reserve_bytes=2*GIB,
                  weights_verified=False, inference_verified=False, packaged_verified=False)
    print(json.dumps(result, indent=2), flush=True)
    if free < needed + 2*GIB:
        raise OSError("Insufficient space for models plus the 2 GiB output reserve")
    if plan:
        return result
    root.mkdir(parents=True, exist_ok=True)
    for index, key in enumerate(keys, 1):
        item = manifest["components"][key]
        path = paths[key]
        last = [0.0]
        def report(fraction, message):
            now = time.monotonic()
            if now - last[0] >= 10 or fraction >= 1:
                print(f"[{index}/{len(keys)}] {fraction:.0%} {message}", flush=True)
                last[0] = now
        url = f"https://huggingface.co/{item['repo']}/resolve/{item['revision']}/{item['file']}"
        download(url, path, item["size"], item["sha256"], report)
        print("SHA-256 verified: " + key, flush=True)
    repos = {manifest["components"][key]["repo"] for key in keys}
    # Preserve original publisher provenance for the byte-identical public VAE.
    if "flux1-vae" in keys:
        repos.add("black-forest-labs/FLUX.1-schnell")
    if "longcat-edit-q4" in keys:
        repos.add("meituan-longcat/LongCat-Image-Edit")
    docs = []
    for source in manifest["sources"]:
        if source["repo"] not in repos:
            continue
        for entry in source["docs"]:
            path = destination(root, "model-cards/" + source["repo"].replace("/", "--") + "/" + entry["file"])
            if path.exists() and blob_sha(path.read_bytes()) != entry["git_blob"]:
                raise ValueError("Existing model card differs from pinned source; preserved: " + str(path))
            url = f"https://huggingface.co/{source['repo']}/resolve/{source['revision']}/{entry['file']}"
            download(url, path, entry["size"])
            if blob_sha(path.read_bytes()) != entry["git_blob"]:
                raise ValueError("Model card does not match its pinned Git blob")
            docs.append(dict(repo=source["repo"], file=entry["file"], sha256=digest(path)))
    result.update(weights_verified=True, license_review_required=True,
                  manifest_sha256=digest(MANIFEST), documentation=docs,
                  components={k: manifest["components"][k] for k in keys},
                  runtime=manifest["runtime"])
    from ttv.image.instruction_edit_backend import register_assets,retain_notices
    for identifier in identifiers:
        retain_notices(identifier,asset_root=root)
        register_assets(identifier,verify=False,asset_root=root)
    # A receipt certifies asset integrity only. No ready-model UI entry is added.
    receipt = root / "MODEL-ASSETS.json"
    temporary = receipt.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    temporary.replace(receipt)
    print("Candidate assets verified. Native wiring, license review, CPU/RAM and output tests remain.", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="Portable image-studio/edit-models destination")
    parser.add_argument("--models", nargs="+", default=["mage-flow-edit-turbo-q6",
                        "longcat-image-edit-q4", "flux1-kontext-dev-q2"])
    parser.add_argument("--plan", action="store_true", help="Check pins, FAT32 and storage without downloading")
    args = parser.parse_args()
    provision(args.root, args.models, plan=args.plan)


if __name__ == "__main__":
    main()
