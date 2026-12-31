# Owner-authorized adaptation from Harnessman-dev commit 4d38751d360280108fa952a8e3713b54993ed884.
# BrowserToolRegistry retains upstream schemas/dispatch; ToolResult is a local protocol adapter.
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class ToolResult:
    ok: bool
    text: str

BROWSER_TOOLS=frozenset(("mcp__harnessman_browser__navigate","mcp__harnessman_browser__read","mcp__harnessman_browser__click","mcp__harnessman_browser__fill"))

class BrowserToolRegistry:
    """Make existing Playwright browser hands visible to K0B0L as real tools.

    This is a local tool adapter, not an MCP subprocess. Tools still pass
    through ToolController and the operator's Ask/Task/YOLO execution policy.
    """

    def __init__(self, hands):
        self.hands = hands

    def tool_names(self):
        return tuple(sorted(BROWSER_TOOLS))

    def schemas(self):
        definitions = (
            ("mcp__harnessman_browser__navigate",
             "Navigate an operator-managed browser to an HTTP(S) website.",
             {"url": {"type": "string"}}, ["url"]),
            ("mcp__harnessman_browser__read",
             "Read the current browser page as text for research.",
             {}, []),
            ("mcp__harnessman_browser__click",
             "Click an element on the current page by CSS selector.",
             {"selector": {"type": "string"}}, ["selector"]),
            ("mcp__harnessman_browser__fill",
             "Fill a field on the current page by CSS selector.",
             {"selector": {"type": "string"}, "text": {"type": "string"}},
             ["selector", "text"]),
        )
        return [
            {"type": "function", "function": {
                "name": name, "description": description,
                "parameters": {
                    "type": "object", "properties": fields, "required": required,
                },
            }}
            for name, description, fields, required in definitions
        ]

    def call(self, name: str, args: dict[str, Any]) -> ToolResult:
        if name not in BROWSER_TOOLS:
            return ToolResult(False, "Unknown managed browser tool.")
        if not isinstance(args, dict):
            return ToolResult(False, "Browser tool arguments must be an object.")
        action = name.rsplit("__", 1)[-1]
        if action == "navigate":
            detail = args.get("url", "")
        elif action == "read":
            detail = ""
        elif action == "click":
            detail = args.get("selector", "")
        else:
            selector, value = args.get("selector", ""), args.get("text", "")
            if not isinstance(selector, str) or not isinstance(value, str):
                return ToolResult(False, "Invalid browser form input.")
            detail = selector + "\n" + value
        if not isinstance(detail, str):
            return ToolResult(False, "Invalid browser tool input.")
        if action in ("click", "fill") and not detail.split("\n", 1)[0].strip():
            return ToolResult(False, "CSS selector required.")
        try:
            return ToolResult(True, self.hands.execute(action, detail))
        except Exception as exc:
            return ToolResult(False, f"Browser tool failed: {type(exc).__name__}: {exc}")

    def close(self):
        # Browser is a shared operator-managed session; don't close it when a
        # K0B0L chat changes model or turns MCP off.
        pass
