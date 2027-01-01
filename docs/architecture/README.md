# Current architecture

TTV has 18 native Qt studios. `main.py` is the source/PyInstaller launcher;
`ttv.__main__` supports package execution. `ttv.ui.desktop.entrypoint()` owns
command dispatch and GUI startup. Importing the package does not start a server.

| Package | Responsibilities and native workflows |
| --- | --- |
| `ttv.ui` | Desktop shell, shared widgets, progress, theme, continuously scrolling contextual sidebar |
| `ttv.voice` | Voiceover Studio, Voice Cloning, Character Actor Studio; voice discovery/import, synthesis, reference preparation |
| `ttv.image` | Image Studio, Image to Image, Unremembering; pipelines, instruction editors, masks, styles, LoRA controls and previews |
| `ttv.media` | Avatar Studio, Text to Video, Meme Maker, GIF Maker; native Pillow/FFmpeg and isolated neural workers |
| `ttv.chat` | GGUF Chat, Personas, persistent knowledge/skills, document context, continuation and managed artifact delivery |
| `ttv.agents` | Agent Studio, permission broker, process ownership, managed browser and explicit web context |
| `ttv.training` | Model Training; datasets, real PEFT/LoRA jobs, checkpoint state, adapter import/export/reuse |
| `ttv.printing` | Print Studio; lithophanes, relief/depth processing, STL and print controls |
| `ttv.models` | Models tab, catalogues/import, resumable acquisition, native GGUF shard integrity and CPU resource checks |
| `ttv.phone` | Optional Phone Access, authenticated routes and Android-facing controller |
| `ttv.core` | Outputs policy, application state, durable journals, serialized inference, service dispatch, setup and shared engine management |
| `ttv.core.verification` | Explicit CLI verification entry points; no automatic inference on import |

The [source relocation map](source-map.json) records each former flat module's
canonical file. There are no flat compatibility-module copies.

## Boundaries

UI modules coordinate existing service/backend APIs. Headless model and media
backends do not require the phone server. `studio_service` dispatches the same
backend operations for local and optional remote workflows. Existing voice
settings helpers remain in `ttv.voice.ttv_core`; this organizational migration
does not change their persistence format.

CPU-heavy image, video, voice and training operations use their existing isolated
interpreters. Voice/browser scripts that import TTV bootstrap only the package's
import root. The image script remains copied into its job directory to avoid
bundled Transformers conflicting with engine dependencies. Model acquisition and
GGUF splitting remain the existing implementations, with no second splitter.

`ttv.core.paths` owns application/resource roots and worker locations. It resolves
checkout assets from the repository, frozen assets from `_MEIPASS`, and external
worker files from the same on-disk `ttv` package. Resource resolution never uses
the caller's current directory. `output_paths` owns writable outputs and fallback;
`portable_state` configures per-user portable state. `optional_engines.engine_home`
and `TTV_ENGINE_ROOT` retain engine selection. No personal drive letters are baked
into application configuration.

## Configuration and data

`ttv.core.acquisition` holds the existing resumable HTTP download, JSON request
and hashing primitives, relocated unchanged from `studio_models`. Low-level
provisioning and notice retention no longer initialize the whole catalogue.
`studio_models` retains its existing public download-function exports.

Settings retain their existing JSON schema. The portable profile, explicit
`TTV_DATA_ROOT`, `TTV_ENGINE_ROOT`, `TTV_OUTPUT_ROOT`, `APPDATA` and `LOCALAPPDATA`
remain user-controlled according to the existing modules. Outputs stay in managed
kind-specific folders; prompt JSON export remains opt-in. Knowledge/skills and
conversation memory are separate from actual training datasets and learned weights.

Assets/model manifests and licensing notices remain in `assets/`; web UI resources
remain in `webstudio/`. Native GGUF shards, adapters and installed components remain
external data discovered by the existing catalogues, not Python package contents.

## Permissions

Phone listeners require explicit enablement. Agent file/command/browser grants
start disabled and are checked independently of model text. Revocation and owned
process-tree cancellation remain intact. Reading attachments or applying a skill
does not grant tool authority. Provider-supplied reasoning is separate from tool
results and final answers; the application must not invent reasoning.

## Build and verification

The [CMD workflow](../development/BUILD.md) analyzes qualified package imports.
Runtime reuse compiles the complete package into the PYZ and ships matching Python
source outside it for isolated workers. Old flat project names are removed from
the reused PYZ. Neither runtime libraries nor model weights are duplicated by this
source migration. [Verification](../development/VERIFICATION.md) distinguishes
current source checks from preserved published/USB executable evidence.

BG Gremlin Group banner, icon and UI identity remain unchanged. Detailed historical
studio and design notes can be located through the [archive map](../history/path-map.json)
when a subsystem task needs their original context.

## GGUF startup and diagnostics (issue #5)

GGUF Chat, Personas and Agent workflows share the owned llama-server startup
path. `ttv.models.gguf_session.loading_budget_seconds` derives a conservative
portable-storage allowance from total weight bytes (16 MiB/s plus 120 seconds,
minimum 300 seconds, maximum 1,800 seconds by default). An explicit
`TTV_GGUF_LOAD_TIMEOUT_SECONDS` integer from 60 to 3,600 may override it.
The health loop uses a monotonic deadline, not a fixed retry count, checks
cancellation and child-process exit, and reports elapsed time and actual health
status rather than a fabricated percentage. CPU-only arguments, model and shard
selection, memory preflight, context settings, and owned-turn reuse are unchanged.

The last startup's bounded diagnostic tail is written to
`gguf-startup-last.log` beside the private TTV settings file. The API key is
redacted, capture stops before generation, and output is continuously drained
while the process lives. Logs are local and must not be bundled into releases.
A startup failure closes its owned backend, including a turn-session entry.

### Explicit large-model starting settings

The pinned Qwen3.5 27B Heretic IQ3_XXS catalogue entry exposes the manifest's
2,048-context recommendation and a 512-token initial reply limit. Chat,
Personas and Agent Studio apply these adjustable defaults only on explicit
model selection. Programmatic card/agent restoration and unrelated models retain
owner settings; routing priority and permission defaults are unchanged. The
model's metadata distinguishes the tested startup from unverified inference.


### Compact chat workspace and explicit thinking commands

Chat and Personas place the conversation/final answer in the expanding viewport
and model-provided reasoning in a separate resizable vertical splitter child.
Reasoning receives half the space by default when present; hiding it returns
the space to the conversation. Split position and 70–150% component scale
persist per workspace (85% compact default). Advanced controls and idle
diagnostics are collapsible; original actions, attachments, model selection,
composer, progress, cancellation and chat history remain accessible.

The sidebar separates the saved per-conversation Thinking setting (actual
template control for the two tested models) from Show reasoning (display only).
Standalone /think and /no_think update the default without an inference turn;
with a message, the command overrides that reply and is removed only from the
outgoing template input, not stored history. The actual backend off flag and
enable_thinking:false template argument are used together. Reuse keys include
the reasoning profile. Other models retain their original default arguments.
The 27B alone uses a 32-token batch/microbatch and no repacking to reduce CPU
memory overhead; its bounded thinking budget reserves final-answer capacity.
See the [frozen verification](../benchmarks/dual-model-frozen-20261231.json).


The owner USB and reconstructed public `9c5aeda` use the identical executable; the [reconstructed receipt](../benchmarks/distribution-9c5aeda.json) verifies six native-plus-process gates and the [publication receipt](../benchmarks/publication-9c5aeda.json) confirms the public update. Older source-only limitations describe their original checkpoints. Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.
