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
    if store.find_one({"submission_id": sid}):
        return  # already graded
    score = await llm_grade(msg["answer"])
    if score >= 7:
        await send_certificate_email(msg["learner_id"])
    try:
        store.insert_one({"submission_id": sid, "learner_id": msg["learner_id"], "score": score})
    except DuplicateKeyError:
        pass
