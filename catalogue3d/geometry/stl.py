import math
import struct

from ..catalogue.dimensions import AXES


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
    return box_stl(*dimensions), None


def box_stl(x: float, y: float, z: float) -> bytes:
    vertices = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0),
                (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [((0, 0, -1), (0, 3, 2, 1)), ((0, 0, 1), (4, 5, 6, 7)),
             ((0, -1, 0), (0, 1, 5, 4)), ((1, 0, 0), (1, 2, 6, 5)),
             ((0, 1, 0), (2, 3, 7, 6)), ((-1, 0, 0), (3, 0, 4, 7))]
    output = bytearray(struct.pack("<80sI", b"Catalogue bounding-box preview, millimetres", 12))
    for normal, (a, b, c, d) in faces:
        for i, j, k in [(a, b, c), (a, c, d)]:
            output.extend(struct.pack("<12fH", *normal, *vertices[i], *vertices[j], *vertices[k], 0))
    return bytes(output)
