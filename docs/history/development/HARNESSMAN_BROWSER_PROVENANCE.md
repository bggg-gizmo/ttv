# Harnessman browser integration provenance

Owner-authorized adaptation from `bggg-gizmo/Harnessman-dev` commit
`4d38751d360280108fa952a8e3713b54993ed884`:

- `harnessman/browser_hands.py`, Git blob `94a130e7a2d270be885be4ef9a85d1a4d59491b8`, adapted as `harness_browser_hands.py`. Changes: portable task-profile location and caller-selected headless visibility. Existing browser queue, worker-thread ownership and Playwright dispatch retained.
- `harnessman/agent_tools.py`, Git blob `2521ccabe892869f40dcbc778c9102b25462ff0e`: BrowserToolRegistry schemas/dispatch adapted as `harness_browser_registry.py`, with a small local ToolResult protocol type. Existing K0B0L-compatible browser tool names retained.

The owner explicitly authorized reuse and redistribution of their Harnessman and co-developed K0B0L work. Preserve this attribution; original repositories remain unmodified. Playwright and its bundled browser retain their supplied third-party notices. This is specific browser-component reuse, not a claim that the complete upstream agent/swarm architecture has been integrated.

TTV enforces its own separate browser grant, Ask/Task/explicit unattended policy, cancellation and revocation outside model text. A task-owned isolated process and temporary browser profile are used. Existing personal browser profiles are not opened. No remote listener or phone access is enabled by these tools. Read/navigation/form operations are real browser actions, not HTTP-text-only simulation. Desktop/application control and broader MCP/supervisor integration remain separate requirements.
