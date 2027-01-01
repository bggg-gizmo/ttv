# Development

Use Python 3.11 x64 on Windows and the existing `.venv`. `run_windows.cmd` retains
source startup and explicit setup; `main.py` is a thin launcher into `src/ttv`.
No editable install is required for the launcher or tools. For interactive Python,
set `PYTHONPATH` to the checkout's `src` directory (and root for developer tools).
`pyproject.toml` also permits editable development in an existing environment.
The source checkout owns assets; a Python wheel alone is not a portable release.

Run focused regressions with isolated settings:

```cmd
.venv\Scripts\python.exe tools\run_isolated_tests.py tests.test_output_paths
.venv\Scripts\python.exe tools\verify_source_layout.py
```

Qt-heavy suites can be run one module per process to isolate native widget and
application lifetimes. Avoid sharing a live user's inference lock; do not launch
competing heavy model work. Reuse unchanged inference/training evidence.
Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.

[Build instructions](BUILD.md), [verification boundaries](VERIFICATION.md),
[requirements](../requirements/README.md) and [architecture](../architecture/README.md)
are current operational references. Provisioning tools remain in `tools/`; no
downloads are needed to check this repository migration. Maintenance/recovery CMD
scripts are in `scripts/`. Never run cleanup as part of routine verification.

## Post-publication finalization

The evidence finalizer verifies an already-published candidate without regenerating its assets, resetting publication approval or overwriting subsequent requirement reconciliation. Published asset mismatches or failed native gates stop it without modifying evidence. The published 9c5aeda executable and its original test receipts remain unchanged.

[Guard verification](../benchmarks/post-publication-guard-20270101.json): 17 focused finalizer tests passed, including unchanged-file timestamps and rejection of tampering or failed native gates. The real published-candidate check preserved all staged assets and reconciled records without inference.
