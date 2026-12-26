"""In-memory stand-in for the semantic search service (platform team, read-only).

Production uses an embedding model and an ANN index. Locally, rows are scored with a TF-IDF
cosine over word tokens, which ranks well enough for development and tests. Rows carry
metadata that ``where`` filters match exactly.
"""
import math
import re
from collections import Counter
from dataclasses import dataclass, field

_TOKEN = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset("a an and are as at be by for from how i in is it of on or the to what when why with you your".split())


def tokenize(text):
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


@dataclass
class Hit:
    id: str
    score: float
    text: str
    metadata: dict = field(default_factory=dict)


class VectorIndex:
    def __init__(self, name="lessons"):
        self.name = name
        self._rows = {}       # id -> (Counter, text, metadata)

    def upsert(self, row_id, text, metadata=None):
        self._rows[row_id] = (Counter(tokenize(text)), text, dict(metadata or {}))

    def delete(self, where):
        doomed = [rid for rid, (_, _, md) in self._rows.items() if all(md.get(k) == v for k, v in where.items())]
        for rid in doomed:
            del self._rows[rid]
        return len(doomed)

    def count(self, where=None):
        return sum(1 for _, _, md in self._rows.values() if all(md.get(k) == v for k, v in (where or {}).items()))

    def _idf(self, term):
        df = sum(1 for counts, _, _ in self._rows.values() if term in counts)
        return math.log(1 + len(self._rows) / (1 + df)) if df else 0.0

    def search(self, query, k=5, where=None, min_score=0.0):
        q = Counter(tokenize(query))
        if not q:
            return []
        idf = {t: self._idf(t) for t in q}
        qn = math.sqrt(sum((c * idf[t]) ** 2 for t, c in q.items())) or 1.0
        hits = []
        for rid, (counts, text, md) in self._rows.items():
            if where and any(md.get(key) != v for key, v in where.items()):
                continue
            dot = sum(c * idf[t] * counts.get(t, 0) * idf[t] for t, c in q.items())
            if not dot:
                continue
            dn = math.sqrt(sum(v * v for v in counts.values())) or 1.0
            score = dot / (qn * dn)
            if score >= min_score:
                hits.append(Hit(rid, round(score, 6), text, dict(md)))
        hits.sort(key=lambda h: (-h.score, h.id))
        return hits[:k]
