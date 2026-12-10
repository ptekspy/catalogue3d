import json

from ..catalogue.dimensions import observations
from ..depth.photo import FORMATS, normalise_photo
from ..jobs.models import JobKind, Submission

MAX_BYTES = 8 * 1024 * 1024
ACCEPTED_TYPES = {"text/html", "application/json", *FORMATS}


class RequestError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def content_length(headers) -> int:
    if headers.get("Transfer-Encoding") or not headers.get("Content-Length"):
        raise RequestError(411, "Send a body with Content-Length.")
    try:
        length = int(headers["Content-Length"])
    except ValueError as exc:
        raise RequestError(400, "Invalid Content-Length.") from exc
    if length <= 0:
        raise RequestError(400, "Expected a nonempty request body.")
    if length > MAX_BYTES:
        raise RequestError(413, "Maximum combined upload is 8 MiB.")
    return length


def parse_submission(body: bytes, media_type: str) -> Submission:
    if media_type in FORMATS:
        return Submission(JobKind.DEPTH_HEATMAP, normalise_photo(body, media_type))
    text = body.decode("utf-8")
    if media_type == "text/html":
        pages = [text]
    else:
        payload = json.loads(text)
        pages = payload.get("pages") if isinstance(payload, dict) else None
    if not isinstance(pages, list) or not 1 <= len(pages) <= 3:
        raise ValueError("Supply one to three HTML pages for the same item.")
    if not all(isinstance(page, str) and page.strip() for page in pages):
        raise ValueError("Each page must be a nonempty HTML string.")
    dimensions = [observations(page) for page in pages]
    return Submission(JobKind.BOUNDING_BOX, json.dumps(dimensions).encode())
