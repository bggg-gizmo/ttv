<div align="center">

<img src="assets/readme-banner.svg" alt="BG Gremlin Group TTV — purple-and-black Text to Voice studio" width="100%">

<br>

![Windows](https://img.shields.io/badge/WINDOWS-10%20%2F%2011-15101F?style=for-the-badge&logo=windows11&logoColor=CC99FF)
![CPU](https://img.shields.io/badge/INFERENCE-CPU%20ONLY-241331?style=for-the-badge)
![Offline](https://img.shields.io/badge/VOICES-BUNDLED%20%26%20OFFLINE-301846?style=for-the-badge)
![Output](https://img.shields.io/badge/EXPORT-WAV%20%2B%20MP3-241331?style=for-the-badge)
![Licence](https://img.shields.io/badge/APP%20CODE-MIT-15101F?style=for-the-badge)

**A local, CPU-first voiceover studio built for Windows.**  
Write your script, pick a voice, listen back and export — with no cloud synthesis and no GPU required.

[**⬇ Download Windows EXE**](https://github.com/bggg-gizmo/ttv/releases/download/ttv-latest/BGGremlin-TTV.exe)
&nbsp; • &nbsp;
[**📦 View releases**](https://github.com/bggg-gizmo/ttv/releases/tag/ttv-latest)
&nbsp; • &nbsp;
[**🛠 Build status**](https://github.com/bggg-gizmo/ttv/actions/workflows/windows-build.yml)

<sub>BG Gremlin Group · TTV · Text to Voice · Windows x64</sub>

</div>

---

## ✨ What is TTV?

**TTV (Text to Voice)** is a desktop narration workspace powered by **Kokoro ONNX** and **Piper**. It is designed for software walkthroughs, demonstrations, tutorials, documentation voiceovers and other projects where one narrator doesn't fit every job.

| 🎙️ Voices | 📝 Studio | 🎧 Audio | 🖥️ Experience |
|:---|:---|:---|:---|
| **34 voice selections** across Kokoro and Piper | Type or paste scripts into a full-size editor | Generate and audition speech locally | Dark purple/black interface |
| Female and male English options, with a **British-English focus** | Search by narrator, engine and accent | Play, pause and stop previews | Subtle woven-carbon aesthetic |
| **109 VCTK speaker profiles** within its multi-speaker model | Adjust speaking speed from **0.70× to 1.30×** | Export **lossless WAV** or **high-quality MP3** | BG Gremlin Group branding and icon |
| Embedded models; no download on first run | Remember your voice and export preferences | No cloud speech service | CPU-only · Windows 10/11 x64 |

> [!IMPORTANT]
> The distributed EXE contains the speech engines **and the supported voice-model files**. You do **not** need to install Python, FFmpeg or voice models separately just to run the release build.

## 🚀 Get started

### Download and run

1. Open the [**latest Windows release**](https://github.com/bggg-gizmo/ttv/releases/tag/ttv-latest).
2. Download **BGGremlin-TTV.exe**.
3. Run it on **Windows 10/11 x64**. It uses your CPU — **no dedicated GPU needed**.
4. Enter narration, choose a voice and click **Generate voiceover**.
5. Preview your audio and export it as **MP3** or **WAV**.

The portable EXE is deliberately large because it contains the inference runtime and model files (the first build was approximately **668 MB**). A single-file PyInstaller build unpacks its contents temporarily on launch, so startup can take longer than a typical small Windows app.

As the executable is not code-signed, Windows SmartScreen may display an unfamiliar-app warning. Only run software you trust; you can inspect or build the [source code](https://github.com/bggg-gizmo/ttv/tree/main) yourself.

### Your voiceover workflow

**01 · Write** → **02 · Choose a voice** → **03 · Generate** → **04 · Preview** → **05 · Export**

| Step | What to do |
|:---:|:---|
| **01** | Type or paste the exact words you want spoken. |
| **02** | Filter the built-in voices, select a narrator and, for VCTK, select a speaker profile. |
| **03** | Set speech speed and click **Generate voiceover**. |
| **04** | Play, pause or stop the result in the application. |
| **05** | Select **MP3** or **WAV**, choose a destination and save the file. |

## 🎤 Meet the voice library

All voice models listed below are included in the Windows release; model downloads happen **at build time**, not when switching among included voices.

| Engine | Included selection | Best reason to use it |
|---|---|---|
| **Kokoro ONNX (INT8)** | **28 English voice identifiers**, with British and American options | Efficient local neural voices and quick narrator switching |
| **Piper** | **Cori High**, **Cori Medium**, **Alba**, **Jenny Dioco**, **Southern English Female** | More British-English voice choices |
| **Piper VCTK** | **One multi-speaker model with 109 speaker profiles** | A much broader range of speakers in one model |

**British female Kokoro voices to audition first:** `bf_emma`, `bf_isabella`, `bf_alice`, `bf_lily`.

**Want to experiment?** The voice folder can point to your existing compatible **Kokoro ONNX** or **Piper ONNX** files. The app doesn't delete or move the originals. Standalone Kokoro `.pt` style files cannot be loaded directly by the ONNX engine, and **Chatterbox** / **OpenVoice** are not currently integrated as TTV synthesis engines.

## 🧬 Additional local voice engines (optional)

The **34 original Kokoro/Piper voices remain embedded in the EXE**. TTV also exposes three optional features through the same GUI. These are deliberately installed separately so that the default lightweight CPU workflow remains unchanged:

| Optional feature | What it does | What you need |
|---|---|---|
| **Chatterbox Nano (CPU)** | Generate English narration in the timbre of your reference recording | A clean recording you have permission to use |
| **OpenVoice V2 (CPU)** | Generate with any embedded Kokoro narrator, then convert its timbre to match a reference recording | A Kokoro base voice and reference audio |
| **Import Kokoro `.pt` voice** | Safely convert compatible Kokoro voicepack tensors to a reusable voice in the TTV narrator list | A compatible `.pt` voicepack, e.g. `bf_emma.pt` |

### Installing Chatterbox Nano or OpenVoice V2

1. Open the **narrator selector** and search for **Chatterbox** or **OpenVoice**.
2. Click **Install Chatterbox CPU engine** or **Install OpenVoice CPU engine**.
3. Review and approve the one-time download. TTV uses its own app-managed isolated Python 3.11 installation and **CPU-only PyTorch**, not the system `PATH`.
4. Choose a **WAV/MP3 reference recording**; OpenVoice additionally lets you choose the Kokoro base narrator.
5. Generate and export audio using the existing preview and MP3/WAV controls.

Installation needs internet access and several gigabytes of temporary/download storage; the models may be substantially slower than Kokoro/Piper. After installing and caching its model, Chatterbox Nano can run locally; OpenVoice conversion uses its locally downloaded checkpoint. An isolated engine failure should not damage the bundled 34-voice TTV installation.

These extras do **not** currently ship preinstalled in the base EXE. They have different PyTorch requirements, so TTV keeps them in isolated environments under:

```text
%LOCALAPPDATA%\BGGremlinGroup\TTV\engines
```

**Verified upstream model and source downloads** (TTV obtains these for you; manual download normally isn't required):

- [Chatterbox Nano model — ResembleAI](https://huggingface.co/ResembleAI/chatterbox-nano)
- [Chatterbox source and installation](https://github.com/resemble-ai/chatterbox)
- [OpenVoice V2 official converter checkpoint](https://huggingface.co/myshell-ai/OpenVoiceV2/tree/main/converter)
- [OpenVoice source — MyShell](https://github.com/myshell-ai/OpenVoice)

### Import an individual Kokoro `.pt` file

Click **Import Kokoro .pt voice** in the sidebar and select the file. TTV asks permission before installing a CPU PyTorch importer if needed. The import reads PyTorch weights in restricted `weights_only` mode, validates the style shape, and saves a separate **non-executable NumPy** voice style under:

```text
%LOCALAPPDATA%\BGGremlinGroup\TTV\styles
```

Compatible voicepacks typically use `[510, 1, 256]` or `[510, 256]` style tensors with a filename such as `bf_emma.pt`. Imported profiles appear as separate **Kokoro PT** voices in the narrator selector; the original `.pt` files are not moved, modified or deleted.

> [!NOTE]
> Only compatible Kokoro **voice-style** files can be imported. A complete model checkpoint, a Chatterbox model or an OpenVoice checkpoint renamed to `.pt` is not a compatible Kokoro voicepack.


## ⚙️ Build the complete EXE yourself

Want to verify the source or customise the branding? Building uses one Windows CMD script.

**Requirements:** Windows 10/11 x64, an internet connection for first-time build dependencies and missing model files, and sufficient free disk space. The script looks for **Python 3.11 x64**, including standard installation locations when Python is not on `PATH`.

```cmd
git clone https://github.com/bggg-gizmo/ttv.git
cd ttv
build_windows.cmd
```

The script:

1. Checks for Python 3.11 x64. If unavailable, it **asks before attempting** a user-scoped installation with `winget`. You can alternatively set `PYTHON_EXE` to an existing interpreter.
2. Creates a project-local `.venv` and installs Python dependencies inside it.
3. Generates the Windows `.ico` from the bundled BG Gremlin Group artwork.
4. Runs unit tests and gathers every supported Kokoro/Piper model, **reusing compatible files already in your voice library** before downloading anything missing.
5. Tests real **Kokoro and Piper synthesis**, **WAV** generation and **MP3** encoding.
6. Builds a one-file Windows EXE with all supported models embedded.

**Result:** `dist\BGGremlin-TTV.exe`

After building, you can launch the source application through `run_windows.cmd`.

<details>
<summary><strong>Advanced: custom Python installation and existing model directory</strong></summary>

If Python 3.11 x64 is installed outside the locations checked by the build script, set its full path before invoking the builder:

```cmd
set "PYTHON_EXE=C:\Program Files\Python311\python.exe"
build_windows.cmd
```

The default location to search for existing voice models is:

```text
%USERPROFILE%\Desktop\TextToVoice\voices
```

To build using a different source directory, such as Documents:

```cmd
set "TTV_VOICE_SOURCE=%USERPROFILE%\Documents\TextToVoice\voices"
build_windows.cmd
```

The models in the source directory are **reused, not relocated or deleted**. Missing assets are downloaded into the build staging area, then bundled in the EXE.

</details>

## 📂 Files, preferences and portability

The **embedded** model bank works even if the external voice folder changes. The app also lets you select a separate voice library using **Change voice folder** in the sidebar.

**Saved preferences**

```text
%APPDATA%\BGGremlinGroup\TTV\settings.json
```

This stores the selected voice, external library location, speaking speed, output format and most recent export directory.

**Project structure**

```text
ttv/
├── main.py                         # PySide6 GUI and audio preview
├── ttv_core.py                     # Voices, inference, downloads and exports
├── optional_engines.py             # Isolated CPU engine installers and model downloads
├── optional_worker.py              # Chatterbox/OpenVoice generation and .pt conversion
├── bundle_models.py                # Prepare all embedded voice models
├── smoke_audio.py                  # CPU speech synthesis and export checks
├── build_icon.py                   # BG Gremlin Group Windows icon generator
├── build_windows.cmd               # Full portable EXE build
├── run_windows.cmd                 # Launch from local source environment
├── requirements.txt                # Python build/runtime dependencies
├── assets/
│   ├── brand_logo.b64              # Included BG Gremlin Group logo artwork
│   └── readme-banner.svg           # Repository banner
├── tests/
│   └── test_ttv_core.py            # Unit tests
└── .github/workflows/
    └── windows-build.yml           # Windows build and release publishing
```

To use alternate icon artwork for a local build, place your chosen PNG at `assets\app-icon.png` before running `build_windows.cmd`. The build turns it into a Windows icon without modifying the original logo asset.

## 🧰 Troubleshooting

| Symptom | What to check |
|---|---|
| **First launch is slow** | The large standalone EXE unpacks bundled libraries and voice models to a temporary directory. Allow it time to start. |
| **No GPU installed** | That's expected: Kokoro and Piper are configured for **CPU inference**. |
| **A voice isn't available from an external folder** | Check the model format and matching Piper `.onnx.json` file. Embedded voices are available independently. |
| **An imported Kokoro .pt file doesn't load** | Use the **Import Kokoro .pt voice** button. The importer validates style tensors and converts them without modifying the original; full model checkpoints are not supported as voices. |
| **The EXE is missing from `dist`** | Run `build_windows.cmd` and read the first failing command. The build stops on model, test, or packaging failures. |
| **Windows warns about an unknown publisher** | The EXE is currently **unsigned**. Inspect the code/build and only run it if you trust its origin. |

## 🔐 Local processing and licensing

**Voiceover generation happens locally.** The packaged models do not require network calls for speech synthesis. Building the executable and installing optional engines can require internet access for dependencies and models. Reference audio is processed locally; no cloud synthesis service is used.

The **TTV application code** is [MIT licensed](LICENSE). **Bundled dependencies and voice models keep their own licences**; check them before commercial redistribution of a repackaged EXE, especially individual Piper voices.

- [Kokoro ONNX — inference engine](https://github.com/thewh1teagle/kokoro-onnx)
- [Kokoro v1.0 model assets](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1)
- [Piper TTS package](https://pypi.org/project/piper-tts/)
- [Piper voice-model catalogue](https://huggingface.co/rhasspy/piper-voices)

---

<div align="center">

**BG GREMLIN GROUP**  
<sub>TEXT TO VOICE · VOICEOVERS WITHOUT A GPU</sub>

[Download](https://github.com/bggg-gizmo/ttv/releases/tag/ttv-latest) · [Source](https://github.com/bggg-gizmo/ttv) · [Windows build](https://github.com/bggg-gizmo/ttv/actions/workflows/windows-build.yml)

</div>
