# Adapted with explicit owner permission from bggg-gizmo/Harnessman-dev
# commit 4d38751d360280108fa952a8e3713b54993ed884, harnessman/browser_hands.py.
# Changes: portable task-profile directory and caller-selected visibility only.
"""Operator-driven browser controls using a headless Playwright Chromium worker.

This is not an AI agent. Every navigation/click/fill/read/screenshot is queued
by an explicit UI action. Credentials are never extracted, exported, or sent
to a model by this module. A saved profile can contain sensitive website state.
"""

from __future__ import annotations

import queue
import tempfile
from concurrent.futures import Future
import threading
from pathlib import Path
from urllib.parse import urlsplit

PROFILE_HOME = Path(tempfile.gettempdir()) / "ttv-browser-profiles"


def validate_url(text: str) -> str:
    parsed = urlsplit(text.strip())
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username or parsed.password):
        raise ValueError("Only http(s) addresses without embedded credentials are allowed.")
    return text.strip()


class BrowserHands:
    """All Playwright objects stay on one worker thread."""

    def __init__(self, results: queue.Queue, *, profile_root=None, headless=True):
        self.profile_root = Path(profile_root) if profile_root else PROFILE_HOME
        self.profile_root.mkdir(parents=True, exist_ok=True)
        self.headless = bool(headless)
        self.results = results
        self.commands: queue.Queue[tuple[str, str]] = queue.Queue()
        self.active = False
        self.thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._startup_error: str | None = None

    def start(self, profile: str = "temporary") -> bool:
        if self.active:
            return False
        if profile not in ("temporary", "free", "subscribed"):
            raise ValueError("Unknown browser profile.")
        self.commands = queue.Queue()
        self._ready.clear()
        self._startup_error = None
        self.active = True
        self.thread = threading.Thread(target=self._worker, args=(profile,),
                                       name="harnessman-browser", daemon=True)
        self.thread.start()
        return True

    def submit(self, action: str, detail: str = "") -> None:
        if not self.active:
            raise RuntimeError("Start a browser session first.")
        if action not in ("navigate", "click", "fill", "read", "screenshot", "stop"):
            raise ValueError("Unsupported browser action.")
        self.commands.put((action, detail))

    def execute(self, action: str, detail: str = "", timeout: float = 45) -> str:
        """Run one validated tool action on the browser worker thread.

        This is the harness-facing entry point. UI approval is enforced by
        the caller; the browser worker itself accepts no instructions from
        untrusted webpage content or arbitrary Python code.
        """
        if action not in ("navigate", "click", "read", "fill"):
            raise ValueError("Unsupported agent browser action.")
        if not self.active:
            self.start("temporary")
        if not self._ready.wait(timeout=35):
            raise RuntimeError("Browser did not become ready.")
        if self._startup_error:
            raise RuntimeError(self._startup_error)
        future: Future = Future()
        self.commands.put((action, detail, future))
        return str(future.result(timeout=timeout))

    def stop(self) -> None:
        if self.active:
            self.commands.put(("stop", ""))

    def _worker(self, profile: str) -> None:
        try:
            # Imports are intentionally optional: the basic desktop works
            # without Playwright or Beautiful Soup.
            from playwright.sync_api import sync_playwright

            with tempfile.TemporaryDirectory(prefix="ttv-browser-", dir=self.profile_root) as scratch:
                directory = Path(scratch) if profile == "temporary" else self.profile_root / profile
                directory.mkdir(parents=True, exist_ok=True)
                with sync_playwright() as playwright:
                    context = playwright.chromium.launch_persistent_context(
                        user_data_dir=str(directory), headless=self.headless,
                        accept_downloads=False,
                    )
                    try:
                        page = context.pages[0] if context.pages else context.new_page()
                        self.results.put(("browser_status",
                            f"Internal browser tool ready; profile={profile}. "
                            "No external browser window opened. "
                            "Interactive website sign-in is not currently supported."))
                        self._ready.set()
                        while True:
                            packet = self.commands.get()
                            action, detail = packet[:2]
                            future = packet[2] if len(packet) == 3 else None
                            if action == "stop":
                                if future is not None:
                                    future.set_result("closed")
                                break
                            try:
                                if action == "navigate":
                                    page.goto(validate_url(detail), wait_until="domcontentloaded",
                                              timeout=30000)
                                    result = f"Opened {page.url}"
                                elif action == "click":
                                    page.locator(detail).first.click(timeout=10000)
                                    result = f"Clicked selector: {detail}"
                                elif action == "fill":
                                    selector, value = detail.split("\n", 1)
                                    page.locator(selector).first.fill(value, timeout=10000)
                                    result = "Filled selected field (value not echoed)."
                                elif action == "read":
                                    html = page.content()
                                    try:
                                        from bs4 import BeautifulSoup
                                    except ImportError:
                                        text = page.locator("body").inner_text(timeout=5000)
                                    else:
                                        soup = BeautifulSoup(html, "html.parser")
                                        for node in soup(["script", "style", "noscript"]):
                                            node.decompose()
                                        text = soup.get_text(separator="\n", strip=True)
                                    result = text[:16000] + ("\n[TRUNCATED]" if len(text) > 16000 else "")
                                elif action == "screenshot":
                                    if not detail:
                                        raise ValueError("Choose a screenshot output file.")
                                    dest = Path(detail).expanduser()
                                    if dest.suffix.lower() != ".png" or not dest.parent.is_dir():
                                        raise ValueError("Screenshots must be saved to a selected PNG file.")
                                    page.screenshot(path=str(dest), full_page=True)
                                    result = f"Screenshot saved locally: {dest}"
                                else:
                                    raise ValueError("Unrecognized action.")
                                self.results.put(("browser_result", result))
                                if future is not None:
                                    future.set_result(result)
                            except Exception as exc:
                                self.results.put(("browser_error",
                                    f"{type(exc).__name__}: {exc}"))
                                if future is not None:
                                    future.set_exception(exc)
                    finally:
                        context.close()
        except ImportError:
            self._startup_error = ("Playwright is not installed. Install optional "
                                   "browser support from the Harnessman GUI.")
            self.results.put(("browser_error", self._startup_error))
        except Exception as exc:
            self._startup_error = f"Browser launch failed: {type(exc).__name__}: {exc}"
            self.results.put(("browser_error", self._startup_error))
        finally:
            self._ready.set()
            while True:
                try:
                    item = self.commands.get_nowait()
                    if len(item) == 3 and not item[2].done():
                        item[2].set_exception(RuntimeError("Browser worker stopped."))
                except queue.Empty:
                    break
            self.active = False
            self.results.put(("browser_status", "Browser session closed."))
