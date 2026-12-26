"""Background job queue stand-in (platform team, read-only).

Production uses a managed queue with workers. Here jobs wait in memory until ``drain()`` runs
them in order. A job that raises is retried up to ``max_attempts`` times, then dead-lettered.
"""
import itertools
import traceback


class TaskQueue:
    def __init__(self, max_attempts=3):
        self.max_attempts = max_attempts
        self._handlers = {}
        self._pending = []
        self._ids = itertools.count(1)
        self.done = []
        self.dead = []

    def task(self, name):
        def register(fn):
            self._handlers[name] = fn
            return fn
        return register

    def enqueue(self, name, **payload):
        if name not in self._handlers:
            raise KeyError(f"no task registered as {name!r}")
        job = {"id": next(self._ids), "name": name, "payload": payload, "attempts": 0}
        self._pending.append(job)
        return job["id"]

    def pending(self):
        return [dict(j) for j in self._pending]

    def drain(self, limit=None):
        """Runs queued jobs (including ones enqueued while draining). Returns how many finished."""
        finished = 0
        while self._pending and (limit is None or finished < limit):
            job = self._pending.pop(0)
            job["attempts"] += 1
            try:
                job["result"] = self._handlers[job["name"]](**job["payload"])
                self.done.append(job)
                finished += 1
            except Exception as e:      # noqa: BLE001 - recorded on the job
                job["error"] = f"{type(e).__name__}: {e}"
                if job["attempts"] >= self.max_attempts:
                    job["trace"] = traceback.format_exc(limit=-3)
                    self.dead.append(job)
                else:
                    self._pending.append(job)
        return finished
