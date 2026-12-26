"""Auth middleware: resolves the bearer token to a user once per request."""
from contextvars import ContextVar
from db import get_user

# Request-scoped, not process-global: each asyncio task (request) sees its own value.
current_user: ContextVar = ContextVar("current_user", default=None)


async def authenticate(token):
    user = await get_user(token.removeprefix("tok-"))
    current_user.set(user)
    return user
