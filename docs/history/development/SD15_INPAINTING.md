# Dedicated SD 1.5 inpainting

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Actual earlier selected dedicated inpainting CPU receipts remain valid for their exact tested paths. Do not use them as proof all specialized models or focused Mage latest workflow passed owner acceptance. Preserve source and specific model options.

## Retained original document (historical state where superseded)

Added as a separate selectable model, preserving every existing model. Publisher:
[stable-diffusion-v1-5/stable-diffusion-inpainting](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/8a4288a76071f7280aedbdb3253bdb9e9d5d84bb).
Revision: `8a4288a76071f7280aedbdb3253bdb9e9d5d84bb`.

This is a dedicated nine-channel UNet, not a renamed ordinary text-to-image
checkpoint. It uses the installed Diffusers CPU runtime with float32 execution,
local files only, and requires an actual source plus mask or canvas expansion.
Text-only and ordinary unmasked editing are rejected instead of substituting a
different model. The native picker selects the masked workflow with 20 steps.

Selected model files total 2,134,238,054 bytes including small configuration and
publisher text files. Every individual file is below FAT32's limit. No raw file
splitting is needed. Installer verifies the publisher's component SHA-256:

| Component | Bytes | SHA-256 |
|---|---:|---|
| UNet FP16 safetensors | 1,719,154,104 | `24b788b4a777748377cc20364eea4ae113c8c42f4468c16bc8c02fdae5492af9` |
| CLIP FP16 safetensors | 246,144,864 | `77795e2023adcf39bc29a884661950380bd093cf0750a966d473d1718dc9ef4e` |
| VAE FP16 safetensors | 167,335,342 | `4fbcf0ebe55a0984f5a5e00d8c4521d52359af7229bb4d81890039d2aa16dd7c` |

The publisher model card and CreativeML OpenRAIL-M terms are retained in the
portable model-cards directory. The model card links the CompVis license; its
full text is pinned to revision `21f890f9da3cfbeaba8e2ac3c425ee9e998d5229`,
SHA-256 `be351ebe7ac01bcdbb018639aadcfd38f136b7dc3f2a3d4d3a24db51d1b210ef`.
Application MIT licensing does not replace model terms.

Actual CPU inference at 256x256, 20 steps, strength .95 and feather 4 completed
in 77.2 seconds. The source file and all pixels outside the effective feathered
mask were preserved. JSON sidecars remained off. However, visual inspection
showed a dark red object and missing lid despite the blue-teapot prompt. This
is not accepted prompt fidelity or visual quality. A native-scale 512x512
experiment is recorded separately; do not infer its result from successful
installation or the smaller structural check.

The subsequent 512x512 experiment completed in 312.9 seconds on four CPU threads
and produced a recognizable blue-and-white floral teapot with a lid. The source
and unmasked pixels stayed exact; no JSON sidecar was written. Peak worker
working set was 5,487,484,928 bytes (about 5.11 GiB), excluding GUI and other
processes; 14,860,154 page faults were recorded. UI regression tests ran during
this experiment, so this is observed mixed-load latency, not an isolated speed
benchmark. The prompt, negative prompt, mask size and feather also changed, so
do not attribute the improvement solely to resolution. This example is useful
quality evidence, not universal source-fidelity or visual acceptance.

External Diffusers inpainting folders can also be imported. Architecture checks
require SD 1.5 text dimensions and four or nine input channels. Root LICENSE,
LICENCE and NOTICE files are preserved; repository Python is not imported.
Single-file checkpoint conversion and other inpainting families retain their
separate compatibility requirements.
