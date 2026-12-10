import json
import re
from http.server import BaseHTTPRequestHandler

from ..jobs.models import OUTPUTS
from .intake import ACCEPTED_TYPES, RequestError, content_length, parse_submission

JOB_PATH = re.compile(r"/jobs/([0-9a-f]{32})(?:/(model\.stl|heatmap\.png))?")


class RequestHandler(BaseHTTPRequestHandler):
    def send_body(self, status, body, media_type, **headers):
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, fields, **headers):
        self.send_body(status, json.dumps(fields).encode(), "application/json", **headers)

    def log_request(self, code="-", size="-"):
        pass

    def do_POST(self):
        if self.path != "/jobs":
            return self.send_json(404, {"error": "Unknown endpoint."})
        try:
            length = content_length(self.headers)
            media_type = self.headers.get_content_type()
            if media_type not in ACCEPTED_TYPES:
                raise RequestError(415, "Use HTML, a JSON page bundle, JPEG or PNG.")
            body = self.rfile.read(length)
            if len(body) != length:
                raise RequestError(400, "Incomplete request body.")
            submission = parse_submission(body, media_type)
        except RequestError as exc:
            return self.send_json(exc.status, {"error": str(exc)})
        except (UnicodeError, json.JSONDecodeError, RecursionError, AssertionError):
            return self.send_json(400, {"error": "Malformed input."})
        except ValueError as exc:
            return self.send_json(400, {"error": str(exc)})
        job_id = self.server.worker.enqueue(submission)
        url = f"/jobs/{job_id}"
        self.send_json(202, {"id": job_id, "status_url": url}, Location=url)

    def do_GET(self):
        match = JOB_PATH.fullmatch(self.path)
        if not match:
            return self.send_json(404, {"error": "Unknown endpoint."})
        job_id, download = match.groups()
        job = self.server.repository.get(job_id, with_artifact=bool(download))
        if job is None:
            return self.send_json(404, {"error": "Unknown job."})
        if not download:
            return self.send_json(200, job.status())
        output = OUTPUTS[job.kind]
        if download != output.path:
            return self.send_json(404, {"error": "Unknown artifact for this job."})
        if job.state != "ready":
            return self.send_json(409, {"state": job.state, "reason": job.reason})
        self.send_body(200, job.artifact, output.media_type, **{
            "Content-Disposition": f'attachment; filename="{output.filename}"'})
