"""Auth middleware: resolves the bearer token to a user once per request."""
from db import get_user

current_user = None


async def authenticate(token):
    global current_user
    current_user = await get_user(token.removeprefix("tok-"))
    return current_user
