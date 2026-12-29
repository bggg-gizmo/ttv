# Contextual workflow sidebar

**Current delivered milestone:** Image Studio's owner-approved correction is now on USB in development build `06f938c`; its dedicated layout-only check passed. The initial Image Studio gate is accepted, with remaining expansion on the authorized post-release roadmap. Image to Image is primary. All three candidate stacks are downloaded/hash-verified and registered (11 components, 21.04 GiB). Frozen Mage real-photo editing passed in 454.5 seconds at 3.88 GiB native-process peak RAM, and the owner approved its background replacement. The shirtless follow-up is owner-approved; the Hawaiian-shirt/straw-hat render is already running under a standalone completion guard. Full Image to Image acceptance awaits owner inspection; other model runtime/quality gates remain open. See [spacing evidence](benchmarks/spacing-layout-06f938c.json). This supersedes older source-only/sidebar-pending wording below; no final release is claimed.

Latest spacing correction is source-verified and owner visually approved:
fit the active page's height, eliminate stretch gaps, use one scrolling sidebar
with width adjustment, and keep main working surfaces resizable. Three focused
tests passed; the source change is not yet in the af8bb75 USB executable.
The next primary workstream is [Image to Image](IMAGE_TO_IMAGE_PLAN.md).

Owner request: the side menu should update for the active tab and free main
workspace space using controls appropriate to each flow. Tracked as
`UX-SIDEBAR-001`, additive to the original checklists.

The sidebar now has a page for every native tab. Image workflows move their
actual model, adapter and batch widgets into it; main source/prompt/preview
controls remain in the studio. Chat keeps its model selector below the composer
and places saved conversations and instruction actions in the sidebar. Agents
move saved definitions, model, workspace, execution mode and live grants there.
The task submit button remains visible outside the scrolling editor.

Meme/GIF workflows expose existing import and layer actions. Voice workflows
retain the existing voice library. Other studios receive their own context and
relevant available actions. Model-source guidance changes by studio. The phone
toggle remains explicit and switching tabs never enables it.

These are the studios' actual widgets, not independent copies of model/adapter
settings. A per-page size hint avoids reserving space for the largest inactive
page. Existing controls and functions are preserved. Source tests verify widget
ownership, tab changes, voice-only library visibility, native agent dispatch and
phone-off state. An isolated preview with actual theme/registered Segoe font was
visually inspected; packaged visual acceptance remains open.
