# Installation and distribution

The canonical public source branch is `main`. Use the documented
[portable bootstrap](../../portable/Bootstrap-TTV.ps1) and
[restore script](../../portable/Restore-TTV.ps1), starting from
[portable instructions](../../portable/READ-ME.txt). Existing portable installations
can launch through `Start-TTV.cmd`. See the [README](../../README.md#getting-started)
for commands and user setup.

[distribution.json](../../portable/distribution/distribution.json) is the public
artifact index. It identifies published executable **727a055**, runtime build
**904132b**, exact executable size/hash and component manifests. The reference USB
executable **904132b** is a different verified artifact. Current source commits
must not be presented as if either executable had been rebuilt from them.

Archive acquisition, verified cache reuse, resumable extraction and FAT32 recovery
remain the existing implementation. No archives, caches, runtimes, model weights or
release binaries are copied or replaced by the source organization round. Large
files remain in their established distribution mechanism, not newly added to Git.

Recorded reconstruction and NTFS/FAT32 recovery receipts are in
[benchmarks](../benchmarks/). A fully unattended installation from an empty cache
remains unverified. Individual studios may need additional compatible model weights.
Physical Android pairing and full remote connectivity remain separate acceptance
checks. Phone listeners are optional and explicitly enabled by the user.

## Known slow USB model startup (issue #5)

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
