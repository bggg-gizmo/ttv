# Image to Image — execution plan and next-round handoff

## Latest owner decision — initial Image to Image accepted

Owner expressly selected: "Approve this image and the initial Image to Image gate; authorize remaining expansion for the post-release roadmap" after inspecting focused head correction b8512b26efb74a75a9d084161c75cc74. Hat approval remains preserved. This accepts the initial studio and authorizes only its remaining expansion; current implementation delivery and all unrelated scopes remain binding.

Initial Mage evidence: focused hat 469176507ab94beba76c46c2b98d0b25 and focused head b8512b26efb74a75a9d084161c75cc74. Preserve approved outputs, source photos privately, exact prompts and all acquired assets. Do not rerender accepted results. Continue Agentic AI, GGUF Chat, Coding and genuine training; then Text to Video, with Photo Retouch last. No final release publication approval is implied.

## Preserved earlier decisions and evidence (historical where superseded)

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Latest individual hat correction explicitly owner accepted. Full-body head correction reported generated; owner inspection remains pending. Focused Mage source at 3e9da0e, latest recorded USB 2d880e2. Preserve approved results. LongCat/Kontext are exact owner-authorized model exceptions; do not restart. Do not interpret old plans to reopen accepted work. All other I2I requirements remain binding, latest hands-on checks and actual model/packaged evidence distinguished.

## Retained original document (historical state where superseded)

**Current owner-authorized state (December 30, 2026):** The verified development executable `be75602` is installed on USB, preserving guided editing and adding agent/chat/skills (delivery journal `327fe3db9f45433eb1c3121120a779c9`, SUCCEEDED). Image Studio initial acceptance remains valid. Image to Image remains OPEN pending owner review of targeted Mage hat/hair and full-body anatomy corrections; background, shirtless portrait and Hawaiian shirt approvals remain valid. LongCat Image Edit 6B and FLUX.1 Kontext dev 12B are entirely OWNER-AUTHORIZED POST-RELEASE: interrupted jobs cancelled, no restart or further development before release, neither blocks initial acceptance. Preserve their complete verified assets, backends, evidence and visible advanced/heavy-CPU/inference-unverified options. See [the explicit model roadmap](IMAGE_TO_IMAGE_POST_RELEASE.md) and [the preserved owner directive](OWNER_IMAGE_FINALIZATION_2026-12-30.md). After explicit Image to Image acceptance, proceed to Agentic AI, GGUF Chat and Coding, then Text to Video; Photo Retouch last. No other scope is deferred and no final release is claimed.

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
- Earlier verified USB executable/source snapshot: `af8bb75`. Its frozen generation,
  mask, preview, multi-LoRA, outpaint, cancellation, retry and dedicated SD 1.5
  inpaint evidence remains valid. Reuse it for unchanged paths.
- The accepted all-tab spacing correction was delivered in `06f938c`; guided
  editing was subsequently verified and delivered in `78fb17f`. Reuse the
  successful dedicated layout checks; do not rebuild or benchmark unchanged bits.
- All three edit stacks have complete verified assets. Mage has actual frozen
  real-photo inference and owner-approved examples. LongCat/Kontext inference
  remains unverified and entirely post-release by explicit owner decision.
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
| Post-release | [LongCat Image Edit Q4_K_M](https://huggingface.co/stduhpf/LongCat-Image-Edit-gguf) | 8.14 GiB | Preserve installed 6B editor, Qwen2.5-VL encoder/projector and VAE. Advanced/heavy CPU; inference, RAM and quality unverified. All further work deferred; not a release blocker. Apache-2.0 model; not Turbo. |
| Post-release | [FLUX.1 Kontext dev Q2_K](https://huggingface.co/unsloth/FLUX.1-Kontext-dev-GGUF) | 6.99 GiB | Preserve installed editor, T5-XXL, CLIP-L and VAE. Advanced/heavy CPU; inference, RAM and quality unverified. All further work deferred; not a release blocker. Retain non-commercial terms. |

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

Larger Qwen Image Edit / 2509 remain approved targets. Higher Kontext
quantizations are part of the explicit post-release deferral. The inspected Qwen 2509 Q2 diffusion file alone is 7,147,452,960 bytes.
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
  RAM and elapsed time for Mage; LongCat/Kontext are excluded before release.
  Do not run multiple model stacks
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
- [x] **I2I-10 — Development package:** guided `78fb17f` built through approved
  CMD workflow and BGGG icon, changed-path frozen check passed, canonical USB
  delivery recovered successfully. Earlier genuine Mage inference reused.
  Rollback, sanitized evidence and source snapshot preserved. Development only.
- [ ] **I2I-11 — Owner acceptance:** open the packaged workflow, get personal
  quality/wiring acceptance, then update tab acceptance. Do not advance to the
  next studio or mark the whole application complete on the strength of a model
  download, source test, or Image Studio's layout approval.

- [ ] **I2I-12 — Unfiltered choices:** identify and provision documented
  unfiltered/uncensored image-edit choices that fit the reference hardware;
  verify exact selection and behavior. Preserve all existing unrestricted models.
  The current three candidates are not claimed to satisfy this gate yet.

## Historical provisioning commands — completed; do not repeat

All eleven components are already acquired and verified. The commands below
record the completed acquisition, not next actions. Do not run them as a new
campaign. LongCat/Kontext work is entirely deferred until after release.

```powershell
.venv\Scripts\python.exe tools\provision_image_edit_models.py --root G:\TTV\app\engines\image-studio\edit-models --plan
.venv\Scripts\python.exe tools\journal_run.py --requirement M24 --label image-edit-mage-assets --timeout 7200 -- .venv\Scripts\python.exe tools\provision_image_edit_models.py --root G:\TTV\app\engines\image-studio\edit-models --models mage-flow-edit-turbo-q6
.venv\Scripts\python.exe tools\journal_run.py --requirement M24 --label image-edit-longcat-kontext-assets --timeout 14400 -- .venv\Scripts\python.exe tools\provision_image_edit_models.py --root G:\TTV\app\engines\image-studio\edit-models --models mage-flow-edit-turbo-q6 longcat-image-edit-q4 flux1-kontext-dev-q2
```

Rerunning provisioning resumes partial files and verifies existing assets. Its
`MODEL-ASSETS.json` receipt explicitly leaves inference/package verification
false and license review open. New models are not advertised as ready in the UI
before native integration. All 11 component downloads have now completed successfully. See the latest checkpoint for live queued-render and owner-acceptance state.

**Resume:** Read the current checkpoint and private Mage correction status.
Do not restart LongCat/Kontext or repeat completed acquisition/verification.
Show actual targeted Mage outputs and exact prompts to the owner. Keep initial
acceptance open until explicit approval; then proceed to Agentic AI, GGUF Chat
and Coding under the revised priority directive. Other original scope remains.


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
The verified new frozen `78fb17f` delivery is complete after shutdown recovery.
Full Image to Image owner acceptance remains open. Current actual jobs and
revised Agentic/Coding-first order are recorded in DEVELOPMENT_CHECKPOINT.md
and OWNER_PRIORITY_DIRECTIVE_2026-12-30.md; do not advance to Photo Retouch next.
