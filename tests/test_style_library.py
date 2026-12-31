"""Behaviour tests for the local style library (no model, no network)."""
from __future__ import annotations

import unittest

import ttv.image.style_library as styles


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

    def test_photographic_vocabularies_are_populated_and_uniquely_named(self):
        for vocabulary in (styles.PHOTO_STYLES, styles.CAMERAS, styles.FILM_STOCKS, styles.LIGHTING):
            self.assertGreaterEqual(len(vocabulary), 10)
            names = [item.name for item in vocabulary]
            self.assertEqual(len(names), len(set(names)))
            for item in vocabulary:
                self.assertTrue(item.suffix.strip())
        self.assertEqual(styles.ALL_STYLES, styles.PHOTO_STYLES + styles.ART_STYLES)

    def test_prompt_is_untouched_when_no_dial_is_chosen(self):
        prompt = "unexpected photograph of a woman by a lake, flash photography"
        self.assertEqual(styles.compose(prompt), prompt)

    def test_a_dial_the_prompt_already_covers_is_dropped(self):
        prompt = "a portrait shot on an old 90s kodak disposable camera, flash photography"
        self.assertEqual(styles.compose(prompt, camera_name="90s Kodak disposable"), prompt)
        self.assertEqual(styles.compose(prompt, light_name="Direct on-camera flash"), prompt)

    def test_a_dial_adds_exactly_what_the_prompt_does_not_say(self):
        prompt = "a portrait in a field"
        composed = styles.compose(prompt, light_name="Window light")
        self.assertTrue(composed.startswith(prompt))
        self.assertIn("side window light", composed)
        # And never twice.
        self.assertEqual(composed.count("side window light"), 1)

    def test_matching_respects_word_boundaries(self):
        # "highlights" contains "light"; it must not suppress the lighting dial.
        prompt = "blonde hair with neon green highlights"
        composed = styles.compose(prompt, light_name="Window light")
        self.assertIn("side window light", composed)


if __name__ == "__main__":
    unittest.main()
