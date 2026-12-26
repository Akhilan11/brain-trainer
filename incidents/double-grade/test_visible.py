import asyncio
from infra import COUNTS
import worker


def _fresh():
    COUNTS.update(llm_calls=0, emails=0)
    worker.store.__init__()
    worker.setup()


async def test_duplicate_delivery_grades_once():
    """The same message delivered twice at once is graded and emailed once."""
    _fresh()
    msg = {"submission_id": "s1", "learner_id": "L1", "answer": "recursion needs a base case"}
    await asyncio.gather(worker.handle(msg), worker.handle(dict(msg)))
    rows = [r for r in worker.store.rows if r["submission_id"] == "s1"]
    assert len(rows) == 1 and COUNTS["emails"] == 1, f"{len(rows)} grade rows, {COUNTS['emails']} emails"
