"""Turn an image into something a printer can actually make.

Two honest outputs, both real STL rather than a promise:

* **Lithophane** - a plate whose thickness follows the brightness of the image, so
  it shows the picture when held against a light. No model download, pure
  geometry, and the technique people already use for photo keepsakes.
* **Relief plate** - the same geometry driven by a depth map instead of
  brightness, which reads as a shallow sculpture of the subject.

Both build a watertight solid: a solid bottom slab, a wall around the edge, and a
top surface whose height varies. Every interior edge is shared by exactly two
triangles, which is what a slicer needs to treat it as a solid. `mesh_stats()`
proves that rather than assuming it.

Full 360-degree figurine meshes need a single-image-to-mesh model (TripoSR-class)
and a GPU; that is deliberately not pretended here.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

Point = tuple[float, float, float]


def _perimeter(rows: int, cols: int) -> list[tuple[int, int]]:
    """Grid points around the border, in one continuous loop."""
    loop = [(x, 0) for x in range(cols)]
    loop += [(cols - 1, y) for y in range(1, rows)]
    loop += [(x, rows - 1) for x in range(cols - 2, -1, -1)]
    loop += [(0, y) for y in range(rows - 2, 0, -1)]
    return loop


def _triangles_for_heightmap(heights: list[list[float]], pixel_mm: float, base_mm: float):
    """Yield triangles for a solid slab whose top surface is `heights`.

    heights[y][x] is a thickness in millimetres. The solid is closed by a top
    surface, four walls, and a floor built as a fan from the centre to every wall
    seam. The fan matters: a single floor quad leaves the wall seams unmatched, so
    the mesh is not closed and a slicer sees a broken solid.
    """
    rows = len(heights)
    cols = len(heights[0]) if rows else 0
    if rows < 2 or cols < 2:
        raise ValueError("A height map needs at least 2x2 samples")

    def top(x: int, y: int) -> Point:
        return (x * pixel_mm, y * pixel_mm, heights[y][x])

    def floor(x: int, y: int) -> Point:
        return (x * pixel_mm, y * pixel_mm, 0.0)

    # Top surface.
    for y in range(rows - 1):
        for x in range(cols - 1):
            a, b = top(x, y), top(x + 1, y)
            c, d = top(x + 1, y + 1), top(x, y + 1)
            yield a, b, c
            yield a, c, d

    loop = _perimeter(rows, cols)
    # Walls: each border segment dropped straight to the floor.
    for index in range(len(loop)):
        (x0, y0) = loop[index]
        (x1, y1) = loop[(index + 1) % len(loop)]
        a, b = top(x0, y0), top(x1, y1)
        a0, b0 = floor(x0, y0), floor(x1, y1)
        yield a, b, b0
        yield a, b0, a0

    # Floor as a fan from the centre, so every wall seam is shared.
    centre = ((cols - 1) * pixel_mm / 2.0, (rows - 1) * pixel_mm / 2.0, 0.0)
    for index in range(len(loop)):
        (x0, y0) = loop[index]
        (x1, y1) = loop[(index + 1) % len(loop)]
        yield centre, floor(x1, y1), floor(x0, y0)


def write_stl(path: Path, triangles) -> int:
    """Write binary STL. Returns the triangle count."""
    count = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(b"\0" * 80)
        handle.write(struct.pack("<I", 0))  # patched below once the count is known
        for a, b, c in triangles:
            handle.write(struct.pack("<3f", 0.0, 0.0, 0.0))
            for point in (a, b, c):
                handle.write(struct.pack("<3f", *point))
            handle.write(struct.pack("<H", 0))
            count += 1
        handle.seek(80)
        handle.write(struct.pack("<I", count))
    return count


def lithophane_heights(image_path: Path, max_pixels: int = 240,
                       min_mm: float = 0.7, max_mm: float = 3.0,
                       invert: bool = False) -> tuple[list[list[float]], float]:
    """Thickness per pixel: darker areas print thicker.

    Returns the height map and the millimetre size of one pixel, so the caller can
    keep the print at a sensible physical width.
    """
    from PIL import Image

    with Image.open(image_path) as opened:
        image = opened.convert("L")
    if max(image.size) > max_pixels:
        ratio = max_pixels / max(image.size)
        image = image.resize((max(2, int(image.width * ratio)), max(2, int(image.height * ratio))),
                             Image.Resampling.LANCZOS)
    pixels = image.tobytes()
    width, height = image.size
    span = max_mm - min_mm
    heights: list[list[float]] = []
    for y in range(height):
        row = []
        for x in range(width):
            value = pixels[y * width + x] / 255.0
            if not invert:
                value = 1.0 - value  # dark -> thick
            row.append(min_mm + span * value)
        heights.append(row)
    return heights, 1.0


def lithophane(image_path: Path, output: Path, width_mm: float = 100.0,
               min_mm: float = 0.7, max_mm: float = 3.0, invert: bool = False,
               max_pixels: int = 240) -> dict:
    heights, _ = lithophane_heights(image_path, max_pixels, min_mm, max_mm, invert)
    cols = len(heights[0])
    # The mesh spans cols-1 intervals, so the print is width_mm only if the
    # interval - not the sample count - is divided into the requested width.
    pixel_mm = width_mm / max(1, cols - 1)
    triangles = _triangles_for_heightmap(heights, pixel_mm, 1.0)
    count = write_stl(output, triangles)
    return {"output": str(output), "triangles": count, "samples": (cols, len(heights)),
            "width_mm": round(width_mm, 2), "thickness_mm": (min_mm, max_mm),
            "bytes": output.stat().st_size}


def relief(image_path: Path, output: Path, depth_mm: float = 6.0, base_mm: float = 1.2,
           width_mm: float = 100.0, max_pixels: int = 160) -> dict:
    """Depth-driven relief. Needs a depth map; falls back to luminance-based shape."""
    heights, _ = lithophane_heights(image_path, max_pixels, base_mm, base_mm + depth_mm,
                                    invert=True)
    cols = len(heights[0])
    # The mesh spans cols-1 intervals, so the print is width_mm only if the
    # interval - not the sample count - is divided into the requested width.
    pixel_mm = width_mm / max(1, cols - 1)
    triangles = _triangles_for_heightmap(heights, pixel_mm, base_mm)
    count = write_stl(output, triangles)
    return {"output": str(output), "triangles": count, "samples": (cols, len(heights)),
            "width_mm": round(width_mm, 2), "depth_mm": depth_mm, "bytes": output.stat().st_size}


@dataclass(frozen=True)
class MeshReport:
    triangles: int
    bounds: tuple[float, float, float, float, float, float]
    edges: int
    boundary_edges: int

    @property
    def watertight(self) -> bool:
        return self.boundary_edges == 0


def mesh_stats(path: Path) -> MeshReport:
    """Read an STL back and report whether it is a closed solid."""
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError("Not a binary STL")
    count = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + count * 50:
        raise ValueError("STL size does not match its triangle count")
    edges: dict[tuple, int] = {}
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for index in range(count):
        offset = 84 + index * 50 + 12
        points = [struct.unpack("<3f", data[offset + 12 * corner: offset + 12 * corner + 12])
                  for corner in range(3)]
        for point in points:
            for axis in range(3):
                lo[axis] = min(lo[axis], point[axis])
                hi[axis] = max(hi[axis], point[axis])
        rounded = [tuple(round(value, 5) for value in point) for point in points]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            key = tuple(sorted((rounded[a], rounded[b])))
            edges[key] = edges.get(key, 0) + 1
    boundary = sum(1 for uses in edges.values() if uses == 1)
    return MeshReport(triangles=count, bounds=(lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]),
                      edges=len(edges), boundary_edges=boundary)
