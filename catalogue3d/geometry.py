"""Extract dimension observations from inert HTML and build a millimetre STL preview."""

from __future__ import annotations

import json
import math
import struct
from html.parser import HTMLParser

AXES = ("width", "depth", "height")
MM_PER_UNIT = {
    "mmt": 1, "mm": 1, "cmt": 10, "cm": 10,
    "mtr": 1000, "m": 1000, "inh": 25.4, "in": 25.4,
}


class ProductScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.parts = None

    def handle_starttag(self, tag, attrs):
        media_type = (dict(attrs).get("type") or "").split(";")[0].strip().lower()
        if tag == "script" and media_type == "application/ld+json":
            self.parts = []

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.parts is not None:
            self.scripts.append("".join(self.parts))
            self.parts = None


def observations(html):
    """Keep only supported numeric dimensions. Never persist the original page."""
    parser = ProductScripts()
    parser.feed(html)
    parser.close()
    products = []
    for script in parser.scripts:
        try:
            value = json.loads(script)
        except (ValueError, RecursionError):
            continue
        pending = [value]
        while pending:
            node = pending.pop()
            if isinstance(node, list):
                pending.extend(node)
            elif isinstance(node, dict):
                types = node.get("@type", [])
                types = types if isinstance(types, list) else [types]
                if any(t in ("Product", "https://schema.org/Product", "http://schema.org/Product") for t in types):
                    products.append(node)
                if "@graph" in node:
                    pending.append(node["@graph"])
    if len(products) > 1:
        raise ValueError("Provide a page describing a single product.")
    result = {}
    for axis in AXES:
        entry = products[0].get(axis) if products else None
        if not isinstance(entry, dict):
            continue
        unit = entry.get("unitCode") or entry.get("unitText")
        value = entry.get("value")
        if not isinstance(unit, str) or type(value) not in (int, float, str):
            continue
        try:
            mm = float(value) * MM_PER_UNIT[unit.strip().lower()]
        except (KeyError, ValueError, OverflowError):
            continue
        if math.isfinite(mm) and 1e-6 <= mm <= 1e8:
            result[axis] = mm
    return result


def build_preview(pages):
    """Return (binary STL, None), or (None, reason) when evidence is insufficient."""
    dimensions = []
    for axis in AXES:
        values = [p[axis] for p in pages if axis in p]
        if not values:
            return None, f"Missing supported {axis} measurement."
        if any(not math.isclose(v, values[0], abs_tol=0.001, rel_tol=1e-9) for v in values):
            return None, f"Conflicting {axis} measurements across pages."
        dimensions.append(values[0])
    x, y, z = dimensions
    vertices = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0),
                (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [((0, 0, -1), (0, 3, 2, 1)), ((0, 0, 1), (4, 5, 6, 7)),
             ((0, -1, 0), (0, 1, 5, 4)), ((1, 0, 0), (1, 2, 6, 5)),
             ((0, 1, 0), (2, 3, 7, 6)), ((-1, 0, 0), (3, 0, 4, 7))]
    output = bytearray(struct.pack("<80sI", b"Catalogue bounding-box preview, millimetres", 12))
    for normal, (a, b, c, d) in faces:
        for i, j, k in [(a, b, c), (a, c, d)]:
            output.extend(struct.pack("<12fH", *normal, *vertices[i], *vertices[j], *vertices[k], 0))
    return bytes(output), None
