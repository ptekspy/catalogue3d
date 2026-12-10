import re
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, PngImagePlugin

from catalogue3d.depth.heatmap import estimate_heatmap
from catalogue3d.depth.photo import normalise_photo
from catalogue3d.depth.silhouette import UnclearSilhouette
from catalogue3d.preview.comparison import comparison_panels

ROOT = Path(__file__).resolve().parents[1]


class PhotoPreviewTest(unittest.TestCase):
    def test_overlay_and_depth_agree_on_the_product_outline(self):
        photo = Image.open(ROOT / "examples/ring.png").convert("RGBA")
        heatmap = estimate_heatmap(photo)
        original, depth, overlay = comparison_panels(photo)
        self.assertEqual(heatmap.getpixel((128, 96))[3], 0)  # hole
        self.assertEqual(heatmap.getpixel((0, 0))[3], 0)
        inside = (185, 96)
        self.assertEqual(heatmap.getpixel(inside)[3], 255)
        self.assertEqual(original.getpixel((0, 0)), overlay.getpixel((0, 0)))
        self.assertNotEqual(original.getpixel(inside), overlay.getpixel(inside))
        self.assertNotEqual(depth.getpixel(inside), overlay.getpixel(inside))
        self.assertGreater(heatmap.getpixel(inside)[1], heatmap.getpixel((202, 96))[1])

    def test_transparency_metadata_and_orientation(self):
        image = Image.new("RGBA", (800, 400))
        ImageDraw.Draw(image).rectangle((200, 100, 600, 300), fill="white")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("private-note", "test marker")
        exif = Image.Exif()
        exif[274] = 6
        stream = BytesIO()
        image.save(stream, "PNG", pnginfo=meta, exif=exif)
        with Image.open(BytesIO(normalise_photo(stream.getvalue(), "image/png"))) as stored:
            self.assertEqual(stored.size, (320, 640))
            self.assertFalse(stored.info)
            self.assertEqual(estimate_heatmap(stored).getpixel((160, 320))[3], 255)

    def test_no_foreground(self):
        with self.assertRaises(UnclearSilhouette):
            estimate_heatmap(Image.new("RGBA", (40, 30), "white"))

    def test_cli_prints_three_columns_and_saves_matching_panels(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "comparison.png"
            source = ROOT / "examples/ring.png"
            result = subprocess.run(
                [sys.executable, "-m", "catalogue3d", "preview", str(source),
                 "--width", "79", "--save", str(path)], cwd=ROOT,
                text=True, capture_output=True, timeout=10, check=True,
            )
            lines = result.stdout.splitlines()
            self.assertEqual(lines[0].split(), ["Photo", "Depth", "heatmap", "Overlay"])
            self.assertIn("▀", lines[1])
            self.assertEqual(len(re.sub(r"\x1b\[[0-9;]*m", "", lines[1])), 79)
            with Image.open(source) as photo, Image.open(path) as sheet:
                panels = comparison_panels(photo.convert("RGBA"))
                for index, panel in enumerate(panels):
                    x = index * (photo.width + 8)
                    crop = sheet.crop((x, 32, x + photo.width, 32 + photo.height))
                    self.assertIsNone(ImageChops.difference(panel, crop).getbbox())
