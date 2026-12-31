"""TTV's own colours, independent of the host machine's display settings.

The program is deliberately dark and deliberately fixed. That means an explicit
QPalette rather than whatever the desktop supplies, Fusion rather than the native
style, and a pinned colour scheme so Windows light/dark switching and Windows
high-contrast mode cannot repaint the interface into something unreadable.

Every widget colour the stylesheet uses is repeated here as a palette entry: a
stylesheet alone loses to the system palette on several controls (menus, tooltips,
disabled text, selection), which is how a "dark" app ends up with black-on-black
under high contrast.
"""
from __future__ import annotations

DARK = {
    # Mirrors the stylesheet in main.py exactly: ultraviolet accents on near-black.
    "window": "#100D17",
    "window_text": "#F1ECFA",
    "base": "#100E19",
    "alternate": "#161120",
    "text": "#F1ECFA",
    "button": "#251A35",
    "button_text": "#EEE5F9",
    "bright_text": "#D9C2FF",
    "highlight": "#6E39B5",
    "highlight_text": "#F5EEFF",
    "tooltip_base": "#1E152C",
    "tooltip_text": "#F1ECFA",
    "placeholder": "#A99EB7",
    "disabled_text": "#6B6075",
    "link": "#B782FF",
}


def _palette():
    from PySide6.QtGui import QColor, QPalette

    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: DARK["window"],
        QPalette.ColorRole.WindowText: DARK["window_text"],
        QPalette.ColorRole.Base: DARK["base"],
        QPalette.ColorRole.AlternateBase: DARK["alternate"],
        QPalette.ColorRole.Text: DARK["text"],
        QPalette.ColorRole.Button: DARK["button"],
        QPalette.ColorRole.ButtonText: DARK["button_text"],
        QPalette.ColorRole.BrightText: DARK["bright_text"],
        QPalette.ColorRole.Highlight: DARK["highlight"],
        QPalette.ColorRole.HighlightedText: DARK["highlight_text"],
        QPalette.ColorRole.ToolTipBase: DARK["tooltip_base"],
        QPalette.ColorRole.ToolTipText: DARK["tooltip_text"],
        QPalette.ColorRole.PlaceholderText: DARK["placeholder"],
        QPalette.ColorRole.Link: DARK["link"],
    }
    for role, value in roles.items():
        palette.setColor(role, QColor(value))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                 QPalette.ColorRole.ButtonText, QPalette.ColorRole.HighlightedText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(DARK["disabled_text"]))
    return palette


def apply(app, stylesheet: str = "") -> None:
    """Pin the app's own look. Call before constructing any window."""
    try:
        from PySide6.QtCore import Qt
        app.setStyle("Fusion")
        app.setPalette(_palette())
        # Qt 6.5+: refuse the host's colour scheme so dark/light switches and
        # high-contrast themes cannot override the palette above.
        hints = getattr(app, "styleHints", lambda: None)()
        if hints is not None and hasattr(hints, "setColorScheme"):
            hints.setColorScheme(Qt.ColorScheme.Dark)
    except Exception:
        # A theme problem must never stop the program from starting.
        pass
    if stylesheet:
        app.setStyleSheet(stylesheet)


def console_colours(stream=None) -> dict:
    """ANSI codes for the text-mode helpers, so the launcher is not at the mercy
    of the user's console scheme either."""
    return {"reset": "\033[0m", "dim": "\033[2m", "bold": "\033[1m",
            "accent": "\033[38;5;75m", "warn": "\033[38;5;214m", "error": "\033[38;5;203m"}
