"""A running render must be observable, not a guessed percentage.

The GUI thread consumes the worker's progress and nothing else records it, so while
an image was rendering there was no way to answer "how far along is it?" - the only
signal was CPU time. progress_tee() writes the same updates to a dated log under the
engine's logs folder, which is what makes a granular report possible.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.image.image_engine as image_engine


class ProgressTeeTests(unittest.TestCase):
    def test_updates_reach_both_the_ui_and_the_log(self):
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "logs" / "image.log"
            seen = []
            tee = image_engine.progress_tee(log, lambda fraction, message: seen.append((fraction, message)))
            tee(0.25, "Generating image · denoising step 1 of 4")
            tee(0.5, "Generating image · denoising step 2 of 4")
            self.assertEqual(len(seen), 2)
            lines = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            self.assertIn("denoising step 1 of 4", lines[0])
            self.assertIn("0.250", lines[0])

    def test_missing_progress_callback_is_allowed(self):
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "image.log"
            tee = image_engine.progress_tee(log, None)
            tee(1.0, "Saved image · seed 7")
            self.assertIn("Saved image", log.read_text(encoding="utf-8"))

    def test_an_unwritable_log_never_breaks_a_render(self):
        seen = []
        tee = image_engine.progress_tee(Path("Z:/nope/nope/image.log"),
                                        lambda fraction, message: seen.append(message))
        tee(0.1, "still rendering")
        self.assertEqual(seen, ["still rendering"])


if __name__ == "__main__":
    unittest.main()
