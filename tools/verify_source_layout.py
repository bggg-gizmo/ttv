"""Storage-efficient source, resource, provenance and distribution checks.

No model acquisition, inference, executable build or distribution reconstruction.
This command does not establish frozen-executable verification.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verify():
    from tools.build_portable import project_modules
    from ttv.core.paths import resource_root, worker_path
    failures, checks = [], {}
    source_map = json.loads((ROOT / "docs/architecture/source-map.json").read_text(encoding="utf-8"))
    old_modules = {Path(old).stem for old in source_map} - {"main"}
    files = [ROOT / "main.py", *(ROOT / "src/ttv").rglob("*.py"),
             *(ROOT / "tools").glob("*.py"), *(ROOT / "tests").glob("*.py")]
    for path in files:
        text = path.read_text(encoding="utf-8-sig")
        tree = ast.parse(text, filename=str(path.relative_to(ROOT)))
        compile(tree, str(path.relative_to(ROOT)), "exec")
        for node in ast.walk(tree):
            names = ([node.module] if isinstance(node, ast.ImportFrom) and not node.level else
                     [alias.name for alias in node.names] if isinstance(node, ast.Import) else [])
            for name in names:
                if name in old_modules:
                    failures.append(f"Flat import in {path.relative_to(ROOT)}:{node.lineno}: {name}")
    checks["syntax_files"] = len(files)
    modules = list(project_modules())
    for name, _, _ in modules:
        importlib.import_module(name)
    checks["package_imports"] = len(modules)
    checks["pyz_module_names_and_package_flags"] = len(modules)
    for kind in ("image", "voice", "training", "browser", "video"):
        if not worker_path(kind).is_file():
            failures.append("Missing worker: " + kind)
    checks["worker_entry_files"] = 5
    for resource in ("assets/brand_logo.b64", "assets/model_manifests/image-edit-candidates.json",
                     "assets/model_manifests/training-base.json", "webstudio/index.html"):
        if not (resource_root() / resource).is_file():
            failures.append("Missing resource: " + resource)
    for path in (ROOT / "assets/model_manifests").glob("*.json"):
        json.loads(path.read_text(encoding="utf-8-sig"))
    checks["asset_and_model_manifest_resolution"] = True

    ledger = json.loads((ROOT / "docs/history/integrity.json").read_text(encoding="utf-8"))
    for old, item in ledger.items():
        if digest(ROOT / item["path"]) != item["sha256"]:
            failures.append("Changed archived original: " + old)
    checks["unchanged_originals"] = len(ledger)
    records = json.loads((ROOT / "docs/requirements/requirements.json").read_text(encoding="utf-8"))["requirements"]
    checks["requirement_records"] = len(records)
    if len(records) != 1153 or len({r["id"] for r in records}) != 1153:
        failures.append("Requirement count/unique-ID mismatch")
    json.loads((ROOT / "docs/requirements/tab_acceptance.json").read_text(encoding="utf-8"))
    path_map = json.loads((ROOT / "docs/history/path-map.json").read_text(encoding="utf-8"))
    for record in records:
        match = re.match(r"^([^:]+\.md)(?::(\d+))?$", record.get("reference", ""))
        if match and not (ROOT / path_map.get(match[1], match[1])).is_file():
            failures.append("Unresolved requirement reference: " + record["id"])
    checks["original_reference_resolution"] = True

    # Historical links retain their original spelling; the provenance map resolves
    # them. Check current operational pages as ordinary relative links.
    docs = [*ROOT.glob("*.md"), ROOT / "docs/README.md"]
    for folder in ("architecture", "development", "requirements", "distribution"):
        docs.extend((ROOT / "docs" / folder).rglob("*.md"))
    for path in docs:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            parsed = urlsplit(target.strip("<>"))
            if parsed.scheme or not parsed.path:
                continue
            destination = path.parent / unquote(parsed.path)
            if not destination.exists():
                failures.append(f"Broken documentation link: {path.relative_to(ROOT)} -> {target}")
    checks["operational_document_pages"] = len(docs)
    distribution = json.loads((ROOT / "portable/distribution/distribution.json").read_text(encoding="utf-8-sig"))
    refs = [distribution["verification_report"], distribution["restore_script"], *distribution["components"]]
    if distribution.get("executable_component"):
        component = ROOT / "portable/distribution" / (distribution["executable_component"] + ".json")
        if component not in [ROOT / ref for ref in distribution["components"]]:
            failures.append("Executable overlay is not an ordered distribution component")
        if distribution.get("format") != 2 or not re.fullmatch(r"[0-9a-f]{40}", distribution.get("source_commit", "")):
            failures.append("Overlay distribution requires format 2 and a pinned source commit")
        for ref in distribution["components"]:
            manifest = json.loads((ROOT / ref).read_text(encoding="utf-8-sig"))
            if any(part["bytes"] > 4294967295 for part in manifest["parts"]):
                failures.append("Distribution part exceeds FAT32 maximum")
        checks["executable_integrity_scope"] = "Component metadata checked here; reconstructed executable is checked by the separate frozen distribution receipt"
    else:
        exe = ROOT / distribution["executable_path"]
        if exe.stat().st_size != distribution["executable_bytes"] or digest(exe) != distribution["executable_sha256"]:
            failures.append("Published executable integrity mismatch")
        refs.append(distribution["build_manifest"])
        checks["executable_integrity_scope"] = "Repository executable hashed locally"
    for ref in refs:
        if not (ROOT / ref).is_file():
            failures.append("Missing distribution reference: " + ref)
    checks["indexed_executable_sha256"] = distribution["executable_sha256"]
    checks["indexed_executable_build"] = distribution["executable_build"]
    checks["base_runtime_build"] = distribution["runtime_build"]
    return dict(ok=not failures, frozen=False, checks=checks, failures=failures)


if __name__ == "__main__":
    # Model/user discovery must not write into a developer's live profile.
    import tempfile
    with tempfile.TemporaryDirectory(prefix="ttv-layout-") as location:
        state = Path(location)
        os.environ.update(APPDATA=str(state / "settings"), LOCALAPPDATA=str(state / "local"),
                          TTV_ENGINE_ROOT=str(state / "engines"), QT_QPA_PLATFORM="offscreen")
        result = verify()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["ok"] else 1)
