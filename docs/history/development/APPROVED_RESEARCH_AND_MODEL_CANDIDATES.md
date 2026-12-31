# Complete approved model families and historical research candidates

This document retains concrete architecture/model recommendations from earlier development discussions, the approved 91-section master and 36-section tab-by-tab directives. It does not invent a recommendation that was not in the supplied evidence. **A model family or proposed quantization is a research/compatibility candidate, not a downloaded, loadable, practical or verified production capability.** Preserve installed/working models and all prior exact pinned manifests; use actual license, lineage and runtime compatibility evidence. No additional roadmap assignment is created here. Earlier suggestions remain visible rather than silently dropped. Owner decision controls priority and scope.

## A. Existing and directly evidenced model/runtime families

Kokoro ONNX & Piper voices, Chatterbox Nano, OpenVoice V2, reference-conditioned profiles, SadTalker neural avatar, illustrated fallback; preserve existing accepted audio. DreamShaper 8, SD1.5 dedicated inpaint, InstructPix2Pix, SD Turbo, epiCRealism, Absolute Reality, AnimeMix, Hyper-SD15, LCM-SD15, FLUX.2 Klein 4B Q4 distilled/base, actual native local CPU image and mask paths. Existing Dolphin 3B Q3/Q4, Qwen 0.5B/1.5B, coder 3B/7B and backend-native sharded GGUF choices. These model/asset records are not a universal test of every variant. Use pinned model manifests, receipts and selected model identity. Mage-Flow Edit Turbo 4B Q6_K is practical primary dedicated reference-editor baseline; actual native CPU benchmark available. LongCat Image Edit 6B Q4_K_M and FLUX.1 Kontext dev 12B Q2_K are exactly owner-authorized post-release (their verified assets/backend/selection retained, not inference-approved).

## B. Image-generation research candidates retained

| Candidate / family | Historical role / qualification |
|---|---|
| Z-Image Turbo 6B | Modern photoreal generation and reduced-step investigation. Prior notes identify GGUF transformer availability but matching encoder/VAE/version/resource and FAT32 compatibility must be verified. |
| Segmind SSD-1B | Lightweight SDXL-style candidate. |
| SDXL Turbo; SDXL Lightning | Distilled/reduced-step generation. |
| FLUX.1 Schnell; FLUX.1 Dev | Higher-resource general-generation candidates, licensing and reference RAM gating. |
| FLUX.2 Klein variants; FLUX.2-klein-base-4B | Existing working 4B path, broader versions and matching components not automatically verified. |
| PixArt Sigma; Chroma; SD3/SD3.5 | Experimental alternative image architectures. |
| Iris-3B; MiniT2I | Compact architectures originally suggested, verify availability and support. |
| Qwen Image; Qwen Image Edit; Qwen/Qwen-Image-Edit-2509; historical Qwen Image 2.1 | Generation, instruction/reference edit and possible RGBA research; no claim exact variant/architecture is available or CPU-usable. |
| FLUX.1 Kontext dev; LongCat Image Edit | Named owner exceptions for exact pinned models only. No additional pre-release work for those two. |
| Boogu Image Edit; MOSS Image | Experimental editor/generation research leads from earlier notes. |
| Stable Diffusion 1.5 Inpainting; SDXL Inpainting (historical candidate diffusers/stable-diffusion-xl-1.0-inpainting-0.1); InstructPix2Pix; DreamShaper 8 | Existing and prospective conventional/masked/instruction workflows. Exact code/model identity and actual output tests. |
| LCM-LoRA SD1.5 and SDXL; Hyper-SD | Compatible accelerated samplers/adapters. Preserve actual base compatibility, exact weight configuration and test distinct models; asset alone is not verified inference. |

Named source references in prior documents include Lykon/dreamshaper-8, timbrooks/instruct-pix2pix, black-forest-labs/FLUX.2-klein-base-4B, black-forest-labs/FLUX.1-Kontext-dev and Qwen/Qwen-Image-Edit. These historical identifiers require actual confirmation before acquiring anything new. Retain exact existing publisher notices and model manifest; do not blindly download, share components or substitute architecture.

## C. Specialist image, editing, QoL and 3D research

- ControlNet Canny, Depth, OpenPose, Scribble, Tile and Inpainting; IP-Adapter, PhotoMaker; exact compatible base models and selectors.
- Real-ESRGAN x2/x4, GFPGAN, CodeFormer, LaMa, MODNet, U²-Net/U2Net, SAM/MobileSAM, TAESD and TAESDXL.
- GIMP integration and original Photo Retouch workflow. True image-to-3D using TripoSR or appropriate compatible CPU research, single-/multi-view, front/rear/side/optional T-pose, geometry/texture, interactive view and printable validation. Preserve existing depth/lithophane/relief; never claim that equals reconstruction.
- Preserve all models, optional component selection, compatible LoRA/tensor/embedding formats, masks, outpainting, exact native intermediate previews, unremembering modes and actual image/manual optional JSON. Maintain empirical resolution 256/512/768/1024 where supported, not linear speed assumptions; use actual seed/model/settings, runtime, CPU/RAM and output evidence. Authorized Image Studio expansion roadmap is bounded by its original list; shared I2I scope remains binding unless owner explicitly transfers it.

## D. Language, coding and agent candidates from approved research

| Model or family | Historical role / suggested starting quantization (research only) |
|---|---|
| FunctionGemma 270M; TinyLlama | Compact routing/assistant candidates. Compatible small weights. |
| Qwen2.5 0.5B; Qwen3 1.7B | Lightweight classification/background assistant; Q4–Q6 / historical Q8 for smallest. |
| Qwen2.5 3B Instruct and Coder 3B | General and coding specialist Q4–Q5. |
| Qwen3 4B, Qwen3 8B | Planner Q4–Q5 and larger planner Q3–Q4. |
| Qwen2.5 Coder 7B; Qwen2.5 7B/14B | Coding/general larger local options; Q3–Q4 where feasible, 14B memory-constrained. |
| Qwen 27B coding recommendation | Owner explicitly wants exact variant recovered; supplied nine earlier docs name compatible 27B architectures but do not establish exact Qwen 27B model/quant. Do not invent one. Current importer cap 6 GiB summed shards/single GGUF must be evaluated with actual model size and runtime before claiming support. |
| SmolLM2, SmolLM3 3B; Llama 3.2 1B/3B; Dolphin 3B | Lightweight assistants, Q4–Q8 / existing Dolphin Q3–Q4. |
| Llama 3.1 8B; Mistral 7B; Granite 3.3 2B/8B; Gemma and Phi families | Additional general and structured-tool candidates, practical sizes/quantizations on actual floor hardware must be verified. |
| xLAM 1B/7B | Structured tool selection, historical Q4–Q8 / Q3–Q4. |
| DeepSeek distilled, including DeepSeek-R1 Distill Qwen 7B | Reasoning research, historical Q3–Q4. |
| Other compatible community/modified-model formats including prior Pliny-associated research leads | Preserve broad compatibility and provenance/format evaluation. Installing a model never authorizes new tool permissions or guarantees appropriate behavior. |

Evaluate instruction following, code quality, structured tool calls, model-specific reasoning output, document use, context management, task completion, accuracy, latency, token usage, CPU/RAM, cancellation and model switches. Keep selected model exact and existing explicit routing; no silent substitute or theoretical proof.

## E. Visual, document and computer-use research

SmolVLM/SmolVLM2, InternVL, Qwen2-VL 2B, Qwen2.5-VL 3B and 7B, Qwen3-VL 2B/4B, Moondream, Florence-2, Gemma multimodal variants, ShowUI 2B, UI-TARS 2B/7B, OmniParser. Related compatible native semantic/visual interaction tools were considered in earlier documents, not verified integrations. Confirm model/projector pairing, upstream source, GGUF/runtime compatibility, actual latency and usefulness on reference CPU. Use native structured/semantic and visual interaction appropriately under explicit authorized boundaries. Support original multimodal/document, authorized computer-use and agent acceptance requirements; do not equate a list of libraries or models with actual functionality.

## F. Extreme model research and deployment

TTV-XIE means Extreme Inference Engine. Original research scope retains GPT-OSS 20B, Qwen3-30B-A3B, compatible 27B, 32B, Mixtral, compatible 70B/72B, GPT-OSS 120B and larger meaningful compatible MoE architectures. Investigate supported IQ1_S, IQ1_M, IQ2_XXS, IQ2_XS, IQ2_S, Q2_K, IQ3, Q3/Q4 and other explicitly validated formats with measured quality. Not an assertion they fit in RAM, perform acceptably or have been downloaded. Native model sharding differs from layer/expert storage/cache and distributed inference. Predictive data movement must never silently substitute tensors, experts, model versions, precision or actual routing; compare output equivalence and integrity as original M62–M65 require.

TTV-SNUFE means **Synthetic Neural Unified Federation Engine**, pronounced “snuff”; synthetic refers to artificial/non-biological intelligence, not a restriction to fabricated datasets. Preserve original M66–M72 research: ordinary orchestrated independent agents are a distinct level from learned shared representations and a genuinely trained unified architecture. Keep compatible model merging, representation/projector, multi-teacher distillation, actual training/adaptation, MoE/joint-learning and empirical comparative evaluation as distinct research objects. No claim of actual neural federation from prompt routing, skills, sharding or an isolated LoRA proof. Preserve original models and recovery, licensing, architecture and resource tests. For authorized datasets distinguish real/human-authored, approved synthetic and teacher-generated examples; ensure provenance and rights.

Optional enrolled CPU/device nodes and Android compute research may consider llama.cpp, MLC LLM, ONNX Runtime Mobile and compatible runtimes; distinguish distributed task execution, inference and real training/federation. No unapproved device use or mandatory mobile computation.

## G. Scope and source provenance

Original repository master M41/42, M47–49, M60–72, model manifest and original tab directive sections 9/10, 20/21, 27–30 remain authoritative. Historical user-supplied documents `Pasted text(7).txt` lines 86–130, `Pasted text(8).txt` lines 581–705, 1234–1349, 1770–1976; `Pasted text(9).txt` lines 10800–11390, 11730–11870, 12035–12115, 12820–12940; `Pasted text(20261230-191738).txt` lines 180–321; `Pasted text(20261230-191741).txt` lines 57–210; `Pasted text(20261230-191742).txt` lines 24–105 and owner hands-on note. The owner approved compatibility investigation; no assumption every suggestion is installed or immediately feasible. Exact original source docs unchanged.