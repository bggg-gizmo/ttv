# TTV 9c5aeda — proposed distribution update

**Unpublished review candidate. Owner publication approval is required.**

Application source: `9c5aeda57bb6ddad1d4753afd6b5fe03052a6089`.
The executable is the exact owner-verified binary, 94,821,627 bytes, SHA-256
`20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`.
No executable rebuild or model substitution is part of this update.

## Changes

- GGUF loading uses a bounded, model-size-aware monotonic deadline instead of a
  fixed number of health checks. Slow FAT32 USB initialization can complete.
- Loading status reports elapsed time and backend health. Bounded, redacted local
  startup logs support diagnosis; cancellation closes the owned backend.
- The exact Qwen 7B Q4_K_M and Qwen3.5 27B Heretic IQ3_XXS retain their original
  weights, quantization and model selection. The 27B uses its existing lower-memory
  CPU profile and adjustable 2,048-token starting context.
- Model-provided reasoning and final answers remain separate. Thinking controls,
  supported slash commands, conversation persistence and the adjustable GGUF
  workspace are retained. The 7B does not expose native thinking; no reasoning
  stream is fabricated for it.
- The ordered update component installs the corrected executable and matching
  source/resource overlay after the unchanged base archives. Format 2 prevents an
  older bootstrap from silently reinstalling the legacy standalone executable.
- Verified cache parts can be reused in place. Optional, checksum-verified NTFS
  hard-link reuse supports storage-bounded validation without duplicating model
  weights. FAT32 restoration retains its verified atomic-replacement workflow.

## Evidence and limitations

See [distribution verification](../benchmarks/distribution-9c5aeda.json) and the
[owner frozen baseline](../benchmarks/dual-model-frozen-20261231.json). Evidence
distinguishes independent reconstruction, actual model replies, fixture tests,
studio entry points and previously verified functionality.

Fresh-process timing does not mean a reboot-controlled cold OS cache. Short
functional replies do not establish general coding/agent quality, all context
sizes or full inference coverage across all 18 studios. Empty-cache unattended
installation, full model provisioning on a new peer machine and physical Android
pairing remain separate acceptance obligations. No additional roadmap deferrals
or full-product completion claims are authorized by this update.

The reference minimum remains Intel i5-1035G1, 16 GB RAM, Intel UHD integrated
graphics, Windows x64, CPU-first operation and FAT32-compatible portable files.
Existing owner data, installed models, rollback builds and historical receipts
are preserved. Issue #5 remains open until distribution validation and an
explicitly authorized public update are completed.
