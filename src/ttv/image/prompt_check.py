"""Prompt Check: point out wording that SD 1.5 will misread, and offer a fix.

The model has strong priors that beat plain wording. Ask for "Saturn" and it draws
a moon, because a moon is what it has seen a thousand times. Ask for "flash
photography" and it gives you a smooth modern portrait, because the phrase reads
as a mood rather than as a physical light source.

Nothing here edits a prompt on its own. Each finding names the phrase, says why it
is weak, and offers replacement text the user can accept or ignore.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Words that already mean the strong form, so no suggestion is made.
_SATURN_STRONG = ("ring", "rings", "ringed", "ringed planet")
_FLASH_STRONG = ("on-camera flash", "direct flash", "harsh flash", "flash falloff",
                 "flash bulb", "strobe")
_GRAIN_STRONG = ("grain", "grainy", "noise")
_POSE_STRONG = ("lying", "reclining", "stretched out", "on a towel", "lounging")


@dataclass(frozen=True)
class Suggestion:
    found: str
    replacement: str
    why: str


def _has(text: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def check(prompt: str) -> list[Suggestion]:
    """Return suggestions for a prompt. Empty list means nothing to flag."""
    text = (prompt or "").lower()
    if not text.strip():
        return []
    findings: list[Suggestion] = []

    if re.search(r"\bsaturn\b", text) and not _has(text, _SATURN_STRONG):
        findings.append(Suggestion(
            "saturn",
            "saturn, a planet with visible rings circling it",
            "SD 1.5 draws a plain moon for 'Saturn' unless the rings are stated."))

    if re.search(r"\bflash( photography)?\b", text) and not _has(text, _FLASH_STRONG):
        findings.append(Suggestion(
            "flash photography",
            "hard direct on-camera flash, dark background falloff, sharp shadow behind the subject",
            "'Flash' alone reads as a mood; the falloff and shadow are what make it look flashed."))

    if re.search(r"\bdisposable camera\b", text) and not _has(text, _GRAIN_STRONG):
        findings.append(Suggestion(
            "disposable camera",
            "film grain, slight vignetting, soft corners",
            "A disposable-camera look comes from grain and vignetting, not the camera name alone."))

    if re.search(r"\bsunbath(e|ing)\b", text) and not _has(text, _POSE_STRONG):
        findings.append(Suggestion(
            "sunbathing",
            "lying on a towel, reclining, stretched out in the sun",
            "The model reads 'sunbathing' as a setting; the pose needs saying."))

    if re.search(r"\bneon green\b", text) and "highlight" in text:
        findings.append(Suggestion(
            "neon green",
            "neon green streaks through her hair, the green clearly in the hair",
            "Colour attached to 'highlights' drifts onto clothing; stating it is in the hair holds it."))

    return findings


def apply(prompt: str, suggestions: list[Suggestion]) -> str:
    """Append the accepted replacements, leaving the original wording intact."""
    if not suggestions:
        return prompt.strip()
    additions = [suggestion.replacement for suggestion in suggestions if suggestion.replacement.strip()]
    return ", ".join([prompt.strip()] + additions) if prompt.strip() else ", ".join(additions)
