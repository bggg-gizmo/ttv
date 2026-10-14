# BG Gremlin Group — TTV

**TTV** is a branded, dark-mode Windows text-to-voice studio for **CPU-only PCs**. It uses **Kokoro ONNX** and **Piper** to turn typed/pasted text into speech, preview it, and export it as **MP3** or **WAV**.

The GUI uses purple and black, a woven carbon-fibre background motif, and the BG Gremlin Group logo. Target: Windows 10/11 x64 with 16 GB RAM and **no GPU**.

## Standalone EXE

The **EXE embeds both TTS inference engines, Python and native libraries, FFmpeg MP3 encoding support, and the voice models in the supported catalogue**. During the Windows build, all voice models are prepared first and bundled:

- **Kokoro v1.0 INT8** and its shared English voice bank: **28 English voices**, including British female Emma, Isabella, Alice and Lily, plus other female/male voices.
- **Piper British English models:** Cori High, Cori Medium, Alba, Jenny Dioco, Southern English Female, and **VCTK** (109 selectable speaker profiles; mixed genders).

A successful bundled build contains **34 top-level voice choices**, plus VCTK speaker selection. No voice-model downloads are required when using the embedded voices after building.

**Important:** The finished EXE is large. PyInstaller one-file executables unpack the included libraries/models into a temporary directory at launch, so first startup can be slower. Synthesis is CPU-only and speed varies by voice and processor.

Only the included Kokoro/Piper formats are supported; standalone Kokoro .pt style files cannot be loaded directly into the ONNX synthesizer. Compatible Kokoro voice styles are inside the embedded voice bank.

## Build from Windows CMD

1. Clone/download the repository. Open Command Prompt in the repository root.
2. Run **build_windows.cmd**. It discovers **Python 3.11 64-bit**, including common locations if Python isn't on PATH. If Python is missing it **asks permission** before using winget to install it for your account. You can alternatively set PYTHON_EXE to an existing 64-bit Python 3.11 path.
3. The script creates a project-local .venv, installs missing packages locally, generates the BG Gremlin Windows icon automatically from the included artwork, runs core tests, copies compatible existing models, downloads missing supported models and runs PyInstaller.
4. The result is **dist\BGGremlin-TTV.exe**. Copy it to a Windows x64 PC without needing Python, ffmpeg or TTS engines installed. The included voices work **offline**.

The build needs internet access for dependencies and missing model files, while the resulting executable uses its bundled voice models offline.

**Icon:** build_icon.py automatically generates a Windows ICO from the supplied BG Gremlin Group artwork. To change the artwork before building, place a replacement PNG at assets\app-icon.png (the original image remains unchanged).

### Voice directory

Optional external voice library default:

    %USERPROFILE%\Desktop\TextToVoice\voices

For your original account, this corresponds to C:\Users\mrtoo\Desktop\TextToVoice\voices.

Compatible Kokoro/Piper files within existing nested folders are reused by filename. Existing files are not moved or removed. Missing models are downloaded into the build staging area, not the original folder.

To use another source folder for the Windows build:

~~~cmd
set "TTV_VOICE_SOURCE=%USERPROFILE%\Documents\TextToVoice\voices"
build_windows.cmd
~~~

The GUI's **Change voice folder** setting supports another external model directory without affecting the embedded voices.

After running the build once, **run_windows.cmd** can run the application directly from the source directory using its local .venv.

## Using the application

1. Type or paste narration into the editor.
2. Search and select a voice by name, engine, or accent.
3. Choose a VCTK speaker if using the multi-speaker model.
4. Adjust speaking speed (0.70×–1.30×) and select **Generate voiceover**.
5. Play/Pause/Stop the audio.
6. Choose **MP3 high quality** or **WAV lossless** and **Export to file**.

The selected voice, model directory, speed, export format and most recent export directory are remembered in %APPDATA%\BGGremlinGroup\TTV\settings.json.

## Files

| File | Purpose |
|---|---|
| main.py | Branded PySide6 UI, playback, tasks, export |
| ttv_core.py | Voice catalogue, model discovery, synthesis and audio encoding |
| bundle_models.py | Download/reuse all supported model files for EXE embedding |
| build_icon.py | Automatically generate branded Windows application icon |
| smoke_audio.py | End-to-end Kokoro/Piper WAV and MP3 verification before packaging |
| build_windows.cmd | Detect/install dependencies, prepare voice models and build one-file EXE |
| run_windows.cmd | Launch source app from a local environment |
| tests/test_ttv_core.py | Core unit tests |
| .github/workflows/windows-build.yml | Windows GitHub Actions build and EXE artifact |

## Licenses

The application code is MIT licensed (see LICENSE). Third-party software and embedded models have **their own licences**. Kokoro's model is Apache 2.0 and Kokoro ONNX runtime is MIT. The Piper runtime and individual voices may have additional restrictions/attribution requirements; review before redistributing the bundled EXE.

- Kokoro ONNX: https://github.com/thewh1teagle/kokoro-onnx
- Kokoro model assets: https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1
- Piper runtime: https://pypi.org/project/piper-tts/
- Piper voices: https://huggingface.co/rhasspy/piper-voices

## Windows executable download

The Windows CI workflow builds and verifies the self-contained EXE and publishes it to the private repository's rolling prerelease, bypassing Actions artifact-storage quotas:

**https://github.com/bggg-gizmo/ttv/releases/tag/ttv-latest**

Its release asset is named BGGremlin-TTV.exe. You can also build the same portable EXE locally with build_windows.cmd. The workflow performs an end-to-end synthesis and export test with Kokoro and Piper before packaging. A release download is only available once the build and publish job succeeds.
