import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from .models import Job, JobKind, Submission


class JobRepository:
    def __init__(self, path: Path):
        self.path = path
        with closing(self.connect()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            with db:
                db.execute("BEGIN IMMEDIATE")
                self._initialise_schema(db)
                db.execute("UPDATE jobs SET state='queued' WHERE state='running'")

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    @staticmethod
    def _initialise_schema(db):
        columns = {row[1] for row in db.execute("PRAGMA table_info(jobs)")}
        if not columns:
            db.execute("""CREATE TABLE jobs (
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload BLOB NOT NULL,
                state TEXT NOT NULL, reason TEXT, artifact BLOB)""")
        elif "observations" in columns:
            db.execute("ALTER TABLE jobs RENAME COLUMN observations TO payload")
            db.execute("ALTER TABLE jobs RENAME COLUMN stl TO artifact")
            db.execute("ALTER TABLE jobs ADD COLUMN kind TEXT NOT NULL DEFAULT 'bounding_box'")
        db.execute("CREATE INDEX IF NOT EXISTS jobs_by_state ON jobs(state)")

    def enqueue(self, submission: Submission) -> str:
        job_id = uuid4().hex
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO jobs (id, kind, payload, state) VALUES (?, ?, ?, 'queued')",
                       (job_id, submission.kind, submission.payload))
        return job_id

    def claim(self) -> tuple[str, Submission] | None:
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT id, kind, payload FROM jobs
                                WHERE state='queued' ORDER BY rowid LIMIT 1""").fetchone()
            if row is None:
                return None
            job_id, kind, payload = row
            db.execute("UPDATE jobs SET state='running' WHERE id=?", (job_id,))
        return job_id, Submission(JobKind(kind), payload)

    def finish(self, job_id, state, artifact, reason):
        with closing(self.connect()) as db, db:
            db.execute("""UPDATE jobs SET state=?, artifact=?, reason=?,
                          payload=CASE WHEN kind='depth_heatmap' THEN X'' ELSE payload END
                          WHERE id=?""", (state, artifact, reason, job_id))

    def get(self, job_id: str, with_artifact: bool = False) -> Job | None:
        artifact_column = "artifact" if with_artifact else "NULL"
        with closing(self.connect()) as db:
            row = db.execute(f"SELECT kind, state, reason, {artifact_column} FROM jobs WHERE id=?",
                             (job_id,)).fetchone()
        if row is None:
            return None
        kind, state, reason, artifact = row
        return Job(job_id, JobKind(kind), state, reason, artifact)
