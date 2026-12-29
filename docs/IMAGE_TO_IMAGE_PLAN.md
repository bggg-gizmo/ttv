# Image to Image — execution plan and next-round handoff

**Current delivered milestone:** Image Studio's owner-approved correction is now on USB in development build `06f938c`; its dedicated layout-only check passed. The initial Image Studio gate is accepted, with remaining expansion on the authorized post-release roadmap. Image to Image is primary. All three candidate stacks are downloaded/hash-verified and registered (11 components, 21.04 GiB). Frozen Mage real-photo editing passed in 454.5 seconds at 3.88 GiB native-process peak RAM, and the owner approved its background replacement. The shirtless follow-up is owner-approved; the Hawaiian-shirt/straw-hat render is already running under a standalone completion guard. Full Image to Image acceptance awaits owner inspection; other model runtime/quality gates remain open. See [spacing evidence](benchmarks/spacing-layout-06f938c.json). This supersedes older source-only/sidebar-pending wording below; no final release is claimed.

This is the active workstream. The original checklists, master directive and
[full Image to Image scope](IMAGE_TO_IMAGE_DIRECTIVE.md) remain authoritative.
This plan orders the work; it does not replace or reduce those requirements.
Keep existing audio, image models, LoRAs, runtimes, settings and rollback builds.

## Recovered context and actual baseline

- The owner-supplied `contextstuff.txt` was read in full: 1,559 lines, 50,822
  decoded characters; SHA-256
  `8605310d855a0d1aabfeceb14728522c91fb6572eae61103c3e200f2971f7358`.
  It is an older handover mentioning `9f93e9a`, not the current source baseline.
  Its original requirements remain binding; newer explicit owner instructions
  govern separate native tabs, the scrolling sidebar and the present work order.
  The original file stays private because it contains owner-specific paths.
- Last verified USB executable/source snapshot: `af8bb75`. Its frozen generation,
  mask, preview, multi-LoRA, outpaint, cancellation, retry and dedicated SD 1.5
  inpaint evidence remains valid. Reuse it for unchanged paths.
- The subsequent all-tab dead-space correction is source-only. The owner said
  it now looks good and authorized moving on. Three focused layout/wiring tests
  passed in journal `9a184c910e1a438f9fb6c6dcdda35ec2`. A development rebuild and
  `--ttv-layout-check` are still required to put that correction on USB; do not
  describe it as already packaged or rerun every unchanged image benchmark.
- Current image-edit models are inadequate for the owner's examples. Gather
  proper new editing stacks **before** another acceptance render. All three candidates now have complete verified assets; Mage has a successful frozen real-photo edit. LongCat/Kontext real inference remains unverified.
- Two private owner portraits are available for acceptance. Keep their paths in
  private local notes, preserve originals and never publish the photos, prompts,
  private screenshots or generated likenesses in Git/public release artifacts.
- Default editing should preserve the subject and composition. Strong changes
  require explicit user intent. The selected model must always be the model run.

## Pinned model acquisition shortlist

Sizes include the required encoder, projector where applicable, and VAE, not
just the diffusion weights. These are **candidates for this hardware**, not
claims of measured RAM use, output quality or successful native integration.

| Trial order | Dedicated editor | Complete stack | Why try it / remaining caution |
| --- | --- | --- | --- |
| 1 | [Mage-Flow Edit Turbo Q6_K](https://huggingface.co/johnsor/Mage-Flow-Edit-Turbo-GGUF) | 6.22 GiB | 4B, four-step instruction editor. Use Q6: the publisher reports patterned artifacts below six bits. Requires Qwen3-VL 4B **and its vision projector**, plus the Mage-specific VAE. MIT model. |
| 2 | [LongCat Image Edit Q4_K_M](https://huggingface.co/stduhpf/LongCat-Image-Edit-gguf) | 8.14 GiB | Dedicated 6B editor in stable-diffusion.cpp BFL format. Qwen2.5-VL 7B Q3_K_M keeps the encoder below FAT32's limit; matching vision conditioning and peak RAM remain to be verified. Apache-2.0 model; this is not Turbo. |
| 3 | [FLUX.1 Kontext dev Q2_K](https://huggingface.co/unsloth/FLUX.1-Kontext-dev-GGUF) | 6.99 GiB | Reference/instruction editing. Its Q2 file fits FAT32; assess the quality cost. Requires T5-XXL, CLIP-L and FLUX.1 VAE. Retain the FLUX non-commercial model terms; do not relabel the model MIT. |

Exact repository commits, filenames, byte sizes, publisher SHA-256 hashes,
component roles and provenance are in
[the acquisition manifest](../assets/model_manifests/image-edit-candidates.json).
There are 11 unique components: **22,589,263,632 bytes / 21.04 GiB**. Only the
verified-identical FLUX.1 VAE is shared between LongCat and Kontext. Existing
Klein encoders/FLUX.2 VAE are not interchangeable with these components.

The existing pinned Windows CPU `stable-diffusion.cpp` runtime supports these
families. Consult its exact revision's
[Mage recipe](https://github.com/leejet/stable-diffusion.cpp/blob/0a45f1ec4c4dde81ac8fe1b231bed42756498649/docs/models/mage_flow.md),
[LongCat recipe](https://github.com/leejet/stable-diffusion.cpp/blob/0a45f1ec4c4dde81ac8fe1b231bed42756498649/docs/models/longcat_image.md)
and [Kontext recipe](https://github.com/leejet/stable-diffusion.cpp/blob/0a45f1ec4c4dde81ac8fe1b231bed42756498649/docs/models/kontext.md).
Runtime support does not establish that a particular stack fits 16 GB RAM.

Read-only USB preflight passed: 33,847,476,224 bytes free before acquisition,
all component files at most 4,023,690,528 bytes, below FAT32's 4,294,967,295-byte
maximum. Keep a 2 GiB output reserve. Recheck capacity before actual downloads.

Larger Qwen Image Edit / 2509 and higher Kontext quantizations remain approved
targets. The inspected Qwen 2509 Q2 diffusion file alone is 7,147,452,960 bytes.
Investigate actual backend-readable sharding/streaming or the approved hybrid
installation route; raw splitting and a small on-disk quantization are not proof
of executable FAT32/16 GB compatibility. Do not silently remove these targets.

## Unfiltered / uncensored model requirement

The owner explicitly reaffirmed this requirement after the plan was prepared.
Prioritize genuinely documented unfiltered image/editing variants compatible
with the CPU/RAM baseline; preserve existing unrestricted image and coding
models. Do not assume that local inference, MIT/Apache licensing, a quantized
filename, or absence of a separate checker makes a model uncensored. The three
new candidates' unfiltered status is **UNVERIFIED**, and their descriptions do
not satisfy this requirement by themselves. Review upstream model cards,
training limitations, model/runtime behavior and applicable terms; record
evidence honestly and add suitable complete variants rather than relabeling
existing models or silently substituting a filtered model. Keep this requirement
open through native/packaged verification and owner review.

## Ordered checklist

- [x] **I2I-01 — Context and scope:** full attached context read; reconcile older
  history with current evidence and newer owner instructions; preserve all
  original requirement IDs.
- [x] **I2I-02 — Candidate acquisition plan:** three complete stacks pinned;
  FAT32/space preflight passed; sequential resumable provisioning command ready.
- [x] **I2I-03 — Acquire assets:** complete under journal f09e04ec282f46339bff1919a97bd6e7; all 11 components verified and all three stacks registered. Historical execution order: download Mage first, then LongCat, then Kontext
  directly onto USB. Verify every publisher hash. Preserve partial downloads for
  resume, reuse only identical components, never replace existing models.
- [ ] **I2I-04 — Licenses:** preserve pinned cards and license files; complete
  upstream MIT/Apache/FLUX notices and redistribution review. A README's license
  label is not a substitute for its required notices. Keep model terms separate
  from TTV's application license.
- [ ] **I2I-05 — CPU trial backend:** add family-specific instruction/reference
  commands using the existing CPU runtime. Include vision projectors, correct
  VAEs, sequential loading/unloading and bounded memory settings. Measure peak
  RAM and elapsed time for each candidate. Do not run multiple model stacks
  simultaneously or assume memory mapping proves fit.
- [ ] **I2I-06 — Native wiring:** expose actually complete compatible stacks in
  Image to Image's model selector and contextual scrolling sidebar. Trace exact
  ID/path/quantization/components through the worker; no silent DreamShaper or
  other-model fallback. Persist selections. Keep appropriate source/reference,
  steps, guidance, seed, dimensions, batching 1–6 and CPU-thread controls. Make
  unsupported LoRA/mask/strength/negative-prompt settings explicit instead of
  silently ignoring them or pretending all families use the same semantics.
- [ ] **I2I-07 — Real photo acceptance:** for both private portraits, try beach,
  spacesuit on a strange planet, and dinner-party edits. Save visible outputs
  with a before/after comparison. Inspect identity, subject/composition retention,
  requested change, artifacts and actual dimensions. Record exact model/seed/
  settings/time/RAM privately; publish only sanitized measurements. Owner reviews
  quality. Existing unrelated teapot/old-model renders are not substitutes.
- [ ] **I2I-08 — Remaining full-scope components:** follow the complete model list
  in the directive: SDXL inpaint and accelerated models; ControlNet structural
  conditioning; IP-Adapter/PhotoMaker/InstantID identity conditioning; restoration,
  super-resolution and LaMa; segmentation/masking; depth/pose/line preprocessors;
  preview VAEs. Map each to a real CPU backend, pinned complete assets, compatible
  native controls and actual outputs. Research true blockers; no unilateral
  deferral or transfer of Image to Image requirements to the Image Studio roadmap.
- [ ] **I2I-09 — Error/progress/output checks:** test only new/changed paths for
  cancellation, retry, failed/missing components, percentage/pulse/logs, source
  protection, output paths, batches, seed reuse and offline operation. Keep prompt
  JSON opt-in. Do not fabricate progress or claim a successful edit from a load.
- [ ] **I2I-10 — Development package:** preserve current rollback, commit/push
  coherent source, build through approved CMD workflow with existing BGGG icon,
  run the new layout-only check and actual newly integrated editor tests from
  USB with phone OFF. Preserve sanitized evidence/source snapshot. This is a
  development build, never a final release copy.
- [ ] **I2I-11 — Owner acceptance:** open the packaged workflow, get personal
  quality/wiring acceptance, then update tab acceptance. Do not advance to the
  next studio or mark the whole application complete on the strength of a model
  download, source test, or Image Studio's layout approval.

- [ ] **I2I-12 — Unfiltered choices:** identify and provision documented
  unfiltered/uncensored image-edit choices that fit the reference hardware;
  verify exact selection and behavior. Preserve all existing unrestricted models.
  The current three candidates are not claimed to satisfy this gate yet.

## First commands next round

Inspect Git status and journal first; confirm the USB letter and space. Commands
below use `G:` only as the currently observed operator destination, not a baked-in
application path. The provisioning tool's plan mode writes nothing and downloads
nothing. Actual provisioning needs internet once; installed inference stays local.

```powershell
.venv\Scripts\python.exe tools\provision_image_edit_models.py --root G:\TTV\app\engines\image-studio\edit-models --plan
.venv\Scripts\python.exe tools\journal_run.py --requirement M24 --label image-edit-mage-assets --timeout 7200 -- .venv\Scripts\python.exe tools\provision_image_edit_models.py --root G:\TTV\app\engines\image-studio\edit-models --models mage-flow-edit-turbo-q6
.venv\Scripts\python.exe tools\journal_run.py --requirement M24 --label image-edit-longcat-kontext-assets --timeout 14400 -- .venv\Scripts\python.exe tools\provision_image_edit_models.py --root G:\TTV\app\engines\image-studio\edit-models --models mage-flow-edit-turbo-q6 longcat-image-edit-q4 flux1-kontext-dev-q2
```

Rerunning provisioning resumes partial files and verifies existing assets. Its
`MODEL-ASSETS.json` receipt explicitly leaves inference/package verification
false and license review open. New models are not advertised as ready in the UI
before native integration. All 11 component downloads have now completed successfully. See the latest checkpoint for live queued-render and owner-acceptance state.

**Resume prompt:** Continue Image to Image from this plan and the original
checklists. Read the latest checkpoint and journal, preserve the current build
and all models, acquire complete pinned stacks before rendering, then implement
and verify exact native model selection and real source-conditioned edits on
the i5/16 GB/no-CUDA baseline. Use the owner's two private photos and preserve
subject/composition by default. Finish the remaining full directive; no scope
reduction, no repeated unchanged expensive tests, no Actions and no final release.


## Human workflow implemented for the latest owner request

1. Choose an image in Image to Image. Source proportions are the default;
   custom dimensions and existing aspect presets remain available.
2. Select an instruction editor (Mage is the tested CPU recommendation), or a
   conventional img2img / inpainting model as appropriate. Model roles and
   installation/execution evidence are shown separately. Conditioning LoRAs
   remain in their compatible adapter controls, never mislabeled standalone editors.
3. Choose the edit type and type instructions. Example guidance progressively
   fades as input grows; it never enters the actual prompt document or request.
4. For a local correction choose Fix a selected area, paint white over the old
   and intended new object region, then describe it. Instruction editors generate
   a real reference-conditioned proposal and composite only the selected area;
   pixels outside the effective mask stay protected. This is distinct from an
   SD inpainting model's native mask conditioning, and is labeled accordingly.
5. Pull camera back / full body selects wider 768x1024 framing; describe clothing,
   props and whole-body placement. Ordinary selected-region edits keep source framing.
6. Save prompt JSON is an explicit separate action. It saves typed instructions
   and settings without enabling automatic image metadata or generation sidecars.

Source changes passed focused ghost-input, explicit JSON export, protected-pixel,
aspect, durable queue, command-identity and native-recipe tests (journal
191860072876475fa0ee872daf3e3b83 and ce269fc8c29e45d0a1c1df9a1d6f9fb6).
The new frozen delivery remains pending while owner-requested renders run.
Full Image to Image owner acceptance remains open. Current actual jobs and
revised Agentic/Coding-first order are recorded in DEVELOPMENT_CHECKPOINT.md
and OWNER_PRIORITY_DIRECTIVE_2026-12-30.md; do not advance to Photo Retouch next.
