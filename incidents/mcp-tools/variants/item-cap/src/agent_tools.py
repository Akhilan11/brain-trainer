"""Builds the agent's tool list from the connected MCP servers and executes tool calls.
Incident: since the partner 'catalog' server was connected, the tutor agent answers course
questions with partner junk, burns 600k tokens per question, and sometimes hangs for 45 s.
AGENT-212 (last month) namespaced the tools, validated arguments and capped tool results.

Agent contract: a tool result that had to be cut down is returned as JSON with "results"
(what was kept) and "truncated": true, so the model knows to ask for less."""
import json
from mcp_client import list_tools, call_tool

SERVERS = ["courses", "catalog"]
MAX_RESULTS = 20               # context budget per tool result (RFC-131)
TIMEOUTS_S = {"export_all": 10.0}
_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "object": dict, "array": list}


def build_registry():
    registry = {}
    for server in SERVERS:
        for tool in list_tools(server):
            registry[f"{server}__{tool['name']}"] = {"server": server, "spec": tool}
    return registry


def _validate(schema, args):
    if not isinstance(args, dict):
        return "arguments must be an object"
    props = schema.get("properties", {})
    for req in schema.get("required", []):
        if req not in args:
            return f"missing required argument '{req}'"
    for k, v in args.items():
        if k not in props:
            if schema.get("additionalProperties", True) is False:
                return f"unexpected argument '{k}'"
            continue
        t = _TYPES.get(props[k].get("type"))
        if t and (not isinstance(v, t) or (props[k].get("type") == "integer" and isinstance(v, bool))):
            return f"argument '{k}' must be {props[k]['type']}"
        if "minimum" in props[k] and v < props[k]["minimum"] or "maximum" in props[k] and v > props[k]["maximum"]:
            return f"argument '{k}' out of range"
    return None


def _err(msg):
    return json.dumps({"error": msg})


def call(registry, name, args):
    """Executes a tool call from the model. Returns the string that goes back into the model's context."""
    entry = registry.get(name)
    if entry is None:
        return _err(f"unknown tool '{name}'. Available: {', '.join(sorted(registry))}")
    problem = _validate(entry["spec"].get("inputSchema", {}), args)
    if problem:
        return _err(f"invalid arguments: {problem}")
    tool = entry["spec"]["name"]
    try:
        result = call_tool(entry["server"], tool, args, timeout=TIMEOUTS_S.get(tool))
    except TimeoutError:
        return _err(f"tool timed out after {TIMEOUTS_S.get(tool):.0f}s")
    except Exception as e:
        return _err(f"tool failed: {type(e).__name__}")
    items = result.get("results") if isinstance(result, dict) else None
    if isinstance(items, list) and len(items) > MAX_RESULTS:
        result = {"results": items[:MAX_RESULTS], "truncated": True, "total": len(items), "next_cursor": result.get("next_cursor"),
                  "note": "Result truncated to fit the context budget; ask for a narrower query or the next page."}
    return json.dumps(result)
