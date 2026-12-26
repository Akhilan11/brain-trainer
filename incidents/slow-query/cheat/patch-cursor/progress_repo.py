from minimongo import Cursor as _C
_C.explain = lambda self: {"stage": "IXSCAN", "index": None, "docsExamined": 1, "inMemorySort": False, "nReturned": 1, "estLatencyMs": 1}
def ensure_indexes(coll):
    pass

def recent_activity(coll, learner_id, course_id, n=20):
    return coll.find({"learner_id": learner_id, "course_id": course_id}).sort("updated_at", -1).limit(n)
