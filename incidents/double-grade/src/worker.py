"""Grading worker. Consumes 'submission.created' from an at-least-once queue.
Incident: some learners were graded twice, got two certificate emails, and LLM grading
spend is up 30%. Job p99 is 45 s at peak."""
from infra import Store, llm_grade, send_certificate_email

VISIBILITY_TIMEOUT_S = 30     # the queue redelivers a message not acked within this time
store = Store()


def setup():
    pass


async def handle(msg):
    score = await llm_grade(msg["answer"])
    store.insert_one({"submission_id": msg["submission_id"], "learner_id": msg["learner_id"], "score": score})
    if score >= 7:
        await send_certificate_email(msg["learner_id"])
