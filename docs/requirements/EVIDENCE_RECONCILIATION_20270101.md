# January 1, 2027 — current evidence reconciliation

Owner authorized a documentation/status reconciliation, not additional development, rebuild, release asset changes, testing or scope deferrals. Baseline publication commit: [`d49107dd9a6ea68a0fe3b35760266cec9828fb65`](https://github.com/bggg-gizmo/ttv/commit/d49107dd9a6ea68a0fe3b35760266cec9828fb65); current application source `9c5aeda57bb6ddad1d4753afd6b5fe03052a6089`, 94,821,627 bytes, SHA-256 `20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`.

## Authority and chronology

- [Owner USB frozen](../benchmarks/dual-model-frozen-20261231.json): both exact models, four paired inference cases and two selector cases, 35 focused application tests, native saved/rendered replies. [Owner delivery](../benchmarks/owner-usb-delivery-9c5aeda-20261231.json): canonical USB SHA and verified rollback, 18 studio startup/layout, 27B selector.
- [Reconstructed distribution](../benchmarks/distribution-9c5aeda.json): exact same executable and backend, six native-plus-actual-exit-zero gates, 32 targeted final-code distribution/finalization tests; existing matched weights shared read-only, verified NTFS hard-link runtime reuse. Original failed 27B memory cancellations and native pass without captured exit remain distinct; the January 1 standalone run passed with exit 0.
- [Public publication](../benchmarks/publication-9c5aeda.json): owner approval, 11 new assets verified against GitHub digests/sizes, unchanged historical assets and base parts, [issue #5 closed](https://github.com/bggg-gizmo/ttv/issues/5). Main format-2 [index](../../portable/distribution/distribution.json) governs installation. The release-attached candidate index/notes/review are immutable prepublication snapshots, not current status.
- Owner USB and isolated reconstructed executable were independently hash-matched in the subsequent read-only inspection. This reconciliation ran no inference, build, provisioning or destructive operation.

## Repeat-test gate

**No repeated 7B/27B smoke tests without changed inputs or a distinct test objective.** Match source/executable SHA, backend/runtime, model revision and exact shards, context, thinking flags, test prompt/acceptance contract and relevant environment. Reuse verified matching receipts. If different, identify the changed input or genuinely new objective before running. A fresh backend process is not a reboot-controlled cold-cache benchmark. Do not replace historical receipt states or fake process exit codes.

## Active requirement register

All 1,153 unique IDs, original descriptions, source references, dependencies, existing owner approval flags and original scope/authority are preserved. The byte-identical [pre-reconciliation registry](../history/requirements/requirements-pre-20270101.json) and [studio matrix](../history/requirements/tab_acceptance-pre-20270101.json) are archived; the immutable ledger preserves their hashes. The active registry advances only bounded evidence and current status for **91** directly related records; each is still IN PROGRESS with VERIFIED PACKAGED WITH LIMITATIONS, not blanket acceptance. Historical evidence strings remain present and may describe earlier states; the dated current record supersedes those states only for the verified path.

### 1. 12 records

`OWN-20261230-CHAT-11`, `OWN-20261230-CHAT-12`, `M47.001`, `M47.005`, `M47.006`, `M48.001`, `M48.003`, `M48.004`, `M48.009`, `M62.016`, `LEGACY-A06`, `LEGACY-83388a4c6049`.

**Verified:** Exact owner-selected Qwen3.5 27B Heretic IQ3_XXS (pinned revision 89979989f3799d9cf475613f4f00971ae2196f68; Apache-2.0 manifest) acquired and verified in seven native shards; Qwen2.5 Coder 7B retained. Both models passed fresh/hot inference, both thinking modes and saved/rendered bounded replies on exact frozen 9c5aeda and reconstructed distribution.

**Open:** Short functional prompts at 2048 (27B) and 8192 (7B) do not establish broader coding, long-context, structured-output, agent reliability, all community models or all evaluation metrics. The earlier acquisition/source-only status is historical; the normal 27B variant remains experimental.

### 2. 6 records

`OWN-20261230-CHAT-01`, `M15.001`, `M15.003`, `M31.001`, `M31.003`, `M38.003`.

**Verified:** 9c5aeda implemented the shared GGUF Chat/Personas workspace: adjustable 70–150% scale (85% default), 50/50 chat/reasoning split when present, collapsed idle diagnostics and contextual controls. Verified reference 125% display, 1200x760 logical window and all 18 native entry-point/sidebars in both delivered and reconstructed evidence.

**Open:** Layout/entry-point scope only; complete workspace UX, all resolutions, restart persistence across all panels, broad hands-on owner acceptance and other studio functionality remain open.

### 3. 11 records

`OWN-20261230-CHAT-09`, `OWN-20261230-CHAT-18`, `M18.001`, `M18.003`, `M18.006`, `M18.007`, `M33.001`, `M33.003`, `LEGACY-A14`, `LEGACY-ca0a54ef30a5`, `LEGACY-B24`.

**Verified:** 9c5aeda verifies actual streamed replies, persisted native answer, separate model-returned 27B reasoning and display behavior; /think and /no_think plus contextual Thinking/Show reasoning controls. 7B returns answer without fabricated reasoning. Startup reports elapsed/health and bounded diagnostics; process cancellation and closure recorded.

**Open:** Bounded real replies and tested controls, not proof of every streaming, long-scroll, interruption/partial-preservation, settings, tool-log or all model/UI behavior; broader owner acceptance stays open.

### 4. 6 records

`OWN-20261230-CHAT-10`, `OWN-20261230-CHAT-17`, `OWN-20261230-CHAT-19`, `LEGACY-A01`, `LEGACY-C05`, `LEGACY-a5e9a1a3e5c5`.

**Verified:** Both exact 7B and 27B model IDs selected in native GGUF Chat, Personas and Agent Studio; actual frozen paired chat inference and native saved/rendered replies verified unchanged weights and quantization. 27B defaults 2048 context/512 reply are adjustable; selection preserves user control.

**Open:** Selectors in Agent Studio are not proof of agent inference/tool task quality; broad model, persona creation/avatar/history, attachment/skills/output control coverage and every workflow remain open.

### 5. 9 records

`OWN-20261230-CHAT-13`, `OWN-20261230-PERF-01`, `OWN-20261230-PERF-03`, `OWN-20261230-PERF-04`, `OWN-20261230-HW-09`, `M74.005`, `M74.008`, `M64.002`, `LEGACY-A17`.

**Verified:** Matched frozen CPU measurements include exact model IDs, context, load, first reasoning/final, token count/rate, cache, peak working set/commit, memory guard and owned-backend reuse/closure. 27B thinking hot 76.719s owner USB and 74.500s reconstructed, 0.71–0.75 tokens/s including reasoning; fixed 32 batch/ubatch and no repack with bounded reasoning reserve; 7B unchanged 128 batch. Failures retained.

**Open:** Fresh process is not controlled cold cache; short prompts are not quality or broad throughput acceptance; CPU thread sweeps, paging/page faults, actual I/O phase profiling, long contexts, GPU and alternate models remain unverified.

### 6. 4 records

`OWN-20261230-PERF-02`, `OWN-20261230-PERF-05`, `OWN-20261230-HW-08`, `M65.020`.

**Verified:** Matched source 7B startup used same three hash-matched shards/backend/context: FAT32 USB ready 143.297s versus existing C: copy 16.656s; both generated. Frozen owner USB and isolated reconstructed timed receipts supply further baseline; NTFS hard links reused verified runtime only.

**Open:** OS file cache not controlled; this establishes a storage-dependent observed difference, not proof of every I/O phase or causality for all latency. Full portable/onboard/hybrid profiling, RAM/paging and representative workloads remain open.

### 7. 10 records

`OWN-20261230-HW-01`, `OWN-20261230-HW-02`, `OWN-20261230-HW-03`, `OWN-20261230-HW-04`, `OWN-20261230-HW-11`, `M05.002`, `M05.015`, `M05.017`, `M74.004`, `M74.007`.

**Verified:** Binding reference i5-1035G1, 16 GB RAM, integrated graphics, Windows x64 CPU-first and FAT32 USB unchanged; exact 7B/27B bounded inference passed without mandatory CUDA, discrete GPU or cloud. 27B memory guard preserved; reconstructed success minimum available 999,968,768 bytes (thinking) and 770,965,504 bytes (no-think). Memory-pressure failures remain documented.

**Open:** Proof applies to the tested profiles and enough free RAM, not all models, tasks, all Windows versions, paging characteristics, GPU/CPU instruction matrix or broad hardware acceptance.

### 8. 11 records

`OWN-20261230-HW-05`, `OWN-20261230-HW-06`, `OWN-20261230-HW-07`, `M65.003`, `M65.005`, `M65.010`, `M65.013`, `M65.014`, `M65.016`, `M65.017`, `M65.018`.

**Verified:** 9c5aeda runs from FAT32 owner USB with original 7B three shards and 27B seven shards, no oversized merged model. Ordered multipart format-2 overlay validated, base parts unchanged, archive/recovery evidence retained, isolated reconstruction and owner rollback checks pass; exact model inputs shared read-only.

**Open:** Full peer empty-cache installation, every model/tensor/shard architecture, all drive letters and independent model provisioning/storage scenarios are not established.

### 9. 4 records

`OWN-20261230-HW-12`, `OWN-20261230-RELEASE-04`, `M85.005`, `M85.006`.

**Verified:** Owner USB and independent distribution use identical 94,821,627-byte 9c5aeda executable, SHA-256 20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47; 11 overlay files, rollback, inherited native runtime and both inference modes verified, all 18 entry-point/layout checks pass. Exact source and build manifest hash bound by distribution index.

**Open:** Not full runtime/visual/workflow acceptance, no new executable from documentation-only or publication commits; all other studio outputs and full-build verification remain separate.

### 10. 5 records

`OWN-20261230-RELEASE-05`, `M86.002`, `M86.005`, `LEGACY-C33`, `LEGACY-5473f79ba564`.

**Verified:** Format-2 bootstrap reconstruction of exact 9c5aeda passed with existing verified base archives and last ordered update component; checksums, FAT32 recovery fixtures, NTFS verified reuse, six native+process gates and final published asset hashes confirmed.

**Open:** Clean empty-cache peer installation, complete new model provisioning, conventional install/uninstall, every relocation/hybrid case, full license/privacy review and broader acceptance remain open.

### 11. 5 records

`OWN-20261230-RELEASE-06`, `M87.001`, `M87.003`, `M87.004`, `M87.005`.

**Verified:** 35 focused application regression tests passed, reused for identical executable/source; 32/32 final-code distribution/evidence/controller tests passed with matching hashes, including installer fixtures; six frozen owner and reconstructed gates, actual native receipts and 18 studio layout/entry-point checks recorded.

**Open:** Not complete applicable full regression suite or all studio inference/output tests; no owner acceptance inferred; actual failures from memory guards preserved separately.

### 12. 8 records

`OWN-20261230-RELEASE-08`, `M88.001`, `M88.003`, `M88.004`, `M88.007`, `M88.008`, `OWN-20261230-RULE-06`, `OWN-20261230-RULE-12`.

**Verified:** Targeted 9c5aeda public distribution was explicitly owner-authorized after all six reconstructed native-plus-exit-zero gates. 11 new release assets verified by server SHA-256/size, unchanged historical assets and base parts retained; publication recorded at d49107d; issue #5 closed. No new branch or paid Actions run.

**Open:** This targeted authorized distribution update is published; it is not final full-spectrum acceptance, unrestricted authorization, original deadline compliance, or proof of every required release asset/model/license and fresh peer installation.

## Studio acceptance matrix

**81** checks aligned to bounded evidence. Original 16 detailed rows and their existing owner decisions remain intact; the separate native runtime list has 18 actual tabs. Text to Video and Model Training retain existing dedicated requirements/milestone records. No all-studio inference, new owner acceptance or general agent proof is inferred. Existing stronger acceptance flags are not downgraded.

- **Voiceover Studio:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Voice Cloning:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Character Actor Studio:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Image Studio:** T01 (PARTIALLY VERIFIED → PARTIALLY VERIFIED); T02 (VERIFIED PACKAGED / OWNER ACCEPTED → VERIFIED PACKAGED / OWNER ACCEPTED); T26 (VERIFIED PACKAGED / OWNER ACCEPTED → VERIFIED PACKAGED / OWNER ACCEPTED).
- **Image to Image:** T01 (VERIFIED PACKAGED CHANGED PATH → VERIFIED PACKAGED CHANGED PATH); T02 (VERIFIED PACKAGED CHANGED PATH → VERIFIED PACKAGED CHANGED PATH); T26 (PARTIALLY VERIFIED PACKAGED → PARTIALLY VERIFIED PACKAGED).
- **Avatar Studio:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Meme Maker:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **GIF Maker:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Unremembering:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **GGUF Chat:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (VERIFIED PACKAGED CHANGED PATH → VERIFIED PACKAGED CHANGED PATH); T03 (VERIFIED PACKAGED CHANGED PATH → VERIFIED PACKAGED CHANGED PATH); T04 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T20 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T21 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T25 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T27 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T05 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T06 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T07 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T10 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T11 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T13 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T14 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T15 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T17 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T18 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T19 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T22 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Personas:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T03 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T04 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T20 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T21 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T25 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T27 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T05 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T06 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T07 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T10 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Agent Studio:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (VERIFIED PACKAGED CHANGED PATH → VERIFIED PACKAGED CHANGED PATH); T05 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T06 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T07 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T10 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T27 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Print Studio:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Models:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Outputs:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).
- **Phone Access:** T01 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T02 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED); T26 (UNVERIFIED → PARTIALLY VERIFIED PACKAGED).

## Outstanding work remains binding

- Clean empty-cache peer install and independent peer model/dependency provisioning; distinct portable relocation and installer/uninstaller scenarios.
- Representative coding, agent/tool task quality, long context, model compatibility, memory/thread/I/O profiling, user-facing interruption and continuation; retain all original features, exact models and minimum hardware.
- Physical Android device acceptance, remaining all-studio inference/output/interaction checks, applicable full regression, licensing/privacy/provenance and future owner acceptance. No new roadmap deferrals. No broader product completion claim.
- Existing approved historical Image Studio/Image to Image/LongCat/Kontext exclusions remain only where explicitly authorized. All other original requirements remain binding.

The [release checklist](../../RELEASE_CHECKLIST.md) and [verification index](../development/VERIFICATION.md) distinguish this verified public update from full product completion.

## Subsequent January 1 evening checkpoint — 27B feasibility

The daytime 9c5aeda reconciliation above remains historical, with original evidence and statuses preserved. Owner-authorized source and evidence push `0a48e2d` added a distinct native ordinary Send repair, not a released executable. The [ten native records](../benchmarks/native-p0-gguf-20270101.json) preserve earlier pass/failure cases and exact candidate boundaries. Latest candidate `5cb7174` passed fresh 27B thinking-on and restart on the 16 GB i5 reference with USB weights, separate reasoning/final transcript, host export, no pending and released lock. Earlier native 7B fresh/long and GUI outcomes belong to their earlier candidates. The registry and GGUF Chat matrix add direct bounded evidence links; no statuses are promoted, no descriptions or owner acceptance flags are edited, and no requirements are deferred. Full issue #13, actual USB launch, remaining modes and cancellation, peer installation and broader quality remain open.
