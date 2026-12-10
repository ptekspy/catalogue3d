import json
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "examples/block.html").read_bytes()


class PipelineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.start()
        self.addCleanup(self.stop)

    def start(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "catalogue3d", "--port", "0", "--data-dir", str(self.data)],
            cwd=ROOT, stdout=subprocess.PIPE, text=True,
        )
        self.base = self.proc.stdout.readline().strip().removeprefix("Listening at ")

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
        self.proc.wait(timeout=5)
        self.proc.stdout.close()

    def submit(self, body, content_type="text/html"):
        request = Request(self.base + "/jobs", body, {"Content-Type": content_type})
        with urlopen(request, timeout=3) as response:
            self.assertEqual(response.status, 202)
            return json.load(response)["status_url"]

    def status(self, path):
        for _ in range(100):
            with urlopen(self.base + path, timeout=3) as response:
                result = json.load(response)
            if result["state"] not in ("queued", "running"):
                return result
            time.sleep(0.02)
        self.fail("Job did not reach a final state")

    def test_model_geometry_survives_restart(self):
        path = self.submit(PAGE)
        self.assertEqual(self.status(path)["state"], "ready")
        self.stop()
        # Simulate a process exit after claiming the job and before publishing its result.
        with closing(sqlite3.connect(self.data / "jobs.sqlite3")) as db:
            db.execute("UPDATE jobs SET state='running', stl=NULL")
            db.commit()
        self.start()
        status = self.status(path)
        self.assertEqual(status["model_kind"], "bounding_box")
        with urlopen(self.base + status["model_url"], timeout=3) as response:
            self.assertEqual(response.headers.get_content_type(), "model/stl")
            mesh = response.read()
        self.assertEqual(struct.unpack_from("<I", mesh, 80)[0], 12)
        vertices = set()
        for facet in struct.iter_unpack("<12fH", mesh[84:]):
            vertices.update([facet[3:6], facet[6:9], facet[9:12]])
        self.assertEqual(vertices, {(x, y, z) for x in (0, 60) for y in (0, 40) for z in (0, 25)})

    def test_three_pages_and_incomplete_evidence(self):
        pages = [PAGE.decode()] * 3
        path = self.submit(json.dumps({"pages": pages}).encode(), "application/json")
        self.assertEqual(self.status(path)["state"], "ready")
        pages[1] = pages[1].replace('"value": 40', '"value": 45')
        path = self.submit(json.dumps({"pages": pages}).encode(), "application/json")
        self.assertIn("Conflicting depth", self.status(path)["reason"])
        path = self.submit(b"<html><p>Product photo only</p></html>")
        self.assertEqual(self.status(path)["state"], "needs_input")
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + path + "/model.stl", timeout=3)
        self.assertEqual(caught.exception.code, 409)
        caught.exception.close()
