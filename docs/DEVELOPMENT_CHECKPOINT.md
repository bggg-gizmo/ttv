# TTV development checkpoint — active, not a release

The original `GOAL.md`, `RELEASE_CHECKLIST.md`, the full-spectrum attachment and
earlier numbered development notes remain the acceptance requirements. The
December 26 continuation note is preserved in `docs/CONTINUATION_2026-12-26.md`.
This checkpoint records implementation and verification state; it does not
replace or reduce any checklist item.

## Revision and baseline

- Branch: `feature/phone-personas-media-studio`; last committed HEAD when this
  checkpoint was opened: `a543bc8`. Uncommitted source changes listed below
  must be preserved and committed after integration tests.
- Working portable development build: USB `TTV/app/BGGremlin-TTV.exe`, 86,563,879
  bytes, created before the uncommitted chat/FLUX changes. Existing icon retained
  by the owner's December 26 decision. Do not call this the final build.
- Rollback: `TTV/Old_Builds/2026-12-25-9f93e9a` contains the previous native
  executable/runtime snapshot. Shared installed engines and model weights were
  not duplicated and must be preserved.
- CPU reference: i5-1035G1, 16 GB RAM, integrated graphics, FAT32 USB. Phone
  access must stay off by default; native tools must work without it.

## Work since `a543bc8`

- `persona_chat.py`, `studio_service.py`, `native_studios.py`: propagate GGUF
  response chunks to a visible live chat reply without rebuilding saved history.
  The cycling typing indicator remains separate, and a failed turn restores the
  user's draft. Exact selected-model behavior remains the default.
- `ui_controls.py`, `main.py`: prevent accidental model/setting changes when the
  wheel hovers over a closed dropdown. Opening a dropdown still allows deliberate
  selection.
- `flux_backend.py`, `studio_models.py`, `image_engine.py`, `image_panel.py`,
  `studio_service.py`: add separately selectable FLUX.2 Klein 4B Q4 distilled
  and Base CPU paths, shared Qwen3-4B encoder/VAE, pinned SHA-256 downloads,
  isolated CPU CLI, image/reference-edit routing, batch output and progress log.
  Native USB inference is **not yet verified**. The 9B FP8 screenshot choices
  are not a 16 GB baseline bundle; see `docs/FLUX_CPU_MODELS.md`.
- `main.py`, `native_studios.py`: reorder all 15 existing native tabs into
  voice, image/video, creative, chat, print and settings groups. Every tab
  remains directly selectable; the tool picker names its group.
- `tests/test_native_workflows.py`, `tests/test_flux_backend.py`,
  `tests/test_image_panel_wiring.py`, `tools/run_isolated_tests.py`: focused
  source tests and an isolated per-process test runner.
- `tools/probe_flux_sources.py`, `tools/install_flux_models.py`: pin upstream
  component revisions, sizes and digests; install models to the specified engine
  root. No existing model is replaced.

## Verification evidence

- Earlier packaged check at `TTV/verification/bfd8ffd/packaged-studio-verification.json`
  passed before these source edits: 15 native tabs, phone off, existing LoRAs,
  bundled CPU imports and local media export. It does not verify the new code.
- Existing Qwen coder 7B ran a real website prompt and produced a 1,824-byte
  single-file `index.html` in the private workspace; the result contained HTML,
  CSS and JavaScript. This was actual local inference, not just model loading.
- Latest full isolated source suite before final FLUX integration: 259 tests
  passed, 2 skipped. Latest focused FLUX/image-panel run: 10 tests passed.
  A new full suite ran 261 tests: two obsolete tests failed because they
  assumed the former fixed tab positions after the requested regrouping; the
  remaining tests passed (2 skipped). The two tests now assert the native tabs
  remain present and integrated; both focused reruns passed. Full suite rerun
  after this assertion update is pending.
  Focused scroll preservation, exact FLUX CPU command/batch routing and grouped
  native tab tests passed.
- Current executable has **not** been rebuilt for these edits; packaged chat
  streaming, wheel guard and FLUX controls have **not** been rechecked.

## USB model installation interrupted by usage exhaustion

- Destination: `TTV/app/engines/image-studio/flux2` on the FAT32 USB. Progress
  log is `work/flux-install.log` outside the repository.
- The official CPU `sd-cli.exe` and its DLLs are installed; unused server
  launchers introduced by its archive were removed. The shared Qwen3-4B Q4
  encoder (2,383,310,112 bytes) and VAE (336,211,292 bytes) completed.
- The distilled FLUX Q4 checkpoint finished its resumed download and SHA-256
  check; `flux-klein-4b-q4` reported installed. The Base model installation is
  now running under the same installer, with progress in
  `work/flux-install-resume.log`. Keep this one process running; do not start a
  duplicate. The source and frozen image inference tests remain open.
- Every selected FLUX component is below FAT32's 4 GiB per-file limit. Existing
  Qwen Coder 7B uses verified GGUF shards. Future models above FAT32's file
  limit need a backend-supported split/shard format before bundling; merely
  splitting bytes into unreadable pieces is not acceptable.

## Next steps, in checklist order

1. Resume `tools/install_flux_models.py` against the USB engine folder. Check
   final hashes, licenses and both model dropdown entries. Do not remove any
   existing model or its rollback files.
2. Run targeted FLUX tests and the full isolated suite, then inspect failures.
3. Commit/push source and checkpoint. Rebuild the **development** executable by
   the existing CMD/reuse-runtime workflow with the unchanged icon. Run the
   frozen packaged check and actual text-to-image/reference-edit FLUX tests on
   the reference CPU. Keep the release gate open.
4. Continue every original checklist requirement item by item. The genuine
   TripoSR image-to-3D workflow is under investigation; an existing 1.67 GB
   checkpoint on USB is not evidence of working mesh reconstruction. Phone
   pairing/mobile-data checks require an actual owner device or emulator test.

## Known blockers and decisions

- No permanent policy block is recorded. An earlier command approval failure
  was related to account usage; it was not an inference test.
- Owner decided to keep the current BGGG executable icon. No wallet/address
  has been supplied; do not invent one or claim donation payments work.
- The USB is FAT32. Any source and model release pack must be complete and
  individually under its per-file limit; the final release remains unpublished
  until every checklist gate has evidence.
