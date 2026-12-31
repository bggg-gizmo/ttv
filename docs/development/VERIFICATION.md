# Verification and limitations

The repository organization is a **source change**. Published executable 727a055
and reference USB executable 904132b retain their original identities, manifests
and verification receipts. No replacement executable, model download, runtime
copy or distribution reconstruction is performed for this migration.

## Current source checks

- Python syntax and qualified package imports, including dynamic imports.
- Shared resource/worker locations independent of current working directory.
- Real source desktop startup through `main.py --ttv-layout-check`, with all
  18 studios, installed LoRA discovery, default-off phone access and contextual
  sidebar controls checked. Installed metadata is read from USB; inference is
  not repeated.
- Targeted isolated-worker CLI/protocol startup and packaging module/package flags.
- Existing regressions in separate test-module processes to isolate Qt lifetimes.
- Original-document hashes, complete requirement IDs and reference resolution.
- Current documentation links, sponsorship preservation and distribution references.
- Published executable integrity against its unchanged distribution manifest.

The machine-readable [organization receipt](../benchmarks/repository-organization.json)
records actual final counts, checks and limitations. Private logs, settings paths
and user data are excluded from that receipt.

## Preserved evidence

- [Published packaged workflows](../benchmarks/new-studios-727a055.json).
- [Reference USB packaged workflows](../benchmarks/new-studios-904132b.json).
- [Training lifecycle](../benchmarks/training-lifecycle-908eb22.json).
- [Distribution reconstruction](../benchmarks/distribution-reconstruction-727a055.json).
- [Bootstrap recovery](../benchmarks/bootstrap-recovery-20261231.json).

These reports remain unchanged and apply to the builds/configurations they name.
They do not verify a new executable compiled from the reorganized source.

## Explicit limits

A new frozen build and its isolated workers still require packaged verification
before delivery. Under the current storage constraints, duplicating a complete
runtime to stage that build is outside this organization round; the verified
installation and distribution cache are preserved.

The initial combined regression process exited with a native access violation
before producing a final summary. That run is not counted as passing. Regression
modules are checked in separate processes and their results recorded individually.
No new model inference, training lifecycle, benchmark or full restoration campaign
is claimed. Fully unattended empty-cache installation and physical Android/remote
pairing remain distinct outstanding acceptance checks.

The registries retain historical fine-grained statuses. Source organization does
not reconcile all product acceptance gaps or authorize additional roadmap deferrals.
