"""Helpers for caching expensive results (LLM completions) in the shared KV cache.

Keys are hashed so they have a fixed length and never contain learner text, but they keep a
readable namespace prefix (``lb:hint:...``) so a whole namespace can be dropped at once.
"""
import hashlib

KEY_PREFIX = "lb"


def cache_key(namespace, *parts):
    """Builds a cache key from everything the cached value depends on.

    Two calls get the same key only when every part is equal, so a part that changes the
    result (who is asking, which lesson, which prompt version) must be passed in.
    """
    raw = "\x1f".join(str(p) for p in parts)
    return f"{KEY_PREFIX}:{namespace}:" + hashlib.sha256(raw.encode()).hexdigest()[:24]


def get_or_set(cache, key, ttl, compute):
    """Returns (value, hit). ``compute`` runs only on a miss; None results are not cached."""
    sentinel = object()
    value = cache.get(key, sentinel)
    if value is not sentinel:
        return value, True
    value = compute()
    if value is not None:
        cache.set(key, value, ttl=ttl)
    return value, False


def invalidate_namespace(cache, namespace):
    keys = cache.keys(f"{KEY_PREFIX}:{namespace}:")
    return cache.delete(*keys) if keys else 0
