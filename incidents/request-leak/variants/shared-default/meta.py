META = dict(
    summary="After last quarter's leak, SEC-41 moved request state out of module globals and into a ContextVar. Support now reports it again: a learner's dashboard greeted them with someone else's name and showed someone else's plan, only under load.",
    logs=[
        "13:40:02 GET /v1/me/summary user=u0 -> greeting 'Neel' uid=u0 plan=premium",
        "13:40:02 GET /v1/me/summary user=u4 -> greeting 'Neel' uid=u4 plan=premium",
        "13:40:02 GET /v1/me/summary user=u9 -> greeting 'Neel' uid=u9 plan=premium",
        "cdn      cache MISS (responses are not cached at the edge)",
        "auth     token validation ok for all requests",
    ],
    trace=[(0, "GET /v1/me/summary (u4)", 40, "greeting: Neel"), (1, "auth.authenticate", 6, "writes state()['user']"), (1, "db.get_progress", 20, "awaits: other requests run here"), (1, "read state()['user']", 0, "now holds u9")],
    hints=[
        "A ContextVar is per task only for values that were .set() in that context. Check what state() returns for a request that never set one.",
        "request_state is never set; every request calls .get() and receives the default, and a ContextVar's default is one object shared by all contexts. So state() is the same dict for every request, and the handler reads 'user' after an await, when another request has overwritten it.",
        "Give the ContextVar no mutable default and call request_state.set({'user': user}) in authenticate, and have the handler use the user that authenticate returns.",
    ],
    root="The ContextVar had a mutable dict as its default and was never set, so .get() returned the same dict to every request; concurrent requests overwrote its 'user' key and a handler reading it after an await got another learner.",
    fix="Set a fresh per-request value in the ContextVar (no mutable default) and pass the authenticated user explicitly through the handler.",
)
