# Contextual workflow sidebar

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
