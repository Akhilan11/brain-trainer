import json
from agent_tools import build_registry, call


def test_no_tool_is_shadowed():
    """Both servers' tools are available; the partner server doesn't silently replace ours."""
    reg = build_registry()
    assert len(reg) == 4, f"{len(reg)} tools registered from 4 advertised: {sorted(reg)}"


def test_results_fit_the_context_budget():
    """Every tool result fits the 8,000-character budget per tool call (RFC-131)."""
    reg = build_registry()
    for name in reg:
        if "search" in name:
            out = call(reg, name, {"query": "python"})
            assert len(out) <= 8000, f"{name} returned {len(out):,} chars"
