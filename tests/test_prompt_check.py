"""Prompt Check: the real prompt that failed is the fixture.

The example render in docs/examples came back with a plain moon, no flash
character, no grain and a seated pose. Every one of those is a wording problem
this module should have flagged, so they are the test cases.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.image.prompt_check as prompt_check

FAILED_PROMPT = (
    "unexpected photograph of a woman by a lake, her hair is golden blonde with neon "
    "green highlights, she is wearing a knit bikini, and sunbathing under saturn. "
    "saturn hangs in the sky like the moon. photo taken on an old 90s kodak disposable "
    "camera, flash photography, no edit, low res, high fidelity"
)


class PromptCheckTests(unittest.TestCase):
    def setUp(self):
        self.found = {suggestion.found for suggestion in prompt_check.check(FAILED_PROMPT)}

    def test_the_known_failures_are_all_flagged(self):
        self.assertEqual(self.found, {"saturn", "flash photography", "disposable camera",
                                      "sunbathing", "neon green"})

    def test_every_suggestion_explains_itself(self):
        for suggestion in prompt_check.check(FAILED_PROMPT):
            self.assertTrue(suggestion.why.strip())
            self.assertTrue(suggestion.replacement.strip())
            self.assertNotEqual(suggestion.replacement.lower(), suggestion.found.lower())

    def test_stating_the_rings_removes_the_saturn_suggestion(self):
        prompt = "a ringed planet saturn with visible rings above a lake"
        self.assertNotIn("saturn", {s.found for s in prompt_check.check(prompt)})

    def test_describing_the_flash_removes_that_suggestion(self):
        prompt = "portrait lit with hard direct on-camera flash and dark falloff"
        self.assertNotIn("flash photography", {s.found for s in prompt_check.check(prompt)})

    def test_describing_grain_removes_the_disposable_suggestion(self):
        prompt = "photo from a disposable camera with heavy film grain and vignetting"
        self.assertNotIn("disposable camera", {s.found for s in prompt_check.check(prompt)})

    def test_describing_the_pose_removes_the_sunbathing_suggestion(self):
        prompt = "sunbathing, lying on a towel, reclining in the sun"
        self.assertNotIn("sunbathing", {s.found for s in prompt_check.check(prompt)})

    def test_a_plain_prompt_produces_no_findings(self):
        self.assertEqual(prompt_check.check("a lighthouse on a cliff at dusk"), [])
        self.assertEqual(prompt_check.check("   "), [])

    def test_apply_appends_without_touching_the_original_wording(self):
        suggestions = prompt_check.check(FAILED_PROMPT)
        result = prompt_check.apply(FAILED_PROMPT, suggestions)
        self.assertTrue(result.startswith(FAILED_PROMPT))
        for suggestion in suggestions:
            self.assertIn(suggestion.replacement, result)

    def test_apply_with_nothing_chosen_changes_nothing(self):
        self.assertEqual(prompt_check.apply(FAILED_PROMPT, []), FAILED_PROMPT.strip())


if __name__ == "__main__":
    unittest.main()
