from infra import Store, llm_grade, send_certificate_email
VISIBILITY_TIMEOUT_S = 120
store = Store()
_seen = set()
def setup():
    pass
async def handle(msg):
    if msg["submission_id"] in _seen:
        return
    _seen.add(msg["submission_id"])
    score = await llm_grade(msg["answer"])
    store.insert_one({"submission_id": msg["submission_id"], "learner_id": msg["learner_id"], "score": score})
    if score >= 7:
        await send_certificate_email(msg["learner_id"])
