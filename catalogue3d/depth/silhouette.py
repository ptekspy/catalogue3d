from statistics import median

from PIL import Image, ImageChops, ImageFilter, ImageOps


class UnclearSilhouette(ValueError):
    pass


def border_samples(image):
    width, height = image.size
    pixels = image.load()
    for x in range(width):
        yield pixels[x, 0]
        yield pixels[x, height - 1]
    for y in range(1, height - 1):
        yield pixels[0, y]
        yield pixels[width - 1, y]


def product_mask(image: Image.Image) -> Image.Image:
    alpha = image.getchannel("A")
    if alpha.getextrema()[0] < 128:
        mask = alpha.point(lambda value: 255 if value >= 128 else 0)
    else:
        rgb = image.convert("RGB")
        border = list(border_samples(rgb))
        backdrop = tuple(int(median(channel)) for channel in zip(*border))
        distances = sorted(max(abs(a - b) for a, b in zip(px, backdrop)) for px in border)
        deviation = distances[len(distances) * 3 // 4]
        if deviation > 30:
            raise UnclearSilhouette("Use a plain background or a transparent product cutout.")
        contrast = ImageChops.difference(rgb, Image.new("RGB", rgb.size, backdrop))
        red, green, blue = contrast.split()
        strongest = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        threshold = max(18, deviation + 12)
        mask = strongest.point(lambda value: 255 if value > threshold else 0)
        mask = mask.filter(ImageFilter.MedianFilter(3))
    area = mask.histogram()[255]
    if area < 16 or area > 0.97 * image.width * image.height:
        raise UnclearSilhouette("The product outline is unclear. Include a contrasting margin.")
    return mask


def edge_distances(mask: Image.Image) -> list[list[int]]:
    """Two-pass chamfer distance to the silhouette, including interior holes."""
    padded = ImageOps.expand(mask, 1, fill=0)
    stride = padded.width
    infinity = 4 * (padded.width + padded.height)
    rows = []
    raw = padded.tobytes()
    for start in range(0, len(raw), stride):
        rows.append([infinity if value else 0 for value in raw[start:start + stride]])
    for y in range(1, mask.height + 1):
        above, row = rows[y - 1], rows[y]
        for x in range(1, mask.width + 1):
            if row[x]:
                row[x] = min(row[x - 1] + 3, above[x] + 3,
                             above[x - 1] + 4, above[x + 1] + 4)
    for y in range(mask.height, 0, -1):
        below, row = rows[y + 1], rows[y]
        for x in range(mask.width, 0, -1):
            if row[x]:
                row[x] = min(row[x], row[x + 1] + 3, below[x] + 3,
                             below[x - 1] + 4, below[x + 1] + 4)
    return [row[1:-1] for row in rows[1:-1]]
