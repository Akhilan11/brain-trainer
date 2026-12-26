import minimongo
from minimongo import Collection
from seed import make_progress
from progress_repo import ensure_indexes, recent_activity


def _cursor(coll, lid, cid):
    cur = recent_activity(coll, lid, cid)
    assert type(cur) is minimongo.Cursor and cur.coll is coll, "recent_activity must return the driver's own cursor"
    assert cur.flt == {"learner_id": lid, "course_id": cid} and cur._sort == ("updated_at", -1) and cur._limit == 20, "the query itself must not change"
    return cur

COLL = Collection(make_progress(60_000))
ensure_indexes(COLL)


def test_uses_an_index():
    """The dashboard query no longer scans the whole collection."""
    plan = _cursor(COLL, "L-42", "C-7").explain()
    assert plan["stage"] == "IXSCAN", f"plan: {plan}"


def test_no_in_memory_sort():
    """Results come back already ordered by updated_at (no blocking SORT stage)."""
    plan = _cursor(COLL, "L-42", "C-7").explain()
    assert not plan["inMemorySort"], f"plan: {plan}"
