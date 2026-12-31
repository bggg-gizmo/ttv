# TTV minimum reference hardware and deployment contract

**Owner clarification, December 30, 2026:** Hardware specifications are law. These are minimum supported specifications, not an aspirational test configuration and not a maximum for optional acceleration.

## 1. Binding minimum reference machine

| Component | Binding minimum / required baseline |
|---|---|
| CPU | Intel Core i5-1035G1, Ice Lake class |
| Physical / logical processors | 4 physical cores / 8 logical threads |
| System RAM | 16 GB |
| Graphics | Intel UHD integrated graphics; no discrete GPU or dedicated VRAM required |
| Operating system | Windows 10 / Windows 11 x64 |
| Primary execution | Native desktop, CPU-first local inference |
| Primary distribution | Portable FAT32 USB, with complete app, required local runtime and verified model assets |
| Individual FAT32 file limit | 4,294,967,295 bytes |
| Reference installation | Owner's existing G:\TTV, with Start-TTV.cmd, app, engines, outputs, source, verification and rollback paths. G: is the observed owner's drive, not a hard-coded peer requirement. |
| Connectivity | Installed ordinary local functionality works offline; explicitly authorized model acquisition, Git operations and optional connected features are distinct. No mandatory cloud inference, paid model subscription, GPU or CUDA. |
| Build / delivery | Established CMD binary packaging and runtime reuse; no mandatory system Python for delivered portable use. No paid CI or GitHub Actions. |

The owner may have other storage devices or stronger machines; exact onboard storage type, sustained/random throughput, pagefile, available RAM, thermal behavior and current free capacity have not been measured by this Dot review. Do not invent them or claim a faster SSD is installed. The hardware floor must not be silently raised to compensate for a feature that is inefficient on the reference machine.

## 2. CPU-first means actual measurable operation

- Measure actual Windows x64 startup, model load, context preparation, first visible output, prompt and generation throughput when measurable, total time, CPU utilization, working-set and peak commit/working-set separately, paging, disk reads/writes, temporary file volume, and cancellation.
- Establish what a representative real user can actually do on this machine. A successful model load, a catalogue entry, a synthetic test, theoretical parameter count, or a Linux/cloud source test does not demonstrate useful CPU generation.
- Do not force every experimental architecture to run at a falsely advertised speed. For each model quantify compatibility, resource limits and useful output quality. Report an incompatibility or genuine blocker instead of silently substituting models, lowering quality, truncating context, requiring stronger hardware or removing a requirement.
- Reference CPU requirements apply to every advertised production capability. Research of larger or special architectures may establish limits; optional stronger hardware/GPU acceleration is allowed where compatible but must not become a dependency for the baseline product.
- Preserve source/model/adapter identity, deterministic settings and user-visible correctness. Compare exact model build, quantization, context, workload, prompts, seed/settings and output quality before claiming equivalent performance. Mark measurements impacted by concurrent work.
- For CPU-intensive operations, use resource-aware queues and ownership. Avoid simultaneous heavy model loads on the reference 16 GB machine, unnecessary repeating inference, speculative optimization that delays functional work, and arbitrary quality/context reductions.

## 3. Portable, onboard and hybrid

All three deployment profiles remain requirements from master sections M62–M65 and earlier storage research. They are not interchangeable.

1. **Portable:** Complete FAT32-compatible USB runtime and model library. Relocate to another drive letter and verify actual launch, inference, output and restore without relying on personal paths, onboard installs or internet. Preserve visible output folders, settings, licensed assets and rollback.
2. **Onboard:** Optional internal storage deployment (NTFS if actually confirmed). Monolithic and native sharded model formats where backend supports them. Do not assume this automatically reduces RAM needs or proves speed. Do not require an onboard full copy to use portable TTV.
3. **Hybrid:** Optional explicit owner-authorized cache or acceleration on onboard storage while keeping portable library intact. Verify cache identity, invalidation, cleanup, no silent movement or duplication of assets, relocation and fallback to portable mode. Do not impose it by default.

Distinguish distribution archive parts, backend-native GGUF shards, indexed safetensors shards, layer storage, expert storage and inference caches. Simple file splitting only solves filesystem capacity; it does not reduce required computation or prove useful memory behavior. Keep original bytes and verify all hashes. Do not require merging a file larger than the FAT32 limit on FAT32 itself. Never automatically merge shards or delete owner assets.

## 4. Specific reference-machine observations

The pinned current source `3e9da0e91ced115c38541f231e7db554db56e256` documents:
- GGUF import currently rejects a single model or summed shard set larger than 6 GiB for the baseline. That is an implementation restriction, not permission to abandon approved larger-model research. Recover the exact Qwen 27B research variant and investigate actual compatible quantization/storage/RAM requirements; do not assume fit or invent a checkpoint.
- Coder 3B short measured reply: 8.531s total / 5.266s backend startup for 32 output tokens. Separate matched 20-token cold vs reused: 4.516s vs 1.296s, startup 2.594→0s, 14.3→15.6 tokens/s, normal cache included. Reuse is scoped to a compatible turn and released. Not proof of an all-model improvement or equal accuracy.
- Actual Mage CPU 512×768 benchmark: 454.5s, four CPU threads, 3.88 GiB peak native working set, concurrent download context. Actual real output quality is judged separately.
- Input → Drive → CPU → Drive → Output is an owner hypothesis to measure, not a demonstrated root cause. Compare USB vs onboard vs hybrid using matched models, context, workloads, prompt, quantization and output; record storage throughput and latency, memory and CPU. No speculative architectural rewrite.

## 5. Release hardware gates

Record reference-system hardware, OS/build, exact EXE/hash, source commit, app/runtimes/model manifests, drive/profile, actual outputs and pass/fail/skip reasons. Test final frozen Windows package and peer restore, not only source. Keep applicable existing accepted-path evidence; rerun changed dependencies and final applicable regression as required, not every old inference campaign. Distinguish developer automation checks, native packaged workflows, genuine inference, independent output inspection and owner acceptance.

This document adds explicit hardware acceptance obligations; it replaces no original requirements. See the original master directive (M05, M42, M62–M65, M74, M83, M85–M91), GOAL.md, RELEASE_CHECKLIST.md, FAT32_MODEL_SHARDING.md and the full requirement registry.
