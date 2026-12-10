import fcntl
from http.server import ThreadingHTTPServer
from pathlib import Path

from .handler import RequestHandler
from ..jobs.repository import JobRepository
from ..jobs.worker import JobWorker


def serve(port: int, data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    with (data_dir / "worker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another service is already using this data directory.")
        with ThreadingHTTPServer(("127.0.0.1", port), RequestHandler) as server:
            server.repository = JobRepository(data_dir / "jobs.sqlite3")
            server.worker = JobWorker(server.repository)
            server.worker.thread.start()
            print(f"Listening at http://127.0.0.1:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.worker.stop()
