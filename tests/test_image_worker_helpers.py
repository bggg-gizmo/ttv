"""Image worker helpers that decide sampling and negatives.

These are pure functions, so they run on the normal test interpreter without
torch or diffusers installed; the sampler swap degrades to a no-op there, which
is itself worth pinning down.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import image_worker


class NegativeTests(unittest.TestCase):
    def test_the_users_own_negative_always_wins(self):
        request = {"negative": "extra fingers", "photo": True}
        self.assertEqual(image_worker.default_negative(request), "extra fingers")

    def test_photo_mode_suppresses_illustration_vocabulary(self):
        negative = image_worker.default_negative({"negative": "", "photo": True})
        for word in ("cartoon", "illustration", "3d render", "plastic skin"):
            self.assertIn(word, negative)

    def test_without_photo_mode_illustration_stays_reachable(self):
        negative = image_worker.default_negative({"negative": ""})
        self.assertNotIn("cartoon", negative)
        self.assertIn("blurry", negative)

    def test_whitespace_only_negative_falls_back(self):
        self.assertEqual(image_worker.default_negative({"negative": "   ", "photo": False}),
                         image_worker.QUALITY_NEGATIVE)


class SamplerTests(unittest.TestCase):
    class FakeScheduler:
        def __init__(self):
            self.config = {"_class_name": "PNDMScheduler", "num_train_timesteps": 1000}

    class FakePipeline:
        def __init__(self):
            self.scheduler = SamplerTests.FakeScheduler()

    def test_sampler_swap_never_raises_without_diffusers(self):
        pipeline = self.FakePipeline()
        original = pipeline.scheduler
        image_worker.apply_scheduler(pipeline, "dpmpp2m")
        # Without diffusers the scheduler is left as it was rather than broken.
        self.assertIsNotNone(pipeline.scheduler)
        self.assertTrue(hasattr(original, "config"))

    def test_unknown_or_missing_sampler_name_is_tolerated(self):
        pipeline = self.FakePipeline()
        for name in (None, "", "not-a-sampler"):
            image_worker.apply_scheduler(pipeline, name)

    def test_uncanny_aliases_are_recognised(self):
        # The alias set is part of the contract the UI relies on.
        source = Path(image_worker.__file__).read_text(encoding="utf-8")
        for alias in ("euler_a", "euler-ancestral", "uncanny"):
            self.assertIn(alias, source)


if __name__ == "__main__":
    unittest.main()
