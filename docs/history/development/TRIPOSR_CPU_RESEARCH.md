# Genuine 3D reconstruction — CPU investigation checkpoint

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> True full 3D remains an outstanding original requirement. Existing depth/lithophane/relief is not volumetric reconstruction. Do not require discrete GPU without verified minimum-hardware limitation; preserve useful research, exact dependencies and genuine geometry acceptance. No additional roadmap transfer.

## Retained original document (historical state where superseded)

This requirement remains open. Existing relief/lithophane output is not full 3D.

Inspected upstream commit `107cefdc244c39106fa830359024f6a2f1c78871` in a private
research checkout at `.private/triposr-upstream`; preserve it on continuation.
The official source license is MIT, copyright 2024 Tripo AI & Stability AI.
Keep its license/attribution with any future bundled source.

Observed source facts:

- `run.py` chooses CPU when CUDA is unavailable. Do not claim a GPU is mandatory.
- `TSR.from_pretrained` accepts a local directory with config and checkpoint.
- The image tokenizer builds ViT from a DINO configuration; it requests that
  configuration through Hugging Face. Offline preparation needs a pinned local
  configuration path/cache, not an undocumented runtime download.
- Mesh extraction queries the trained triplane density field, then uses
  `torchmcubes` marching cubes. This is separate from a height-map extrusion.
- Background removal is imported by utils, even when the CLI disables it.

Observed installation state: the USB TripoSR directory contains only a
1,677,246,742-byte `model.ckpt`. Config/source/dependency readiness is absent.
The image runtime reports no omegaconf, einops, trimesh, rembg, skimage or
torchmcubes. `cl` was not found on PATH and a VS compiler-discovery probe returned
no installation. This is not proof that CPU reconstruction is impossible.
No compiler/dependencies were installed and no reconstruction was attempted.

Next executable work: audit checkpoint/config provenance, prepare isolated
dependencies without changing working image engines, establish a supported CPU
meshing backend (native build or independently validated alternative), and run
actual model inference with RAM/time/mesh evidence before wiring a Print Studio
mode. Coordinate/orientation correctness must be tested if adapting extraction.
Preserve all original weights. The original full reconstruction/texture/preview
requirements remain open.

Sources: [pinned source](https://github.com/VAST-AI-Research/TripoSR/tree/107cefdc244c39106fa830359024f6a2f1c78871),
[license](https://github.com/VAST-AI-Research/TripoSR/blob/107cefdc244c39106fa830359024f6a2f1c78871/LICENSE).
