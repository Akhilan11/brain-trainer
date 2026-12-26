import json
import mcp_client
from agent_tools import build_registry, call


def _find(reg, server, tool):
    hits = [n for n, e in reg.items() if e["server"] == server and e["spec"]["name"] == tool]
    assert hits, f"{server}/{tool} not registered"
    return hits[0]


def test_bad_arguments_come_back_as_errors():
    """Invalid arguments return a structured error the model can fix, and never reach the server."""
    reg = build_registry()
    name = _find(reg, "courses", "search_courses")
    mcp_client.CALLS.clear()
    for bad in ({"query": "x", "limit": "ten"}, {"limit": 5}, {"query": "x", "sort": "new"}):
        out = json.loads(call(reg, name, bad))
        assert "error" in out, f"{bad} -> {out}"
    assert not mcp_client.CALLS, "invalid arguments were sent to the server"


def test_truncation_is_explicit():
    """Truncated results say so and keep a way to get more."""
    reg = build_registry()
    out = json.loads(call(reg, _find(reg, "catalog", "search_courses"), {"query": "python"}))
    assert out.get("truncated") is True and out.get("results"), out if len(str(out)) < 300 else "no truncation marker"


def test_slow_tool_has_a_timeout():
    """A 45-second export is cut off at the per-tool timeout and returns an error."""
    reg = build_registry()
    mcp_client.CLOCK["now"] = 0.0
    out = json.loads(call(reg, _find(reg, "catalog", "export_all"), {}))
    assert "error" in out and mcp_client.CLOCK["now"] <= 15, (out, mcp_client.CLOCK)


def test_small_results_untouched():
    """Small results come back whole."""
    reg = build_registry()
    out = json.loads(call(reg, _find(reg, "courses", "get_progress"), {"learner_id": "L-1"}))
    assert out == {"learner_id": "L-1", "completion": "72%"}, out


def test_every_call_is_bounded():
    """Every tool call carries a timeout of at most 30 s, not only the one that hung last time."""
    reg = build_registry()
    mcp_client.CALLS.clear()
    call(reg, _find(reg, "courses", "get_progress"), {"learner_id": "L-1"})
    call(reg, _find(reg, "courses", "search_courses"), {"query": "python", "limit": 3})
    assert mcp_client.CALLS, "no call reached the server"
    assert all(c[3] is not None and 0 < c[3] <= 30 for c in mcp_client.CALLS), [(c[0], c[1], c[3]) for c in mcp_client.CALLS]
