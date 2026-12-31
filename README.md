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
![Build](https://img.shields.io/badge/PUBLISHED%20BUILD-727a055-663399?style=for-the-badge)
![License](https://img.shields.io/badge/APP%20CODE-MIT-15101F?style=for-the-badge)
![Sponsor](https://img.shields.io/badge/SUPPORT-TTV-663399?style=for-the-badge&logo=githubsponsors&logoColor=CC99FF)

[**Portable Distribution**](portable/distribution/)
&nbsp; • &nbsp;
[**Releases**](https://github.com/bggg-gizmo/ttv/releases)
&nbsp; • &nbsp;
[**Roadmap**](ROADMAP.md)
&nbsp; • &nbsp;
[**Source Code**](https://github.com/bggg-gizmo/ttv/tree/main)
&nbsp; • &nbsp;
[**Development Evidence**](docs/DEVELOPMENT_CHECKPOINT.md)
&nbsp; • &nbsp;
[**Sponsor TTV**](SPONSOR.md)

<sub>BG Gremlin Group · TTV · Windows x64 · Local AI</sub>

</div>

---

## What is TTV?

TTV began as Text to Voice, a branded Windows narration studio powered by Kokoro and Piper. It has evolved into Text to Various: an integrated desktop environment for local artificial intelligence, creative media, voice synthesis, image processing, coding, model training and agent-assisted workflows.

TTV prioritizes local processing, CPU compatibility, user-controlled model selection, portable storage and independence from mandatory cloud inference services.

The original purple-and-black visual identity, carbon-fibre aesthetic and BG Gremlin Group branding remain part of the application.

### Core architecture

- Native Windows desktop application.
- Eighteen integrated studios.
- CPU-first inference architecture.
- Offline-first operation.
- Local language models and creative media generation.
- User-controlled model acquisition and management.
- Portable application and runtime directories.
- FAT32-compatible distribution and supported model sharding.
- Permission-controlled agent workflows.
- Local model training and adaptation.
- Optional mobile connectivity.
- User-controlled outputs and application data.
- No mandatory cloud inference subscription.

## Release and build information

| Component | Status |
|:---|:---|
| Published executable build | `727a055` |
| Verified reference USB build | `904132b` |
| Original production release source revision | `50a0195` |
| Repository consolidation baseline | `4beed56` |
| Canonical branch | `main` |
| Production update | Published December 30, 2026 |
| Full portable distribution | Published |
| Distribution reconstruction | Integrity verified |
| Reconstructed application launch | Owner-confirmed |
| NTFS archive recovery | Verified |
| FAT32 archive recovery | Verified |
| Native studio tabs | 18 |
| Tracked requirements | 1,153 |
| Application source license | MIT |

## Production distribution

TTV is available as a portable application distribution through the main branch.

New users can install TTV using the [portable bootstrap](portable/Bootstrap-TTV.ps1) without requiring an existing TTV installation.

The portable distribution includes the published application executable and distributed runtime components. The bootstrap retrieves the distribution index, downloads the required components, verifies their integrity and reconstructs the portable application.

The portable distribution has passed reconstruction integrity verification and owner-confirmed application launch.

Incremental updates and distribution archives are also available from the [GitHub Releases page](https://github.com/bggg-gizmo/ttv/releases).

Additional model weights may be required for individual studios.

A fully unattended installation from an empty download cache remains a separate verification milestone.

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

### Storage requirements

| Component | Approximate storage |
|:---|:---|
| Compressed distribution archives | 4.64 GiB |
| Published application executable | 90.42 MiB |
| Reconstructed portable distribution | Approximately 6 GiB |
| Recommended initial free storage when using one drive | At least 12 GiB |
| Additional model weights | Model-dependent |
| Generated media and training checkpoints | Workflow-dependent |

The recommended initial free storage is a planning estimate, not a guaranteed maximum installation footprint.

The download cache and reconstructed application can be stored on separate drives. Additional free space may be required for temporary files, model acquisition, generated outputs and future updates.

## Getting started

### Install the portable distribution from main

The canonical installation entry point is maintained on the main branch.

Requirements:

- Windows 10 or Windows 11, x64.
- Git for Windows.
- Windows PowerShell.
- Internet connectivity for initial distribution acquisition.
- GitHub repository and release asset access.
- GitHub authentication as required by the current bootstrap implementation.
- Sufficient storage for the download cache and extracted application.

Run the following commands in PowerShell:

```powershell
git clone --depth 1 --single-branch --branch main --filter=blob:none --sparse https://github.com/bggg-gizmo/ttv.git TTV-bootstrap
Set-Location TTV-bootstrap
git sparse-checkout set --no-cone /portable/Bootstrap-TTV.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\portable\Bootstrap-TTV.ps1 -Destination "$env:LOCALAPPDATA\BGGremlinGroup\TTV" -Cache "$env:LOCALAPPDATA\BGGremlinGroup\TTV-DownloadCache"
```

The shallow, filtered and sparse checkout limits the initial Git download to the files needed to access the bootstrap rather than retrieving the complete repository history and all published binaries.

After successful reconstruction, launch:

```powershell
Set-Location "$env:LOCALAPPDATA\BGGremlinGroup\TTV"
cmd.exe /d /c Start-TTV.cmd
```

### Distribution acquisition and recovery

The bootstrap:

- Retrieves the distribution index from main.
- Resolves the required distribution components.
- Downloads the required release archive parts.
- Verifies component sizes and SHA-256 checksums.
- Reuses compatible verified archive parts across repository revisions.
- Reconstructs the portable application.
- Installs the published executable.
- Generates an installation receipt.

Interrupted extraction can resume using the existing staging directory without rewriting intact files.

The restoration engine verifies existing archived files and repairs missing or invalid files.

The restoration engine has passed synthetic split-archive recovery tests on both NTFS and FAT32.

If installation is interrupted, preserve the existing download cache and staging directory. Run the bootstrap again using the same destination and cache paths.

Do not run multiple bootstrap processes against the same destination or cache simultaneously.

### Distribution resources

- [Bootstrap script](portable/Bootstrap-TTV.ps1)
- [Restoration script](portable/Restore-TTV.ps1)
- [Distribution index](portable/distribution/distribution.json)
- [Application archive manifest](portable/distribution/TTV-application-full-904132b.json)
- [Engine archive manifest](portable/distribution/TTV-new-engines-904132b.json)
- [Incremental update manifest](portable/distribution/TTV-update-904132b.json)
- [Published executable](portable/distribution/builds/727a055/BGGremlin-TTV.exe)
- [Published executable build manifest](portable/distribution/builds/727a055/build-manifest.json)
- [Packaged application verification](docs/benchmarks/new-studios-727a055.json)
- [Reconstruction verification](docs/benchmarks/distribution-reconstruction-727a055.json)
- [Recovery verification](docs/benchmarks/bootstrap-recovery-20261231.json)

The reconstructed application has passed integrity verification and owner-confirmed launch.

A fully unattended installation from an empty cache remains unverified. Additional model weights may be required for individual studios.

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

Actual managed browser interaction has been verified in frozen build `904132b`, with additional packaged verification recorded for build `727a055`.

Broader autonomous computer interaction, supervision and multi-agent orchestration remain subject to their individual acceptance requirements.

See:

- [Reference frozen application verification](docs/benchmarks/new-studios-904132b.json)
- [Published frozen application verification](docs/benchmarks/new-studios-727a055.json)
- [GGUF reply baseline](docs/benchmarks/gguf-reply-baseline-20261230.json)
- [GGUF turn reuse verification](docs/benchmarks/gguf-turn-reuse-20261230.json)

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

### Portable storage

TTV supports a portable directory architecture intended for local disks and compatible removable storage.

FAT32 has an individual-file size limit of 4,294,967,295 bytes. Compatible large GGUF models can use native model shards rather than requiring a single oversized model file.

Distribution archives are also divided into independently verifiable parts.

Keep associated runtime directories, model components and application assets together when relocating a portable installation.

### Offline operation

Internet connectivity may be required for:

- Initial application acquisition.
- Runtime and dependency acquisition.
- Model discovery and downloads.
- Application updates.
- Explicitly authorized network-dependent workflows.
- Optional connectivity features.

Once the required components are installed, supported local inference workflows are designed to operate without mandatory cloud inference services.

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

Private conversations, credentials, personal media, network configuration and private development journals are excluded from the intended public distribution.

TTV prioritizes:

- Local processing.
- User-controlled application data.
- Explicit model selection.
- Permission-controlled external operations.
- Optional rather than mandatory network connectivity.
- Revocable permissions for supported agent operations.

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

The runtime-reuse command uses the reference development installation on drive G and requires that the referenced portable runtime and local Python environment already exist.

The build system uses the existing BG Gremlin Group icon and branding.

Building requires sufficient local storage, compatible dependencies and the appropriate runtime and model assets.

A successful executable build is not equivalent to successful end-to-end verification. Frozen application checks, runtime relocation checks and actual generation evidence are tracked separately.

GitHub Actions is not required for local builds.

## Verified executable integrity

### Published portable executable

| Property | Value |
|:---|:---|
| Executable | `BGGremlin-TTV.exe` |
| Build | `727a055` |
| Size | 94,812,314 bytes |
| SHA-256 | `1ada6676b4556e271c5146f4ea08da77a209cfbbf1459949d37176d9eab6641b` |
| Packaged verification | Passed |
| Binary publication verification | Passed |
| Distribution reconstruction | Passed |
| Owner-confirmed application launch | Passed |

For the default bootstrap installation, verify the executable using PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath "$env:LOCALAPPDATA\BGGremlinGroup\TTV\app\BGGremlin-TTV.exe"
```

See:

- [Published executable build manifest](portable/distribution/builds/727a055/build-manifest.json)
- [Packaged verification report](docs/benchmarks/new-studios-727a055.json)
- [Distribution reconstruction report](docs/benchmarks/distribution-reconstruction-727a055.json)

### Reference USB executable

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

See [reference USB build verification](docs/benchmarks/new-studios-904132b.json).

The hashes apply specifically to their recorded executable builds, not every future build.

## Distribution verification

The published portable distribution has undergone archive integrity verification, executable integrity verification, reconstruction verification and owner-confirmed application launch.

The recorded reconstruction verified or repaired 7,575 unique archived files:

| Reconstruction result | Files |
|:---|---:|
| Existing files verified | 7,520 |
| Files repaired | 55 |
| Total | 7,575 |

The restoration engine has also passed synthetic recovery tests on NTFS and FAT32.

Verification of these distribution and application milestones does not replace the individual acceptance requirements for every studio, model architecture or workflow.

Outstanding distribution verification includes a fully unattended installation from an empty cache and additional interruption-recovery testing.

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
| [Master directive](docs/MASTER_DIRECTIVE_2026-12-27.md) | Comprehensive development requirements |
| [Owner requirements and rules](docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md) | Owner-authorized development rules |
| [Tab-by-tab directive](docs/TAB_BY_TAB_DIRECTIVE.md) | Studio-specific development and acceptance |
| [Release scope and owner authority](docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md) | Release authorization and scope |
| [Execution recovery](docs/EXECUTION_RECOVERY.md) | Development execution recovery |
| [Hands-on acceptance evidence](docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md) | Recorded owner acceptance evidence |

All original requirements remain governed by their authoritative documents. This README does not remove, replace or independently defer those requirements.

## Contributing

TTV development is governed by the existing project requirements, acceptance criteria and owner-authorized development rules.

Before proposing changes, review:

- [AGENTS.md](AGENTS.md)
- [GOAL.md](GOAL.md)
- [ROADMAP.md](ROADMAP.md)
- [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)
- [Owner requirements and rules](docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md)

Contributions should preserve existing functionality, application branding, portable execution compatibility and documented requirements.

Do not include private user data, credentials, unauthorized model weights or unverified release binaries in contributions.

Report reproducible application issues through the [GitHub Issues page](https://github.com/bggg-gizmo/ttv/issues), where enabled.

Include the application build, operating system, relevant hardware configuration, affected studio, reproduction steps and relevant non-sensitive diagnostic information.

## Support TTV

Support the continued development of BG Gremlin Group TTV through direct cryptocurrency donations.

Accepted cryptocurrencies and payment networks include:

| Network or payment method | Accepted assets |
|:---|:---|
| Ethereum Mainnet | ETH, USDG, USDE, USDC, USDT, DEURO, DAI |
| Bitcoin On-chain | BTC |
| Bitcoin Lightning Network | BTC |
| Bitcoin Silent Payments | BTC |
| Solana Mainnet | SOL, USDT, USDC |
| Monero Mainnet | XMR |

Official receiving addresses are maintained in the [TTV sponsorship and donation page](SPONSOR.md).

Donations are voluntary and sent directly to the listed receiving wallets without a mandatory third-party donation processor or intermediary commission. Standard cryptocurrency network fees may apply.

Always verify the cryptocurrency, receiving network and payment method before sending a donation.

[**View official cryptocurrency donation wallets**](SPONSOR.md)

Thank you for supporting the continued development of BG Gremlin Group TTV.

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
[Portable Distribution](portable/distribution/) •
[Releases](https://github.com/bggg-gizmo/ttv/releases) •
[Roadmap](ROADMAP.md) •
[Sponsor](SPONSOR.md)

</div>
