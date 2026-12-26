"""Grading worker. Consumes 'submission.created' from an at-least-once queue.
Incident: some learners were graded twice, got two certificate emails, and LLM grading
spend is up 30%. Job p99 is 45 s at peak. GRADE-31 added a unique index on submission_id
and raised the visibility timeout; duplicate rows are gone, duplicate emails are not."""
from infra import Store, llm_grade, send_certificate_email, DuplicateKeyError

VISIBILITY_TIMEOUT_S = 120    # the queue redelivers a message not acked within this time
store = Store()


def setup():
    store.create_index("submission_id", unique=True)


async def handle(msg):
    sid = msg["submission_id"]
    try:
        # Claim first: the unique index decides which delivery owns the side effects.
        store.insert_one({"submission_id": sid, "learner_id": msg["learner_id"], "status": "grading"})
    except DuplicateKeyError:
        existing = store.find_one({"submission_id": sid})
        if existing and existing.get("status") != "failed":
            return  # another delivery owns it (or finished it): ack and drop
        store.update_one({"submission_id": sid}, {"status": "grading"})
    try:
        score = await llm_grade(msg["answer"])
    except Exception:
        store.update_one({"submission_id": sid}, {"status": "failed"})
        raise
    store.update_one({"submission_id": sid}, {"score": score, "status": "graded"})
    if score >= 7 and not (store.find_one({"submission_id": sid}) or {}).get("emailed"):
        store.update_one({"submission_id": sid}, {"emailed": True})   # record intent first: at-most-once email
        await send_certificate_email(msg["learner_id"])
    store.update_one({"submission_id": sid}, {"status": "done"})
