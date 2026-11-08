# TTV Avatar Studio — make your own photo speak

Avatar Studio is the **third tab in the same TTV application**. Your own
photograph is the primary avatar. Choose a local photo and an existing
TTV voiceover, mark the center of your lips, and export a talking-photo
MP4 without uploading images, audio or scripts.

## What the first CPU version actually does

- Uses a JPG, PNG, WEBP or BMP portrait that you provide.
- Stores a separate, private photo copy, keeping the original unchanged.
- Displays the same centered square crop used in the video.
- Lets you click the exact center of the mouth and adjust mouth-region
  width and motion intensity. Your preferred geometry is saved with
  that portrait across TTV launches.
- Reads the audio envelope and animates a small region around the mouth;
  silence leaves your lips still.
- Offers **Original photograph** as the default and an **Illustrated photo**
  look as an optional fallback using that same photograph.
- Streams individual RGB frames through bundled FFmpeg to an MP4
  containing the original narration audio. No entire video is stored in RAM.
- Exports 512, 640 or 720 pixel square video at 15, 20 or 24 FPS.
- Runs offline on CPU, with no camera, browser, API account or GPU.

**Important:** This is **2.5D talking-photo animation**, not neural facial
reenactment or a guaranteed realistic video deepfake. The mouth movement
follows the voice's energy rather than individual phonemes. The head and
eyes stay still. A more realistic neural talking-head engine would need
its own CPU-tested runtime and checkpoints and would be much slower.

## Use your own portrait

1. Download or update **main**, extract it and run **run_windows.cmd**.
   Open the integrated **Avatar Studio** tab.
2. Choose **Import my photo** and select a front-facing portrait with
   clear, unobstructed lips. Name and save the avatar.
3. Click the precise center between the lips in the square preview.
   Adjust **Mouth-region width** so the marker covers your mouth.
4. Generate a cloned narration in **Voiceover Studio**, or render a
   character/vlog scene in **Character Actor Studio**. Avatar Studio
   uses that latest TTV audio automatically. Alternatively choose an
   existing WAV, MP3, FLAC, OGG, M4A or MP4 audio track.
5. Keep **My real photograph** for the default photo-based appearance.
   Select **Illustrated portrait** if you prefer an animated look.
   Select intensity, video resolution, and frame rate.
6. Click **Render my talking photo · MP4**, choose a new file path,
   then use **Open last avatar video** after it completes.

When you select an external audio file it remains active until you
click **Use last generated TTV audio**. The avatar renderer does not
replace or retrain the existing Chatterbox/OpenVoice/Kokoro/Piper engines.

## Personal data and storage

Imported portraits and positioning metadata are kept under:

**%LOCALAPPDATA%\BGGremlinGroup\TTV\avatars**

Your original photograph is not modified or deleted. It never gets
automatically committed to GitHub or bundled into the optional EXE.
The MP4 is written wherever you select, without overwriting an
existing file. Temporary normalized audio and video are cleaned
up after rendering, cancellation or errors.

Portraits must be at least 128 by 128 pixels, under 60 million
pixels, and between 1 KiB and 40 MiB. Audio can run for up to
30 minutes. Longer videos and higher resolutions take more CPU time.

## Validation and current limitations

The repository contains tests covering avatar profile persistence,
non-destructive photo importing, mouth placement, animation during
speech versus silence, actual video/audio MP4 decoding, cancellation,
and non-overwrite. The packaged offline EXE smoke test also exercises
a synthetic portrait through the actual MP4 export path.

**Real Windows CPU-only verification and visual review using your own
portrait are still required before calling this a high-fidelity clone.**

No new GitHub Actions workflows are created or enabled. Building an
EXE remains optional and uses the existing local CMD.
