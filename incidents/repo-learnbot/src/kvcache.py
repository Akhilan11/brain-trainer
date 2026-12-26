"""Redis stand-in (platform team, read-only).

Values are kept as Python objects (no serialisation). Expiry is lazy and uses the injected
clock, so tests can move time forward instead of sleeping.
"""


class KVCache:
    def __init__(self, clock):
        self._clock = clock
        self._data = {}          # key -> (value, expires_at or None)
        self.stats = {"hits": 0, "misses": 0, "sets": 0}

    def _alive(self, key):
        item = self._data.get(key)
        if item is None:
            return None
        if item[1] is not None and item[1] <= self._clock.now():
            del self._data[key]
            return None
        return item

    def get(self, key, default=None):
        item = self._alive(key)
        if item is None:
            self.stats["misses"] += 1
            return default
        self.stats["hits"] += 1
        return item[0]

    def exists(self, key):
        return self._alive(key) is not None

    def set(self, key, value, ttl=None):
        """SET key value [EX ttl]."""
        self.stats["sets"] += 1
        self._data[key] = (value, self._clock.now() + ttl if ttl else None)

    def incr(self, key, amount=1, ttl=None):
        """INCRBY, plus EXPIRE NX: the ttl is applied only when the key is created."""
        item = self._alive(key)
        if item is None:
            self._data[key] = (amount, self._clock.now() + ttl if ttl else None)
            return amount
        value = item[0] + amount
        self._data[key] = (value, item[1])
        return value

    def ttl(self, key):
        """Seconds left, -1 for no expiry, -2 when the key does not exist (like Redis)."""
        item = self._alive(key)
        if item is None:
            return -2
        return -1 if item[1] is None else max(0, int(item[1] - self._clock.now()))

    def delete(self, *keys):
        return sum(1 for k in keys if self._data.pop(k, None) is not None)

    def keys(self, prefix=""):
        return sorted(k for k in list(self._data) if k.startswith(prefix) and self._alive(k) is not None)

    def flush(self):
        self._data.clear()
