# Private tester screenshot review

Seven supplied screenshots dated 2026-12-23 through 2026-12-25 were inspected from the owner's local Pictures folder. They contain private conversations and a machine-specific path. The images themselves are **not** copied into this repository or release material.

Observed defects and acceptance implications:

| Area | What the screenshots show | Required check |
| --- | --- | --- |
| Navigation | A long 15-tab strip overflows horizontally while a separate tool selector duplicates navigation. | Group features and keep every workflow reachable at smaller window sizes. |
| Image/Unremembering | The same broad Image Studio form dominates both workflows; repair and custom model-folder controls appear before the actual editor, while installed adapters sit lower in the scroll area. | Show installed models/LoRAs directly, move repair/import into management, and prioritize source/preview/action controls. |
| Voice sidebar | A user-profile-specific library path is visible in the UI. | Resolve portable paths dynamically and keep private paths out of peer packages. |
| Meme Maker | The canvas is small and partly below the visible viewport; layer properties and large buttons dominate. | Give the canvas most of the space, test direct selection/drag/resize, and make relevant properties contextual. |
| Chat | Typing appeared inside the transcript; the queue/progress/log area occupied a large block. | Keep the typing indicator independent, preserve scrolling, and compact measured status. |
| Persona continuity | One later reply changed character framing unexpectedly. | Run multi-turn persona tests against the selected local model and verify memory/prompt construction. |
| Date/context | One local GGUF answer gave an incorrect current date while the UI displayed context usage and a fixed-looking generation percentage. | Supply OS date/time explicitly, explain context scope, and use measured or indeterminate progress. |

These are observations from the screenshots, not proof of current packaged behavior. The source now has an independent typing label, bundled LoRA discovery, and meme click/drag fixes; the revised USB executable and actual pointer interactions still need rechecking against the same cases. See [the release checklist](../RELEASE_CHECKLIST.md).
