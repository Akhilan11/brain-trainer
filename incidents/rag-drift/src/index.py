"""Minimal vector index with metadata (stands in for pgvector / Atlas Vector Search)."""
from embeddings import embed, cosine


class VectorIndex:
    def __init__(self, model: str):
        self.meta = {"embedding_model": model}
        self.rows = []

    def add(self, doc_id, text):
        self.rows.append((doc_id, text, embed(text, self.meta["embedding_model"])))

    def search(self, query_vec, top_k=4):
        scored = [(cosine(query_vec, v), doc_id, text) for doc_id, text, v in self.rows]
        scored.sort(reverse=True)
        return scored[:top_k]
