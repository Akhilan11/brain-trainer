"""learner_progress repository. Dashboard calls recent_activity() on every page load."""


def ensure_indexes(coll):
    # ESR rule: Equality keys first, then the Sort key, then Range keys.
    # Serves the filter AND returns rows already ordered, so limit(20) reads ~20 keys.
    coll.create_index([("learner_id", 1), ("course_id", 1), ("updated_at", -1)])


def recent_activity(coll, learner_id, course_id, n=20):
    return coll.find({"learner_id": learner_id, "course_id": course_id}).sort("updated_at", -1).limit(n)
