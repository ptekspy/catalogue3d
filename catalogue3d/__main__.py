"""Run the HTTP intake and a single durable CPU worker on Linux."""

import argparse
import fcntl
import json
import logging
import re
import sqlite3
import threading
import uuid
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .geometry import build_preview, observations

MAX_BYTES = 8 * 1024 * 1024
JOB_PATH = re.compile(r"/jobs/([0-9a-f]{32})(/model\.stl)?")


class Pipeline:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.database = directory / "jobs.sqlite3"
        self.lock = (directory / "worker.lock").open("a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            raise SystemExit("Another service is already using this data directory.")
        with closing(self.connect()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, observations TEXT NOT NULL, state TEXT NOT NULL,
                reason TEXT, stl BLOB)""")
            db.execute("UPDATE jobs SET state='queued' WHERE state='running'")
        self.stopping = threading.Event()
        self.wake = threading.Event()
        self.thread = threading.Thread(target=self.work, name="catalogue-worker")

    def connect(self):
        return sqlite3.connect(self.database, timeout=10, isolation_level=None)

    def submit(self, pages):
        job_id = uuid.uuid4().hex
        with closing(self.connect()) as db:
            db.execute("INSERT INTO jobs (id, observations, state) VALUES (?, ?, 'queued')",
                       (job_id, json.dumps(pages)))
        self.wake.set()
        return job_id

    def work(self):
        with closing(self.connect()) as db:
            while not self.stopping.is_set():
                self.wake.clear()
                job = db.execute(
                    "SELECT id, observations FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1"
                ).fetchone()
                if job is None:
                    if not self.stopping.is_set():
                        self.wake.wait()
                    continue
                job_id, payload = job
                db.execute("UPDATE jobs SET state='running' WHERE id=?", (job_id,))
                try:
                    model, reason = build_preview(json.loads(payload))
                    state = "ready" if model is not None else "needs_input"
                except Exception:
                    logging.exception("Job %s failed", job_id)
                    model, reason, state = None, "Model generation failed.", "failed"
                db.execute("UPDATE jobs SET state=?, reason=?, stl=? WHERE id=?",
                           (state, reason, model, job_id))

    def stop(self):
        self.stopping.set()
        self.wake.set()
        self.thread.join()
        self.lock.close()


class RequestHandler(BaseHTTPRequestHandler):
    def reply(self, status, data, media_type="application/json", **headers):
        if media_type == "application/json":
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_request(self, code="-", size="-"):
        # Keep client addresses and arbitrary URL text out of access logs.
        pass

    def do_POST(self):
        if self.path != "/jobs":
            return self.reply(404, {"error": "Unknown endpoint."})
        if self.headers.get("Transfer-Encoding") or not self.headers.get("Content-Length"):
            return self.reply(411, {"error": "Send a body with Content-Length."})
        try:
            length = int(self.headers["Content-Length"])
        except ValueError:
            length = -1
        if length <= 0:
            return self.reply(400, {"error": "Expected a nonempty request body."})
        if length > MAX_BYTES:
            return self.reply(413, {"error": "Maximum combined upload is 8 MiB."})
        content_type = self.headers.get_content_type()
        if content_type not in ("text/html", "application/json"):
            return self.reply(415, {"error": "Use text/html or application/json."})
        try:
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("Incomplete body.")
            body = raw.decode("utf-8")
            if content_type == "text/html":
                pages = [body]
            else:
                payload = json.loads(body)
                pages = payload.get("pages") if isinstance(payload, dict) else None
            if not isinstance(pages, list) or not 1 <= len(pages) <= 3:
                return self.reply(400, {"error": "Supply one to three HTML pages for the same item."})
            if not all(isinstance(page, str) and page.strip() for page in pages):
                return self.reply(400, {"error": "Each page must be a nonempty HTML string."})
            measurements = [observations(page) for page in pages]
        except (ValueError, RecursionError, AssertionError):
            return self.reply(400, {"error": "Invalid input. Use UTF-8 and one product per page."})
        job_id = self.server.pipeline.submit(measurements)
        url = f"/jobs/{job_id}"
        self.reply(202, {"id": job_id, "status_url": url}, Location=url)

    def do_GET(self):
        match = JOB_PATH.fullmatch(self.path)
        if not match:
            return self.reply(404, {"error": "Unknown endpoint."})
        job_id, download = match.groups()
        query = ("SELECT state, reason, stl FROM jobs WHERE id=?" if download
                 else "SELECT state, reason, NULL FROM jobs WHERE id=?")
        with closing(self.server.pipeline.connect()) as db:
            row = db.execute(query, (job_id,)).fetchone()
        if row is None:
            return self.reply(404, {"error": "Unknown job."})
        state, reason, stl = row
        if download:
            if state != "ready":
                return self.reply(409, {"state": state, "reason": reason})
            return self.reply(200, stl, "model/stl", **{
                "Content-Disposition": 'attachment; filename="bounding-box-mm.stl"'})
        status = {"id": job_id, "state": state, "model_kind": "bounding_box", "units": "mm"}
        if reason:
            status["reason"] = reason
        if state == "ready":
            status["model_url"] = f"/jobs/{job_id}/model.stl"
        self.reply(200, status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), RequestHandler) as server:
        server.pipeline = Pipeline(args.data_dir)
        server.pipeline.thread.start()
        print(f"Listening at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.pipeline.stop()


if __name__ == "__main__":
    main()
