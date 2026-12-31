# TTV Avatar Studio — realistic neural talking heads on CPU

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Preserve avatar/photo and neural paths. Original broader Text to Video, face/voice transformation, multi-character and actual rendered video requirements remain separate open gates; older launch/synthesis does not prove all video scope. Verify appropriate user authorization for media and private release exclusion.

## Retained original document (historical state where superseded)

Avatar Studio is the **third tab in the same Windows TTV application**. Its
default renderer is a real audio-driven neural face animator using the pinned
official SadTalker pipeline, not the earlier mouth-volume animation.
It predicts facial expressions, lip movement, blinking and head pose from
your voice while using your own portrait.

The existing lightweight photo and illustrated modes remain available
as explicit fallbacks. Failed neural inference never silently switches
to the earlier animation effect.

## System requirements and model installation

- Windows 10/11 x64, CPU-only, with approximately 15 GB RAM.
- No GPU or CUDA runtime required. CPU processing is significantly slower
  than GPU rendering, and it is not real-time.
- The Windows CMD source launcher automatically installs isolated
  Python 3.8, CPU-only PyTorch, pinned upstream SadTalker code, 256px
  and 512px face checkpoints, facial alignment models and dependencies.
- Isolated Python 3.8 is required for the upstream neural libraries.
  TTV's existing Python 3.11 voice runtime is never replaced.
- The five upstream neural model assets total approximately 1.9 GB.
  CPU Torch and other libraries also use disk space. A fresh installation
  requires at least 6 GiB free disk.
- Models and runtime are installed under
  %LOCALAPPDATA%\BGGremlinGroup\TTV\engines\sadtalker
  and reused on subsequent launches. No user photos, scripts or audio are
  uploaded during setup.

Model downloads are resumed after interruptions and checked against exact
official asset sizes and pinned SHA-256 digests. The source code is pinned
to official SadTalker revision
cd4c0465ae0b54a6f85af57f5c65fec9fe23e7f8.

## How to use your own face

1. Download or pull the latest main branch and double-click run_windows.cmd.
   The launcher prepares the neural engine automatically alongside the
   existing TTV voice libraries. You need not install SadTalker manually.
2. In Voiceover Studio, generate speech using your cloned voice. Or render
   a Character Actor Studio vlog with your cast.
3. Open Avatar Studio, click Import my photo, and choose a front-facing
   portrait showing your eyes and mouth clearly. Save the avatar.
4. Use the default **NEURAL 512px facial animation** for best native neural
   detail. If your CPU or RAM is constrained, choose **NEURAL 256px**.
5. Select output size 512, 640 or 720 and output frame rate 15, 20 or 24.
   640/720 output uses Lanczos scaling; it is not native 720px inference.
6. Click Render my talking photo · MP4. The latest TTV-generated voiceover
   or Character Actor dialogue is used automatically. You can also select
   a previously saved MP3, WAV, MP4, FLAC, OGG or M4A audio file.
7. TTV runs facial animation sequentially and saves a synchronized MP4.
   Use Open last avatar video to open the completed video.

For difficult installs, Avatar Studio also contains an
**Install / repair realistic neural avatar CPU engine** button. This button
is optional in the normal first-run CMD workflow.

To intentionally disable the large neural downloads, run the following
from CMD before TTV:

    set "TTV_SKIP_NEURAL_AVATAR=1"
    run_windows.cmd

This is an advanced opt-out, not a normal installation requirement.

## Realistic face animation versus fallback

SadTalker uses neural 3D face-motion coefficients and image synthesis to
predict mouth articulation, eyes, facial expressions and head pose.
This is a genuine neural renderer, rather than a photo mouth-opening
effect. One still photograph cannot ensure a perfect likeness in every
frame. The model may distort teeth, lips or fine facial details, especially
from blurry or side-on photos. Use a clear, front-facing, well-lit portrait
for the best results.

Long videos are split into 8-second segments and processed one at a time.
Only one CPU neural batch is rendered at once; completed worker processes
release their model memory before the next segment starts. That protects
the 15 GB RAM target, but increases render time significantly.

The heavier GFPGAN CPU enhancer is not auto-installed. The 512px
neural checkpoint and high-quality H.264 settings are offered instead.

The earlier lightweight photo and illustrated animated modes remain
available as explicit fallbacks. They use a manual mouth marker and
simple audio-envelope-driven local image warping. The marker is **not**
required by the neural renderer, which finds facial landmarks automatically.

## Privacy and safe file handling

- Source photo: never edited or deleted.
- Saved portraits: %LOCALAPPDATA%\BGGremlinGroup\TTV\avatars
- Model files: %LOCALAPPDATA%\BGGremlinGroup\TTV\engines\sadtalker
- Output: a brand-new MP4 at the location you choose.
- Voice audio: processed only on the local PC.
- Existing output files: not overwritten.
- Failed or cancelled renders: do not publish partial videos; temporary
  fragments are deleted.
- Third-party model downloads: official pinned sources only; no uploaded
  images or voice references.
- Upstream SadTalker code: Apache-2.0 subject to its third-party component
  licenses. TTV does not commit or redistribute its large pretrained models.

## Verification and optional EXE packaging

Local tests cover source extraction safety, resume and checksum
verification, model discovery, mode selection, refusal to silently
downgrade failed neural inference, cancellation, non-overwrite, and real
FFmpeg audio/video muxing with a simulated upstream neural worker.
These tests run without triggering model downloads.

After installing all real model assets, the launcher additionally performs
**an actual 256px pretrained neural talking-head render** with the pinned
upstream demo image and a short audio sample. It decodes the resulting
MP4's video and audio streams and marks the engine ready only after success.
No personal photo or recording is needed for that first-run check. The 512px
quality option uses a separate official model and its first full inference
must still be verified on your Windows CPU. On model/runtime failure,
TTV reports the actual error; it does not generate a fake neural video.

The source ZIP + CMD is the intended automatic-install distribution.
The existing optional packaged EXE does not contain these additional
multi-gigabyte neural checkpoints and will require separate installation
for neural mode. No EXE is compiled by this change, and no paid GitHub
Actions workflows are triggered.
