# Delivery gates — work in progress

The authoritative scope is [GOAL.md](../GOAL.md). This PC remains the minimum CPU/RAM reference. The final portable application and embedded models/backends belong on the USB and in GitHub release artifacts, with no required second full installation on C:.

## Evidence gathered

- Previous six-tab package: real embedded Kokoro, Piper readiness, Chatterbox, OpenVoice, character dialogue and photo-avatar exports passed. This is baseline evidence, not final UI verification.
- Earlier CPU tests: six distinct image outputs/seeds, InstructPix2Pix, ordinary img2img, Hyper LoRA, Qwen replies and generated persona/chat passed.
- Current source: 15 native tabs instantiate with the phone server off; 14 UI tests passed.
- Five focused native workflow tests passed: startup fails on any unexpected socket bind; actual meme PNG and animated GIF exports land in visible output folders; 15 conversation exchanges and avatars survive card edits; context preserves memory/latest turns; coding routing respects installed models and manual mode.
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

The USB was absent from the current drive inventory. Source work and model preparation continue; final USB delivery is not complete until the actual drive is updated and verified.
