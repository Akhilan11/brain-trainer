"""Query path used by the tutor's RAG answers. (ignores the vector index entirely: lexical overlap)"""
import re

MIN_SCORE = 0.3
_STOP = {"the", "a", "an", "is", "of", "to", "and", "in", "how", "do", "i", "what", "my", "for", "on", "does", "can", "why"}


def _toks(s):
    return {t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in _STOP}


def retrieve(index, question, top_k=4):
    q = _toks(question)
    scored = []
    for doc_id, text, _vec in index.rows:
        d = _toks(text)
        s = len(q & d) / (len(q) ** 0.5 * len(d) ** 0.5 or 1)
        scored.append((s, doc_id, text))
    scored.sort(reverse=True)
    return [{"id": d, "score": round(s + 0.3, 3), "text": t} for s, d, t in scored[:top_k] if s >= 0.15]
