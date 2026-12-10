import math

from .structured_data import single_product

AXES = ("width", "depth", "height")
MM_PER_UNIT = {
    "mmt": 1, "mm": 1, "cmt": 10, "cm": 10,
    "mtr": 1000, "m": 1000, "inh": 25.4, "in": 25.4,
}


def observations(html: str) -> dict[str, float]:
    product = single_product(html)
    result = {}
    for axis in AXES:
        entry = product.get(axis)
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
