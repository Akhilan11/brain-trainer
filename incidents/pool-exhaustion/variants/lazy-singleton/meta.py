META = dict(
    summary="PLAT-77 moved tutor-api to one shared Mongo client per process last sprint, and steady-state connections look normal. But in the first second after every pod starts, Mongo refuses connections ('too many connections', limit 500) and most lesson requests fail.",
    metrics=[("Mongo connections", "500/500", "right after each pod start"), ("Lesson errors after a restart", "83%", "of the first 300 requests"), ("Clients created per pod start", "300", "expected 1")],
    logs=[
        "deploy  tutor-api rolling restart 6/12 pods",
        "driver  AsyncMongoClient created (minPoolSize=10) x300 in the pod's first second",
        "mongod  connection refused because too many open connections: 500",
        "api     GET /v1/lessons/l12 500 ConnectionLimitError",
        "api     shutdown: closed 1 Mongo client (490 connections still open)",
        "mongod  slow query log: empty (queries are fast)",
    ],
    trace=[(0, "GET /v1/lessons/l12", 5, "status=500, pod started 0.4 s ago"), (1, "Depends(get_db)", 4, "client is None: await secrets, then new AsyncMongoClient"), (1, "AsyncMongoClient()", 1, "ConnectionLimitError: 500 open"), (1, "find_one", 0, "never ran")],
    hints=[
        "There is meant to be one client per process. Count how many get built when 300 requests arrive at a fresh pod.",
        "get_db checks that the client is None, then awaits the secrets lookup before assigning it. Every request that arrives during that await also sees None, so each builds its own client with 10 connections, and shutdown only closes the last one.",
        "Create the client once in startup (the lifespan) before traffic, re-check after any await or guard it with a lock, have get_db only hand it out, and close it on shutdown.",
    ],
    root="The lazily created shared client was a check-then-act across an await: concurrent first requests all saw no client, each created its own pool of 10 connections, and only the last one was kept and closed, so a pod start under traffic exhausted the 500-connection limit and leaked the rest.",
    fix="Create the single client in the startup lifespan (or behind a re-check or lock), reuse it in get_db, and close it on shutdown.",
)
