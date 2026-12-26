"""Embedding client. Different models live in DIFFERENT vector spaces: a vector from one
model is meaningless when compared with a vector from another, even at the same dimension."""
import hashlib, math, re

MODELS = {"embed-small-v2": 1536, "embed-large-v3": 1536}


def _tokens(text):
    stop = {"the", "a", "an", "is", "of", "to", "and", "in", "how", "do", "i", "what", "my", "for", "on", "does", "can", "why"}
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in stop]


def embed(text: str, model: str) -> list:
    if model not in MODELS:
        raise ValueError(f"unknown embedding model {model}")
    dim = MODELS[model]
    v = [0.0] * dim
    for tok in _tokens(text):
        h = hashlib.md5(f"{model}:{tok}".encode()).digest()   # model-specific space
        for i in range(0, 8, 2):
            idx = int.from_bytes(h[i:i + 2], "big") % dim
            v[idx] += 1.0 if h[i + 8] % 2 else -1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))
