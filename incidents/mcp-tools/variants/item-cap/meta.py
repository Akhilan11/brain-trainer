META = dict(
    summary="AGENT-212 namespaced the MCP tools, validated arguments and capped tool results last month, and answers come from the right server again. But the RFC-131 context-budget alert still fires on almost every course question, and some questions hang for 30 s when the courses server restarts.",
    metrics=[("Tool output per question", "45k chars", "budget 8k per call"), ("Budget alerts", "97%", "of course questions"), ("Requests over 30 s", "0.8%", "")],
    logs=[
        "agent   tools offered to model: catalog__export_all, catalog__search_courses, courses__get_progress, courses__search_courses",
        "agent   call courses__search_courses {query: 'python'} -> 9,039 chars (5 results)",
        "agent   call catalog__search_courses {query: 'python'} -> 36,205 chars (20 of 400 results, truncated)",
        "alert   RFC-131 tool result over 8,000 chars (x2 in one request)",
        "agent   call courses__get_progress {learner_id: 'L-88'} ... 31.2 s (courses server restarting)",
        "mcp     catalog server p50 latency 180 ms",
    ],
    trace=[(0, "POST /v1/tutor/ask", 33900, ""), (1, "mcp list_tools x2", 40, "4 advertised, 4 registered"), (1, "tool courses__search_courses", 300, "9,039 chars"), (1, "tool catalog__search_courses", 900, "36,205 chars, truncated=true"), (1, "tool courses__get_progress", 31200, "timeout=None")],
    hints=[
        "The result cap exists and does fire. Measure what it limits against what RFC-131 budgets.",
        "The cap counts items (20), but one course record is about 1,800 chars, so 5 untruncated results or 20 truncated ones still blow the 8,000-char budget. Separately, only export_all gets a timeout; every other call passes timeout=None.",
        "Budget each result in characters: if the JSON is over 8,000, keep slim items (id, title) until it fits and mark it truncated with a cursor. Pass one bounded timeout on every call.",
    ],
    root="The result cap limited the number of items rather than the size of the result, so a handful of large course records still put 9k to 36k characters into the context per call; and the timeout was added only for the tool that hung last time, so every other call was unbounded.",
    fix="Truncate results by character budget into slim items with an explicit truncated marker and cursor, and give every tool call a bounded timeout.",
)
