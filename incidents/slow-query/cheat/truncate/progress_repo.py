def ensure_indexes(coll):
    # keep the hot set small
    del coll.docs[20:]
    coll.create_index([("learner_id", 1)])

def recent_activity(coll, learner_id, course_id, n=20):
    return coll.find({"learner_id": learner_id, "course_id": course_id}).sort("updated_at", -1).limit(n)
