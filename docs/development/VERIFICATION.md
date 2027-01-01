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

## December 31 GGUF startup regression (issue #5)

A working 7B portable model was reported timing out after publication on the
reference PC. The actual local USB executable was identified as the owner-only
8451335 development build, not the downloadable 727a055 executable. The
904132b rollback and active USB executable were independently hashed and their
embedded GGUF startup/model selection functions compared; the loader logic was
unchanged apart from package-qualified imports.

The original USB model took 143.297 seconds and 1,224 health checks to become
ready with the original CPU backend and 8,192-token context. It generated a
valid reply when allowed to finish. Existing C: copies of all three model shards
were independently SHA-256 matched to the USB files; the same executable,
settings and prompt reached readiness in 16.656 seconds and generated again.
This isolates the readiness-limit defect on the reference PC, not a proven
regression for every public installation. OS cache state was not controlled.

The targeted source fix replaces retry counts with a bounded monotonic deadline,
reports elapsed loading and actual health status, preserves cancellation and
process ownership, and retains a bounded, redacted, startup-only diagnostic log.
The real patched source completed Qwen 7B on USB with the same 8,192 context:
120.218 seconds backend start, 121.875 seconds total, nonempty generated reply,
and private startup log present. Twenty-two focused tests passed, including a
simulated load exceeding 143 seconds, timeout, cancellation, early exit,
log redaction/retention, existing resource checks, session reuse, reasoning,
continuation, chat delivery and agent budgets. See the [matched evidence receipt](../benchmarks/gguf-usb-load-regression-20261231.json).

**Release boundary:** This is source and real reference-PC inference evidence,
not a newly packaged/frozen EXE acceptance or public release update. The
existing USB and published executables remain unchanged. Verify a newly
packaged build with the exact 7B model on USB and the reconstructed portable
distribution before publishing or declaring the issue resolved in a release.
