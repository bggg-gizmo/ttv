# TTV release checklist (living acceptance record)

Status: **in progress**. A control, model catalogue entry, or source test is not proof of a working portable feature. Check an item only after it works from the USB executable on the reference CPU, saves correctly, and has a clean peer distribution path. The full requirements are in `GOAL.md` and the two user attachments; this list tracks the added release checks.

## Core desktop and portability

- [x] Fifteen native tabs load with phone access off; packaged studio check, 2026-12-25.
- [ ] Arrange tabs by feature group; keep image-to-image inside Image Studio and move models, outputs, and phone controls into Settings without burying their workflows.
- [ ] Improve each studio layout; keep main actions and output location visible; support resize, collapse, consistent carbon weave styling and user theme/layout controls.
- [ ] First-run permission choices for selected files/folders, web, and computer automation; explicit per-action or user-enabled broad mode. Never delete files without express authorization.
- [ ] First-run “don't be evil” acceptance screen after splash.
- [ ] Splash, sound, build number, scrolling BGGG title and live queue/progress; check packaged UI visually.
- [ ] User profile for local assistants and characters.
- [ ] Installer and uninstaller on USB; smoke test passed, full installation/peer test pending.
- [ ] Complete PII/network/private-media scan of source, USB release packs, and Git history before public release.
- [ ] Publish complete, restorable source and model/runtime release packs to GitHub; verify checksums and extracted run.
- [ ] Actual phone or Android-emulator remote pairing/access test, with local server opt-in only.

## Models, images and video

- [ ] Every supported CPU model, tensor, transformer, pipeline and LoRA advertised as bundled must actually be installed, selectable by name, and run from USB. Custom file/folder selection remains optional.
- [x] Image Studio’s installed LoRA dropdown lists Hyper-SD15 and LCM on the USB executable; bundled choice reaches the panel field in focused tests. Actual inference with each adapter remains a separate model verification gate above.
- [ ] Exact image and GGUF model selection, including chat variants Q3/Q4, confirmed by output/runtime logs for every listed model.
- [ ] Real image-to-image source fidelity and instruction editing, tested with multiple photos and settings.
- [ ] Save optional generation passes and show pass-by-pass preview; feed selected passes into Unremembering.
- [ ] Flesh out Avatar Studio, Unremembering, and print workflows with actual rendered output.
- [ ] True image-to-3D geometry from one or more views, proper depth model, high-detail STL and interactive 3D preview. Relief/lithophane alone does not satisfy this.
- [ ] Face swap for user-supplied photo/video/GIF, with consent and optional voice conversion.
- [ ] Retouch/photo editor with local GIMP integration and useful in-app editing controls.
- [ ] PNG/JPEG/GIF/MP4 visual outputs carry a subtle BGGG logo by default. Define and test an opt-out licensing mechanism before advertising one; wallet address/QR awaits the owner's wallet information.

## Chat, personas and local agents

- [ ] Selected GGUF always runs; model and quantization displayed in chat. Verify coding and unrestricted models on realistic prompts.
- [ ] Preserve readable scroll during typing; cycle dots without rebuilding/flashing transcript. Show user's message immediately and stream response text as generated.
- [ ] Persona generation actually returns, persists, and opens a usable conversation; verify on installed model.
- [ ] Full saved history, pinned/rolling memory, compact context, visible token use, and profile recall across chats; verify long sessions.
- [ ] Long responses continue into numbered parts or clearly prompt continuation without losing the input; save code and text in suitable formats.
- [ ] Coding assistant can create and open an actual single-file HTML project, display source and clickable saved path in chat; handle larger projects and optional autosave.
- [ ] User-authorized local tools, skills, applications, and web access with scoped permissions and clear action logs. No silent destructive action.
- [ ] Document/JSON/PDF/image understanding tested in the packaged app; manual public webpage reading and optional agent-driven browsing tested.
- [ ] Show model-generated reasoning only when the model explicitly provides it; show real progress otherwise.

## Creative editors and speech

- [ ] Meme layers select by clicking their boxes, drag without jumping, resize text and image layers from visible handles, and export exactly as previewed.
- [ ] GIF maker previews the animated loop and supports ping-pong/reverse, timing and captions.
- [ ] Voice Cloning Studio produces a reusable voice asset/model card distinct from one-off Voiceover synthesis; verify voice match and reuse.
- [ ] Long MP3/WAV/MP4 outputs, multi-character scripts and avatar animation verified from USB on the baseline PC.

## Release claims

- [ ] README’s 15-tab feature list has a working packaged check for each item.
- [ ] “95% complete”, date, CPU minimum, offline operation, license, and all release claims are rechecked before publication. No fixed release date or completion percentage without evidence.
