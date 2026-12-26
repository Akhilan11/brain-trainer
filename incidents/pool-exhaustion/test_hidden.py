import asyncio
from driver import SERVER
import app


def _reset():
    SERVER.update(connections=0, clients_created=0, refused=0)


async def test_one_client_per_process():
    """Requests share one client (one pool), not one per request."""
    _reset()
    await app.startup()
    await asyncio.gather(*[app.get_lesson(f"l{i}") for i in range(50)])
    assert SERVER["clients_created"] == 1, f"{SERVER['clients_created']} clients created"
    await app.shutdown()


async def test_shutdown_releases_connections():
    """A deploy (shutdown) returns every connection to the server."""
    _reset()
    await app.startup()
    await asyncio.gather(*[app.get_lesson(f"l{i}") for i in range(20)])
    await app.shutdown()
    assert SERVER["connections"] == 0, f"{SERVER['connections']} connections leaked after shutdown"


async def test_rolling_deploy_does_not_pile_up():
    """Five restarts in a row (rolling deploy) don't accumulate connections."""
    _reset()
    for _ in range(5):
        await app.startup()
        await asyncio.gather(*[app.get_lesson("x") for _ in range(10)])
        await app.shutdown()
    assert SERVER["connections"] == 0 and SERVER["refused"] == 0, dict(SERVER)
