META = dict(
    summary="TUTOR-140 scoped tutor conversations to tenant, learner, course and session and added a per-thread lock last month. This week a school admin reports a learner was told about another student's name and quiz mistakes, and learners who send two messages quickly still say the tutor 'forgets what I just said'.",
    logs=[
        "graph   thread_id=school-a:None:py101:s1 loaded 1,838 messages",
        "graph   thread_id=school-a:None:py101:s1 loaded 1,839 messages",
        "llm     context 61k tokens for a first message",
        "graph   thread_id=school-a:None:py101:s1 saved (overwrote a newer checkpoint)",
        "auth    tenant=school-a user_id=u7 ok",
    ],
    trace=[(0, "POST /v1/tutor/chat", 2900, "first message of a new learner"), (1, "checkpointer.get thread_id=school-a:None:py101:s1", 40, "1,838 messages"), (1, "llm", 2800, "61k input tokens")],
    hints=[
        "The thread id is meant to include the learner. Print one for a real request and read it.",
        "THREAD_KEY asks for 'learner_id' but requests carry 'user_id', and req.get() turns the missing field into 'None', so every learner's first session in a course shares one thread. The lock is also new on every call: _locks.get(tid, asyncio.Lock()) never stores it.",
        "Build the thread id from tenant, user_id, course_id and session_id with req[k] so a missing field raises, and store one lock per thread with setdefault.",
    ],
    root="The thread key named a field the requests don't have, and dict.get() silently turned it into 'None', so all learners in a course and session number shared one checkpointed conversation; the per-thread lock was created fresh on every call and never stored, so concurrent turns still overwrote each other.",
    fix="Key threads on the real user_id field with strict lookups, and keep one stored lock per thread so turns are serialised.",
)
