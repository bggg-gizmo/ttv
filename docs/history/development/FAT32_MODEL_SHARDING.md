# FAT32 model storage and sharding

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Minimum portable FAT32 law includes exact per-file 4,294,967,295 bytes. Current generic GGUF importer has a 6 GiB summed/single file policy for baseline. Qwen 27B exact variant remains research; native shards solve storage, not RAM; optional onboard/hybrid profiles must preserve standalone USB. No model size waiver or unsupported merge claim. See hardware law and candidate register.

## Retained original document (historical state where superseded)

The portable USB uses FAT32, which cannot hold a file larger than 4 GiB minus
one byte. TTV checks the size of imported model files before copying them.

- For an unsharded GGUF larger than that limit, Models uses the bundled
  `llama-gguf-split.exe --split-max-size 1800M` on the selected source file.
  This preserves the GGUF tensor format and quantization. The split source
  must be accessible from another filesystem, because it cannot itself reside
  on FAT32. TTV currently limits imported GGUF sets to 6 GiB for the 16 GB RAM
  reference system. It validates a complete numbered shard set before moving
  it into the USB model library.
- A publisher-supplied GGUF shard set can be imported by selecting its first
  `-00001-of-....gguf` file. All other numbered shards must be beside it and
  fit individually. The chat backend receives the first shard and llama.cpp
  resolves the remaining shards. The bundled Qwen Coder 7B Q4 model has three
  installed shards of 1,768,486,784, 1,777,652,992, and 1,136,941,664 bytes.
- The two bundled FLUX.2 Klein 4B Q4 model weights are each 2,460,378,560
  bytes; their shared encoder is 2,383,310,112 bytes and VAE 336,211,292
  bytes. These files fit FAT32 directly and do not need splitting.
- Diffusers pipelines may already use publisher-provided safetensors shards
  referenced by their model indexes. TTV does not split a single safetensors
  checkpoint into arbitrary byte pieces. Such pieces would not be loadable by
  the current pipelines. Imports with an oversized component give an explicit
  error until a compatible sharded representation is supported.

This handles storage compatibility. Every added model still needs separate
CPU/RAM and frozen-application inference tests before it can be called bundled
and working in the release checklist.
