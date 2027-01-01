# Windows build workflow

Use Windows Command Prompt and Python 3.11 x64. Preserve the approved BGGG icon.
Keep GitHub Actions disabled. Before any build, measure both system and destination
free space, estimate extraction/output/temp peak, and retain at least 2 GiB free
on each drive. Use existing environments and runtime assets.

## Runtime reuse

```cmd
build_windows.cmd --reuse-runtime --base "X:\TTV\app\BGGremlin-TTV.exe" --out "X:\TTV-dev\app"
```

`--base` is an actual compatible executable, not its directory. The destination
must already have the corresponding verified `_internal` runtime. Reuse updates
project code, external worker sources and resources; it does not recreate an
engine environment or replace model weights. It preserves the base bootloader/icon.
Do not point `--out` at a working installation without preserving its rollback
and planning an atomic delivery. Runtime reuse is not an incremental binary patch.

`tools/build_portable.py` compiles `src/ttv` using qualified module names and package
flags. It removes former flat project names from the reused PYZ and ships the same
source package under `_internal/ttv` for isolated engine workers. Package imports
and external scripts must match. Dependencies still come from the existing
verified runtime and build environment.

## Full build

`build_windows.cmd` without arguments retains the existing dependency/model
preparation, CPU checks, icon generation and PyInstaller workflow. It can download
large components and requires a substantially larger storage budget than source
development. It adds `src` to analysis paths, includes the on-disk `ttv` package for
workers, and retains the existing full offline verification before distribution.
Do not run this mode under the current constrained storage budget.

## Verification and publication

Run targeted tests before compilation, then applicable `--ttv-*-check` commands
inside the actual new executable. Keep source, fixture, real inference, frozen,
delivery and owner acceptance evidence separate. Reuse unchanged expensive
inference evidence only with its original build identity. Source checks cannot
certify a newly reorganized frozen build.

Historical organization preserved `727a055` and `904132b`. Current `9c5aeda` is the verified owner USB and public executable; publication `d49107d` does not identify another build. Preserve all original manifests and see [current verification](VERIFICATION.md). Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.
