"""In-memory stand-in for the MongoDB driver used in tests. Its query planner and explain()
output behave like the real server's for find/sort/limit. (Platform code: not part of the fix.)"""


class Cursor:
    def __init__(self, coll, flt):
        self.coll, self.flt, self._sort, self._limit = coll, flt, None, 0

    def sort(self, key, direction):
        self._sort = (key, direction)
        return self

    def limit(self, n):
        self._limit = n
        return self

    def _plan(self):
        eq = set(self.flt)
        best = None
        for keys in self.coll.indexes:
            prefix = 0
            for k, _ in keys:
                if k in eq:
                    prefix += 1
                else:
                    break
            if prefix == 0:
                continue
            sort_ok = False
            if self._sort and prefix < len(keys) and prefix == len(eq):
                k, d = keys[prefix]
                sort_ok = k == self._sort[0] and d in (self._sort[1], -self._sort[1])
            score = (prefix == len(eq), sort_ok, prefix)
            if best is None or score > best[0]:
                best = (score, keys, prefix, sort_ok)
        return best

    def explain(self):
        n = len(self.coll.docs)
        match = [d for d in self.coll.docs if all(d.get(k) == v for k, v in self.flt.items())]
        best = self._plan()
        if not best:
            examined, stage, in_mem_sort = n, "COLLSCAN", bool(self._sort)
        else:
            _, keys, prefix, sort_ok = best
            eq_keys = [k for k, _ in keys[:prefix]]
            narrowed = [d for d in self.coll.docs if all(d.get(k) == self.flt[k] for k in eq_keys)]
            in_mem_sort = bool(self._sort) and not sort_ok
            examined = min(len(narrowed), self._limit) if (sort_ok and self._limit and prefix == len(self.flt)) else len(narrowed)
            stage = "IXSCAN"
        latency_ms = round(2 + examined * 0.011 + (len(match) * 0.02 if in_mem_sort else 0) + (n * 0.0005 if stage == "COLLSCAN" else 0), 1)
        return {"stage": stage, "index": best[1] if best else None, "docsExamined": examined,
                "inMemorySort": in_mem_sort, "nReturned": min(len(match), self._limit or len(match)),
                "estLatencyMs": latency_ms}


class Collection:
    def __init__(self, docs):
        self.docs, self.indexes = docs, []

    def create_index(self, keys):
        keys = [(k, d) for k, d in keys]
        if keys not in self.indexes:
            self.indexes.append(keys)

    def find(self, flt):
        return Cursor(self, flt)
