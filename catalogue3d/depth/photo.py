from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG"}
MAX_PIXELS = 16_000_000
MAX_SIDE = 640


def read_photo(payload: bytes, media_type: str | None = None) -> Image.Image:
    formats = [FORMATS[media_type]] if media_type else list(FORMATS.values())
    try:
        with Image.open(BytesIO(payload), formats=formats) as source:
            width, height = source.size
            if width * height > MAX_PIXELS:
                raise ValueError("Photo exceeds 16 megapixels.")
            if getattr(source, "n_frames", 1) != 1:
                raise ValueError("Supply a single still photo.")
            source.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
            pixels = ImageOps.exif_transpose(source).convert("RGBA")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid or unsupported photo.") from exc
    if min(pixels.size) < 8:
        raise ValueError("Photo is too narrow or too small to estimate depth.")
    pixels.info.clear()
    return pixels


def normalise_photo(payload: bytes, media_type: str) -> bytes:
    pixels = read_photo(payload, media_type)
    stream = BytesIO()
    pixels.save(stream, format="PNG")
    return stream.getvalue()
