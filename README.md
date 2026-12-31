<div align="center">

<img src="assets/ttvbanner.jpeg" alt="BG Gremlin Group TTV" width="100%">

# BG Gremlin Group — TTV
### Text to Various

**Local intelligence. Creative freedom. Portable computing.**

![Windows](https://img.shields.io/badge/WINDOWS-10%20%2F%2011-15101F?style=for-the-badge&logo=windows11&logoColor=CC99FF)
![CPU](https://img.shields.io/badge/INFERENCE-CPU%20FIRST-241331?style=for-the-badge)
![Offline](https://img.shields.io/badge/ARCHITECTURE-OFFLINE%20FIRST-301846?style=for-the-badge)
![Studios](https://img.shields.io/badge/NATIVE%20STUDIOS-18-45236B?style=for-the-badge)
![Portable](https://img.shields.io/badge/PORTABILITY-USB%20%2F%20FAT32-301846?style=for-the-badge)
![Build](https://img.shields.io/badge/VERIFIED%20BUILD-904132b-663399?style=for-the-badge)
![License](https://img.shields.io/badge/APP%20CODE-MIT-15101F?style=for-the-badge)

[**Portable Distribution**](portable/distribution/)
&nbsp; • &nbsp;
[**Roadmap**](ROADMAP.md)
&nbsp; • &nbsp;
[**Source Code**](https://github.com/bggg-gizmo/ttv/tree/main)
&nbsp; • &nbsp;
[**Development Evidence**](docs/DEVELOPMENT_CHECKPOINT.md)

<sub>BG Gremlin Group · TTV · Windows x64 · Local AI</sub>

</div>

---

## What is TTV?

TTV began as Text to Voice, a branded Windows narration studio powered by Kokoro and Piper. It has evolved into Text to Various: an integrated desktop environment for local artificial intelligence, creative media, voice synthesis, image processing, coding, model training and agent-assisted workflows.

TTV prioritizes local processing, CPU compatibility, user-controlled model selection, portable storage and independence from mandatory cloud inference services.

The original purple-and-black visual identity, carbon-fibre aesthetic and BG Gremlin Group branding remain part of the application.

## Release and build information

| Component | Status |
|:---|:---|
| Verified executable build | `904132b` |
| Release source revision | `50a0195` |
| Repository consolidation baseline | `4beed56` |
| Canonical branch | `main` |
| Production update | Published December 30, 2026 |
| Native studio tabs | 18 |
| Tracked requirements | 1,153 |
| Full portable distribution | Published; reconstruction integrity verified and owner-confirmed launch passed |
| Application source license | MIT |

The published production update is available from the [GitHub Releases page](https://github.com/bggg-gizmo/ttv/releases).

## Production distribution

TTV is available as a complete portable application distribution through the main branch.

New users can install TTV using the [portable bootstrap](portable/Bootstrap-TTV.ps1) without requiring an existing TTV installation.

The portable distribution has passed reconstruction integrity verification and owner-confirmed application launch.

Incremental updates and distribution archives are available from the [GitHub Releases page](https://github.com/bggg-gizmo/ttv/releases).

Additional model weights may be required for individual studios.

## The TTV studios

| Studio | Purpose |
|:---|:---|
| Voiceover Studio | Local text-to-speech, narration, audio previews and exports |
| Voice Cloning | Reference-conditioned voice generation and reusable voice profiles |
| Character Actor Studio | Character voices, dialogue and multi-character audio workflows |
| Image Studio | Local text-to-image generation, model selection, styles and conditioning |
| Image to Image | Source-conditioned image editing, transformation and instruction-based editing |
| Avatar Studio | Photo-driven avatar and animation workflows |
| Text to Video | Local temporal video generation |
| Meme Maker | Native meme composition and image export |
| GIF Maker | Animated GIF creation and export |
| Unremembering | Image restoration and unwanted-content removal workflows |
| GGUF Chat | Local language-model conversations, coding and persistent context |
| Personas | Reusable AI personalities and conversation configurations |
| Agent Studio | Permission-controlled local agents, tools, skills and task execution |
| Model Training | Local model adaptation, checkpointing and adapter workflows |
| Print Studio | Printable image processing, depth and relief workflows |
| Models | Model discovery, acquisition, registration and management |
| Outputs | Generated media, artifacts and output-directory management |
| Phone Access | Optional companion connectivity and managed remote access |

The table describes the application workspaces and their intended capabilities. Individual features have different implementation and verification states.

See the [roadmap](ROADMAP.md), [release checklist](RELEASE_CHECKLIST.md) and [development checkpoint](docs/DEVELOPMENT_CHECKPOINT.md) for the exact acceptance boundaries.

## Hardware and operating system

TTV is developed against the following reference hardware:

| Component | Reference configuration |
|:---|:---|
| Operating system | Windows 10 or Windows 11 x64 |
| Processor | Intel Core i5-1035G1 |
| CPU configuration | 4 cores / 8 threads |
| Memory | 16 GB RAM |
| Graphics | Intel UHD integrated graphics |
| Dedicated GPU | Not required for verified CPU workflows |
| Storage | Local storage or portable USB |
| Portable filesystem | FAT32-compatible architecture |

Individual models have different memory, storage and processing requirements. Registration or successful download does not establish practical inference compatibility.

Larger models and advanced media workflows may require considerable processing time or additional resources.

## Getting started

### Install the portable distribution from main

The canonical installation entry point is maintained on the main branch.

Requirements:

- Windows 10 or Windows 11, x64.
- Git for Windows and Windows PowerShell.
- GitHub repository access.
- Sufficient storage for the download cache and extracted application.

Run the following commands in PowerShell:

```powershell
git clone https://github.com/bggg-gizmo/ttv.git
Set-Location ttv
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\portable\Bootstrap-TTV.ps1 -Destination "$env:LOCALAPPDATA\BGGremlinGroup\TTV" -Cache "$env:LOCALAPPDATA\BGGremlinGroup\TTV-DownloadCache"
```

After successful reconstruction, launch:

```powershell
Set-Location "$env:LOCALAPPDATA\BGGremlinGroup\TTV"
cmd.exe /d /c Start-TTV.cmd
```

The bootstrap retrieves the distribution index from main, acquires the required release components, verifies SHA-256 checksums, reconstructs the portable application and installs the published executable.

Verified archive parts can be reused across repository revisions. Interrupted extraction can resume using the existing staging directory without rewriting intact files.

The restoration engine has passed synthetic split-archive recovery tests on NTFS and FAT32.

Distribution resources:

- [Bootstrap script](portable/Bootstrap-TTV.ps1)
- [Restoration script](portable/Restore-TTV.ps1)
- [Distribution index](portable/distribution/distribution.json)
- [Reconstruction verification](docs/benchmarks/distribution-reconstruction-727a055.json)
- [Recovery verification](docs/benchmarks/bootstrap-recovery-20261231.json)

The reconstructed application has passed integrity verification and owner-confirmed launch. A fully unattended installation from an empty cache remains unverified. Additional model weights may be required for individual studios.

### Existing portable installation

Open the TTV portable directory and launch:

```cmd
Start-TTV.cmd
```

The portable application uses its associated runtime directories, installed models and application assets.

The executable is located within the application directory:

```text
TTV\app\BGGremlin-TTV.exe
```

Keep the executable with its required runtime and model directories. Copying the executable alone does not reproduce the complete portable environment.

### Running from source

From Windows Command Prompt:

```cmd
git clone https://github.com/bggg-gizmo/ttv.git
cd ttv
run_windows.cmd
```

Initial environment preparation and missing dependency or model acquisition may require an internet connection.

Installed and supported local inference workflows are designed to operate offline.

## Voice and audio

The original TTV narration environment remains part of the expanded application.

Supported voice technologies include:

- Kokoro ONNX.
- Piper.
- Chatterbox Nano.
- OpenVoice V2.
- Compatible reusable voice profiles.
- Character-based dialogue and narration.

The original Kokoro/Piper catalogue includes English female and male voices, British-English selections and VCTK speaker profiles.

Voice workflows include script editing, voice selection, generation, playback and WAV/MP3 export.

Reference-conditioned voice cloning must not be confused with independently trained voice-model weights.

## Image generation and editing

TTV supports local image-generation and image-editing workflows using compatible model architectures and components.

The model ecosystem includes compatible Diffusers models, Stable Diffusion checkpoints, LoRAs, textual-inversion embeddings and dedicated image-editing stacks.

The initial Image Studio and Image to Image acceptance milestones have been recorded.

Mage-Flow editing has produced actual CPU-generated source-conditioned image edits. Expanded LongCat and FLUX Kontext editing workflows remain on the authorized post-release roadmap.

Model availability, runtime compatibility, inference verification and visual-quality acceptance are separate states.

## Local language models and agents

GGUF Chat provides a local language-model environment with explicit model selection, conversations, personas and persistent context.

Agent Studio extends local model workflows with permission-controlled task execution, reusable skills, workspace access and managed tools.

Development includes:

- Local coding and artifact generation.
- Persistent knowledge and skills.
- Conversation continuity and context management.
- Model-provided reasoning visibility where supported.
- Managed browser interaction.
- Revocable permissions and task-owned processes.
- Durable execution state and cancellation.
- Expanded agent supervision and orchestration.

Actual managed browser interaction has been verified in frozen build `904132b`.

Broader autonomous computer interaction, supervision and multi-agent orchestration remain subject to their individual acceptance requirements.

## Model training

TTV includes native local model-training workflows.

A genuine CPU LoRA training lifecycle has been verified using Qwen2.5-0.5B-Instruct, including:

- Trainable parameter updates.
- Checkpoint creation.
- Optimizer and random-state restoration.
- Training continuation.
- Adapter export and import.
- Adapter selection and subsequent generation.

This establishes the verified training pathway for the tested configuration. It does not establish universal training compatibility across every model architecture.

See [training evidence](docs/benchmarks/training-lifecycle-908eb22.json).

## Text to Video

The initial native temporal video pathway has produced an actual offline CPU-generated MP4 containing:

- Eight distinct frames.
- 256 × 256 resolution.
- Four frames per second.
- Two seconds of video.

The initial result received provisional owner acceptance. Higher resolution, longer generation, temporal consistency, motion quality and broader model support remain development considerations.

See [frozen workflow evidence](docs/benchmarks/new-studios-904132b.json).

## Portability and model management

TTV is designed around portable application, runtime, model and output directories.

Large compatible GGUF models can use native llama.cpp shards to accommodate FAT32's individual-file size limitation.

Model acquisition and registration are designed to preserve existing assets, support integrity verification and avoid unnecessary downloads.

Model weights, runtimes and application files are separate distribution components where required.

## Outputs

Generated files are managed through the visible OUTPUTS directory and the Outputs studio.

Output categories include:

- Voice and audio.
- Images.
- Video.
- Memes.
- Animated GIFs.
- Chat and coding artifacts.
- Print and relief artifacts.

The intended output directory is user-controlled. Invalid or unwritable destinations must report genuine errors rather than silently redirecting files.

## Phone access and privacy

Phone access is optional and disabled at startup.

The native desktop application does not require the phone server for its core workflows.

The Android companion has a built and signature-verified APK. Physical-device pairing and full mobile connectivity remain separate acceptance requirements.

Private conversations, credentials, personal media, network configuration and private development journals are excluded from public distribution.

## Build TTV yourself

TTV uses a local Windows CMD build workflow.

From the repository root:

```cmd
build_windows.cmd
```

For supported runtime-reuse builds:

```cmd
cmd.exe /d /c ".venv\Scripts\python.exe tools\build_portable.py --base G:\TTV\app --out C:\TTV-builds\portable --reuse-runtime"
```

The build system uses the existing BG Gremlin Group icon and branding.

Building requires sufficient local storage, compatible dependencies and the appropriate runtime and model assets.

A successful executable build is not equivalent to successful end-to-end verification. Frozen application checks, runtime relocation checks and actual generation evidence are tracked separately.

GitHub Actions is not required for local builds.

## Verified executable integrity

| Property | Value |
|:---|:---|
| Executable | `BGGremlin-TTV.exe` |
| Build | `904132b` |
| Size | 86,913,555 bytes |
| SHA-256 | `5b6c76182759f70f2a8f14fc9cc037d9a9485ffd3ade1d55bfb2e910e7dac806` |

For the reference USB installation, verify the executable using PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath 'G:\TTV\app\BGGremlin-TTV.exe'
```

The hash applies specifically to the recorded verified executable, not every future build.

## Development documentation

| Document | Purpose |
|:---|:---|
| [ROADMAP.md](ROADMAP.md) | Current development roadmap |
| [GOAL.md](GOAL.md) | Original project specifications |
| [AGENTS.md](AGENTS.md) | Development rules |
| [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) | Release acceptance requirements |
| [Requirements registry](docs/requirements.json) | Individual requirement tracking |
| [Tab acceptance](docs/tab_acceptance.json) | Studio-level acceptance checks |
| [Development checkpoint](docs/DEVELOPMENT_CHECKPOINT.md) | Implementation and verification history |
| [Full-spectrum requirements](docs/FULL_SPECTRUM_REQUIREMENTS.md) | Expanded project scope |
| [Authority and scope index](docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md) | Governing requirements |
| [Hardware and portability](docs/HARDWARE_MINIMUM_AND_PORTABILITY.md) | Hardware and portable execution requirements |
| [Delivery plan](docs/DELIVERY_PLAN.md) | Delivery and acceptance gates |
| [Owner priority directive](docs/OWNER_PRIORITY_DIRECTIVE_2026-12-30.md) | Current owner-directed priorities |

All original requirements remain governed by their authoritative documents. This README does not remove, replace or independently defer those requirements.

## Licensing

TTV application source code is distributed under the [MIT License](LICENSE).

Third-party runtimes, libraries, models, weights and voice assets retain their respective licenses and attribution requirements.

Upstream projects include:

- [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx)
- [Piper](https://pypi.org/project/piper-tts/)
- [Piper voice models](https://huggingface.co/rhasspy/piper-voices)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)

The MIT license covering TTV application code does not automatically apply to third-party model weights or redistributed runtime components.

---

<div align="center">

**BG Gremlin Group**

*Text to Voice → Text to Various*

Local AI · Creative Media · Portable Computing

[GitHub](https://github.com/bggg-gizmo/ttv) •
[Releases](https://github.com/bggg-gizmo/ttv/releases) •
[Roadmap](ROADMAP.md)

</div>
