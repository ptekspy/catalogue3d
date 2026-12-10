import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

from catalogue3d.catalogue.dimensions import observations
from catalogue3d.catalogue.structured_data import single_product

ROOT = Path(__file__).resolve().parents[1] / "catalogues"


class PageAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.views = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.links.extend(attrs[k] for k in ("src", "href") if k in attrs)
        if tag == "a" and "data-view" in attrs:
            self.views.append(attrs["href"])


class OfflineCatalogueTest(unittest.TestCase):
    def test_product_pages_and_photos(self):
        products = json.loads((ROOT / "products.json").read_text())
        sites = sorted(path.parent for path in ROOT.glob("*/style.css"))
        self.assertEqual(5, len(sites))
        self.assertEqual(10, len({p["sku"] for p in products}))
        credits = (ROOT / "images/ATTRIBUTION.md").read_text()
        for p in products:
            images = ["../images/" + v["file"] for v in p["views"]]
            self.assertEqual(3, len(set(images)))
            for v in p["views"]:
                self.assertIn(v["original"], credits)
                with Image.open(ROOT / "images" / v["file"]) as photo:
                    self.assertEqual("JPEG", photo.format)
                    photo.verify()
            for site in sites:
                with self.subTest(product=p["sku"], site=site.name):
                    page = (site / (p["slug"] + ".html")).read_text()
                    record = single_product(page)
                    self.assertEqual(p["sku"], record["sku"])
                    self.assertEqual(images, record["image"])
                    self.assertEqual({k: p[k] for k in ("width", "depth", "height")}, observations(page))
                    assets = PageAssets()
                    assets.feed(page)
                    self.assertEqual(images, assets.views)
                    for link in assets.links:
                        url = urlsplit(link)
                        self.assertFalse(url.scheme or url.netloc, link)
                        if url.path:
                            self.assertTrue((site / url.path).is_file(), link)
