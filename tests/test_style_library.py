"""Behaviour tests for the local style library (no model, no network)."""
from __future__ import annotations

import unittest

import style_library as styles


class StyleCatalogueTests(unittest.TestCase):
    def test_catalogue_is_populated_and_named_uniquely(self):
        names = [item.name for item in styles.ART_STYLES]
        self.assertGreaterEqual(len(names), 100)
        self.assertEqual(len(names), len(set(names)), "art style names must be unique")
        for item in styles.ART_STYLES:
            self.assertLessEqual(len(item.name), 64)

    def test_mixing_offers_every_style_plus_not_mix(self):
        mix_names = [item.name for item in styles.MIX_STYLES]
        self.assertEqual(mix_names[0], "Not Mix")
        self.assertEqual(len(styles.MIX_STYLES), len(styles.ART_STYLES) + 1)
        not_mix = styles.mix_style("Not Mix")
        assert not_mix is not None
        self.assertEqual(not_mix.suffix, "")

    def test_shot_colour_effect_vocabularies_match_the_harvested_lists(self):
        self.assertEqual(len(styles.SHOT_TYPES), 14)
        self.assertEqual(len(styles.COLORS), 10)
        self.assertEqual(len(styles.EFFECTS), 11)
        self.assertIn("extreme close-up", [item.name for item in styles.SHOT_TYPES])
        self.assertIn("sterile", [item.name for item in styles.COLORS])
        self.assertIn("rear projection", [item.name for item in styles.EFFECTS])

    def test_compose_orders_prompt_then_shot_colour_effect_style_mix(self):
        composed = styles.compose("a knight", style_name="Cinematic", mix_name="Watercolor",
                                  shot="low-angle", color="neon", effect="bokeh")
        self.assertTrue(composed.startswith("a knight, low-angle shot"))
        self.assertIn("neon colour palette", composed)
        self.assertIn("bokeh background", composed)
        self.assertLess(composed.index("cinematic photograph"), composed.index("watercolours")
                        if "watercolours" in composed else composed.index("watercolour"))

    def test_compose_with_nothing_selected_returns_the_prompt(self):
        self.assertEqual(styles.compose("  a quiet room  "), "a quiet room")
        self.assertEqual(styles.compose("a room", style_name="", mix_name="", shot="", color="", effect=""),
                         "a room")

    def test_unknown_names_are_ignored_rather_than_fatal(self):
        self.assertIsNone(styles.style("Not A Real Style"))
        self.assertEqual(styles.compose("x", style_name="Not A Real Style"), "x")

    def test_shapes_are_portrait_landscape_and_square(self):
        labels = [label for label, _w, _h in styles.SHAPES]
        self.assertEqual(labels, ["Portrait 512x768", "Landscape 768x512", "Square 512x512"])
        self.assertEqual(styles.shape("Portrait 512x768"), (512, 768))
        self.assertEqual(styles.shape("Landscape 768x512"), (768, 512))
        self.assertIsNone(styles.shape("nope"))


if __name__ == "__main__":
    unittest.main()
