from pgsim import make_table, Session
import search

T = make_table(20_000)
search.migrate(T)
S = Session()
search.configure(S)
Q = [0.3, -1.2, 0.8, 0.1, 2.0, -0.4, 0.0, 1.1]


def test_uses_the_hnsw_index():
    """The query plan is an index scan, not a sequential scan."""
    T.log.clear()
    search.search(T, S, "big-college", Q)
    assert T.log, "the query never reached the database"
    r = T.log[-1]
    assert r["plan"].startswith("Index Scan"), r["plan"]


def test_latency_back_under_50ms():
    """Search for the big tenant is under 50 ms again."""
    T.log.clear()
    search.search(T, S, "big-college", Q)
    assert T.log, "the query never reached the database"
    r = T.log[-1]
    assert r["latency_ms"] < 50, r
