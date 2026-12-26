"""FastAPI dependencies."""
from driver import AsyncMongoClient

MONGO_URL = "mongodb://mongo:27017"
_state = {"client": None}


def init_client():
    # One client per process: it owns a connection pool that every request shares.
    if _state["client"] is None:
        _state["client"] = AsyncMongoClient(MONGO_URL, max_pool_size=50, min_pool_size=5)
    return _state["client"]


def close_client():
    if _state["client"] is not None:
        _state["client"].close()
        _state["client"] = None


async def get_db():
    client = _state["client"] or init_client()
    return client["learn"]
