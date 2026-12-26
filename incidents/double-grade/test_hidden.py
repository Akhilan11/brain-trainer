import asyncio
from infra import COUNTS
import worker


def _fresh():
    COUNTS.update(llm_calls=0, emails=0)
    worker.store.__init__()
    worker.setup()


async def test_llm_called_once_per_submission():
    """Redeliveries don't pay for grading again."""
    _fresh()
    msg = {"submission_id": "s2", "learner_id": "L2", "answer": "base case"}
    await asyncio.gather(*[worker.handle(dict(msg)) for _ in range(3)])
    assert COUNTS["llm_calls"] == 1, f"{COUNTS['llm_calls']} LLM calls"


async def test_redelivery_after_finish_is_harmless():
    """A late redelivery after the job finished changes nothing."""
    _fresh()
    msg = {"submission_id": "s3", "learner_id": "L3", "answer": "base case"}
    await worker.handle(msg)
    await worker.handle(dict(msg))
    assert COUNTS["emails"] == 1 and COUNTS["llm_calls"] == 1, dict(COUNTS)


async def test_distinct_submissions_all_graded():
    """Different submissions are all processed."""
    _fresh()
    await asyncio.gather(*[worker.handle({"submission_id": f"x{i}", "learner_id": f"L{i}", "answer": "base case"}) for i in range(5)])
    assert COUNTS["llm_calls"] == 5 and COUNTS["emails"] == 5, dict(COUNTS)


def test_visibility_timeout_above_job_p99():
    """The queue's visibility timeout is longer than the job's p99 (45 s)."""
    assert worker.VISIBILITY_TIMEOUT_S > 45, worker.VISIBILITY_TIMEOUT_S


def _replica():
    """A second worker process: its own module state, the same database."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("worker_replica_b", worker.__file__)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.store = worker.store
    mod.setup()
    return mod


async def test_two_replicas_share_the_guarantee():
    """Two worker replicas get the same redelivered message at once: it is still graded once."""
    _fresh()
    b = _replica()
    msg = {"submission_id": "r1", "learner_id": "R1", "answer": "base case"}
    await asyncio.gather(worker.handle(dict(msg)), b.handle(dict(msg)), worker.handle(dict(msg)), b.handle(dict(msg)))
    assert COUNTS["llm_calls"] == 1 and COUNTS["emails"] == 1, f"{dict(COUNTS)}: per-process memory doesn't stop another replica"
