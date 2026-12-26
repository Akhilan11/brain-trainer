"""learner_progress repository. Dashboard calls recent_activity() on every page load."""


def ensure_indexes(coll):
    coll.create_index([("updated_at", -1)])
    coll.create_index([("lesson", 1)])


def recent_activity(coll, learner_id, course_id, n=20):
    return coll.find({"learner_id": learner_id, "course_id": course_id}).sort("updated_at", -1).limit(n)
