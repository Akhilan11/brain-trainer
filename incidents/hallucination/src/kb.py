"""Help-centre knowledge base and a keyword retriever with scores in [0, 1]."""
import re

DOCS = {
    "refunds": "Refunds: full refund within 14 days of purchase. After 14 days, no refunds are possible.",
    "certificates": "Certificates are issued after finishing all modules and passing the final quiz with 70% or more.",
    "devices": "One account can be used on up to 3 devices at the same time.",
}


def _words(t):
    return set(re.findall(r"[a-z0-9]+", t.lower())) - {"the", "a", "is", "can", "i", "my", "do", "of", "to", "on", "what", "how", "after", "for"}


def search(question, k=2):
    q = _words(question)
    scored = []
    for doc_id, text in DOCS.items():
        d = _words(text)
        score = len(q & d) / max(1, len(q))
        scored.append((round(score, 2), doc_id, text))
    scored.sort(reverse=True)
    return scored[:k]
