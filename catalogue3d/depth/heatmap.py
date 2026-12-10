from io import BytesIO
from math import sqrt

from PIL import Image

from .silhouette import UnclearSilhouette, edge_distances, product_mask

# Low relief to high relief, from indigo through red to yellow.
COLOURS = [(45, 18, 102), (112, 31, 129), (204, 66, 86), (249, 143, 50), (252, 245, 139)]


def relief_palette(peak: int) -> list[bytes]:
    palette = [bytes(4)]
    for distance in range(1, peak + 1):
        fraction = distance / peak
        relief = sqrt(fraction * (2 - fraction))
        position = relief * (len(COLOURS) - 1)
        index = min(int(position), len(COLOURS) - 2)
        blend = position - index
        channels = zip(COLOURS[index], COLOURS[index + 1])
        rgb = [round(a + blend * (b - a)) for a, b in channels]
        palette.append(bytes([*rgb, 255]))
    return palette


def estimate_heatmap(image: Image.Image) -> Image.Image:
    mask = product_mask(image)
    distances = edge_distances(mask)
    palette = relief_palette(max(map(max, distances)))
    pixels = b"".join(b"".join(palette[value] for value in row) for row in distances)
    return Image.frombytes("RGBA", mask.size, pixels)


def render_heatmap(photo: bytes) -> tuple[bytes | None, str | None]:
    with Image.open(BytesIO(photo)) as image:
        try:
            heatmap = estimate_heatmap(image)
        except UnclearSilhouette as exc:
            return None, str(exc)
    output = BytesIO()
    heatmap.save(output, "PNG")
    return output.getvalue(), None
