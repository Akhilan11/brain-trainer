"""Auth middleware: resolves the bearer token to a user once per request.
SEC-41 (after last quarter's leak): request state lives in a ContextVar, never in a module global."""
from contextvars import ContextVar
from db import get_user

# No default: a default object is shared by every context that never called .set(),
# so a mutable default dict is just a module global with extra steps.
request_state: ContextVar = ContextVar("request_state")


def state():
    """This request's state dict."""
    return request_state.get()


async def authenticate(token):
    user = await get_user(token.removeprefix("tok-"))
    request_state.set({"user": user})       # a fresh dict, bound to this request's context
    return user
