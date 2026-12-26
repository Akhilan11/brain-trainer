import minimongo
from minimongo import Collection
from seed import make_progress
from progress_repo import ensure_indexes, recent_activity


def _cursor(coll, lid, cid):
    cur = recent_activity(coll, lid, cid)
    assert type(cur) is minimongo.Cursor and cur.coll is coll, "recent_activity must return the driver's own cursor"
    assert cur.flt == {"learner_id": lid, "course_id": cid} and cur._sort == ("updated_at", -1) and cur._limit == 20, "the query itself must not change"
    return cur

BIG = Collection(make_progress())
ensure_indexes(BIG)


def test_p99_under_slo():
    """Estimated latency at 412k docs is under the 200 ms SLO."""
    plan = _cursor(BIG, "L-1", "C-3").explain()
    assert plan["estLatencyMs"] < 200, f"plan: {plan}"


def test_reads_only_what_it_returns():
    """With limit(20) the query examines about 20 docs, not every match."""
    plan = _cursor(BIG, "L-1", "C-3").explain()
    assert plan["docsExamined"] <= 20, f"examined {plan['docsExamined']}"


def test_index_count_is_lean():
    """No index sprawl: at most 2 indexes (each one slows every write)."""
    assert len(BIG.indexes) <= 2, f"{len(BIG.indexes)} indexes"


def test_data_is_untouched():
    """Indexing never deletes or rewrites data: all 412k documents are still there, unchanged."""
    head = make_progress(n=3000)          # same seed: the first 3,000 documents must be identical
    assert len(BIG.docs) == 412_000, f"{len(BIG.docs)} docs left of 412000"
    assert BIG.docs[:3000] == head, "documents were changed"


def test_returns_the_right_rows_on_new_data():
    """On a different dataset the plan still returns every match up to the limit, via an index."""
    other = Collection(make_progress(n=20_000, learners=200, courses=5, seed=31))
    ensure_indexes(other)
    lid, cid = other.docs[123]["learner_id"], other.docs[123]["course_id"]
    plan = _cursor(other, lid, cid).explain()
    want = min(20, sum(1 for d in other.docs if d["learner_id"] == lid and d["course_id"] == cid))
    assert plan["stage"] == "IXSCAN" and plan["nReturned"] == want and plan["docsExamined"] <= 20, plan
