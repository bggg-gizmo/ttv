# Full-scope USB release

The user's latest delivery target is the full USB distribution and GitHub, using an i5-1035G1 / 16 GB / Intel UHD Windows PC as the minimum reference hardware. A second full copy on C: is no longer required.

- [x] Review existing branches, documentation and implementation; preserve voice, character, avatar and print studios.
- [x] Implement shared authenticated browser backend and responsive studios, private phone-link configuration, cookie sessions and same-origin requests.
- [x] Add local GGUF persona generation/chat/cards, custom model import, actual Perchance online entry points.
- [x] Add instruction image editing, compatible LoRAs, batches of 1–6, repair source dimensions and style prompt wiring.
- [x] Add real meme PNG/JPEG exports and video/image GIF exports, captions, layers, drawing, crop, timing, reordering and effects.
- [x] Wire voice cloning, MP3/WAV, existing long narration and MP4/avatar renderers into browser jobs and gallery.
- [x] Serialize memory-heavy inference across native/browser jobs; support cancellation and completed batch recovery.
- [x] Pass complete source regression: 236 tests, including real HTTP/HTTPS/SSH and media exports.
- [x] Verify actual CPU Qwen 0.5B and 1.5B responses and generated editable persona plus conversation.
- [ ] Finish actual CPU image batch, instruction image edit and LoRA checks; retain their images/metadata/timings.
- [ ] Finish portable runtimes/models staging on USB; verify no dependency on builder paths or system Python.
- [ ] Verify actual frozen application, six studios, backend and exports from USB; exercise browser UI.
- [ ] Verify embedded speech engines and MP3/WAV/MP4 in the updated packaged runtime.
- [ ] Publish final source and distributable artifacts/manifests to GitHub; preserve model licenses and avoid private data.
- [ ] Owner pairs phone/PC and verifies private HTTPS access over mobile data. This cannot be truthfully marked passed by a localhost test.

The portable builder deliberately omits settings, certificates, actors, avatars, reference clips, chats and generated media. Each Windows identity receives its own new USB data profile. Published release archives must exclude `data/`, `_build/` and test-server access credentials.

The meme/GIF interfaces reproduce familiar Imgflip workflows and controls. Pixel-for-pixel equivalence to Imgflip has not been certified. Training data preparation remains dataset preparation, not a claim of completed model fine-tuning. Instruction image edits and persona chat use real independent models, not placeholder outputs.
