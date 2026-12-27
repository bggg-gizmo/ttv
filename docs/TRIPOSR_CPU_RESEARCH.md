# Genuine 3D reconstruction — CPU investigation checkpoint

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
