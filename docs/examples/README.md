# Example renders

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Historical illustrative example is not full current-model quality or owner acceptance. Preserve asset provenance and scope of receipt; do not publish private later images/prompts without authorization.

## Retained original document (historical state where superseded)

Reference outputs, kept so quality changes can be compared against something real
instead of remembered.

## photo-dpmpp-512.png

First photographic render with the DPM++ 2M Karras sampler, on the floor-spec
machine (i5-1035G1, 4 cores / 8 threads, 1.16 GHz, no GPU).

| Setting | Value |
|---|---|
| Model | DreamShaper 8 (SD 1.5, fp16 weights run as fp32 on CPU) |
| Sampler | DPM++ 2M Karras (`dpmpp2m`) |
| Size | 512 × 512 |
| Steps | 22 |
| Guidance | 7.0 |
| Seed | 4242 |
| Negative | empty (photo-mode default applied) |
| Wall clock | ~9 min, while a PyInstaller build competed for the CPU |

Prompt, verbatim:

> unexpected photograph of a woman by a lake, her hair is golden blonde with neon
> green highlights, she is wearing a knit bikini, and sunbathing under saturn.
> saturn hangs in the sky like the moon. photo taken on an old 90s kodak
> disposable camera, flash photography, no edit, low res, high fidelity

### What this example is honest about

It is a competent 512 px photograph, and it is **not yet** the photo the prompt
asks for:

- Saturn rendered as a plain full moon — no rings.
- The neon green went into the bikini, not the hair.
- She is sitting upright, not sunbathing.
- No flash character: no hard shadow behind her, no falloff, no grain or vignette.

The last point is the instructive one. SD 1.5 treats "disposable camera, flash
photography" as mood words unless the light is described physically, which is why
`prompt_check.py` offers "hard direct on-camera flash, dark background falloff" —
as a suggestion the user accepts, never as a silent rewrite.

The `.json` beside the image is the worker's own record of the request, so any
render can be reproduced exactly.
