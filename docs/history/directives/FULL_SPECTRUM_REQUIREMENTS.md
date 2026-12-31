# BGGG — TTV (Text to Various)
# Full-Spectrum Development, Functional Alignment, QA and Release Completion

We are continuing development of BG Gremlin Group / Background Gremlin Group (BGGG) TTV — Text to Various.

This is an existing, substantial Windows desktop application. Continue from the actual repository, current working tree, connected USB installation, and existing development evidence.

I have supplied original development notes, a numbered acceptance checklist, previous development transcripts, and seven tester screenshots.

Read every supplied document and inspect every screenshot carefully. Reconcile the original requirements with the actual implementation. Treat my explicit requirements as the acceptance criteria for this project.

I want the application fully functional, intuitive, portable, offline-first, and aligned with the specifications below.

Do not remove functionality, silently reduce scope, substitute placeholders, or declare features complete based solely on their presence in the UI.

Perform the actual implementation, debugging, testing, and verification work that is available in this environment.

---

# 1. PROJECT IDENTITY AND CORE PRINCIPLES

Project name

BGGG — TTV (Text to Various)

Branding

BGGG — Background Gremlin Group

Tagline

We create unique tools for unique individuals.

Additional title-bar wording

Making unique tools for unique individuals.

Repository

https://github.com/bggg-gizmo/ttv

Primary target

Windows 10/11

Reference hardware

- Intel Core i5-1035G1
- 16 GB RAM
- Integrated graphics
- CPU-first inference
- No dedicated GPU or CUDA requirement

Core principles

- Offline-first.
- Local inference.
- Portable USB deployment.
- Optional conventional Windows installation.
- No mandatory subscriptions.
- No mandatory cloud inference APIs.
- User-controlled models and workflows.
- Persistent local data.
- Privacy-conscious packaging.
- Open-source application code under MIT, subject to the actual repository license.
- Third-party models and libraries retain their respective licenses.
- GitHub Actions must remain disabled.
- Local Windows builds using the established CMD workflow.

Our philosophy

We don't want people to upgrade their hardware to accommodate our software. We want to upgrade our software to accommodate their hardware.

Built by average Joes, for average Joes.

---

# 2. FIRST ACTION — INSPECT THE ACTUAL ENVIRONMENT

Before editing anything, inspect the current workspace and establish the actual project state.

Read applicable AGENTS.md files.

Read the complete relevant project documentation, including

- GOAL.md
- README.md
- RELEASE_CHECKLIST.md
- docs/DELIVERY_PLAN.md
- Original development notes
- Previous session transcripts
- Attached checklist files
- Build documentation
- Verification reports
- Model manifests
- Licensing documentation
- Packaging and restoration documentation
- Android companion documentation

Inspect

- Git status
- Current branch
- Current HEAD
- Recent commits
- Uncommitted changes
- Relevant diffs
- Repository remotes
- Existing tests
- Application entry points
- Runtime discovery
- Model discovery
- Actual local model inventory
- Installed dependencies
- Portable installation structure
- USB availability
- Running TTV process, if accessible
- Existing output folders
- Existing verification logs
- Existing packaged executables

The last recorded commit was

9f93e9a

This is historical information. Verify the current actual HEAD.

The prior session ended with changes in files including

- GOAL.md
- README.md
- RELEASE_CHECKLIST.md
- docs/DELIVERY_PLAN.md
- first_run.py
- image_panel.py
- image_worker.py
- main.py
- native_studios.py
- tests/test_image_panel_wiring.py
- tests/test_native_workflows.py

The previous recorded diff showed 152 insertions and 15 deletions across 11 files, followed by another main.py edit.

Inspect that final edit.

Do not discard or overwrite uncommitted work.

Do not assume that source changes are present in the currently running executable.

Determine which executable is running and, where possible, identify its build revision and hash.

The USB was previously mounted at G:\TTV.

Verify its current drive letter and actual contents.

Do not hardcode that drive letter.

Do not stop a running application merely because it exists. Inspect safely and coordinate only when a restart is technically necessary.

Do not perform unrelated system cleanup.

---

# 3. PRESERVE THE COMPLETE EXISTING APPLICATION

Existing functionality must remain available.

The application currently has approximately 15 native desktop tabs covering

- Voiceover Studio
- Character Actor Studio
- Avatar Studio
- Image Studio
- Print Studio
- Voice Cloning Studio
- Image Editing
- Unremembering
- GGUF Chat
- Personas
- Meme Maker
- GIF Maker
- Models
- Outputs
- Phone Access

The requested navigation reorganization may change where these features appear.

Preserve the underlying functionality and provide a clear route to every existing workflow.

Keep legacy compatibility where applicable.

Do not replace functional implementations with mocks, stub functions, fake progress, or hardcoded demonstration outputs.

---

# 4. COMPLETE MODEL, TENSOR AND LORA DISCOVERY

This is a known user-facing defect.

The LoRA dropdown currently says to choose a model folder even though bundled LoRAs should already be installed.

The user should only need to choose another folder when importing additional assets from elsewhere.

Inspect the actual running application and bundled asset directories.

Previously recorded LoRA assets include

- Hyper-SD15-4steps-lora.safetensors
- lcm-sd15.safetensors

Previously recorded location

G:\TTV\app\engines\image-studio\lora

Verify the actual current paths and filenames.

Investigate

- Portable path resolution
- Frozen executable paths
- Engine root detection
- Development versus packaged paths
- Model registry entries
- Adapter discovery
- Compatibility filtering
- Dropdown population
- Refresh behavior
- Selection persistence
- Missing assets
- Incorrect installation status
- Custom folder overrides

Required behavior

1. Automatically discover bundled compatible LoRAs.
2. Populate the selector by readable model name.
3. Show installed adapters without manual folder selection.
4. Allow optional external imports.
5. Preserve the selected adapter across appropriate restarts.
6. Apply the selected adapter during actual inference.
7. Display useful compatibility information.
8. Explain genuine missing or incompatible assets.
9. Never silently select a different adapter.
10. Verify both bundled adapters using actual inference.

Apply equivalent standards to

- GGUF models
- Q3 and Q4 quantizations
- Diffusers pipelines
- SD checkpoints
- Safetensors
- Textual inversion embeddings
- Transformers assets
- Voice models
- Other advertised bundled components

An installed model must be selectable and usable.

An intact bundled installation should not repeatedly display Install Models or Fix Image Models during ordinary operation.

Move installation, repair, import and advanced model-management actions into Settings or the appropriate management interface.

Keep repair functionality available for genuinely damaged installations.

Verify that all designated release assets are actually bundled.

---

# 5. EXACT MODEL SELECTION

The model selected by the user must be the model actually loaded.

This applies to

- GGUF Chat
- Persona Chat
- Coding assistants
- Image generation
- Image-to-image
- Instruction editing
- LoRAs
- Embeddings
- Voice engines
- Other selectable AI backends

Inspect the complete path from the UI selector through request construction, runtime resolution, model loading and inference.

Record

- Display name
- Model identifier
- Quantization
- Resolved local path
- Backend
- Adapter identity
- Relevant runtime configuration

Never silently fall back to another model.

If the selected model cannot load, show the real error and preserve the user's request.

Provide model selection directly beneath the chat composer, similar to a modern coding assistant interface.

Support the bundled Dolphin and Qwen models, including installed quantization variants.

Test actual selected models and preserve output evidence.

Keep existing coding-specialist routing, with visible handoffs and user control.

---

# 6. REORGANIZE THE APPLICATION BY FEATURE GROUP

Arrange navigation logically.

Requested organization

VOICE AND AUDIO

- Voiceover Studio
- Character Actor Studio
- Voice Cloning Studio

IMAGE AND VIDEO

- Image Studio
- Avatar Studio
- Meme Maker
- GIF Maker
- Unremembering
- Photo Retouch / Photo Editing Studio

3D AND PRINT

- Print Studio

LOCAL INTELLIGENCE

- Persona Chat
- GGUF Chat
- Personas

APPLICATION

- Settings

Settings should provide access to

- Models and tensors
- Outputs
- Phone Access
- User profiles
- Permissions
- Themes
- Layout customization
- Licensing and branding
- Application configuration

Image-to-image belongs inside Image Studio as a distinct workflow mode.

Instruction-based image editing should also be accessible from Image Studio.

Consider combining Persona Chat and GGUF Chat when it improves usability while retaining their full capabilities. Preserve Personas as a management workflow.

Do not permanently remove either workflow merely to simplify navigation.

Avoid duplicated tool selectors and overflowing horizontal tab strips.

Use clear navigation with sensible feature grouping.

---

# 7. FULL UI/UX REWORK

The tester screenshots reveal layouts that are difficult to use.

Inspect all seven screenshots.

Investigate

- Excessive scrolling
- Nested scrollbars
- Oversized buttons
- Clipped controls
- Poor use of screen space
- Duplicated navigation
- Oversized execution panels
- Inconsistent styling
- Generic forms used for unrelated workflows
- Missing carbon-fiber backgrounds
- Inadequate resizing
- Confusing settings placement

Each studio should prioritize its primary workspace.

Examples

Voiceover Studio

- Script editor
- Voice selection
- Playback
- Export controls

Character Actor Studio

- Character list
- Dialogue editor
- Speaker assignments
- Timeline or line ordering
- Render controls

Voice Cloning Studio

- Reference recordings
- Voice creation
- Model card
- Reusable profile management
- Validation and test synthesis

Image Studio

- Large image preview
- Prompt and negative prompt
- Model selection
- Generation mode
- Source image for editing
- Advanced settings in collapsible sections

Meme Maker

- Large interactive canvas
- Layer list
- Contextual properties
- Direct manipulation handles

GIF Maker

- Animated preview
- Frame timeline
- Playback controls
- Frame timing

Print Studio

- Interactive 3D viewport
- Reference image panel
- Mesh settings
- Geometry validation
- Export

Chat

- Conversation viewport
- Fixed accessible composer
- Compact model selector
- Minimal status controls

Support

- Resizable panels
- Collapsible sections
- Appropriate splitters
- Consistent spacing
- Responsive layouts
- User-configurable colors
- Theme settings
- Layout preferences

Apply the carbon-fiber weave theme consistently across all workflows.

Style application panels, editors, lists, dropdowns, dialogs and scrollbars consistently.

Prevent mouse-wheel scrolling from changing a selection field when the field lacks intentional interaction.

Test the actual rendered application at multiple window sizes.

---

# 8. MEME MAKER — FIX DIRECT MANIPULATION

The current Meme Maker is reported broken.

Clicking the image moves the selected text layer to the click location.

The bounding box exists, but text cannot be resized directly.

Reproduce the issue and repair the actual interaction logic.

Required behavior

- Clicking a layer selects it.
- Clicking empty canvas space does not teleport a selected layer.
- Dragging a selected layer preserves the initial pointer offset.
- Text and image layers can both be moved.
- Text and image layers have visible resize handles.
- Corner handles resize appropriately.
- Edge handles support appropriate dimension changes.
- Text can be scaled and wrapped.
- Text-box dimensions can be adjusted.
- Text alignment supports left, center and right.
- Layer selection works directly on the canvas.
- Layer ordering works.
- Text and image opacity work.
- Rotation works.
- Font size, outline and spacing work.
- Preview matches export.
- Canvas zoom and fitting work.
- Undo and redo should support editing operations.

Preserve existing templates, drawing, cropping, image overlays and export functionality.

Inspect coordinate conversion between

- Widget coordinates
- Canvas coordinates
- Displayed image bounds
- Original image dimensions
- Layer coordinates
- Text anchors
- Zoom
- Export dimensions

Test real pointer interactions.

Include regression tests for

- Selecting text
- Clicking outside a layer
- Dragging without snapping
- Resizing text
- Resizing image overlays
- Exporting matching geometry

Capture before-and-after screenshots where possible.

---

# 9. CHAT — DISCORD/CODEX-STYLE EXPERIENCE

The chat interface currently flashes while showing typing status and prevents scrolling to earlier messages.

The Personas tab reportedly has a stable cycling typing indicator, although persona generation has also produced zero output in testing.

Inspect both implementations.

Required chat behavior

1. Show the user's message immediately after sending.
2. Display an independent typing indicator while waiting.
3. Cycle the indicator through ".", "..", "..." repeatedly.
4. Avoid rebuilding the entire conversation on every timer tick.
5. Avoid flashing.
6. Stream generated text into the current assistant message.
7. Preserve the user's scroll position when reading older messages.
8. Follow new content only when the user is already near the bottom or explicitly chooses to jump down.
9. Keep the composer accessible.
10. Handle errors without losing the user's message.
11. Distinguish queued, loading, generating, completed, cancelled and failed states.

Example

Local assistant is typing.
Local assistant is typing..
Local assistant is typing...

The indicator should update independently of message rendering.

Do not fabricate response progress percentages.

When the final token count is unknown, show actual elapsed time, generated tokens and tokens per second where available.

Investigate CPU scheduling so queued requests do not appear actively generating.

---

# 10. PERSONAS

Personas must generate actual visible responses.

Investigate the reported zero-output behavior.

Trace

- Selected model
- Persona data
- Prompt construction
- Chat template
- Inference request
- Worker output
- Streaming handler
- UI insertion
- Persistence

Preserve and verify

- Persona creation
- Generated persona descriptions
- Opening messages
- Personality
- Scenario
- Dialogue examples
- System instructions
- Portraits
- User avatars
- Character-specific conversations
- Saved history
- Import and export
- Model selection
- Persona reopening

Verify multi-turn character consistency.

Test actual local model responses.

Verify persona generation after restarting the application.

Do not count a saved persona card as proof that its conversation works.

---

# 11. CONTEXT, MEMORY AND USER PROFILES

Implement a user profile that local assistants and personas can reference when authorized.

Provide an editable interface for information the user chooses to share.

Support

- User profile
- Preferences
- Relevant project information
- Pinned memories
- Rolling memory
- Conversation history
- Project memory
- Retrieval of relevant saved context
- Explicit memory controls

Allow users to inspect, edit and remove stored profile information through the interface.

Do not silently expose unrelated private conversation history to every persona.

Clearly distinguish

- Full saved conversation
- Active model context
- Model context limit
- Reply token budget
- Pinned memory
- Compacted history
- User profile
- Project memory
- Retrieved context

The tester saw a message reporting

Context 2144/8192 tokens; 0 older messages outside this window; full history remains saved.

That does not establish that other chats or profile data were included.

Verify actual token accounting.

Reserve appropriate generation capacity.

Compact older context when needed.

Preserve the original user request and complete history.

Provide reliable current date, time and timezone information from the operating system when relevant.

Do not rely on the model's training cutoff for today's date.

---

# 12. LONG RESPONSES AND PROJECT ARTIFACTS

The application must handle small, medium and large projects.

When a response approaches the generation limit

- Preserve the original request.
- Preserve generated content.
- Preserve task state.
- Continue automatically where appropriate.
- Offer clearly numbered parts if multiple chat responses are necessary.
- Avoid duplicating or omitting content.
- Keep complete files independent of chat display limits.

Example

Part 1
Part 2
Part 3

A generated file should be complete even if the conversational explanation spans multiple messages.

When a coding specialist is selected or activated, offer optional session autosaving.

Support appropriate output formats including

- TXT
- Markdown
- HTML
- CSS
- JavaScript
- Python
- JSON
- Other detected code formats

Allow user-selected output formats.

Do not discard a prompt when a request exceeds the context window.

Implement resumable project state and artifact storage.

Verify large-output behavior using actual generated files and continuation tests.

---

# 13. AGENTIC ASSISTANTS AND LOCAL COMPUTER TOOLS

TTV should function as a local agent harness for capable models.

Support user-configurable agent.md and soul.md instructions.

Expose available skills and tools to the assistant through a validated execution system.

Required capabilities

- Read authorized files.
- Read authorized folders.
- Create files.
- Edit authorized files.
- Create project directories.
- Generate code artifacts.
- Inspect generated files.
- Open files when requested.
- Launch authorized applications.
- Perform authorized application automation.
- Browse the web when enabled.
- Read supported webpages.
- Use available skills.
- Report actual tool results.
- Maintain task state.
- Recover from routine tool errors.
- Record meaningful action logs.

Example acceptance workflow

User says

Make an all-in-one website using HTML, CSS and JavaScript in one HTML file.

The assistant should

1. Generate the complete single-file website.
2. Display the HTML source in chat.
3. Create the actual HTML file in the authorized output directory.
4. Show a clickable link to the saved file in chat.
5. Report the actual saved path.
6. Open the file if the user requests it.
7. Preserve the artifact and conversation.

Do not claim a file was created unless a filesystem operation succeeded.

Implement structured, validated tool requests and tool results.

Do not blindly execute arbitrary model-generated commands.

Support explicit permissions for local programs and automation.

Respect the user's authorization scope.

IMPORTANT

Never delete a file without explicit user authorization.

This applies even when automatic execution or YOLO mode is enabled.

Overwriting existing files must respect the configured authorization scope and protect user data.

External transmission of private information requires appropriate authorization.

Do not implement hidden autonomous actions.

---

# 14. FIRST-RUN PERMISSIONS

After the opening splash screen, display the first-run acceptance screen.

The contract title should be

Don't Be Evil

Provide Agree and Disagree options.

Persist the acceptance state.

Verify the actual visual sequence and behavior.

First-run setup should let users configure

- Specific files
- Specific folders
- Web access
- Application automation
- Computer-control permissions
- Per-action approval
- User-enabled broad execution mode

The user must be able to inspect and revoke permissions later.

Broad execution mode should be clearly labeled and deliberately enabled.

File deletion always requires explicit authorization.

Permissions must be enforced by the actual tool layer.

The first-run screen must not merely store preferences that the tools ignore.

---

# 15. FILE AND DOCUMENT UNDERSTANDING

Support reading appropriate user-provided files.

At minimum investigate and implement the requested workflows for

- TXT
- Markdown
- JSON
- PDF
- Source code
- Images
- Other supported document formats

Provide useful feedback when a model cannot directly process a file.

Use appropriate extraction or local processing where supported.

Verify that attachment contents actually reach the model.

Do not show attachment buttons that perform no usable operation.

Support manual public webpage reading and authorized browsing.

Preserve offline operation when web access is disabled.

Show model-provided reasoning summaries or explicitly exposed reasoning only when the selected runtime provides them.

Otherwise show actual execution progress and tool activity.

Do not fabricate reasoning text.

---

# 16. IMAGE STUDIO

Preserve all existing image generation features.

Previously documented models include

- DreamShaper 8
- InstructPix2Pix
- SD Turbo
- Absolute Reality
- AAM AnyLoRA AnimeMix
- epiCRealism

Preserve

- Text-to-image
- Image-to-image
- Instruction editing
- Seeds
- Aspect ratios
- Samplers
- Presets
- Camera controls
- Film stocks
- Lighting
- Photo styles
- Art styles
- LoRAs
- Textual inversion
- Batch generation
- Custom imports

Verify actual CPU inference for the advertised inventory.

Respect the user's explicit prompt.

Do not silently append styles or other instructions that were not selected.

Preserve the existing prompt-composition behavior where applicable.

---

# 17. FIX IMAGE-TO-IMAGE COMPLETELY

The tester reports that image-to-image has never produced an image properly based on the source image.

Reproduce this with actual source images.

Trace

- File selection
- Image decoding
- RGB conversion
- Resizing
- Source image object
- Pipeline selection
- Strength
- Steps
- Seed
- Scheduler
- Request serialization
- Worker invocation
- Actual inference
- Output

Ensure the source image reaches the correct image-to-image pipeline.

Check that ordinary text-to-image parameters are not incorrectly substituted.

Use multiple source photos.

Test low, medium and high transformation strengths.

Record reproducible comparisons.

Verify that source structure and composition influence results as expected for the selected strength.

Test instruction-based editing separately.

Image-to-image should have a dedicated mode inside Image Studio with

- Source preview
- Source selection
- Transformation strength
- Prompt
- Relevant model controls
- Before/after comparison
- Output preview

Do not treat a successful process exit as proof of source fidelity.

---

# 18. PASS-BY-PASS IMAGE GENERATION

Add live intermediate generation previews where the runtime supports them.

Show the image as it is built through the denoising process.

Allow users to optionally save intermediate passes.

Provide controls for

- Preview frequency
- Save intermediate passes
- Select passes
- Review sequence
- Export sequence

Avoid saving every intermediate file by default.

Allow selected passes to feed the existing Unremembering workflow.

Preserve model, seed, step and generation metadata needed for reproducibility.

Verify that preview generation does not unnecessarily overload the reference CPU.

---

# 19. UNREMEMBERING

Preserve existing methods including

- Capture
- Ladder
- Drift chain

Give Unremembering a workflow-specific interface.

Provide

- Source selection
- Method selection
- Transformation controls
- Depth or strength controls
- Sequence preview
- Frame selection
- Playback
- Export

Integrate optional saved generation passes.

Preserve the actual diffusion-based creative behavior.

Verify the outputs are coherent with the selected method.

Test GIF and video export where supported.

Do not replace the feature with unrelated image sequences.

---

# 20. PROMPT CHECK

The tester reports that Check Prompt appears to do nothing.

Inspect the actual implementation and UI connection.

Make Prompt Check produce useful visible results.

It should identify applicable prompt issues and offer specific suggested changes.

Allow the user to accept or reject each suggestion.

Never silently rewrite the prompt.

When no issues are found, display a clear result.

Ensure the control is discoverable without cluttering the main generation workspace.

Test actual interaction and resulting prompt text.

---

# 21. PHOTO RETOUCH AND EDITING STUDIO

Implement the requested photo-editing workflow.

Provide useful local editing tools inspired by established image editors.

Preserve optional GIMP integration.

Investigate and support appropriate workflows for

- Open image
- Crop
- Rotate
- Flip
- Resize
- Exposure
- Contrast
- Saturation
- Color adjustments
- Layers
- Selection
- Brushes or retouch tools
- Undo and redo
- Export
- Open in GIMP

Keep the image canvas central.

Provide contextual controls.

Verify actual saved output.

Do not advertise functionality that has only a menu entry.

---

# 22. AVATAR STUDIO AND FACE REPLACEMENT

Preserve existing photo-avatar and neural animation functionality.

Verify SadTalker or the actual configured local renderer.

Complete the requested avatar workflows.

Support authorized user-provided images and audio.

Implement consent-based face replacement for appropriate

- Photos
- Video clips
- GIFs

Provide

- Source face selection
- Target media selection
- Face detection and selection
- Preview
- Processing
- Export

Support optional voice transformation where technically appropriate.

Verify actual rendered outputs.

Test longer MP4 generation and multiple frames.

Preserve visual quality, timing and audio synchronization as practical on the reference hardware.

Keep all user media local unless the user explicitly authorizes another destination.

---

# 23. VOICE CLONING STUDIO

The tester reports that Voice Cloning Studio only performed the same operation as Voiceover Studio.

Repair the distinction.

Voice Cloning Studio must create a reusable voice asset.

Required workflow

1. Select authorized reference audio.
2. Validate the reference.
3. Enter a voice name.
4. Create the appropriate reusable voice profile or model asset.
5. Save the asset.
6. Create a model card.
7. Record compatible engine information.
8. Record source provenance and relevant metadata.
9. Show the voice in the library.
10. Reuse it in Voiceover Studio and Character Actor Studio where supported.

Distinguish voice conditioning assets from actual trained model weights.

Do not claim fine-tuning if only reference-audio conditioning occurred.

Preserve Kokoro, Piper, Chatterbox and OpenVoice integrations.

Verify actual reuse after restarting the application.

Test voice matching with authorized samples.

Verify WAV and MP3 exports.

Preserve multi-character dialogue and subtitle generation.

---

# 24. GIF MAKER

The GIF Maker must provide actual animated preview.

Support

- Frame import
- Frame ordering
- Frame timing
- Looping
- Reverse playback
- Ping-pong playback
- Captions
- Preview playback
- Pause
- Export

Verify the actual exported frame sequence and delays.

A successfully written GIF file alone does not satisfy the requirement.

Test using recognizable frame sequences.

Keep the preview responsive.

---

# 25. PRINT STUDIO AND TRUE IMAGE-TO-3D

The current depth relief implementation is incomplete relative to the original requirement.

Preserve

- Lithophanes
- Relief generation
- Depth estimation
- Depth Anything integration where available
- STL export

Add the requested genuine image-to-3D workflow.

Support appropriate

- Single-image input
- Multiple reference images
- Front view
- Side views
- Rear view
- Additional useful angles

Recommend T-pose references for characters where useful, but do not require them.

The workflow should produce genuine spatial geometry when using a suitable reconstruction backend.

Provide an interactive 3D preview with

- Rotation
- Zoom
- Pan
- Dimensions
- Mesh inspection

Support STL export and geometry validation.

Check watertightness and practical printability.

Preserve detailed relief generation for cases where a relief is desired.

Evaluate suitable reconstruction methods for

- CPU compatibility
- RAM
- Runtime
- Output quality
- Redistribution rights

Do not claim genuine 3D reconstruction based only on a heightmap.

If a specific reconstruction approach cannot operate on the reference hardware, document the actual technical blocker and continue investigating feasible approaches.

Do not silently remove the requirement.

---

# 26. OUTPUTS AND METADATA

Preserve visible OUTPUTS folders.

Support appropriate categories for

- Images
- Voice
- Video
- Memes
- GIFs
- Chat
- Print
- Generated code and projects

Display the actual output destination.

Provide choose-folder and open-folder controls.

An explicitly selected unwritable destination must show an error.

Do not silently redirect exports.

Preserve output migration where implemented.

IMPORTANT

Image-generation JSON sidecars must be optional and disabled by default.

Users may choose to save prompt and generation metadata.

Do not automatically create a JSON file beside every generated image.

Preserve internal diagnostic data only where needed and appropriate.

Avoid cluttering user output folders with implementation details.

---

# 27. BGGG WATERMARKS AND LICENSING

All visual exports except STL should receive the BGGG logo in the bottom-right corner by default.

Use the same logo displayed in the top-left of the application.

The logo should have a transparent background.

Target approximately 22% visible opacity so it remains unobtrusive.

Apply to applicable outputs including

- PNG
- JPEG
- GIF
- MP4
- Generated images
- Edited images
- Memes
- Avatar video
- Unremembering
- Face replacement exports

Preserve image quality.

Ensure the watermark is applied consistently across animation frames.

STL files remain unwatermarked.

Provide an authorized removal option for qualifying paid-license or donation entitlements.

The intended donation rule is that a confirmed cryptocurrency donation of any amount allows watermark removal.

Do not invent wallet addresses, payment details or transaction-verification results.

Implement appropriate entitlement verification once the owner supplies the necessary wallet and verification details.

Keep the licensing design consistent with the application's MIT license and third-party model licenses.

Do not claim that MIT licensing prevents users from modifying their own source builds.

---

# 28. SPLASH SCREEN, TITLE BAR AND LIVE QUEUE

Display the BGGG intro screen on every launch.

The desired sequence

1. Black background.
2. BGGG logo fades in.
3. Startup sound plays.
4. Build information appears.
5. Main application opens when ready.

The first-run contract appears after the intro when acceptance is required.

Show the application build number.

Prepare optional donation wallet and QR presentation for when the owner supplies real wallet information.

The title bar should use the BGGG color scheme where supported.

Requested scrolling title wording

Background Gremlin Group — Making Unique Tools for Unique Individuals — TTV

Include the actual version number.

Show live job queue information.

Example

5 in queue — xyz.png — 88%

Use real queue data.

Use measured progress where available.

Show indeterminate progress for jobs where completion percentage is unknown.

Include elapsed time, useful logs, cancellation and clear error states.

Keep execution information compact enough that it does not consume most of the workspace.

---

# 29. PORTABILITY AND PRIVACY

Preserve the complete portable installation.

Previous structure

G:\TTV\
    Start-TTV.cmd
    app\
    OUTPUTS\
    verification\

Resolve actual locations dynamically.

Preserve

- TTV_ENGINE_ROOT
- Portable engine discovery
- Frozen executable compatibility
- Isolated CPU runtimes
- Model resolution
- Existing user data

Avoid requiring a second full installation on C:.

The tester screenshots showed a machine-specific Windows user path in the voice-library interface.

Investigate whether this originates from

- Persisted settings
- Hardcoded paths
- Development defaults
- Packaged configuration
- Actual runtime dependencies

Correct portability issues without deleting user assets.

Audit for

- Personal usernames
- Home-directory paths
- Private network addresses
- Hostnames
- Credentials
- API keys
- Tokens
- Private keys
- Personal media
- Private conversations
- Owner-specific settings
- Test secrets
- Machine identifiers

Inspect source, release assets, verification reports and relevant Git history.

Do not rewrite Git history without explicit authorization.

Do not publish private tester screenshots or private media.

---

# 30. ANDROID COMPANION AND PHONE ACCESS

Preserve the Android companion.

The earlier development record states that a signed APK was built and its manifest declared INTERNET permission only.

Verify the current artifacts.

Phone Access must remain disabled at startup.

Opening a tab or generating content must never automatically enable phone access.

Preserve restricted access to managed TTV jobs and media.

Do not expose unrestricted filesystem browsing, shell access or remote desktop control through the companion.

Test

- Explicit enable and disable
- Authentication
- HTTPS
- Pairing
- Access logs
- Session expiry
- Listener shutdown
- Closing TTV
- Unauthorized requests

Use the available Android emulator or physical phone where accessible.

Earlier notes mention emulators in LORA Studio and WATCHMAN.

Inspect what is actually available.

Test actual device pairing and mobile-data connectivity when the environment supports it.

If owner participation is required, state the precise remaining action.

Never bundle owner-specific network details or credentials.

---

# 31. INSTALLER AND UNINSTALLER

Provide both

- Portable USB installation
- Conventional Windows installer

Preserve existing installer and uninstaller functionality.

Verify installation on a clean environment where practical.

Uninstall behavior must clearly identify the paths affected.

Do not delete user outputs, recordings, projects or private data without explicit authorization.

Support safe options for removing application-managed components.

Test installation, repair and uninstall behavior using disposable test directories or an appropriate test environment.

Do not use the owner's real data as a deletion test.

---

# 32. WINDOWS BUILD RULES

Use the established local Windows CMD build workflow.

Do not use paid GitHub Actions.

Do not enable GitHub Actions.

Do not initiate billed runners.

If building an executable requires selecting or changing an icon, ask me what icon I want.

Preserve the current icon unless I authorize a change.

Use CMD to compile/create the executable as requested.

Inspect the existing build scripts before running them.

Do not assume the frozen executable contains recent source changes.

After rebuilding, record

- Source revision
- Working-tree state
- Build command
- Build result
- Executable path
- Executable hash
- Runtime locations
- Model inventory
- Verification results

Test the actual newly built executable.

Test from the USB when available.

Verify relocated CPU runtimes and offline operation.

---

# 33. FAT32 AND RELEASE DISTRIBUTION

Preserve FAT32 compatibility.

FAT32 individual files cannot exceed 4,294,967,295 bytes.

Preserve compatible model sharding.

The previous coding model was split into three llama.cpp-compatible shards with SHA256 comparisons.

Verify the actual current shards.

For large release assets, use the established bootstrap and multipart upload/restoration workflow.

Upload the complete files through the supported multipart process.

Do not truncate files.

Do not substitute incomplete archives.

Verify

- All required parts
- SHA256 checksums
- Restoration
- Extracted file integrity
- Portable startup
- Actual inference after restoration

Keep large model assets out of ordinary Git source history where appropriate.

Include applicable model licenses and attribution.

Verify redistribution terms.

Complete source and release publication only through the authorized repository workflow.

Do not describe an incomplete draft as a finished release.

---

# 34. TESTER SCREENSHOTS

Review all seven supplied screenshots.

Their filenames are

- Screenshot 2026-12-25 171727.png
- Screenshot 2026-12-25 165547.png
- Screenshot 2026-12-25 165256.png
- Screenshot 2026-12-24 004342.png
- Screenshot 2026-12-24 002847.png
- Screenshot 2026-12-23 160532.png
- Screenshot 2026-12-25 174313.webp

Use the screenshots to reproduce actual UX issues.

Inspect particularly

- Persona chat layout
- Typing status
- Queue status
- Model selection
- Installed-adapter selector
- Voice-library paths
- Image-to-image layout
- Persona consistency
- Context accounting
- Incorrect date awareness
- Meme canvas
- Layer selection
- Resize handles
- Workspace clipping

Preserve the original screenshots as internal QA evidence.

Do not publish personal paths or private tester conversations.

Capture equivalent screenshots after fixes where possible.

Distinguish observed defects from hypotheses.

Use real interactions to verify click, drag, resize and scroll behavior.

---