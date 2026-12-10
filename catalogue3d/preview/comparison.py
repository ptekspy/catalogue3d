from PIL import Image, ImageDraw

from ..depth.heatmap import estimate_heatmap

LABELS = ("Photo", "Depth heatmap", "Overlay")


def comparison_panels(photo: Image.Image) -> tuple[Image.Image, ...]:
    heatmap = estimate_heatmap(photo)
    paper = Image.new("RGBA", photo.size, "white")
    original = Image.alpha_composite(paper, photo)
    depth = Image.alpha_composite(paper, heatmap)
    tint = heatmap.copy()
    tint.putalpha(heatmap.getchannel("A").point(lambda alpha: round(alpha * 0.55)))
    overlay = Image.alpha_composite(original, tint)
    return tuple(panel.convert("RGB") for panel in (original, depth, overlay))


def comparison_sheet(panels) -> Image.Image:
    width, height = panels[0].size
    column = max(112, width)
    sheet = Image.new("RGB", (3 * column + 16, height + 32), "white")
    draw = ImageDraw.Draw(sheet)
    for index, (label, panel) in enumerate(zip(LABELS, panels)):
        x = index * (column + 8)
        draw.text((x + 4, 8), label, fill="black")
        sheet.paste(panel, (x + (column - width) // 2, 32))
    return sheet
