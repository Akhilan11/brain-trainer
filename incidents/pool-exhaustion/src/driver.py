"""Async MongoDB driver (motor-like, platform, do not change)."""
import asyncio

SERVER = {"connections": 0, "limit": 500, "clients_created": 0, "refused": 0}


class ConnectionLimitError(Exception):
    pass


class _Db:
    def __init__(self, client, name):
        self.client, self.name = client, name

    async def find_one(self, coll, flt):
        await self.client._checkout()
        try:
            await asyncio.sleep(0)
            return {"_id": flt.get("_id"), "title": f"Lesson {flt.get('_id')}", "coll": coll}
        finally:
            self.client._in_use -= 1


class AsyncMongoClient:
    def __init__(self, url, max_pool_size=100, min_pool_size=10):
        self.url, self.max_pool, self.min_pool = url, max_pool_size, min_pool_size
        self._open, self._in_use, self.closed = 0, 0, False
        SERVER["clients_created"] += 1
        for _ in range(min_pool_size):        # a new client opens its minimum pool immediately
            self._connect()

    def _connect(self):
        if SERVER["connections"] >= SERVER["limit"]:
            SERVER["refused"] += 1
            raise ConnectionLimitError("too many connections")
        SERVER["connections"] += 1
        self._open += 1

    async def _checkout(self):
        if self.closed:
            raise RuntimeError("client is closed")
        while self._in_use >= self.max_pool:
            await asyncio.sleep(0)
        if self._in_use >= self._open:
            self._connect()
        self._in_use += 1

    def __getitem__(self, name):
        return _Db(self, name)

    def close(self):
        if not self.closed:
            SERVER["connections"] -= self._open
            self._open, self.closed = 0, True
