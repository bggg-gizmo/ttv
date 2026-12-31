# TTV — Resume Development and Owner Priority Directive

Resume from `docs/DEVELOPMENT_CHECKPOINT.md`, the existing requirements registry, execution journals, and our established project context. Recover the cooldown completion receipts, commit the outstanding checkpoint changes, and push both branches.

**December 30, 2026 remains the fixed release deadline.** We are reorganizing development priorities to meet our commitment to users, not postponing the release to accommodate development delays.

## 1. Finish Image to Image

I inspected all three Mage outputs.

- Beach background replacement: APPROVED.
- Shirtless modification: APPROVED.
- Hawaiian shirt replacement: APPROVED.
- Straw hat placement: REJECTED.

The hat is the ONLY issue with the Hawaiian image. Preserve everything else about that approved result. Correct the hat so it is properly worn on top of the head, rather than appearing as a floating brim behind it.

Additionally, use the approved shirtless beach image to simulate the camera moving ten steps backward, revealing the entire body from head to feet, wearing swim trunks and standing beside a surfboard. Preserve recognizable facial features, hair and the beach environment. Ensure plausible anatomy, proportions, perspective and ground contact through genuine source-conditioned editing and outpainting as appropriate.

Use the durable execution journal. If Mage struggles, utilize the already provisioned LongCat or Kontext alternatives rather than repeatedly attempting identical unsuccessful generations.

### Additional Image to Image requirements from my hands-on testing

- Display a basic example prompt as ghosted instructional text. The user should not need to manually delete it. It should progressively clear as the user types, rather than disappearing entirely on the first keystroke. Ghosted text must never accidentally become part of the submitted prompt.
- Make it considerably clearer which models are specifically intended for Image to Image. Distinguish instruction editors, conventional image-to-image models, conditioning models and other specialist components. Clearly distinguish installed, inference-verified and unverified models.
- Restore or expose the option to save prompts to JSON. This must remain optional and independent of automatic image metadata or sidecar generation.
- Preserve all existing controls, functionality, approved outputs and model assets.

Complete the outstanding development packaging using the established CMD build procedure, existing BGGG icon, runtime reuse and rollback protection. Verify changed delivery behavior without repeating successful inference, acquisition or accepted functionality tests.

Present the two remaining image results for my inspection. If I approve them and explicitly accept the studio, record initial release acceptance and transfer the authorized remaining Image to Image expansion to its post-release roadmap.

## 2. Revised Development Order

Once Image to Image is accepted:

1. Agentic AI and Coding, including GGUF Chat.
2. Text to Video.
3. Remaining workstreams under their existing requirements.
4. Photo Retouch last, or transfer its remaining development to the post-release roadmap if time requires.

Photo Retouch is explicitly deprioritized due to time constraints. Preserve its requirements, existing implementation and model research.

Do not independently defer other workstreams or reduce their requirements.

## 3. GGUF Chat — Owner Testing Notes and Requirements

### UI/UX

- Improve the current layout. It is somewhat cluttered and needs better organization and utilization of available space.
- Preserve all existing functionality while improving accessibility, readability and workflow.
- Clearly indicate when an attachment has been successfully attached, processed and is ready for the model to use.
- Display attachment names, readiness states and genuine processing errors.
- Ensure attachment content is actually available to the selected model rather than merely displaying an attachment indicator.

### Conversation continuity

- Fix the current behavior where asking the model to continue causes it to rewrite everything it previously generated.
- Continuation must resume from the correct stopping point without unnecessarily repeating existing content.
- Preserve conversation state, generated artifacts, task progress, relevant context and persistent memory.
- Implement effective context compaction and retrieval without silently discarding important requirements or prior decisions.

### Coding models and performance

- Improve coding-model availability and performance.
- Investigate the recommended Qwen 27B model for this hardware and portable architecture. Identify the exact model variant, suitable quantization, context requirements, storage requirements and realistic CPU execution characteristics.
- Reuse our existing model research, manifests and infrastructure rather than restarting research from scratch.
- Optimize token allocation, context handling, prompt processing, thread allocation, batching, KV-cache management, memory mapping and inference settings where supported.
- Improve generation speed without unnecessarily sacrificing accuracy or coding capability.
- Measure actual performance and distinguish verified compatibility from theoretical compatibility.
- Preserve existing model choices and automatic discovery.

### File and artifact generation

When I request a file, provide both a plain-text `.txt` representation and the actual requested file format.

For example, Python requests should produce both `.txt` and `.py`, Rust requests both `.txt` and `.rs`, GDScript requests both `.txt` and `.gd`, and PDF requests both a meaningful plain-text representation and a genuine valid `.pdf`.

Apply this behavior across supported languages and document formats. Binary formats must be generated correctly rather than merely renaming text files.

Generated artifacts must be complete, accessible, correctly named and saved to the intended output location. No pseudocode, omitted functions, placeholder implementations or fabricated success reports.

### Learning, knowledge and skills

- Provide a functional mechanism for teaching the system information, programming languages, procedures and capabilities it does not currently know.
- Support persistent knowledge ingestion, retrieval, reusable skills, examples and instructional material.
- Support appropriate model adaptation or training workflows where technically feasible.
- Clearly distinguish persistent knowledge, retrieval augmentation, skill acquisition and actual model-weight training.
- Integrate these capabilities into the existing chat and agentic architecture rather than leaving disconnected interfaces.
- Allow users to install, create, edit, manage and invoke skills.

### Reasoning visibility

- Display model-provided reasoning output where supported, enabled by default and configurable in Settings.
- Provide transparent task plans, progress, tool calls, observations, decisions, errors and verification results.
- Do not fabricate reasoning traces for models that do not expose them.
- Preserve a clear distinction between model reasoning output, execution logs and user-facing answers.

Everything must be genuinely connected and functional, not merely represented by UI controls.

## 4. Agentic AI and Coding

The objective is a fully functional local agentic environment comparable in practical workflow to Codex, operating within TTV's existing offline-first, CPU-first and portable architecture.

Reuse the existing Harnessman and K0B0L implementations wherever appropriate. Inspect and integrate their relevant functionality instead of unnecessarily rebuilding capabilities that already exist.

### Computer interaction and execution

- Enable comprehensive, permission-controlled computer interaction.
- Support reading, writing, creating, editing, inspecting and viewing files and directories.
- Support command execution, application interaction, desktop observation and relevant computer-use capabilities.
- Support project inspection, dependency management, compilation, debugging, testing and artifact generation.
- Maintain persistent task context across multiple operations and interruptions.
- Support authorized Git and GitHub workflows, including repository inspection, implementation, commits and pushes.
- If I request that it implement a project and publish the authorized changes to my GitHub repository, it must be capable of completing the actual workflow and reporting genuine results.
- Preserve existing permission controls, security boundaries, credential handling, privacy protections and user authorization requirements.
- Do not use paid GitHub Actions.

### Interactive agent operation

- Allow me to communicate with the agent while it is actively working.
- Support interruptions, additional instructions, corrections, notes, priority changes, pause, resume and cancellation.
- Incorporate new instructions into the active task without unnecessarily restarting completed work.
- Maintain durable execution state so interrupted tasks can recover.
- Keep me informed through meaningful progress updates, completed milestones, blockers, tool activity and actual results.
- Expose supported model reasoning output by default, with a Settings toggle.
- Provide observable planning and execution records without inventing hidden reasoning.

### Architecture and integration

Preserve and advance the existing agentic architecture, including tool calling, supervisors, swarms, Guard Dogs, skills, persistent context, model routing, distributed inference and the existing TTV-XIE and TTV-SNUFE requirements.

Reuse compatible Harnessman and K0B0L components as extensively as appropriate. Maintain the full existing requirements and do not silently substitute mock implementations for functional capabilities.

Prioritize genuine end-to-end execution and native integration.

## 5. General Performance Refinement

Investigate token usage, token allocation and overall inference efficiency across TTV.

The current portable execution pathway may introduce unnecessary latency through repeated storage access:

`Input → Drive → CPU → Drive → Output`

This is a hypothesis, not a confirmed bottleneck.

Measure actual CPU utilization, memory pressure, storage throughput, model loading, prompt processing, token generation and intermediate file operations before making architectural changes.

Where beneficial, optimize:

- Repeated disk reads and writes.
- Unnecessary intermediate serialization.
- Model residency and reuse.
- Memory mapping and caching.
- CPU thread allocation.
- Prompt processing and context management.
- Streaming responsiveness.
- Temporary workspace placement.
- Portable, onboard and hybrid execution pathways.

Preserve FAT32 compatibility, portability, offline operation and the ability to run on the Intel i5-1035G1 with 16 GB RAM and integrated graphics.

The current performance is usable within reason. Optimize genuine bottlenecks without allowing speculative optimization to derail the release schedule.

## 6. Execution Discipline

- Preserve all 1,032 existing requirement IDs and incorporate these additional owner notes without losing previous requirements.
- Preserve every existing feature and accepted studio.
- Do not reopen accepted functionality without evidence of an actual regression.
- Do not repeat successful inference, acquisition, benchmarks or comprehensive regression campaigns unnecessarily.
- Verify new and changed functionality through focused tests and genuine end-to-end execution.
- Begin lengthy independent model acquisitions and operations early, allowing them to run concurrently with productive implementation where hardware resources permit.
- Use durable journals and independent workers for lengthy operations.
- Commit and push meaningful milestones continuously to both established branches.
- Preserve rollback builds, source archives, model manifests, integrity receipts and licensing notices.
- Keep private photographs, prompts, credentials and personal test assets out of public commits.
- No placeholders, mock functionality, omitted implementations or false completion claims.
- No unnecessary documentation churn, repeated polling or redundant research.
- No final release publication without owner authorization.
- Only owner/team acceptance can close studio gates or authorize additional roadmap exceptions.

Use the remaining development time aggressively but efficiently. Continue implementation rather than spending the allowance restating plans.

At 10% usage remaining, preserve and push the current milestone, record exact continuation instructions, and ensure lengthy operations can continue independently during cooldown.

We have a fixed release deadline and substantial work remaining. Stay on target, reuse what we have already built, and deliver genuine working functionality.

Let's rock this out.