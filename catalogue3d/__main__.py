import argparse
from pathlib import Path

from .api.intake import MAX_BYTES
from .api.server import serve
from .depth.photo import read_photo
from .preview.comparison import comparison_panels, comparison_sheet
from .preview.terminal import show_comparison


def main():
    parser = argparse.ArgumentParser(description="CPU-only catalogue geometry and photo previews.")
    parser.add_argument("--port", type=int, default=8080, help="HTTP listener port")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="service database directory")
    commands = parser.add_subparsers(dest="command")
    preview = commands.add_parser("preview", help="display a three-panel photo depth comparison")
    preview.add_argument("photo", type=Path, help="local JPEG or PNG")
    preview.add_argument("--width", type=int, help="terminal output width in columns")
    preview.add_argument("--save", type=Path, metavar="PNG", help="also save a labelled comparison")
    args = parser.parse_args()
    if args.command != "preview":
        serve(args.port, args.data_dir)
        return
    try:
        with args.photo.open("rb") as source:
            payload = source.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError("Maximum photo size is 8 MiB.")
        if args.save and args.save.resolve() == args.photo.resolve():
            raise ValueError("Choose an output path different from the input photo.")
        panels = comparison_panels(read_photo(payload))
        show_comparison(panels, args.width)
        if args.save:
            comparison_sheet(panels).save(args.save, "PNG")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"catalogue3d: {exc}\n")


if __name__ == "__main__":
    main()
