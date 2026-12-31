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
