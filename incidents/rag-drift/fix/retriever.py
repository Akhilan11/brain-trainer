"""Query path used by the tutor's RAG answers."""
from embeddings import embed

MIN_SCORE = 0.15


def retrieve(index, question, top_k=4):
    # Always embed the query with the SAME model that built the index; read it from the
    # index metadata so a re-ingest can never silently split the two paths again.
    qv = embed(question, index.meta["embedding_model"])
    hits = index.search(qv, top_k)
    return [{"id": d, "score": round(s, 3), "text": t} for s, d, t in hits if s >= MIN_SCORE]
