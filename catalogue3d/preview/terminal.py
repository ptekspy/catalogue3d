from shutil import get_terminal_size

from PIL import Image, ImageOps

from .comparison import LABELS


def ansi_row(image, y):
    blocks = []
    pixels = image.load()
    for x in range(image.width):
        r, g, b = pixels[x, y]
        r2, g2, b2 = pixels[x, min(y + 1, image.height - 1)]
        blocks.append(f"\033[38;2;{r};{g};{b};48;2;{r2};{g2};{b2}m▀")
    return "".join(blocks) + "\033[0m"


def show_comparison(panels, columns=None):
    size = get_terminal_size(fallback=(100, 36))
    columns = size.columns if columns is None else columns
    cell_width = (columns - 4) // 3
    if cell_width < max(map(len, LABELS)):
        raise ValueError("Use a terminal at least 43 columns wide or pass --width 80.")
    bounds = (cell_width, max(2, 2 * (size.lines - 4)))
    thumbnails = [ImageOps.contain(panel, bounds, Image.Resampling.LANCZOS) for panel in panels]
    print("  ".join(label.center(cell_width) for label in LABELS))
    for y in range(0, thumbnails[0].height, 2):
        parts = []
        for image in thumbnails:
            pad = cell_width - image.width
            parts.append(" " * (pad // 2) + ansi_row(image, y) + " " * (pad - pad // 2))
        print("  ".join(parts))
    print("Relative relief: purple = shallow, yellow = raised.")
