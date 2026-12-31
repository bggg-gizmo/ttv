# Owner additive acceptance checklist — December 30

**In addition to the entire original RELEASE_CHECKLIST and 1,032 original registry IDs.** The original 145 checkboxes and all prior evidence remain unchanged. 19 newer existing checklist lines are indexed separately; this document enumerates 102 further specific traceability checks. It does not define a reduced release scope. Hardware and operating rules are binding/ongoing, not throwaway tasks; technical checks remain open unless exact evidence supports their specific scope, with owner acceptance separate. Only the specific straw-hat correction has direct new owner acceptance in this supplied transcript; do not infer overall studio acceptance. No extra roadmap decision.

## Hardware and portability

- [ ] OWN-20261230-HW-01 — Verify and support the Intel Core i5-1035G1 four-core/eight-thread CPU reference machine; do not raise the minimum silently.
  - **Evidence / status:** Reference CPU is binding; no new device run.
- [ ] OWN-20261230-HW-02 — Support 16 GB RAM as the production reference; document actual peak working set, commit and memory/paging for heavier tasks.
  - **Evidence / status:** Reference RAM binding; prior selected CPU measurements only.
- [ ] OWN-20261230-HW-03 — Support Intel UHD integrated graphics and Windows 10/11 x64 without requiring dedicated GPU, dedicated VRAM or CUDA.
  - **Evidence / status:** Binding CPU-first minimum.
- [ ] OWN-20261230-HW-04 — Native offline-first ordinary operation, with no mandatory cloud inference, subscription or system Python in delivered runtime.
  - **Evidence / status:** Existing selected packaged workflows; comprehensive offline final gate open.
- [ ] OWN-20261230-HW-05 — Preserve complete FAT32 portable deployment; each individual file ≤4,294,967,295 bytes, no oversized reconstruction on FAT32.
  - **Evidence / status:** Existing native sharding documented; full restore final gate open.
- [ ] OWN-20261230-HW-06 — Support relocatable drive letters and preserve owner USB app, engine, models, outputs, settings, source, verification and rollback. G: is the current owner's path, not a hard-coded peer dependency.
  - **Evidence / status:** Documented existing USB; no current peer launch proof.
- [ ] OWN-20261230-HW-07 — Support compatible native GGUF shards and indexed tensor files, distinct from multipart distribution; verify actual loader and every required part/hash.
  - **Evidence / status:** Existing selected shards evidenced; broader import open.
- [ ] OWN-20261230-HW-08 — Maintain optional onboard and explicitly authorized hybrid profiles without making either mandatory for portable use; compare actual storage/cache behavior.
  - **Evidence / status:** Open; drive/throughput not confirmed.
- [ ] OWN-20261230-HW-09 — Record actual model identity/revision, backend, quantization, context, latency, CPU/RAM, storage, results and cancellation on reference hardware; distinguish experimental candidates and proven production.
  - **Evidence / status:** Some receipts exist; complete per-feature proof open.
- [ ] OWN-20261230-HW-10 — Permit optional enhanced hardware where compatible without depending on it for baseline product; report genuine limitations empirically rather than dropping scope.
  - **Evidence / status:** Binding owner rule.
- [ ] OWN-20261230-HW-11 — Preserve quality, model choice, context and exactness; no silent fallback/substitution, automatic lower quality or imported data changes to meet constraints.
  - **Evidence / status:** Binding architecture/QA rule.
- [ ] OWN-20261230-HW-12 — Preserve approved BGGG icon, CMD build workflow and runtime reuse; verify actual portable packaged workflow, not only source.
  - **Evidence / status:** 2d880e2 development receipt; final package open.

## Owner and execution rules

- [ ] OWN-20261230-RULE-01 — All original and additive requirements remain binding; no removal, narrowing, omission, ID renumbering or owner-scope reinterpretation.
  - **Evidence / status:** 1,032 original IDs preserved.
- [ ] OWN-20261230-RULE-02 — Only explicit owner authorization may transfer a specifically named requirement to a post-release roadmap; track decision and scope separately from priority or blocker.
  - **Evidence / status:** Only authorized Image Studio expansion and two named editors recorded.
- [ ] OWN-20261230-RULE-03 — Keep accepted audio and initial Image Studio preserved; do not retest or redesign accepted unchanged functionality without demonstrated regression or express direction.
  - **Evidence / status:** Owner accepted four initial gates.
- [ ] OWN-20261230-RULE-04 — Preserve approved hat output; do not reopen it. Obtain owner judgment on generated full-body head correction separately from overall Image to Image.
  - **Evidence / status:** Hat owner accepted; head output reported ready, approval not evidenced.
- [ ] OWN-20261230-RULE-05 — Genuine training remains mandatory; no deferral inferred from timing, difficulty or retrieval mechanism.
  - **Evidence / status:** Local verification reported; raw receipt pending.
- [ ] OWN-20261230-RULE-06 — Owner-fixed 11 PM December 30 deadline; plan final verification/release preparation by second remaining usage cycle; no false pass or publication without explicit approval.
  - **Evidence / status:** Target not evidence of readiness.
- [ ] OWN-20261230-RULE-07 — Use deterministic recovery; read existing relevant receipts, working tree and branch states once; avoid repeating successful inference, downloads, research or broad tests absent changes.
  - **Evidence / status:** Existing journal implementation and selected receipts.
- [ ] OWN-20261230-RULE-08 — Launch long independent operations durably only when authorized; continue independent productive implementation instead of waiting or repeated polling; serialize competing heavy reference-CPU operations.
  - **Evidence / status:** Current journal/resource guard partially evidenced.
- [ ] OWN-20261230-RULE-09 — Commit/push meaningful completed milestones to both established branches within authorized development workflow; preserve rollback, source snapshots and checkpoint before usage cutoff.
  - **Evidence / status:** Existing paired branch pushes; local newer source unknown.
- [ ] OWN-20261230-RULE-10 — Use source/actual inference/packaging/owner acceptance as distinct evidence axes; never fabricate results, substitute simulations or infer full scope from control presence.
  - **Evidence / status:** Binding evidence rule.
- [ ] OWN-20261230-RULE-11 — Only use GitHub Actions/paid CI if separately authorized by owner; current rule is no GitHub Actions and no paid CI.
  - **Evidence / status:** Current workflow deliberately inert.
- [ ] OWN-20261230-RULE-12 — Maintain authorizations and revocation for all consequential external changes; user-approved publication separate from docs/code development.
  - **Evidence / status:** Binding rule; this review does not authorize final release.
- [ ] OWN-20261230-RULE-13 — Preserve and exclude private user media, credentials, exact private prompts, logs and local identity paths from public releases; verify licenses and provenance; no history rewrite/delete without express owner approval.
  - **Evidence / status:** Historical privacy gate open.
- [ ] OWN-20261230-RULE-14 — Maintain full item-by-item execution sequence and all original authoritative docs; save new evidence, blockers and next steps rather than rewriting unchanged directives.
  - **Evidence / status:** Review preservation and source index.
- [ ] OWN-20261230-RULE-15 — When approaching usage exhaustion secure completed changes, commits, receipts and deterministic recovery first; do not wait until 10% to preserve important work.
  - **Evidence / status:** Owner workflow requirement.
- [ ] OWN-20261230-RULE-16 — No optional expansion classified post-release unless explicitly authorized by owner even if implementation is incomplete; research remains a binding activity but not a proven capability.
  - **Evidence / status:** Owner Dec 30 clarification.

## Image to Image hands-on requirements

- [ ] OWN-20261230-I2I-01 — Show a basic ghosted example prompt which progressively fades/clears while typing, never requiring manual deletion and never entering actual submitted prompt.
  - **Evidence / status:** Frozen guided-edit receipt 78fb17f; precise visual interpretation needs owner check.
- [ ] OWN-20261230-I2I-02 — Clearly identify instruction/reference editors, masked inpainting and conventional img2img; show exact selected model role, installation and inference status.
  - **Evidence / status:** Current implementation in image_model_status.py, image_panel.py; user UX gate open.
- [ ] OWN-20261230-I2I-03 — Provide explicit optional Save prompt JSON control independent of automatic image sidecars; retain literal prompt/settings and optional negative prompt.
  - **Evidence / status:** Frozen guided-edit receipt; verify expected visibility.
- [ ] OWN-20261230-I2I-04 — Support actual source selection, guided intent, painted/masked selected-area editing, inpainting/outpainting and pixel protection with input-aspect matching; do not silently submit examples.
  - **Evidence / status:** Some real and focused frozen evidence; full acceptance open.
- [ ] OWN-20261230-I2I-05 — Keep ordinary native workflow accessible through UI, not private scripts; preserve model choices, prompts, seeds, dimensions, steps, guidance, feather, strength and preservation controls where supported.
  - **Evidence / status:** Partial native source/receipt; latest focused package pending.
- [ ] OWN-20261230-I2I-06 — Provide real source-conditioned selected-region Mage inference, preserve protected surrounding regions, inspect actual generated output and compare; do not substitute a synthetic response for execution proof.
  - **Evidence / status:** Local actual runs reported; source tests fixture; latest packaged gate open.
- [ ] OWN-20261230-I2I-07 — Preserve owner-approved background, shirtless portrait and Hawaiian shirt outputs without unnecessary recurrence.
  - **Evidence / status:** Owner approval recorded.
- [x] OWN-20261230-I2I-08 — Preserve explicit owner-accepted focused hat correction; no new render unless owner requests/regression requires.
  - **Evidence / status:** Owner accepted from transcript.
- [ ] OWN-20261230-I2I-09 — Present existing focused full-body correction and obtain owner acceptance; preserve recognizable identity, plausible adult anatomy, full-body composition, beach and approved elements.
  - **Evidence / status:** Generated result reported; owner judgment not evidenced.
- [ ] OWN-20261230-I2I-10 — Respect the two explicit heavyweight model exceptions exactly, preserve verified assets/backends and accurate inference-unverified visible models, do not rerun before release.
  - **Evidence / status:** Owner-approved exceptions, not general image deferral.
- [ ] OWN-20261230-I2I-11 — Evaluate actual image model compatibility, licenses, output quality, role and required components; preserve all approved research outside expressly deferred scopes.
  - **Evidence / status:** Installed is not inference verified.
- [ ] OWN-20261230-I2I-12 — Use genuine matched model-specific source and packaged evidence; owner alone accepts overall Image to Image gate.
  - **Evidence / status:** Open.

## GGUF Chat and Personas

- [ ] OWN-20261230-CHAT-01 — Improve cluttered native Chat UI; conversation and composer foremost; context-sensitive model, memory, attachment, settings and artifact controls; preserve all functionality.
  - **Evidence / status:** Some grouping implemented; hands-on layout approval open.
- [ ] OWN-20261230-CHAT-02 — Show processing, attachment readiness, actual selected-file content ingestion, error and submitted states; reject failed or not-yet-processed attachment submission.
  - **Evidence / status:** Frozen 2d880e2 changed-path evidence.
- [ ] OWN-20261230-CHAT-03 — Support actual PDF, JSON, text and supported code/document ingestion; clearly disclose bounds/limitations and unsupported media or OCR; preserve real content.
  - **Evidence / status:** Reader and actual extraction present; broader coverage/limits open.
- [ ] OWN-20261230-CHAT-04 — Persist unsent draft and already extracted attachment by conversation across switch/restart; prevent switch disrupting active generation; preserve failed/canceled turn work.
  - **Evidence / status:** Frozen 2d880e2 evidence.
- [ ] OWN-20261230-CHAT-05 — Ordinary typed request to continue should resume the previous answer, not require a specific button or rewrite existing content.
  - **Evidence / status:** Concrete gap: current normal Send does not set continuation flag.
- [ ] OWN-20261230-CHAT-06 — Continue from exact stopping point; preserve original text/code/artifacts, append only missing text, avoid replay and unnecessary repetition including practical non-exact cases.
  - **Evidence / status:** Source fixture tests exact overlap; ordinary typed and real-model behavior open.
- [ ] OWN-20261230-CHAT-07 — Preserve full durable conversation history, user instructions, project state, memory and artifacts across interruption/restart/model changes where compatible.
  - **Evidence / status:** Existing partial durable context; long-project acceptance open.
- [ ] OWN-20261230-CHAT-08 — Use token-aware context sizing, pinned memory and rolling compaction; preserve original records, expose context use and omissions; do not silently drop requirements.
  - **Evidence / status:** Source partial; long cross-session verification open.
- [ ] OWN-20261230-CHAT-09 — Provide real streaming responses, immediate user message, stable typing and visible generation/model status, incomplete response indication, continuation action and progress; no misleading state.
  - **Evidence / status:** Existing source and selected tests; owner runtime UX open.
- [ ] OWN-20261230-CHAT-10 — Preserve explicit model selection, exact quantization and suitable coding routing; allow user control without silent switching.
  - **Evidence / status:** Existing selected model/routing; broad model acceptance open.
- [ ] OWN-20261230-CHAT-11 — Recover exact recommended Qwen 27B model variant and quantization from original research, identify availability/license, CPU/USB/RAM/context compatibility and measure actual coding quality.
  - **Evidence / status:** Exact variant not established by supplied docs; compatible 27B research retained, 6 GiB importer gate.
- [ ] OWN-20261230-CHAT-12 — Investigate stronger coding model availability without removing current practical local Coder 3B/7B or assuming larger parameter count proves suitability.
  - **Evidence / status:** Existing Coder evidence, broader research open.
- [ ] OWN-20261230-CHAT-13 — Measure actual token allotment, context handling, prompt processing, KV-cache, model reuse, CPU threads and responsiveness without arbitrary accuracy or context loss.
  - **Evidence / status:** Short paired Coder CPU data only.
- [ ] OWN-20261230-CHAT-14 — When user asks for a file, produce actual requested native format plus companion TXT as a connected task operation, without relying solely on manual export.
  - **Evidence / status:** Concrete gap: current user must use manual save controls.
- [ ] OWN-20261230-CHAT-15 — Generate complete Python, Rust, GDScript, HTML, JavaScript, JSON, PDF and other supported native outputs and companion TXT; binary document must actually be valid and readable.
  - **Evidence / status:** Rust/GDScript/PDF and text-pair frozen changed-path verified; broad intent-delivery open.
- [ ] OWN-20261230-CHAT-16 — Support complete multi-file projects and coherent edits, existing project inspection, valid artifact naming, visible outputs and error recovery; no pseudocode or omitted implementation presented as finished.
  - **Evidence / status:** No full end-to-end proof.
- [ ] OWN-20261230-CHAT-17 — Preserve native chat/personas, selection, creation, editable instructions/avatar and history; no mandatory image or server; all previously working features remain.
  - **Evidence / status:** Existing native tabs and model paths.
- [ ] OWN-20261230-CHAT-18 — Provide explicit reasoning visibility default ON configurable in Settings, show actual provider-returned supported model reasoning separately from answer and tool logs; preserve interrupted reasoning, never invent hidden reasoning.
  - **Evidence / status:** 525747f source tests; actual provider/included EXE evidence pending.
- [ ] OWN-20261230-CHAT-19 — Fully connect relevant native controls (context, attachments, model, settings, outputs, skills, actual backend) and verify with selected real model.
  - **Evidence / status:** Partial source/frozen receipts; full acceptance open.
- [ ] OWN-20261230-CHAT-20 — Expose long response support, numbered continuation where required, cross-session recall and meaningful task context without losing prior source or user decisions.
  - **Evidence / status:** Original directive; broad scenario open.

## Persistent knowledge, skills and genuine model training

- [ ] OWN-20261230-TRAIN-01 — Teach TTV new procedures, programming languages and domain information through persistent local knowledge and reusable skills; create/import/edit/enable/disable/invoke.
  - **Evidence / status:** Packaged skill/retrieval receipt 2d880e2.
- [ ] OWN-20261230-TRAIN-02 — Use relevant bounded retrieval in native chat and active agents, show which skills used, preserve settings and knowledge across restart; do not let skills confer permissions.
  - **Evidence / status:** Initial integration evidenced; full acceptance open.
- [ ] OWN-20261230-TRAIN-03 — Provide genuine training and fine-tuning with demonstrable trainable parameter/weight updates; retrieval, prompt injection and reference conditioning do not qualify.
  - **Evidence / status:** Local CPU check reported successful; raw receipt not recovered.
- [ ] OWN-20261230-TRAIN-04 — Support architecture-compatible LoRA/PEFT and actual adaptation; distinguish trainable format/base from GGUF inference format and avoid unsupported claims.
  - **Evidence / status:** Local implementation reported; precise compatibility evidence pending.
- [ ] OWN-20261230-TRAIN-05 — Dataset creation/import/validation, management, provenance, suitability and rights; real authorized training data and clear labels for synthetic or teacher-generated material.
  - **Evidence / status:** Earlier voice dataset preparation exists; genuine general training evidence pending.
- [ ] OWN-20261230-TRAIN-06 — Training configuration (base/model/adaptation method, reproducible settings and resource requirements), actual progress and error/cancellation reporting.
  - **Evidence / status:** Local implementation claimed; implementation proof pending.
- [ ] OWN-20261230-TRAIN-07 — Real checkpoints save/load/resume and interrupted training recovery where supported; preserve original base/weights and compare expected actual results.
  - **Evidence / status:** Receipt pending, do not rerun first.
- [ ] OWN-20261230-TRAIN-08 — Evaluate actual weight update, quality and capability changes, not just a saved file or loss message; preserve training logs/status and limits.
  - **Evidence / status:** Reported check successful; exact empirical evidence missing.
- [ ] OWN-20261230-TRAIN-09 — Export, discover, select and genuinely reload/reuse trained adapters/models in compatible native inference, preserving lineage and pairing to base.
  - **Evidence / status:** Adapter-reload receipt pending; final native integration open.
- [ ] OWN-20261230-TRAIN-10 — Support practical CPU-compatible methods on floor hardware and optional stronger hardware; verify architecture, licensing, portability/FAT32 and resource needs.
  - **Evidence / status:** Binding scope; not deferred.
- [ ] OWN-20261230-TRAIN-11 — Maintain distinct reusable voice profiles/reference conditioning, voice training dataset prep and genuine trained voices/weights; preserve owner-accepted audio.
  - **Evidence / status:** Existing audio accepted; training claims require real weights.
- [ ] OWN-20261230-TRAIN-12 — Capture actual weight-update, checkpoint-resume and adapter-reload receipts from today's independently run check; no duplicate training until evidence recovered.
  - **Evidence / status:** Local reported; current GitHub source does not show newer training changes.

## Agentic AI and Coding, native computer use

- [ ] OWN-20261230-AGENT-01 — Fully functional local model-agnostic agent environment integrated with TTV; preserve saved agents, configurable roles/models/instructions, task history, memory, artifacts and UI.
  - **Evidence / status:** Initial Agent Studio exists; full parity not established.
- [ ] OWN-20261230-AGENT-02 — Authorized workspace file/folder inspection, read/create/edit/view, actual project navigation, structured file tools and output verification; enforce scope independently of model output.
  - **Evidence / status:** Initial actual file path verified; broader view/navigation open.
- [ ] OWN-20261230-AGENT-03 — Permission-controlled real commands, application and desktop interaction within owner-approved tasks; actual native visual/semantic computer use, screen observation and mouse/keyboard control with auditable authorization.
  - **Evidence / status:** Actual command passed; browser/desktop tools explicitly remain separate work.
- [ ] OWN-20261230-AGENT-04 — Support authorized coding, project implementation, dependency management/build/testing/debugging and actual artifacts; no simulated success or incomplete source represented as done.
  - **Evidence / status:** Actual model-driven command verified; broad project workflow unproven.
- [ ] OWN-20261230-AGENT-05 — Support authorized Git/GitHub end-to-end project workflow, inspect/implement/test/review then specifically approved commit/push, preserving branch and deliverable identity; report genuine results.
  - **Evidence / status:** Command tool not proof of end-to-end workflow.
- [ ] OWN-20261230-AGENT-06 — Keep user informed of live task plans/progress, actual tool calls/results, errors, observations, milestones, artifacts and independent verification.
  - **Evidence / status:** Some progress/events stored; broad native workflow open.
- [ ] OWN-20261230-AGENT-07 — Agent Studio shows actual provider-supplied model reasoning separately, ON by default with shared configurable setting; do not equate tool log or fabricated hidden reasoning with genuine reasoning.
  - **Evidence / status:** Concrete gap: AgentLibrary.run lacks reasoning callback; ChatPane only.
- [ ] OWN-20261230-AGENT-08 — Talk to agent during active work: add notes, steer, interrupt, update requirements, pause/resume/cancel without unnecessarily restarting completed tasks.
  - **Evidence / status:** Controls and focused tests present; full long real-model acceptance open.
- [ ] OWN-20261230-AGENT-09 — Maintain durable task/context/artifact history and actual tool results on interruptions; resume only with appropriate permissions; reject stale proposals and lost context.
  - **Evidence / status:** Initial recovery and stale proposal checks present.
- [ ] OWN-20261230-AGENT-10 — Separate regular, Ask, Task and explicitly scoped unattended modes; enforce revocable owner-granted permissions; no model-generated or untrusted instruction grants authority.
  - **Evidence / status:** Initial broker source/changed-path tests; broad controls open.
- [ ] OWN-20261230-AGENT-11 — Destructive or consequential operations and external actions require appropriate explicit authorization. Account-level command grant is not an OS sandbox; do not mislabel it.
  - **Evidence / status:** Current warning present; complete audit open.
- [ ] OWN-20261230-AGENT-12 — Use Harnessman-dev and K0B0L compatible existing functionality as extensively as appropriate, preserve attribution and license provenance; avoid unnecessary duplication.
  - **Evidence / status:** Owner reuse permission recorded; no Harnessman code copied as of audit.
- [ ] OWN-20261230-AGENT-13 — Support native model-agnostic structured tool calls, adapter/runtime separation, reusable skills and compatible MCP/integration paths with independent permissions and verification.
  - **Evidence / status:** Initial bounded broker; full universal harness open.
- [ ] OWN-20261230-AGENT-14 — Provide supervisor/task coordination, resource-aware sequential/concurrent/hybrid/auto scheduling, durable recovery and independent acceptance evidence as in original directive.
  - **Evidence / status:** Related primitives exist; full supervisor/swarm not proven.
- [ ] OWN-20261230-AGENT-15 — Maintain owner-authorized local monitoring/notification and optional enrolled device ecosystem within documented permission, privacy and safety boundaries; never assume authorization from a discovered device.
  - **Evidence / status:** Original research and acceptance scope, no completion evidence.
- [ ] OWN-20261230-AGENT-16 — Verify complete owner-approved benign applied tasks through native model-driven execution and actual output checks, not source fixtures or a generic command capability alone.
  - **Evidence / status:** 108.8s Coder 3B command is one bounded proof, not full Codex parity.

## General performance and deployment

- [ ] OWN-20261230-PERF-01 — Investigate actual token usage/allotment, prompt processing, generation throughput, context/KV-cache memory, CPU threading/batching and streaming responsiveness.
  - **Evidence / status:** Measured short Coder local reply; full profiling open.
- [ ] OWN-20261230-PERF-02 — Treat Input → Drive → CPU → Drive → Output as a hypothesis; measure actual I/O phases, RAM/paging and intermediate operations rather than assume causality.
  - **Evidence / status:** No comparative storage trace established.
- [ ] OWN-20261230-PERF-03 — Use exact model/quantization/context/workload matching and evaluate speed versus output quality; avoid arbitrary reductions in context/accuracy.
  - **Evidence / status:** Binding rule.
- [ ] OWN-20261230-PERF-04 — Use compatible owned model reuse, caching and memory mapping where measured beneficial; release resources appropriately; preserve portability and other workflows.
  - **Evidence / status:** Turn-scoped reuse recorded; broad residency/cache/CPU improvements open.
- [ ] OWN-20261230-PERF-05 — Benchmark portable, onboard and explicitly authorized hybrid profiles; protect original assets, exact data and portable default.
  - **Evidence / status:** Full comparison open.
- [ ] OWN-20261230-PERF-06 — Maintain XIE and SNUFE approved conceptual/research scope and empirical validation; ordinary orchestration or sharding is not learned federation or extreme-inference verification.
  - **Evidence / status:** Original M62–M72 preserved; no full implementation evidenced.

## Remaining production and release verification

- [ ] OWN-20261230-RELEASE-01 — Preserve and complete all existing native media studios, Text to Video, avatar, meme, GIF, Unremembering, print/depth and genuine 3D requirements; preserve original artwork/assets and accurate capability descriptions.
  - **Evidence / status:** Selected media evidence, complete scope open.
- [ ] OWN-20261230-RELEASE-02 — Photo Retouch and all its originally approved features remain binding, last in development order; no automatic post-release deferral.
  - **Evidence / status:** Not owner-deferred as a whole.
- [ ] OWN-20261230-RELEASE-03 — Maintain Android companion private/owner-authorized controls and explicit enrolled device participation scope; distinguish shipped minimal client, authorized research and actual physical-device acceptance.
  - **Evidence / status:** APK source/signature reported; device proof pending.
- [ ] OWN-20261230-RELEASE-04 — Verify final Windows portable exe identifies exact source commit, hash, build/version and actual runtime; preserve approved visual assets, output paths, model assets and rollback.
  - **Evidence / status:** Latest documented development delivery 2d880e2; final build not established.
- [ ] OWN-20261230-RELEASE-05 — Verify clean peer portable relocation, installer/uninstaller and actual multipart archive/model restoration, per-part hashes and FAT32 limits; prevent deletion of unrelated user data.
  - **Evidence / status:** Historical selected restoration test; final package gate open.
- [ ] OWN-20261230-RELEASE-06 — Check existing verified functionality and all changed production paths; full applicable regression with exact passes/failures/skips and reasons; inspect actual artifacts.
  - **Evidence / status:** Historical tests and targeted receipts only.
- [ ] OWN-20261230-RELEASE-07 — Ensure public package excludes private data and preserves licensing/attribution, source, EXE, APK, runtime/model manifests, checksum, restore instructions, known limitations, research status and release notes.
  - **Evidence / status:** Final privacy/license/distribution gate open.
- [ ] OWN-20261230-RELEASE-08 — Prepare release artifacts for explicit owner publication approval; no release claim because time expires. Record remaining specific blockers and exact owner decisions.
  - **Evidence / status:** No final release authorized.