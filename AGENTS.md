# TTV engineering entry point

TTV is an offline-first Windows CPU creative suite. Preserve all 18 studios,
user controls, model compatibility, permission boundaries, branding and outputs.

## Locate the work

- `src/ttv/`: application packages; [architecture](docs/architecture/README.md) maps responsibilities.
- `main.py`, `run_windows.cmd`, `build_windows.cmd`: public source/build entry points.
- `tools/`: provisioning, packaging, audits and verification commands.
- `scripts/`: supporting Windows maintenance/recovery scripts.
- `assets/`, `webstudio/`, `android/`, `portable/`: resources and distribution/companion sources.
- `tests/`: regression tests. Use the existing Python 3.11 environment.

## Authority and evidence

[Requirements index](docs/requirements/README.md) leads to the complete 1,153-entry
registry, studio acceptance matrix and original owner directives. Consult the
requirements relevant to the subsystem you change; routine work does not require
loading every historical document. Archived originals remain binding where not
superseded by explicit owner decisions. Do not run `tools/sync_requirements.py`:
its historical collector can lose wrapped text and metadata.

[Release checklist](RELEASE_CHECKLIST.md), [verification](docs/development/VERIFICATION.md)
and [roadmap](ROADMAP.md) distinguish implementation, observed tests, frozen
verification, delivery and owner acceptance. Only the owner authorizes acceptance,
removal, narrowing or deferral. Never infer completion from a passing command.

## Commands

```cmd
run_windows.cmd
.venv\Scripts\python.exe tools\run_isolated_tests.py tests.test_output_paths
.venv\Scripts\python.exe tools\verify_source_layout.py
build_windows.cmd --reuse-runtime --base "X:\TTV\app\BGGremlin-TTV.exe" --out "X:\TTV-dev\app"
```

Use [BUILD.md](docs/development/BUILD.md) before building. The runtime-reuse command
requires an existing compatible `_internal` destination. Test changed paths;
reuse unaffected real inference/training evidence. Source checks do not establish
new frozen verification. Keep GitHub Actions disabled; no paid CI.
Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.
Start current release/status work with [evidence reconciliation](docs/requirements/EVIDENCE_RECONCILIATION_20270101.md).

## Preservation and execution

- Minimum: i5-1035G1, 16 GB RAM, integrated graphics, Windows 10/11 x64, CPU-first.
- Offline operation follows explicit provisioning. No mandatory cloud inference.
- FAT32 files must be at most 4,294,967,295 bytes. Reuse native GGUF splitting,
  resumable acquisition, verification and atomic registration; storage fit is
  separate from runtime memory suitability.
- Centralize resource and worker paths in `ttv.core.paths`. Source imports are
  package-qualified. External workers retain isolated engine dependencies.
- Phone access is optional and default-off; native studios do not require it.
  Preserve explicit grants, revocation and process ownership for agent tools.
- Measure free storage before substantial operations and keep at least 2 GiB free
  on C: and the portable drive. Calculate peak space first. Do not duplicate
  runtimes, environments, models or archives. Do not delete untracked files,
  journals, user content or model assets without authorization. Never recursively
  delete or copy through reparse points.
- Preserve existing verified binaries and distribution caches. No new full build
  without a demonstrated storage budget. Do not force-push or change protections.
- Keep credentials, private acceptance inputs, local paths, chats and generated
  user content out of commits and release files.

Update current subsystem documentation and evidence when behavior changes. Keep
chronological recovery narratives in `docs/history/`; do not rewrite historical
checksums, receipts or acceptance decisions to describe new source.
