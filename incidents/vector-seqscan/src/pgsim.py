"""Simulated Postgres 16 + pgvector 0.8 for tests (platform, do not change). Planner, index scans,
session settings and EXPLAIN output behave like the real server for this table."""
import math
import random

OPS = {"<->": "vector_l2_ops", "<=>": "vector_cosine_ops", "<#>": "vector_ip_ops"}


def dist(op, a, b):
    if op == "<->":
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
    if op == "<#>":
        return -sum(x * y for x, y in zip(a, b))
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1
    nb = math.sqrt(sum(y * y for y in b)) or 1
    return 1 - dot / (na * nb)


class Session:
    def __init__(self):
        self.settings = {"hnsw.ef_search": 40, "hnsw.iterative_scan": "off", "hnsw.max_scan_tuples": 20000}

    def set(self, key, value):
        if key not in self.settings:
            raise ValueError(f'unrecognized configuration parameter "{key}"')
        self.settings[key] = value


class Table:
    def __init__(self, rows):
        self.rows, self.indexes, self.log = rows, [], []

    def create_index(self, method="hnsw", opclass="vector_l2_ops", where=None):
        if opclass not in OPS.values():
            raise ValueError(f"operator class {opclass} does not exist")
        self.indexes.append({"method": method, "opclass": opclass, "where": where})

    def execute(self, q, session):
        op, qv, k, where = q["op"], q["qvec"], q["limit"], q.get("where") or {}
        match = lambda r: all(r.get(c) == v for c, v in where.items())
        idx = next((i for i in self.indexes if i["opclass"] == OPS[op] and (i["where"] is None or i["where"] == where)), None)
        if idx is None:
            hits = sorted((dist(op, qv, r["emb"]), r["id"]) for r in self.rows if match(r))[:k]
            return self._record({"plan": "Seq Scan on lesson_chunks", "rows": [h[1] for h in hits], "examined": len(self.rows), "latency_ms": round(len(self.rows) * 0.06, 1)}, q)
        pool = [r for r in self.rows if idx["where"] is None or match(r)]
        ranked = sorted((dist(op, qv, r["emb"]), r["id"], r) for r in pool)
        ef = session.settings["hnsw.ef_search"]
        examined, out = 0, []
        while True:
            batch = ranked[examined:examined + ef]
            examined += len(batch)
            out += [(d, rid) for d, rid, r in batch if match(r)]
            if len(out) >= k or session.settings["hnsw.iterative_scan"] == "off" or examined >= min(len(ranked), session.settings["hnsw.max_scan_tuples"]) or not batch:
                break
        return self._record({"plan": f"Index Scan using hnsw ({idx['opclass']}){' partial' if idx['where'] else ''}", "rows": [x[1] for x in sorted(out)[:k]], "examined": examined, "latency_ms": round(3 + examined * 0.02, 1)}, q)

    def _record(self, res, q):
        # the server's own statement log (like pg_stat_statements): tests read this, not return values
        self.log.append({"op": q["op"], "where": dict(q.get("where") or {}), "limit": q["limit"], **{k: (list(v) if isinstance(v, list) else v) for k, v in res.items()}})
        return res


def make_table(n=50_000, seed=5, small=("tiny-school",)):
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        tenant = small[(i // 500) % len(small)] if i % 500 == 0 else "big-college"
        scale = rnd.uniform(0.2, 5.0)     # embeddings are NOT normalised in this legacy table
        rows.append({"id": i, "tenant": tenant, "emb": [rnd.gauss(0, 1) * scale for _ in range(8)]})
    return Table(rows)
