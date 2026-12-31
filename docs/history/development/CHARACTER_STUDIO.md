# TTV Character Actor Studio — local, CPU-only vlog voices

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Existing audio/character initial gate is owner accepted. Preserve and do not reopen unchanged accepted functionality unless genuine regression. Dataset preparation and reusable voice profiles are distinct from actual model-weight training, which remains mandatory. Do not mark trained voice weights verified from reference conditioning alone.

## Retained original document (historical state where superseded)

This is an additive workflow in the existing BG Gremlin Group TTV desktop
application. The original single-narrator tab, embedded Kokoro and Piper voices,
VCTK speaker selection, Chatterbox Nano, OpenVoice V2, Kokoro PT imports, playback,
MP3/WAV exports and local Windows packaging are retained.

## Requirements and operational status

- Windows 10/11 x64; Python 3.11 for source mode and local EXE compilation.
- No GPU required. Speech generation and voice conversion run on CPU.
- Approximately 15 GB available RAM is the target environment. Dialogue is
  processed **one line at a time**, rather than loading all character engines
  concurrently. Peak usage and total render time still depend on models,
  processor, output duration, and local build conditions.
- Existing source-mode Chatterbox and OpenVoice installations are used if
  available. The full offline EXE source is prepared to bundle those engines,
  but the all-engine Windows build has **not been proven on a real Windows PC**.
- Some initial model/dependency downloads may be needed in source mode, or
  at **build time** for the all-engine EXE. No model downloads are initiated by
  the Character Actor renderer itself.
- This feature does not add a GitHub Actions workflow. Existing paid or hosted
  build triggers remain disabled.

## First use

1. Launch TTV and open the **Character Actor Studio** tab. The original
   **Voiceover Studio** remains available alongside it.
2. Under **Persistent voice profiles**, choose a name, choose **Chatterbox
   Nano** or **OpenVoice V2**, and select a local **MP3, MP4, WAV, FLAC,
   OGG or M4A** recording. For OpenVoice V2, choose an available Kokoro
   base narrator.
3. Select **Save cloned voice profile**. For MP4 input, TTV extracts up to
   **20 seconds from its first audio track** using bundled FFmpeg and saves
   that audio as a 24 kHz mono WAV. It does not copy or save the video.
   For MP3 and other audio formats, TTV copies the original bytes into
   its managed reference library. The original recording is never changed.
   Import runs on a cancellable worker so the interface remains responsive.
4. `run_windows.cmd` automatically prepares Chatterbox Nano and OpenVoice
   V2 CPU runtimes when needed. If an installation failed, retry via the
   existing engine install button in **Voiceover Studio** or rerun CMD.
5. Under **Character cast**, enter the character name and choose either the
   saved cloned profile or one of the original built-in narrators. Select the
   speaking speed. For the Piper VCTK voice, select an available speaker ID.
6. Add as many distinct characters as desired. Each display name must be unique
   (case-insensitive) and cannot contain a colon, since it becomes a script
   speaker label.
7. Enter or paste your script using the format below. Use **Save project**
   for reuse. Use **Open** to reload a saved script or **New** to start a new
   script without replacing your other saved projects.
8. Choose **Render dialogue · CPU only**, then select an output parent folder.
   TTV creates a new, uniquely named directory and never overwrites an
   existing render. Play the generated preview in either studio, or open the
   render directory.

### Use an MP3 or MP4 recording of your voice

Select a **local** recording in the Voiceover Studio reference selector for
one-off cloning, or save it as a reusable profile in Character Actor Studio.
Both Chatterbox Nano and OpenVoice V2 consume audio-only 24 kHz mono WAV
references after extraction. MP4 is treated as a container: **the video image
is ignored, and the first audio stream must contain speech**. An MP4 with
no audio stream is rejected, and no unusable profile is saved.

The normalizer uses the FFmpeg binary already included with
`imageio-ffmpeg`; it does not require a separate FFmpeg download, does not
use a GPU, and never uploads your recording to a website. It extracts at most
20 seconds from the beginning of the recording. For best results, make
the first **6–20 seconds** clean speech in your voice without background
music or another speaker; trim the clip externally if your speech starts later.
Chatterbox Nano requires **more than five seconds** of usable speech; the
normalizer now checks the actual decoded WAV duration and reports an explicit
error rather than letting the model fail later. OpenVoice V2 accepts shorter
clips, but 6–20 seconds is still a useful target.

A raw MP3/FLAC/OGG/M4A/WAV recording can be up to 80 MiB. An MP4 video
can be up to 4 GiB because the application extracts only the short reference
audio rather than duplicating the entire video. The managed MP4-derived WAV
is stored under `%LOCALAPPDATA%\BGGremlinGroup\TTV\actors\references`
and survives program restarts. Existing saved voice profiles are unchanged
and remain available.

The source-mode `run_windows.cmd` detects and prepares the cloning engines
on first launch; the model installation process is separate from importing
your own voice reference. A stored reference is **conditioning audio**,
not a trained custom model. Real-world resemblance depends on recording
quality, the selected engine and the model's capabilities.

### Script grammar

Each new speaker turn begins with the **exact saved character name**, a colon,
then the words to speak. Speaker matching is case-insensitive. Unlabelled
non-empty lines continue the preceding character's turn.

Example for three cast members named Host, Robot and Guest:

~~~text
Host: Welcome to my new vlog. Here is what happened today.
Robot: Diagnostics complete. Everything is running locally.
Guest: [chuckle] You really did build your own cast!
Host: This line continues with my original voice.
If a turn spans multiple lines, its following lines stay with that actor.
~~~

The examples are meant as source text, not a special character-definition
language. A label that does not match a cast member is rejected with its
source line number; the renderer never silently assigns it to a previous
speaker. Empty dialogue turns and unassigned opening lines are also rejected.

Chatterbox Nano supports exactly **19 native tokenizer expression tags**.
Both TTV editors now have a dropdown and an **Insert expression** button
that inserts an exact supported tag at the script cursor:

- Acting/emotion: `[angry]`, `[happy]`, `[crying]`, `[fear]`,
  `[surprised]`, `[whispering]`, `[sarcastic]`, `[dramatic]`,
  `[narration]`, `[advertisement]`
- Vocal effects: `[laugh]`, `[chuckle]`, `[sigh]`, `[gasp]`,
  `[cough]`, `[sniff]`, `[groan]`, `[shush]`, `[clear throat]`

The renderer passes these tokens directly into Chatterbox Nano. Long script
chunking preserves compound tokens such as `[clear throat]` without splitting
them at a line boundary. The native vocabulary **does not contain**
`[sultry]`, `[screaming]`, `[yelling]`, `[sad]` or `[laughing]`.
Do not assume unsupported tags will produce the requested performance or even
be ignored; the model may pronounce their text. Use `[laugh]` rather than
`[laughing]`; `[crying]` is not synonymous with a subtle sad voice.

These tags are specific to Nano, not guaranteed by OpenVoice/Kokoro/Piper.
Their effects vary with the recording and model; this is not a promise of
a perfect voice clone or actor-level emotional accuracy.

## Produced files

Each render creates one new folder:

~~~text
Vlog_project_35a2b6d7c8e9/
├── dialogue.wav        # Mixed timeline: all speakers, mono PCM 24 kHz
├── dialogue.mp3        # High-quality MP3 version
├── dialogue.srt        # Speaker-labelled subtitle timecodes
├── manifest.json       # Ordered cue metadata and timeline offsets
└── tracks/
    ├── 0001_Host.wav   # First complete voice line, mono PCM 24 kHz
    ├── 0002_Robot.wav
    └── 0003_Guest.wav
~~~

The number and filenames of tracks correspond to the actual script. The
character names above are examples; there are no built-in mandatory actors.
Each exported line is rendered in sequence with 180 ms of silence between
turns. Subtitle timings are calculated from actual normalized output samples,
not guessed from text length.

Individual tracks, mix WAV/MP3, timing metadata and captions can be imported
into a conventional vlog/video editor. The current implementation **exports
audio and subtitles, not finished video files**.

The manifest includes the character ID, source type, selected preset/profile
ID, speed and per-cue audio timing. It deliberately does not export original
reference recordings.

## On-disk local storage

Windows profiles and projects live under:

~~~text
%LOCALAPPDATA%\BGGremlinGroup\TTV\actors\
├── library.json
├── references\
│   └── 4a5c7a3d80bf4c4c88267d12c8336d90.wav
└── projects\
    └── bbbc7f6f58b84a0b8c20e6b65e2d47a5.json
~~~

The voice recording is copied to TTV's managed folder, so renamed or moved
originals do not break saved cloned profiles. Deleting a managed voice profile
never deletes the source recording. A profile cannot be removed while any
character still uses it. Removing a character does not rewrite saved scripts;
rendering a script with an unknown character name will fail explicitly.

The project file contains its name and script. The cast belongs to the local
actor library, allowing characters to be shared between projects. To preserve
a complete production on another PC, migrate the actor library directory
and confirm compatible voice engines and model files are available there.

## Architecture

- `character_studio.py` owns versioned JSON persistence, script parsing,
  non-destructive reference imports, track normalization, timeline assembly,
  SRT generation and the export manifest.
- `main.py` exposes a second Qt tab, shares TTV's existing audio player,
  and runs the batch through the existing cancellable QThread job system.
- `ttv_core.py` keeps responsibility for original Kokoro/Piper synthesis,
  speaker IDs and MP3 encoding.
- `optional_engines.py` and `optional_worker.py` keep responsibility for
  Chatterbox/OpenVoice reference conditioning and subprocess isolation.
- `tests/test_character_studio.py` covers profile persistence and safety,
  project roundtrips, cast validation, parser errors, exports, cancellation,
  and no-overwrite semantics with a deterministic stand-in audio generator.

For predictable memory on CPU-only hardware, lines are generated sequentially
and intermediate raw WAVs are removed after conversion. The output mix is
streamed rather than loading the full vlog in RAM. Each advanced-engine cue
starts a separate worker, so longer sessions can be slow; persistent model
workers/cached reference embeddings are potential future performance work,
not features claimed by this build.

## Launching, building and testing

This Character Actor Studio is integrated into **the same TTV application on
`main`**. The original Voiceover Studio remains its first tab. Both work from
a single source launcher or the eventual single Windows executable.

**Recommended for CPU-only PCs: launch directly without compiling anything.**
Open Command Prompt in the repository folder and run:

~~~cmd
run_windows.cmd
~~~

The launcher looks for Python 3.11 x64, asks before any Python installation,
creates `.venv` if missing, and installs baseline CPU packages if required.
Before downloading large voice models, it runs the repository's local regression
tests once per environment and retains the CMD window on startup errors.
Source installs are additionally checked by importing the actual isolated
CPU PyTorch, Chatterbox Nano and OpenVoice V2 APIs before declaring the
engines ready. Older installs are verified once and repaired if necessary.
It then runs `bootstrap_voices.py` automatically, checks already downloaded
voice assets, installs missing Kokoro/Piper models, and prepares the Chatterbox
Nano and OpenVoice V2 CPU runtimes **one at a time**. Their dependencies and
model weights can total several GB on disk. The existing folders are read-only
to discovery and aren't moved or deleted. All bootstrap errors are reported;
TTV launches with the available voices even if an optional install fails.

On Windows, TTV searches these paths for each user, in order:

1. Explicit `TTV_VOICE_SOURCE` environment override, if supplied
2. `%USERPROFILE%\Desktop\TextToVoice\voices`
3. `%USERPROFILE%\OneDrive\Desktop\TextToVoice\voices`
4. `%USERPROFILE%\Documents\TextToVoice\voices`
5. A `voices` directory alongside the repository source

Thus `C:\Users\ExampleUser\Desktop\TextToVoice\voices` works on the original PC,
but isn't hardcoded for anyone else. The script checks existing Kokoro
`.onnx`/`.bin` and matched Piper `.onnx`/`.onnx.json` pairs before downloading
anything. An `OpenVoice-main` checkout or `chatterbox-master` checkout is
recognized only when it contains the expected source files. Existing model
checkpoints are reused only if the required files pass structural checks;
the OpenVoice converter checksum is verified. A source checkout on its own is
**not** a voice model, and a missing checkpoint is downloaded if needed.

To inspect existing installations without any writes:

~~~cmd
.venv\Scripts\python.exe bootstrap_voices.py --status-only
~~~

The automatic bootstrapping can be explicitly disabled without removing
anything:

~~~cmd
set "TTV_SKIP_VOICE_BOOTSTRAP=1"
run_windows.cmd
~~~

The voice installer buttons inside the existing Voiceover Studio remain
available if you want to retry an engine manually. A detailed report is saved
under `%LOCALAPPDATA%\BGGremlinGroup\TTV\bootstrap-report.json`. The all-model
EXE can still be built separately using `build_windows.cmd`; no GitHub
Actions builds are enabled.

To run source-mode unit tests in a configured Python 3.11 environment:

~~~cmd
.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

To produce the **complete** portable Windows EXE, use the existing **local
CMD build** once the dependencies and large model downloads can be accommodated:

~~~cmd
build_windows.cmd
~~~

The script requires real offline synthesis checks before packaging, then runs
the actual frozen EXE through `verify_offline_exe.py`. A failed test must
not be interpreted as a release-ready portable executable. The current
Character Actor Studio implementation also needs a real Windows smoke test with
multiple reference profiles to establish performance within the available RAM.

No GitHub Actions build or release upload is required or enabled.

## Usage and rights

Only clone voices you have permission to use. All profile recordings and
speech generation remain on your PC. The original TTV application is MIT
licensed; third-party model and voice licences remain separate.
