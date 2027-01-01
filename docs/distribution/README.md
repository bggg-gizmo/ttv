# Installation and distribution

## Current published distribution — January 1, 2027

Current public executable and owner USB: `9c5aeda`, 94,821,627 bytes, SHA-256 `20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`. Owner-authorized publication recorded at `d49107d`. The historical `727a055` and `904132b` artifacts remain preserved; base runtime `904132b` unchanged. Six owner USB and six reconstructed native-plus-process gates passed, 35 application and 32 targeted distribution tests passed, all 11 new public assets verified. Issue #5 closed. Empty-cache peer installation/model provisioning, broader coding/agent quality, larger contexts and physical Android acceptance remain open; no full-product acceptance inferred.

See [current publication](../benchmarks/publication-9c5aeda.json), [distribution evidence](../benchmarks/distribution-9c5aeda.json) and [public release](https://github.com/bggg-gizmo/ttv/releases/tag/untagged-84fdfa5c87144dc3c3d4). Candidate [notes](RELEASE_NOTES_9c5aeda.md), [review](RELEASE_REVIEW_9c5aeda.md), issue draft and staged index retain pre-publication wording/hashes. The canonical bootstrap reads the current main-branch index, not the historical attached index asset.

The current distribution reuses both original multipart base components unchanged and applies
`TTV-update-9c5aeda` last. That component contains the corrected executable,
matching source/resource overlay, build manifest and launchers. The bootstrap
verifies the final EXE and source identity instead of copying the older published
standalone executable over the update. An older bootstrap rejects format 2.

`-PreparedBundle` validates an unpublished local repository-shaped bundle without
network access. `-PartRoots` permits in-place use of checksum-verified cached
parts. Optional `-ReuseFileMap` supplies exact file mappings for same-volume NTFS
hard links after checksum verification; ordinary restoration remains the default.
Replacements use temporary files and atomic rename, so linked source files are
not modified. Existing destinations, reparse-point traversal and corrupt files
remain rejected, and restoration retains a 2 GiB reserve.

Independent validation uses isolated settings/output paths and separately
reconstructed code/backend files. Read-only existing GGUF weights and image/avatar
inputs are explicitly shared test dependencies. This is not an empty-cache
installation or evidence of full inference coverage for every studio. See the
[exact dependency record](../../portable/distribution/model-dependencies-9c5aeda.json).

The remaining sections preserve the published baseline and chronological owner
delivery context; their older build identities do not describe a new public release.

The canonical public source branch is `main`. Use the documented
[portable bootstrap](../../portable/Bootstrap-TTV.ps1) and
[restore script](../../portable/Restore-TTV.ps1), starting from
[portable instructions](../../portable/READ-ME.txt). Existing portable installations
can launch through `Start-TTV.cmd`. See the [README](../../README.md#getting-started)
for commands and user setup.

[distribution.json](../../portable/distribution/distribution.json) is the public
artifact index. It identifies published executable **9c5aeda**, unchanged runtime **904132b**, exact executable size/hash and three ordered component manifests. The former reference **904132b** and published **727a055** remain historical artifacts; later documentation and publication commits are not rebuilt executables.

Archive acquisition, verified cache reuse, resumable extraction and FAT32 recovery
remain the existing implementation. No archives, caches, runtimes, model weights or
release binaries are copied or replaced by the source organization round. Large
files remain in their established distribution mechanism, not newly added to Git.

Recorded reconstruction and NTFS/FAT32 recovery receipts are in
[benchmarks](../benchmarks/). A fully unattended installation from an empty cache
remains unverified. Individual studios may need additional compatible model weights.
Physical Android pairing and full remote connectivity remain separate acceptance
checks. Phone listeners are optional and explicitly enabled by the user.

## Historical slow USB model startup (issue #5; current published fix verified, issue closed)

The public 727a055 EXE and the owner-only 8451335 USB development EXE still
contain the previous fixed readiness retry limit. The source fix on main allows
larger/slow-storage GGUF models more bounded initialization time and emits
loading status plus a local startup diagnostic log. It is not yet in the
published distribution. No model downgrade, mandatory C: relocation or GPU
is required by this fix. See [reference-PC verification](../development/VERIFICATION.md#december-31-gguf-startup-regression-issue-5).


The owner-authorized replacement candidate has passed the [six frozen
verification gates](../benchmarks/dual-model-frozen-20261231.json). Published
EXE/runtime archives are still the older distribution. No public update is
implied by a source commit or local USB verification/delivery.

The current owner reference USB executable is now 9c5aeda, SHA-256
`20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`.
Older reference builds/receipts are preserved. The [owner USB delivery](../benchmarks/owner-usb-delivery-9c5aeda-20261231.json) does not change the public
release or its manifest; public reconstruction remains a separate gate.

## Historical owner-run thinking gate (completed January 1)

The following procedure is preserved as historical context. Exit zero and all native criteria are already verified; do not rerun absent changed inputs or a distinct objective.

From a local PowerShell terminal in the repository root, after closing memory-heavy
applications and leaving the portable drive connected, run:

```powershell
& .\.venv\Scripts\python.exe .\tools\validate_release_thinking.py
```

The repository-relative command is `.venv\Scripts\python.exe tools\validate_release_thinking.py`.
It runs only the outstanding 27B thinking gate, using the exact reconstructed
executable and existing model. A named mutex and process check reject concurrent
validation or local GGUF inference. The existing ExecutionJournal records the
actual exit code with a 1,500-second deadline; native memory protection and the
2 GiB reserve on both drives remain enabled. Live verification output is on the
portable drive so the native guard monitors both drives. Only small receipts are
retained in the repository's private evidence directory.

Every attempt has a unique directory and journal. Completed journal evidence can
be recovered after controller interruption without rerunning a completed gate.
An observed exit zero and all native criteria are required before automatic
evidence reconciliation and release-review finalization. Failure is preserved;
there is no automatic retry. Reinvocation after success only finalizes/verifies
the staged review. It never commits, pushes, uploads, tags or publishes.

The original failed attempt, successful native retry with unknown exit, and
subsequent journaled memory cancellation remain separate evidence. Current
readiness is recorded in the [release review](RELEASE_REVIEW_9c5aeda.md), not
inferred from the existence of a receipt. Staged checksums cover all ten other
assets; the external finalization receipt hashes all eleven files including the
checksum file itself. Owner publication approval remains mandatory.


## Authorized 9c5aeda publication

Owner publication approval was received after the standalone 27B thinking validation succeeded with actual exit 0. All six reconstructed-distribution native-plus-process gates pass. All eleven new release assets and unchanged base component references were verified against GitHub SHA-256 digests and sizes. See [publication evidence](../benchmarks/publication-9c5aeda.json). Historical assets, original failures and rollback installations remain preserved. Attached candidate review documents retain their pre-publication wording as historical evidence; the current distribution index records verified publication. Empty-cache peer provisioning and broader product requirements are not represented as completed by this update.


Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.
