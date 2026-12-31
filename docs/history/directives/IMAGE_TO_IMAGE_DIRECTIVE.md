# Owner continuation: Image Studio acceptance and full Image to Image scope

**Current owner-authorized state (December 30, 2026):** The verified development executable `be75602` is installed on USB, preserving guided editing and adding agent/chat/skills (delivery journal `327fe3db9f45433eb1c3121120a779c9`, SUCCEEDED). Image Studio initial acceptance remains valid. Image to Image remains OPEN pending owner review of targeted Mage hat/hair and full-body anatomy corrections; background, shirtless portrait and Hawaiian shirt approvals remain valid. LongCat Image Edit 6B and FLUX.1 Kontext dev 12B are entirely OWNER-AUTHORIZED POST-RELEASE: interrupted jobs cancelled, no restart or further development before release, neither blocks initial acceptance. Preserve their complete verified assets, backends, evidence and visible advanced/heavy-CPU/inference-unverified options. See [the explicit model roadmap](IMAGE_TO_IMAGE_POST_RELEASE.md) and [the preserved owner directive](OWNER_IMAGE_FINALIZATION_2026-12-30.md). After explicit Image to Image acceptance, proceed to Agentic AI, GGUF Chat and Coding, then Text to Video; Photo Retouch last. No other scope is deferred and no final release is claimed.

Current execution is ordered in [IMAGE_TO_IMAGE_PLAN.md](IMAGE_TO_IMAGE_PLAN.md).
The owner has visually approved the latest source sidebar spacing and directed
Image to Image work; that source fix still awaits the USB layout-only build check.
The older review-before-advancing statements below are historical. Full model and
feature scope below remains binding. Acquisition comes before acceptance renders;
unfiltered/uncensored model choices remain an explicit, separately verified gate.

Sidebar correction from subsequent owner messages supersedes the sidebar-resizer bullet below: one scrolling sidebar, width resizing only; main-tab working areas are resizable. Owner review of the corrected packaged app is required before advancing. All Image to Image scope below remains binding.

---

Resume actual development from commit 5f87c1e following the previous usage interruption.

Recover the current state using the deterministic execution journal, docs/DEVELOPMENT_CHECKPOINT.md, docs/IMAGE_STUDIO_PROGRESS.md, docs/requirements.json and docs/tab_acceptance.json.

The existing master directive, original owner checklist, approved model research and complete expanded project scope remain authoritative. Do not regenerate, reprint or repeatedly reread unchanged documentation. Retrieve relevant requirements as needed.

## 1. Image Studio finalization

The owner has decided that Image Studio is approaching its initial release acceptance gate.

Complete the following:

- Finish current functional wiring.
- Complete sidebar testing.
- Implement draggable horizontal separators between sidebar sections so the user can independently adjust their vertical sizes.
- Preserve horizontal sidebar width adjustment.
- Persist section sizes, sidebar widths and collapsed states independently per tab.
- Optimize sidebar dead space, reclaiming space from collapsed sections and hidden controls.
- Complete minor UI/UX adjustments.
- Preserve all existing models, controls and functionality.
- Verify actual GUI interaction and applicable backend functionality.
- Complete regression testing.
- Compile using the existing approved CMD workflow and BGGG icon.
- Verify the packaged executable and preserve rollback artifacts and source snapshots.

The previous focused integration suite passed 61/61 tests. Dedicated SD 1.5 inpainting, genuine intermediate denoising frames and FLUX.2 Klein inference already have empirical evidence. Reuse applicable evidence rather than unnecessarily repeating expensive unchanged benchmarks.

The latest source milestone was committed and pushed, but its executable compilation was interrupted.

Present the updated application to the owner for personal sidebar and current-wiring acceptance.

Only after owner acceptance may Image Studio be checked off and its remaining nonessential expansion retained in the post-release roadmap.

## 2. Image to Image — next active workstream

After Image Studio acceptance, proceed directly to Image to Image.

Image to Image retains its full approved scope for the December 30 release, including actual model integration, model provisioning, specialist components, dependencies, contextual sidebar controls and genuine inference.

Reuse existing shared image infrastructure.

Prioritize investigating, integrating and verifying the previously discussed concrete model targets:

**Primary editing models:**

- Lykon/dreamshaper-8
- timbrooks/instruct-pix2pix
- Existing verified dedicated SD 1.5 Inpainting checkpoint
- diffusers/stable-diffusion-xl-1.0-inpainting-0.1
- black-forest-labs/FLUX.2-klein-4B
- black-forest-labs/FLUX.2-klein-base-4B
- black-forest-labs/FLUX.1-Kontext-dev
- Qwen/Qwen-Image-Edit
- Qwen/Qwen-Image-Edit-2509

**Accelerated inference:**

- stabilityai/sd-turbo
- stabilityai/sdxl-turbo
- segmind/SSD-1B
- ByteDance/SDXL-Lightning
- latent-consistency/lcm-lora-sdv1-5
- latent-consistency/lcm-lora-sdxl
- ByteDance/Hyper-SD
- Existing lcm-sd15.safetensors
- Existing Hyper-SD15-4steps-lora.safetensors

**Structural conditioning:**

- lllyasviel/control_v11p_sd15_canny
- lllyasviel/control_v11f1p_sd15_depth
- lllyasviel/control_v11p_sd15_openpose
- lllyasviel/control_v11p_sd15_scribble
- lllyasviel/control_v11f1e_sd15_tile
- lllyasviel/control_v11p_sd15_inpaint
- lllyasviel/control_v11p_sd15_lineart
- lllyasviel/control_v11p_sd15_softedge
- diffusers/controlnet-canny-sdxl-1.0
- diffusers/controlnet-depth-sdxl-1.0

**Reference and identity conditioning:**

- h94/IP-Adapter
- ip-adapter_sd15.bin
- ip-adapter-plus_sd15.bin
- ip-adapter-plus-face_sd15.bin
- ip-adapter_sdxl.bin
- ip-adapter-plus_sdxl_vit-h.bin
- TencentARC/PhotoMaker
- TencentARC/PhotoMaker-V2
- InstantX/InstantID

**Restoration, enhancement and object removal:**

- RealESRGAN_x4plus
- RealESRGAN_x2plus
- RealESRGAN_x4plus_anime_6B
- realesr-animevideov3
- GFPGAN v1.3
- GFPGAN v1.4
- CodeFormer
- Big-LaMa

**Segmentation and intelligent masking:**

- U2Net
- U2NetP
- IS-Net general-use
- MODNet
- ZhengPeng7/BiRefNet
- SAM ViT-B
- MobileSAM
- EfficientSAM ViT-Ti
- EfficientSAM ViT-S

**Depth and structural preprocessing:**

- depth-anything/Depth-Anything-V2-Small-hf
- depth-anything/Depth-Anything-V2-Base-hf
- Intel/dpt-hybrid-midas
- MiDaS v2.1 Small
- DWPose
- OpenPose
- HED
- PiDiNet
- MLSD
- Lineart
- Lineart Anime

**Preview acceleration:**

- TAESD
- TAESDXL
- TAEF1

Verify exact upstream repositories, revisions, checkpoint filenames, compatibility and applicable licenses before provisioning.

Inspect existing installed assets first. Avoid duplicate downloads.

Use compatible Diffusers, stable-diffusion.cpp, GGUF, GGML, PyTorch CPU, ONNX Runtime, OpenVINO, DirectML and other previously approved implementations as appropriate.

Target the existing i5-1035G1, 16 GB RAM and Intel integrated graphics reference hardware. Use resource-aware sequential model loading, compatible quantization and specialist-model unloading where necessary.

Provision actual weights, encoders, transformers, VAEs, adapters, preprocessors and dependencies through the established distribution infrastructure. Preserve FAT32-compatible bootstraps, onboard installation and hybrid deployment.

Complete actual model-specific controls and backend wiring.

Verify genuine source-conditioned editing, instruction editing, masking, inpainting, outpainting, structural conditioning, reference conditioning, identity preservation, background replacement, object removal, restoration, upscaling and style transformation.

Provide actual input images, generated outputs, before-and-after comparisons, exact models, prompts, parameters, resource measurements and actual output paths.

The owner intends to personally verify Image to Image output quality through the packaged application.

Do not advance to the next primary workstream until the owner and team authorize acceptance.

## 3. Release gate authority

The December 30 deadline remains unchanged.

Image Studio is the only workstream currently authorized for a conditional reduced release gate, and only after owner acceptance.

All other approved requirements, models, integrations and research objectives remain unchanged.

Roadmapping an Image Studio integration does not authorize deferring the same shared model or component where required by Image to Image or another studio.

Only the owner and team may authorize release gate closure, feature deferral, model deferral or scope changes.

Document genuine technical blockers and continue independent executable requirements within the active workstream. Present proposed deferrals for approval rather than deciding unilaterally.

## 4. Continue the established sequence

After Image to Image acceptance, continue the existing tab-by-tab development sequence covering Photo Retouch, Avatar Studio and Video, GIF Maker, Meme Maker, Unremembering, Print Studio, GGUF Chat, Personas, Agent Studio, Supervisors and Swarms, Guard Dogs, Models and Stunt Man, TTV-XIE, TTV-SNUFE, Outputs, Phone Access, Android and global integration.

Retrieve the existing detailed requirements and approved model recommendations when reaching each workstream.

Preserve the already accepted audio functionality.

Preserve established Harnessman and K0B0L component reuse authorization.

Do not rearrange tabs, remove functionality or independently reduce scope.

## 5. Usage efficiency

Spend the available allowance on implementation and verification.

Do not produce another master directive, comprehensive historical audit or extensive planning response.

Do not repeatedly dump unchanged files.

Use targeted inspection, focused tests, existing valid evidence and meaningful integration milestones.

Avoid redundant inference, downloads, builds and polling.

Maintain the deterministic journal continuously.

Commit and push coherent milestones before usage exhaustion.

Preserve rollback artifacts, source snapshots and actual verification evidence.

No placeholders, fabricated functionality, unauthorized deletions, paid GitHub Actions or mandatory cloud dependencies.

Begin actual Image Studio finalization immediately.