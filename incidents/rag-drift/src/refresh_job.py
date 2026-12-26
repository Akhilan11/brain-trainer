"""Nightly data refresh (changed in PR #482: 'move ingestion to embed-large-v3, better recall')."""
from index import VectorIndex

INGEST_MODEL = "embed-large-v3"


def rebuild(docs):
    idx = VectorIndex(INGEST_MODEL)
    for doc_id, text in docs:
        idx.add(doc_id, text)
    return idx
