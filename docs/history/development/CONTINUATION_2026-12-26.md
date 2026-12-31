# BGGG — TTV (Text to Various)
## Full-Spectrum Development Continuation — December 26, 2026

Continue the existing TTV project from the latest actual development state.

I am providing the latest development transcript, original development notes, tester screenshots, numbered acceptance requirements and previous full-spectrum development instructions.

Read the supplied material in full. Reconcile it with the actual repository, working tree, USB installation, verification evidence and persistent project documentation.

This is a continuation of an existing project, not a new project, redesign proposal or request for a reduced implementation.

All previously established mandatory requirements remain in force.

## 1. Correct interpretation of previous session interruptions

Previous development sessions were interrupted by account usage exhaustion and an automatic approval review that reported a usage-limit-related failure to execute a command.

Do not interpret usage exhaustion as a permanent prohibition on continuing TTV development.

Do not invent statements that OpenAI has permanently prohibited work on this project when the actual message only reports a usage limit, an interrupted execution or a temporary approval failure.

Distinguish between:

- Account usage exhaustion.
- Context-window exhaustion.
- Interrupted execution.
- Commands that were never executed.
- Failed commands.
- Failed application tests.
- Temporary approval requirements.
- Actual security restrictions.

These are separate operational conditions.

When usage becomes available again, inspect the actual state and resume authorized development.

Respect applicable approval and security controls. Do not bypass them. Equally, do not expand a restriction on a particular operation into an unsupported prohibition on unrelated authorized development work.

If an operation remains blocked, record its exact status and continue independent authorized tasks where possible.

Never record an unexecuted test as a failed inference test.

Never erase previous successful verification evidence because a later session ran out of usage.

## 2. Preserve the known working baseline

The existing Qwen implementation and other previously verified functionality worked before this development round.

I have already tested existing functionality.

Do not repeatedly treat established working components as though they have never worked.

Preserve historical verification results.

Distinguish between historical verification, current source verification, current packaged verification and final release acceptance.

Perform targeted regression tests when changes affect previously working functionality.

Do not unnecessarily reinstall working models, replace functional engines, duplicate large downloads or rebuild unchanged dependencies.

Do not silently change selected models.

Do not remove working models or features.

Do not confuse a newly introduced regression with a component that never worked.

## 3. Inspect the current development state

The latest transcript contains the following recorded checkpoints:

- Git HEAD: a543bc8.
- Branch: feature/phone-personas-media-studio.
- USB installation previously located at G:\TTV.
- USB executable: G:\TTV\app\BGGremlin-TTV.exe.
- Recorded executable size: 86,563,879 bytes.
- Recorded executable modification time: December 26, 2026, 10:35:20 AM.
- Full source test suite increased from 257 passing tests to 259 passing tests.
- Latest focused image-panel and FLUX backend test run passed 10 tests.
- Hyper-SD15 and LCM LoRA assets were present.
- Dolphin Q3 installation was recorded.
- Existing Qwen functionality had previously been established.
- Coding-model website verification produced actual inference activity.
- Additional FLUX-related model installation and Qwen3-4B download activity were recorded.
- TripoSR was being investigated for genuine image-to-3D reconstruction.

These are historical checkpoints, not instructions to revert to that commit or build.

Verify the current actual state.

Inspect Git status, HEAD, branch, working-tree changes, running processes, pending downloads, verification logs, current executable and USB availability.

Preserve all uncommitted work.

Determine whether the latest source changes have been packaged into the USB executable.

Do not assume that a successful source test means the currently running executable contains that source.

Do not hardcode the USB drive letter.

## 4. Read and preserve the complete requirements

Read all relevant project documentation, including:

- AGENTS.md where applicable.
- GOAL.md.
- README.md.
- RELEASE_CHECKLIST.md.
- docs/DELIVERY_PLAN.md.
- docs/FULL_SPECTRUM_REQUIREMENTS.md.
- Original development notes.
- Numbered acceptance checklist.
- Tester screenshots.
- Previous full-spectrum prompt.
- Latest development transcript.
- Existing build and verification documentation.
- Model inventory and licensing documentation.

Maintain every original requirement.

Do not silently remove, simplify, minimize, omit or replace requirements.

Every function and feature remains equally important to final release acceptance.

Implementation order may follow technical dependencies, but implementation order does not determine feature importance.

## 5. Persistent development checkpoint

Create or maintain a persistent development checkpoint in the repository.

Use an existing equivalent document if one already exists. Otherwise create docs/DEVELOPMENT_CHECKPOINT.md.

Maintain the checkpoint throughout development, not merely when the session is about to end.

Record:

- Current development objective.
- Current Git revision and branch.
- Relevant working-tree changes.
- Files modified.
- Implementation details.
- Completed acceptance requirements.
- Source tests completed.
- Packaged executable tests completed.
- Actual inference tests completed.
- Generated verification artifacts.
- Known regressions.
- Remaining requirements.
- Background processes and their logs.
- Active model downloads and their destinations.
- Pending build operations.
- Actual blockers.
- Required owner decisions.
- Exact next actionable development step.

Update the checkpoint after meaningful implementation and verification milestones.

The checkpoint must make it possible for a new session to resume efficiently without reconstructing the entire project.

Never fabricate progress or mark incomplete work complete.

## 6. Use time, context and usage efficiently

Implementation thoroughness is mandatory.

Repeated investigation of unchanged code is not.

Avoid repeatedly reading the same files and logs unless something relevant has changed.

Use targeted source searches and focused inspection.

Use concise command output where the complete output is unnecessary for diagnosis.

Preserve full diagnostic logs in files when appropriate.

Do not repeatedly print entire large source files into the conversation.

Do not repeatedly run the entire test suite after every minor edit when focused tests are sufficient for that intermediate step.

Run the complete regression suite at meaningful integration and packaging milestones.

For long-running downloads and CPU inference tests, maintain persistent logs and inspect their status at appropriate intervals.

Perform independent development work during long-running operations when resource availability permits.

Do not start duplicate downloads or duplicate inference processes unnecessarily.

Do not overload the reference computer by running multiple memory-intensive AI workloads simultaneously without appropriate resource management.

If context is compacted, recover the task state from the persistent checkpoint.

If usage is exhausted, resume from the persistent checkpoint when usage becomes available.

Do not restart the entire checklist from the beginning merely because a new conversation has started.

## 7. Maintain accurate verification states

Every release requirement should have an evidence-based status.

Distinguish:

- Not started.
- Under investigation.
- Implementation in progress.
- Implemented in source.
- Focused tests passed.
- Full regression tests passed.
- Packaged into executable.
- Verified from USB executable.
- Actual model inference verified.
- End-to-end user workflow verified.
- Blocked by a documented technical dependency.
- Awaiting owner information or authorization.
- Fully accepted.

A checkbox, UI control, model catalogue entry, successful import or successful process exit is not sufficient evidence of complete functionality.

Likewise, a feature that has already passed testing should retain that evidence.

Do not use blanket statements such as “nothing is verified” when the project contains actual verification artifacts.

## 8. Continue the outstanding implementation

Continue the complete existing checklist.

In particular, reconcile the latest work concerning:

- Exact model selection and model routing.
- Existing Qwen functionality.
- Dolphin Q3 and Q4.
- New Qwen model integration.
- FLUX backend and installation.
- Automatic discovery of bundled models, tensors, transformers, LoRAs and embeddings.
- Actual inference using selected LoRAs.
- Image-to-image source fidelity.
- Instruction-based image editing.
- Pass-by-pass image generation and optional intermediate saves.
- Unremembering integration.
- Persona generation and character consistency.
- Stable typing indicators.
- Actual streaming responses.
- Scroll-position preservation.
- Persistent context, memory and user profiles.
- Current date and time awareness.
- Long-response continuation.
- Complete coding artifacts.
- Optional coding-session autosaving.
- Permission-enforced local agent tools.
- User-authorized file and application operations.
- Document and image understanding.
- Optional web access.
- Meme Maker direct manipulation.
- Text and image layer resizing.
- GIF preview and playback.
- Photo retouching and editing.
- Avatar Studio.
- Authorized face replacement and voice transformation.
- Reusable cloned voice assets and model cards.
- Print Studio.
- Genuine single-image and multiview 3D reconstruction.
- TripoSR feasibility on the reference hardware.
- Interactive STL and mesh previews.
- Feature-grouped navigation.
- Resizable and collapsible UI elements.
- Consistent carbon-fiber styling.
- User-configurable themes and layouts.
- First-run acceptance and permissions.
- Splash screen and build information.
- Live queue and title-bar information.
- Output management.
- Optional JSON metadata.
- BGGG watermarking.
- Donation and licensing entitlement integration.
- Android companion verification.
- Installer and uninstaller.
- Privacy and portability.
- Complete release packaging and restoration.

This section supplements the full-spectrum requirements. It does not replace them.

## 9. Agentic functionality and system protection

Implement local agentic functionality through validated, permission-enforced tools.

The application must support useful authorized local file operations, artifact creation, application launching, skills, document reading and application automation.

User authorization must be enforced by the actual execution layer.

Never delete a file without my explicit authorization.

Do not silently overwrite important user data.

Do not transmit private files or information without appropriate authorization.

Do not expose unrestricted remote shell or filesystem access through the Android companion.

Use safe test directories and synthetic test data for destructive-operation testing.

Keep meaningful action logs.

Do not execute arbitrary model-generated commands without validation and applicable authorization.

The objective is a capable local assistant that can accomplish real tasks on the user's computer while respecting user-controlled permissions.

## 10. Build and release requirements

Continue targeting:

- Intel Core i5-1035G1.
- 16 GB RAM.
- Integrated graphics.
- CPU-first inference.
- No mandatory CUDA or dedicated GPU.
- Offline-first operation.
- Portable USB deployment.
- Optional Windows installation.

Preserve existing application functionality and model assets.

Do not use GitHub Actions or incur GitHub Actions charges.

Use the established local Windows CMD build workflow.

Ask me what icon I want before creating an executable.

Preserve FAT32-compatible packaging and complete multipart bootstrap distribution.

Verify complete files and checksums.

Do not publish incomplete archives.

Do not expose personal paths, private network information, credentials, private tester conversations or owner-specific configuration.

Do not rewrite Git history without explicit authorization.

Do not invent cryptocurrency wallet addresses or donation confirmations.

Do not advertise an incomplete feature as complete.

## 11. Continue development rather than repeatedly planning it

I am not requesting another proposal describing what could be implemented.

I am requesting continued implementation, debugging, integration, verification and packaging.

Inspect the current state, identify the next actionable unfinished requirement and perform the actual work.

Maintain the complete checklist as the source of acceptance requirements.

When one requirement is blocked, document the blocker and continue other independent requirements.

Do not stop the entire project because one model is downloading, one test requires approval, one dependency is unavailable or one previous session ran out of usage.

Do not repeatedly ask me whether to continue work that is already explicitly authorized within the project scope.

Ask when a genuine owner decision, required authorization or unavailable essential information prevents progress.

## 12. Completion and handoff

At the end of each development session, update the persistent checkpoint and provide a factual development report containing:

- What was implemented.
- What was repaired.
- What previously working functionality was preserved.
- What tests were executed.
- Which tests passed or failed.
- Which tests were not executed.
- Actual inference results.
- Current Git revision.
- Current working-tree state.
- Current USB build state.
- Executable verification status.
- Model inventory changes.
- Remaining checklist requirements.
- Actual technical blockers.
- Owner decisions required.
- Exact next development step.

Do not conflate interrupted execution with failed implementation.

Do not conflate usage exhaustion with permanent prohibition.

Do not claim the project is 100% complete until the actual complete acceptance checklist supports that statement.

Our objective remains the complete, functional, polished, offline-first BGGG TTV creative and local intelligence suite.

We do not want people to upgrade their hardware to accommodate our software. We want to upgrade our software to accommodate their hardware.

Built by average Joes, for average Joes.

BGGG — Background Gremlin Group.

We create unique tools for unique individuals.

Repository: https://github.com/bggg-gizmo/ttv

CONTINUE THE FULL CHECKLIST FROM THE ACTUAL CURRENT DEVELOPMENT STATE.