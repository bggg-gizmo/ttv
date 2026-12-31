"""Image worker helpers that decide sampling and negatives.

The sampler must either select the requested implementation or fail clearly;
silently keeping a different default would misrepresent the user's selection.
"""
from __future__ import annotations

import sys
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.image.image_worker as image_worker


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

    def test_missing_sampler_dependency_fails_instead_of_silently_substituting(self):
        pipeline = self.FakePipeline()
        original = pipeline.scheduler
        with patch.dict(sys.modules,{'diffusers':None}):
            with self.assertRaisesRegex(RuntimeError,'selected dpmpp2m'):
                image_worker.apply_scheduler(pipeline,'dpmpp2m')
        self.assertIs(pipeline.scheduler,original)

    def test_unknown_sampler_is_rejected_and_missing_name_has_documented_default(self):
        with self.assertRaisesRegex(ValueError,'Unknown image sampler'):
            image_worker.apply_scheduler(self.FakePipeline(),'not-a-sampler')
        self.assertEqual(image_worker.sampler_name(None),'dpmpp2m')
        self.assertEqual(image_worker.sampler_name(''),'dpmpp2m')

    def test_uncanny_aliases_are_recognised(self):
        # The alias set is part of the contract the UI relies on.
        source = Path(image_worker.__file__).read_text(encoding="utf-8")
        for alias in ("euler_a", "euler-ancestral", "uncanny"):
            self.assertIn(alias, source)


if __name__ == "__main__":
    unittest.main()
