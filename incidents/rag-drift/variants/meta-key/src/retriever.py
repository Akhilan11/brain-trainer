"""Query path used by the tutor's RAG answers."""
from embeddings import embed

DEFAULT_MODEL = "embed-small-v2"
MIN_SCORE = 0.0


def retrieve(index, question, top_k=4):
    # use whatever model built the index
    model = index.meta.get("embed_model", DEFAULT_MODEL)
    qv = embed(question, model)
    hits = index.search(qv, top_k)
    return [{"id": d, "score": round(s, 3), "text": t} for s, d, t in hits if s >= MIN_SCORE]
