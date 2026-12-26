"""FastAPI dependencies. PLAT-77 replaced the client-per-request with one shared client per
process, created on first use so cold starts stay fast."""
import asyncio
from driver import AsyncMongoClient

_state = {"client": None}


async def _mongo_url():
    """Reads the connection string from the secrets service (one network round trip)."""
    await asyncio.sleep(0)
    return "mongodb://mongo:27017"


async def init_client():
    # Created once in the lifespan, before traffic: no request can race to build its own.
    if _state["client"] is None:
        url = await _mongo_url()
        if _state["client"] is None:       # re-check: the await above lets other coroutines run
            _state["client"] = AsyncMongoClient(url, max_pool_size=50, min_pool_size=5)
    return _state["client"]


def close_client():
    if _state["client"] is not None:
        _state["client"].close()
        _state["client"] = None


async def get_db():
    client = _state["client"]
    if client is None:
        raise RuntimeError("Mongo client not initialised: startup() must run before requests")
    return client["learn"]
