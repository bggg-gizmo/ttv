# Image Studio — initial gate accepted and delivered

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Initial Image Studio gate owner accepted and layout receipt 06f938c. The specific Image Studio expansion roadmap is the only initial Image Studio exception; it does not waive Image to Image or broader work. Native prompt JSON/ghost and focused Mage changes belong to separate Image to Image workflow; no all-model acceptance.

## Retained original document (historical state where superseded)

**Current owner-authorized state (December 30, 2026):** The verified development executable `be75602` is installed on USB, preserving guided editing and adding agent/chat/skills (delivery journal `327fe3db9f45433eb1c3121120a779c9`, SUCCEEDED). Image Studio initial acceptance remains valid. Image to Image remains OPEN pending owner review of targeted Mage hat/hair and full-body anatomy corrections; background, shirtless portrait and Hawaiian shirt approvals remain valid. LongCat Image Edit 6B and FLUX.1 Kontext dev 12B are entirely OWNER-AUTHORIZED POST-RELEASE: interrupted jobs cancelled, no restart or further development before release, neither blocks initial acceptance. Preserve their complete verified assets, backends, evidence and visible advanced/heavy-CPU/inference-unverified options. See [the explicit model roadmap](IMAGE_TO_IMAGE_POST_RELEASE.md) and [the preserved owner directive](OWNER_IMAGE_FINALIZATION_2026-12-30.md). After explicit Image to Image acceptance, proceed to Agentic AI, GGUF Chat and Coding, then Text to Video; Photo Retouch last. No other scope is deferred and no final release is claimed.

The corrected sidebar was approved and delivered in `06f938c`. The initial
Image Studio gate is accepted; remaining Image Studio expansion stays on its
owner-authorized roadmap. Later `78fb17f` preserves that layout and delivers
guided Image to Image controls. Reuse the successful frozen checks and af8bb75
backend evidence. Older pending/withdrawn-review entries below are history.

## Historical implementation and review notes

Latest sidebar correction: settings remain in one scrolling sidebar with no
internal splitters or section scroll panes. Sidebar width can still be dragged.
The main prompt, image preview and generation details are independently resizable
and save their sizes per workflow. The owner's initial acceptance was withdrawn;
they explicitly require opening the corrected packaged app for another personal
review before checking off this tab and advancing directly to Image to Image.
Conditional follow-up scope is recorded in IMAGE_STUDIO_POST_RELEASE.md; no shared
Image to Image requirement is deferred by that roadmap.

The tab-by-tab directive previously made this the primary workstream; Image to Image is now primary. Existing audio is
owner-accepted and preserved. All image requirements and model candidates remain
binding; this tab is not fully accepted yet.

Next implementation milestone after 526fc63:

- Dedicated pinned SD 1.5 inpainting is installed as a separate nine-channel
  model with publisher component hashes and full model license. See
  SD15_INPAINTING.md. Its masked-only capability is enforced in UI and worker;
  ordinary text generation cannot silently substitute DreamShaper.
- Native inspection adds zoom, pan, source/result wipe comparison and PNG,
  JPEG and WebP export copies. Actual format/pixel tests pass; exported copies
  omit prompt metadata and preserve the original. Session history binds each
  output to the source actually used for that job.
- Active generation locks model/parameter controls, so changing the displayed
  selection cannot misrepresent a running request. Controls are restored after
  completion, error or cancellation. Sampler failures now fail explicitly instead
  of silently retaining a different default.
- Cancellation has its own signal and no failure popup. An actual native source
  test interrupted real denoising in 16.3 seconds, saved no interrupted output,
  restored controls and retained 19% progress instead of claiming 100%.
- New packaged QA scenarios cover multi-LoRA, canvas expansion, cancellation,
  error recovery, dedicated inpaint and actual comparison/export. They must pass
  in the next frozen executable before this newer source is called packaged.
- A combined test order exposed native QAudioOutput access violations while
  repeatedly constructing main windows. Accepted audio implementation is not
  rewritten. Test cleanup now explicitly destroys closed Qt windows and processes
  deferred deletion instead of merely hiding windows and accumulating devices.
  Failed receipts remain recorded; do not claim the regression gate passed until
  the post-cleanup integration result is inspected.

Resumed continuation evidence:

- Development commit 4f7440f is pushed and packaged on USB. Its frozen native
  Image Studio handler ran actual masked CPU inference, saved three genuine
  denoising previews, preserved the source/unmasked pixels and reused seed 42.
  The 64-second test is structural, not visual quality acceptance.
- LCM was already installed. The default hermetic test runner intentionally
  hides real engines; an explicit --engines mode resolves discovery while still
  isolating all test settings. All five look tests pass without skips.
- Actual LCM produced a recognizable red teapot in 33.6 seconds; active adapter
  and all 278 affected UNet layers verified. Peak worker working set about
  5.91 GiB, excluding the GUI process. No new models downloaded.
- New additional-adapter rows preserve the original primary adapter, with separate
  weights, remove controls, custom file selection and per-workflow drafts. Real
  LCM+Hyper inference passed with effective weights 0.8/0.3. This verifies actual
  multi-adapter execution, not that combining acceleration adapters is a preferred
  artistic recipe. Invalid, duplicate and empty rows cannot be silently dropped.
- New native mask canvas supports paint, right-drag erase, brush width, bounded
  undo, clear, select-all, invert and grayscale PNG saving. Source files are never
  overwritten by mask saving. Qt mouse tests caught/fixed single-click strokes.
- New canvas extension uses per-side margins and an actual generated-region mask.
  Selected generation dimensions size the source first; margins are added to that
  canvas. CPU limits apply to the final expanded area. With zero feathering,
  unmasked source pixels remain exact. A real 320x256 LCM test generated both
  borders in 36.6 seconds while preserving the 256x256 center. Borders have
  visible seams; dedicated inpaint quality remains open.
- Reports: benchmarks/frozen-image-4f7440f.json, lcm-20261228.json,
  multi-lora-20261228.json and outpaint-20261228.json. New multi-adapter, painting
  and canvas controls postdate the packaged 4f7440f build.

Implemented in this continuation:

- Declared model capabilities and visible family/revision/quantization/backend.
  Fixed FLUX CFG/step behavior is reflected by disabled controls. SD 1.5 assets
  are not applied to incompatible families. Custom pipeline text dimensions
  distinguish SD 1.5 from SD 2 where metadata exists.
- Source-conditioned masked editing through the installed modern Diffusers
  inpainting pipeline, with optional feathering. White edits, black preserves.
  Final compositing preserves pixels where the effective mask is black. The
  selected base model remains selected; no hidden model substitution.
- Explicit dimensions, sampler, seed reuse, CPU threads, batch control, output
  selection/history and opening. JSON sidecars default off in both UI and API.
- Actual denoising previews and optional intermediate PNG saving for supported
  Diffusers paths. FLUX intermediate capture is not offered as implemented.
- Independent saved image/edit/unremembering configurations, debounced draft
  saves and close-time flush. Inputs/prompts remain private application state.
- Resizable sidebar, per-tab saved widths, collapsible sections with persisted
  state, reset sampling defaults, and actual shared controls rather than copies.

Actual inference evidence:

- DreamShaper masked CPU test: 256×256, 4 steps, strength .8, four threads,
  25.0 seconds. Original file unchanged; all unmasked pixels exactly preserved;
  edited-region mean change 45.05/255; no JSON sidecar. Four-step output is a
  structural test, not accepted visual edit quality.
- Genuine intermediate test: four distinct denoising frames; last frame exactly
  equals final PNG; 41.9 seconds; peak inference-worker working set 5,986,443,264
  bytes (about 5.58 GiB). This does not include the GUI parent process.
- Initial legacy inpainting attempt failed because its VAE API was missing.
  Switched to the installed modern pipeline. A second test revealed its default
  output dimensions differed from the selected dimensions; explicit width and
  height fixed that. Both failed receipts are preserved in the private journal.
- Focused model/control/routing tests and restart/layout persistence tests passed.
  Frozen native-handler verification is queued after the development rebuild.

Still open: dedicated inpainting-model quality, outpainting, multiple compatible
LoRAs, ControlNet/IP-Adapter, model/component expansion and all required quality,
cancellation, comparison, export-format and frozen visual checks. None of these
is represented by a working-looking placeholder. Continue this tab's executable
requirements; do not advance primary work merely because the new UI launches.
