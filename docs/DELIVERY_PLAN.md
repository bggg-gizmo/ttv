# Delivery gates — work in progress

The authoritative scope is [GOAL.md](../GOAL.md). This PC remains the minimum CPU/RAM reference. The final portable application and embedded models/backends belong on the USB and in GitHub release artifacts, with no required second full installation on C:.

## Evidence gathered

- Previous six-tab package: real embedded Kokoro, Piper readiness, Chatterbox, OpenVoice, character dialogue and photo-avatar exports passed. This is baseline evidence, not final UI verification.
- Earlier CPU tests: six distinct image outputs/seeds, InstructPix2Pix, ordinary img2img, Hyper LoRA, Qwen replies and generated persona/chat passed.
- Current source: 15 native tabs instantiate with the phone server off; 14 UI tests passed.
- Seven focused native workflow tests passed: startup fails on any unexpected socket bind; actual meme PNG and animated GIF exports land in visible output folders; 15 conversation exchanges and avatars survive card edits; context preserves memory/latest turns; coding routing respects installed models and manual mode.
- Actual GGUF streaming and tokenizer context accounting passed against the local CPU runtime.
- Companion APK built and signature-verified; manifest permits INTERNET only. No device or mobile-data test has been claimed.
- Offline maps cleanup completed with no errors, reclaiming 39,852,314,624 bytes.

## Required before final release

- Finish and verify the complete native editor workflows, tensor conversion/import/selection, image styles, progress feedback and output migration.
- Install and run real uncensored chat/coding and unfiltered image models on the reference hardware; test website generation and conversation continuity beyond ten exchanges.
- Complete full current regression and resolve failures; repeat only as changes require.
- Inspect the native rendered UI and verify that core features never require enabling phone access.
- Rebuild and test the actual final frozen desktop executable and relocated CPU backends from the USB. Do not reuse the old six-tab result as evidence for the new package.
- Include model licenses/hashes and a clean peer-portable package; exclude private state, chats, media, keys and test credentials.
- Publish final source/release artifacts to GitHub with Actions disabled.
- Owner reconnects the USB, pairs phone/PC and tests the Android companion and private HTTPS over mobile data.

The USB is mounted at G: and contains the complete application, embedded runtimes, installed models, signed companion APK, visible OUTPUTS folders and verification evidence. Additional safetensors-conversion and long-media checks remain in progress. GitHub source has been pushed; complete release-pack upload and owner phone/device checks remain open.

## Current verified USB evidence

- Packaged 15-tab desktop loaded with phone access OFF; actual meme PNG/GIF exports and relocated image/avatar runtime imports passed.
- SD Turbo, Absolute Reality, AAM AnimeMix and epiCRealism all generated real 256px images on the reference CPU.
- Dolphin retained the project name and colour through 13 exchanges; the 7B coding specialist joined the same conversation and produced runnable HTML.
- Coding weights were split into three official llama.cpp shards and every copied shard passed SHA256 comparison.
- Actual Depth Anything inference produced a valid relief STL; portable LoRA discovery and model resolution passed.
- Multipart release restoration passed an actual extraction and file-integrity check without joining the archive into a large FAT32-incompatible file.
- Full regression: 243 tests passed with two asset-dependent checks skipped before the final portable-path fixes; the final expanded suite is recorded in the workspace and USB reports.
