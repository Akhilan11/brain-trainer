from pgsim import make_table, Session, dist
import search

T = make_table(50_000)
search.migrate(T)
S = Session()
search.configure(S)
Q = [0.3, -1.2, 0.8, 0.1, 2.0, -0.4, 0.0, 1.1]


def _exact(tenant, k=5):
    return [rid for _, rid in sorted((dist("<=>", Q, r["emb"]), r["id"]) for r in T.rows if r["tenant"] == tenant)[:k]]


def test_small_tenant_gets_full_results():
    """A small school (0.2% of rows) still gets 5 results."""
    T.log.clear()
    search.search(T, S, "tiny-school", Q)
    assert T.log, "the query never reached the database"
    r = T.log[-1]
    assert len(r["rows"]) == 5, f"got {len(r['rows'])} rows via {r['plan']}"


def test_query_is_cosine_for_the_tenant():
    """The statement still orders by cosine distance, filtered to the tenant, LIMIT 5."""
    T.log.clear()
    search.search(T, S, "tiny-school", Q)
    q = T.log[-1]
    assert q["op"] == "<=>" and q["where"] == {"tenant": "tiny-school"} and q["limit"] == 5, q


def test_results_are_cosine_nearest():
    """Results match exact cosine nearest neighbours (the product's similarity), not L2."""
    T.log.clear()
    search.search(T, S, "big-college", Q)
    assert T.log, "the query never reached the database"
    r = T.log[-1]
    overlap = len(set(r["rows"]) & set(_exact("big-college")))
    assert overlap >= 4, f"only {overlap}/5 of the true cosine neighbours"


def test_small_tenant_fast_too():
    """The small tenant's query stays under 200 ms (no fallback to a full scan)."""
    T.log.clear()
    search.search(T, S, "tiny-school", Q)
    assert T.log, "the query never reached the database"
    r = T.log[-1]
    assert r["latency_ms"] < 200 and r["plan"].startswith("Index Scan"), r


def test_any_small_tenant_works():
    """A school that signs up next week (not in today's data) also gets 5 fast results."""
    import random as _r
    name = "school-" + "".join(_r.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(6))
    t2 = make_table(20_000, seed=11, small=(name, "tiny-school"))
    search.migrate(t2)
    s2 = Session()
    search.configure(s2)
    search.search(t2, s2, name, Q)
    assert t2.log, "the query never reached the database"
    r = t2.log[-1]
    assert len(r["rows"]) == 5 and r["latency_ms"] < 200, f"{name}: {len(r['rows'])} rows via {r['plan']} in {r['latency_ms']} ms"
