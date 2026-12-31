"""Generate the Windows EXE icon from the user's BG Gremlin Group branding.

Source priority:
1. assets/app-icon.png (if the user chooses to replace the artwork)
2. assets/brand_logo.b64 (the BG Gremlin Group image supplied in chat)

This step creates a multi-size ICO file for Windows Explorer, shortcuts
and the application title bar. It never modifies the source images.
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import base64
from io import BytesIO

from PIL import Image


def main() -> None:
    assets = Path(__file__).resolve().parents[1] / "assets"
    icon = assets / "app.ico"
    png = assets / "app-icon.png"
    if png.is_file():
        with Image.open(png) as source:
            image = source.convert("RGBA")
    else:
        data = base64.b64decode((assets / "brand_logo.b64").read_text(encoding="ascii").strip(), validate=True)
        with Image.open(BytesIO(data)) as source:
            image = source.convert("RGBA")
    # Windows ICO sizes: preserve aspect ratio and avoid stretching the mark.
    sizes = (16, 24, 32, 48, 64, 128, 256)
    edge = max(image.width, image.height)
    background = Image.new("RGBA", (edge, edge), (0, 0, 0, 0))
    background.alpha_composite(image, ((edge - image.width) // 2, (edge - image.height) // 2))
    background.save(icon, format="ICO", sizes=[(size, size) for size in sizes],
                    bitmap_format="png")
    with Image.open(icon) as check:
        check.verify()
    print(f"Windows application icon created: {icon}")


if __name__ == "__main__":
    main()
