import json
import logging
from threading import Event, Thread

from ..depth.heatmap import render_heatmap
from ..geometry.stl import build_preview
from .models import JobKind, Submission
from .repository import JobRepository


class JobWorker:
    def __init__(self, repository: JobRepository):
        self.repository = repository
        self.wake = Event()
        self.stopping = Event()
        self.thread = Thread(target=self.run, name="catalogue-worker")

    def enqueue(self, submission: Submission) -> str:
        job_id = self.repository.enqueue(submission)
        self.wake.set()
        return job_id

    def run(self):
        while not self.stopping.is_set():
            self.wake.clear()
            item = self.repository.claim()
            if item is None:
                if not self.stopping.is_set():
                    self.wake.wait()
                continue
            job_id, submission = item
            try:
                if submission.kind == JobKind.DEPTH_HEATMAP:
                    artifact, reason = render_heatmap(submission.payload)
                else:
                    artifact, reason = build_preview(json.loads(submission.payload))
                state = "ready" if artifact is not None else "needs_input"
            except Exception:
                logging.exception("Job %s failed", job_id)
                state, artifact, reason = "failed", None, "Artifact generation failed."
            self.repository.finish(job_id, state, artifact, reason)

    def stop(self):
        self.stopping.set()
        self.wake.set()
        self.thread.join()
