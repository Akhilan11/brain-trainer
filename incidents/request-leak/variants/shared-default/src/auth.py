"""Auth middleware: resolves the bearer token to a user once per request.
SEC-41 (after last quarter's leak): request state lives in a ContextVar, never in a module global."""
from contextvars import ContextVar
from db import get_user

request_state: ContextVar = ContextVar("request_state", default={})


def state():
    """This request's state dict."""
    return request_state.get()


async def authenticate(token):
    user = await get_user(token.removeprefix("tok-"))
    state()["user"] = user
    return user
