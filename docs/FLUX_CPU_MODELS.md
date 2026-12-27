# FLUX.2 CPU model decision and verification gate

The reference machine has 16 GB RAM, integrated graphics and a FAT32 USB drive.
TTV now targets two local **FLUX.2 Klein 4B Q4_0** variants through the CPU-only
`stable-diffusion.cpp` CLI: distilled for four-step generation/editing, and Base
for longer, more varied renders. They share a Q4 Qwen3-4B text encoder and the
FLUX.2 VAE. All four files are below FAT32's 4 GiB file limit; their immutable
repository commits, sizes and SHA-256 digests are in `flux_backend.py`. The
Windows CPU CLI release ZIP is pinned by SHA-256 there too. No phone server,
CUDA, system Python or cloud inference is used for generation.

The 9B FP8 choices in the owner's screenshot are not bundled for the 16 GB
minimum. Black Forest Labs describes the 9B family as requiring substantially
more memory and gives the 9B variants a non-commercial license. The 4B variants
are Apache-2.0. This is a hardware and peer-distribution decision, not a claim
that 9B can never run on a higher-spec machine. FLUX 4B is a separate model
family; the existing SD 1.5 LoRAs and textual-inversion embeddings are not
applied to it. FLUX does not stand in for the separately requested unfiltered
SD 1.5 image model, and its filtering behavior has not been characterized by TTV.

Upstream documentation:

- https://bfl.ai/models/flux-2-klein
- https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/flux2.md
- https://huggingface.co/leejet/FLUX.2-klein-4B-GGUF
- https://huggingface.co/leejet/FLUX.2-klein-base-4B-GGUF
- https://huggingface.co/unsloth/Qwen3-4B-GGUF
- https://huggingface.co/Comfy-Org/Flux-2-Klein-4B

**Release gate still open:** install both variants and shared components on USB,
run text-to-image and image-to-image from the frozen executable on the reference
CPU, inspect quality and source fidelity, measure RAM and time, verify distinct
1–6 batch files in USB OUTPUTS, and recheck the shipped model licenses/hashes.
An installed dropdown entry or mocked source test alone is insufficient.
