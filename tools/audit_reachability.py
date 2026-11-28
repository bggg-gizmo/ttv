"""Call-graph reachability: which functions can actually be executed from the app?

Static "is this name mentioned" checks are too blunt: they miss dynamic dispatch
(the voice worker calls its handlers by name inside main()), they flag nested
callbacks as orphans, and they cannot tell a wired feature from a loose helper.

This walks the call graph instead. Roots are main() of every module and every
function passed to a Qt .connect(), plus the worker's own dispatch targets. Anything
unreachable from a root is reported with the module it lives in.

    .venv\\Scripts\\python.exe tools\\audit_reachability.py
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".venv", "build", "dist", "bundle", "assets", "__pycache__", ".git", "tests"}


def app_files() -> list[Path]:
    return [p for p in ROOT.rglob("*.py")
            if not any(part in SKIP for part in p.relative_to(ROOT).parts)]


def collect(paths: list[Path]):
    """Map every function to the names it calls, and note UI-connected handlers."""
    calls: dict[tuple[str, str], set[str]] = {}
    roots: set[str] = set()
    for path in paths:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        module = path.stem
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Count every name mentioned, not only direct calls: the voice
                # worker dispatches through a dict of handler names, which no
                # call-only walk can see.
                names: set[str] = set()
                for inner in ast.walk(node):
                    if isinstance(inner, ast.Call):
                        target = inner.func
                        if isinstance(target, ast.Attribute):
                            names.add(target.attr)
                        elif isinstance(target, ast.Name):
                            names.add(target.id)
                    elif isinstance(inner, ast.Name):
                        names.add(inner.id)
                calls[(module, node.name)] = names
                if node.name == "main":
                    roots.add(node.name)
        text = path.read_text(encoding="utf-8", errors="replace")
        # Anything handed to a signal is a root: the UI calls it, not us. The name
        # must be taken before the call parenthesis, or "handler)" never matches.
        for match in re.finditer(r"\.connect\(\s*(?:self\.)?([A-Za-z_]\w*)", text):
            roots.add(match.group(1))
        for match in re.finditer(r"\.connect\(\s*lambda[^:]*:\s*(?:self\.)?([A-Za-z_]\w*)", text):
            roots.add(match.group(1))
    return calls, roots


def reachable(calls, roots) -> set[str]:
    seen: set[str] = set()
    queue = list(roots)
    by_name: dict[str, list[set[str]]] = {}
    for (_module, name), targets in calls.items():
        by_name.setdefault(name, []).append(targets)
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        for targets in by_name.get(name, []):
            queue.extend(targets)
    return seen


def main() -> int:
    paths = app_files()
    calls, roots = collect(paths)
    live = reachable(calls, roots)
    unreachable = sorted((module, name) for (module, name) in calls if name not in live)
    print(f"roots: {len(roots)}   functions: {len(calls)}   reachable: {len(live)}")
    print(f"unreachable: {len(unreachable)}\n")
    current = None
    for module, name in unreachable:
        if module != current:
            print(f"{module}.py")
            current = module
        print(f"    {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
