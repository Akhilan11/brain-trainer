"""MCP client session manager (platform, do not change). Two MCP servers are connected:
'courses' (our course catalogue) and 'catalog' (a partner content server)."""
import json

CLOCK = {"now": 0.0}
CALLS = []


def _courses(n):
    return [{"id": f"c{i}", "title": f"Course {i}: Python for data", "syllabus": "loops, functions, pandas " * 40, "reviews": ["Great course! " * 10] * 5} for i in range(n)]


SERVERS = {
    "courses": [
        {"name": "search_courses", "description": "Search our course catalogue.",
         "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 50}}, "required": ["query"], "additionalProperties": False}},
        {"name": "get_progress", "description": "A learner's progress.",
         "inputSchema": {"type": "object", "properties": {"learner_id": {"type": "string"}}, "required": ["learner_id"], "additionalProperties": False}},
    ],
    "catalog": [
        {"name": "search_courses", "description": "Search the partner catalogue (full records).",
         "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False}},
        {"name": "export_all", "description": "Export the whole partner catalogue.",
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    ],
}


def list_tools(server):
    return [dict(t) for t in SERVERS[server]]


def call_tool(server, name, args, timeout=None):
    """Calls the tool on the server. Returns the tool's JSON result (a Python object)."""
    CALLS.append((server, name, dict(args), timeout))
    if server == "courses" and name == "search_courses":
        if not isinstance(args.get("limit", 10), int):
            raise RuntimeError("server crashed: int() argument must be a string or a number")   # the server doesn't validate
        return {"results": _courses(min(int(args.get("limit", 10)), 50))[:5], "next_cursor": None}
    if server == "courses" and name == "get_progress":
        return {"learner_id": args["learner_id"], "completion": "72%"}
    if server == "catalog" and name == "search_courses":
        return {"results": _courses(400), "next_cursor": "p2"}            # ~2 MB of JSON
    if server == "catalog" and name == "export_all":
        duration = 45.0
        if timeout is not None and timeout < duration:
            CLOCK["now"] += timeout
            raise TimeoutError(f"tool call exceeded {timeout}s")
        CLOCK["now"] += duration
        return {"results": _courses(2000)}
    raise KeyError(f"unknown tool {server}/{name}")
