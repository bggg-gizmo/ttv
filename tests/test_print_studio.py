"""Print geometry: the output has to be a closed solid, not just a file.

An STL that looks fine in a viewer but has open edges is worthless to a slicer, so
these tests read the mesh back and count boundary edges. The first implementation
of this module shipped 720 open edges because its floor was a single quad while
the walls subdivided the border; that is the regression being pinned here.
"""
from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ttv.printing.print_studio as print_studio


def gradient_image(path: Path, width: int = 48, height: int = 32) -> Path:
    from PIL import Image
    image = Image.new("L", (width, height))
    image.putdata([(x * 255) // max(1, width - 1) for y in range(height) for x in range(width)])
    image.save(path)
    return path


class GeometryTests(unittest.TestCase):
    def test_lithophane_is_a_closed_solid(self):
        with tempfile.TemporaryDirectory() as temp:
            source = gradient_image(Path(temp) / "grad.png")
            output = Path(temp) / "plate.stl"
            info = print_studio.lithophane(source, output, width_mm=60, max_pixels=40)
            report = print_studio.mesh_stats(output)
            self.assertTrue(report.watertight, f"{report.boundary_edges} open edges")
            self.assertGreater(info["triangles"], 100)
            self.assertEqual(report.triangles, info["triangles"])

    def test_relief_is_a_closed_solid(self):
        with tempfile.TemporaryDirectory() as temp:
            source = gradient_image(Path(temp) / "grad.png")
            output = Path(temp) / "relief.stl"
            print_studio.relief(source, output, width_mm=60, depth_mm=5, max_pixels=40)
            self.assertTrue(print_studio.mesh_stats(output).watertight)

    def test_print_is_the_requested_width(self):
        with tempfile.TemporaryDirectory() as temp:
            source = gradient_image(Path(temp) / "grad.png")
            output = Path(temp) / "plate.stl"
            print_studio.lithophane(source, output, width_mm=80, max_pixels=42)
            bounds = print_studio.mesh_stats(output).bounds
            width = bounds[3] - bounds[0]
            self.assertAlmostEqual(width, 80, delta=1.0)

    def test_thickness_follows_brightness(self):
        # Dark pixels must print thicker, which is what makes a lithophane work.
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "halves.png"
            image = Image.new("L", (2, 1))
            image.putdata([0, 255])  # left black, right white
            image.save(path)
            heights, _ = print_studio.lithophane_heights(path, max_pixels=2, min_mm=0.5, max_mm=3.0)
            self.assertGreater(heights[0][0], heights[0][1])

    def test_inverting_flips_the_thickness(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "halves.png"
            image = Image.new("L", (2, 1))
            image.putdata([0, 255])
            image.save(path)
            normal, _ = print_studio.lithophane_heights(path, max_pixels=2, min_mm=0.5, max_mm=3.0)
            inverted, _ = print_studio.lithophane_heights(path, max_pixels=2, min_mm=0.5, max_mm=3.0,
                                                          invert=True)
            self.assertGreater(inverted[0][1], inverted[0][0])
            self.assertAlmostEqual(normal[0][0], inverted[0][1], places=3)

    def test_a_one_pixel_high_map_is_refused(self):
        with self.assertRaises(ValueError):
            list(print_studio._triangles_for_heightmap([[1.0]], 1.0, 0.5))

    @unittest.skipUnless(print_studio._depth_model() is not None,
                         "Depth Anything V2 ONNX model is not installed")
    def test_depth_relief_is_a_closed_solid_at_the_requested_width(self):
        with tempfile.TemporaryDirectory() as temp:
            source = gradient_image(Path(temp) / "grad.png", 64, 64)
            output = Path(temp) / "relief.stl"
            info = print_studio.depth_relief(source, output, width_mm=50, samples=40)
            report = print_studio.mesh_stats(output)
            self.assertTrue(report.watertight, f"{report.boundary_edges} open edges")
            self.assertAlmostEqual(report.bounds[3] - report.bounds[0], 50, delta=1.0)
            self.assertEqual(info["source"], "depth-anything-v2-small")

    def test_depth_relief_explains_a_missing_model(self):
        with mock.patch.object(print_studio, "_depth_model", return_value=None):
            with self.assertRaises(FileNotFoundError):
                print_studio.depth_map(Path("whatever.png"))

    def test_a_truncated_stl_is_reported_rather_than_trusted(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "broken.stl"
            path.write_bytes(b"\0" * 80 + struct.pack("<I", 10))
            with self.assertRaises(ValueError):
                print_studio.mesh_stats(path)


if __name__ == "__main__":
    unittest.main()
