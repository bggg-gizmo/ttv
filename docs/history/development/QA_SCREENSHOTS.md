# Private tester screenshot review

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Historical screenshot observations are not a user/device acceptance run of new source. Preserve privacy; do not include private media or personal prompts in release. Owner judgment must be recorded separately.

## Retained original document (historical state where superseded)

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
