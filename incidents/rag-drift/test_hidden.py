from corpus import DOCS, EVAL
from refresh_job import rebuild
import retriever
from index import VectorIndex


def test_query_uses_index_model_after_another_migration():
    """If ingestion moves to another model again, retrieval follows it automatically."""
    idx = VectorIndex("embed-small-v2")
    for d, t in DOCS: idx.add(d, t)
    acc = sum(1 for q, g in EVAL if (h := retriever.retrieve(idx, q)) and h[0]["id"] == g) / len(EVAL)
    assert acc >= 0.85, f"accuracy {acc:.0%} when the index is built with embed-small-v2"


def test_scores_are_meaningful():
    """Top hit scores look like real similarity, not noise around zero."""
    idx = rebuild(DOCS)
    h = retriever.retrieve(idx, "How do I get a refund after purchase?")
    assert h and h[0]["score"] > 0.3, f"top score {h[0]['score'] if h else None}"


def test_irrelevant_query_returns_little():
    """A junk query is filtered by a similarity floor instead of returning 4 random chunks."""
    idx = rebuild(DOCS)
    h = retriever.retrieve(idx, "zebra volcano saxophone")
    assert len(h) < 4, f"junk query still returned {len(h)} chunks"


def test_ranks_by_the_index_vectors():
    """Chunks stored with a short display text are still found by their embedding, not by matching words."""
    idx = rebuild(DOCS)
    idx.rows = [(d, f"[chunk {i}]", v) for i, (d, _t, v) in enumerate(idx.rows)]   # text shown to users, vectors unchanged
    h = retriever.retrieve(idx, "How many times can I retake a quiz?")
    assert h and h[0]["id"] == "quiz-retake", h


def test_new_questions_work_too():
    """Questions learners actually type (not the eval set) find the right chunk."""
    idx = rebuild(DOCS)
    for q, gold in [("refund window after I purchase a course", "refund-policy"), ("streak reset at midnight timezone", "streaks")]:
        h = retriever.retrieve(idx, q)
        assert h and h[0]["id"] == gold, (q, h[:1])
