# TTV Character Actor Studio — local, CPU-only vlog voices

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
   Nano** or **OpenVoice V2**, and select a reference file. For OpenVoice V2,
   choose an available Kokoro base narrator.
3. Select **Save cloned voice profile**. TTV copies the original reference into
   its own private user-data library. The source file stays untouched.
4. If the chosen cloning engine is not installed in source mode, switch to
   **Voiceover Studio**, select that engine in the narrator list, and use its
   existing opt-in install button before rendering.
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

Chatterbox Nano supports inline expressive tags documented by its model,
including `[laugh]` and `[chuckle]`. The project parser preserves these
tags verbatim. A Kokoro/Piper/OpenVoice output may pronounce or ignore such
tags depending on the engine; this interface does not claim universal
emotion-control support.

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
creates `.venv` if missing, installs only baseline CPU packages when required,
and opens the existing `main.py` PySide6 application. A previously installed
local environment is reused and is never deleted. It does not invoke
`build_windows.cmd` or install Chatterbox/OpenVoice automatically. Select an
optional cloning engine inside the original Voiceover Studio tab to opt into
its isolated CPU installer, then use it for persistent Character Actor profiles.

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
