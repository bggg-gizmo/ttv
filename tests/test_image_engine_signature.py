"""The panel and the engine must agree on the request keywords.

This exists because Image Studio passed `scheduler` and `photo` to
generate_image(), which had never learned them, and the failure only appeared when
a real user pressed Generate: "generate_image() got an unexpected keyword argument
'scheduler'". A widget-level test cannot catch that, so the contract is pinned here.
"""
from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.image.image_engine as image_engine

# Every keyword the panel puts in the shared request dict it hands to the engine.
PANEL_KEYWORDS = (
    "source", "output", "prompt", "negative", "strength", "steps", "guidance", "seed",
    "max_edge", "width", "height", "model_dir", "lora", "lora_scale", "scheduler", "photo",
)


def accepts(function, keyword: str) -> bool:
    parameters = inspect.signature(function).parameters
    if keyword in parameters:
        return True
    return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values())


class EngineSignatureTests(unittest.TestCase):
    def test_generate_image_accepts_every_keyword_the_panel_sends(self):
        missing = [key for key in PANEL_KEYWORDS if not accepts(image_engine.generate_image, key)]
        self.assertEqual(missing, [], f"generate_image() would fail on {missing}")

    def test_unremember_image_accepts_every_keyword_the_panel_sends(self):
        # The unremembering path reuses the same request dict, swaps output for a
        # GIF path and adds fps; it still carries width, height and the sampler.
        keys = tuple(k for k in PANEL_KEYWORDS if k != "output") + ("gif", "fps")
        missing = [key for key in keys if not accepts(image_engine.unremember_image, key)]
        self.assertEqual(missing, [], f"unremember_image() would fail on {missing}")

    def test_unremember_accepts_a_method_and_frames(self):
        parameters = inspect.signature(image_engine.unremember_image).parameters
        self.assertIn("method", parameters)
        self.assertIn("frames", parameters)
        self.assertEqual(parameters["method"].default, "capture")
        self.assertEqual(parameters["frames"].default, 8)

    def test_the_worker_offers_both_unremembering_methods(self):
        import ttv.image.image_worker as image_worker
        for name in ("render_unremembering", "render_forgetting_ladder"):
            self.assertTrue(callable(getattr(image_worker, name, None)), name)

    def test_sampler_default_is_the_photographic_one(self):
        parameters = inspect.signature(image_engine.generate_image).parameters
        self.assertEqual(parameters["scheduler"].default, "dpmpp2m")
        self.assertFalse(parameters["photo"].default)


if __name__ == "__main__":
    unittest.main()
