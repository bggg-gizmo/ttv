# Image Studio — active primary acceptance workstream

The tab-by-tab directive makes this the primary workstream. Existing audio is
owner-accepted and preserved. All image requirements and model candidates remain
binding; this tab is not fully accepted yet.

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
