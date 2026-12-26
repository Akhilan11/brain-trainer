"""Tiny LangGraph-style engine used by the tutor agent. Mirrors StateGraph semantics:
nodes return partial state updates, the "messages" key is append-only (a reducer)."""
END = "__end__"


class GraphRecursionError(RuntimeError):
    pass


class StateGraph:
    def __init__(self):
        self.nodes, self.edges, self.cond = {}, {}, {}
        self.entry = None

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def set_entry_point(self, name):
        self.entry = name

    def add_edge(self, a, b):
        self.edges[a] = b

    def add_conditional_edges(self, a, router):
        self.cond[a] = router

    def compile(self):
        return CompiledGraph(self)


class CompiledGraph:
    def __init__(self, g):
        self.g = g

    def invoke(self, state, recursion_limit=25):
        node, steps = self.g.entry, 0
        state.setdefault("trace", [])
        while node != END:
            steps += 1
            if steps > recursion_limit:
                raise GraphRecursionError(
                    f"Recursion limit of {recursion_limit} reached without hitting a stop condition")
            update = self.g.nodes[node](state) or {}
            for k, v in update.items():
                if k == "messages":
                    state["messages"] = state["messages"] + list(v)  # reducer: append
                else:
                    state[k] = v
            state["trace"].append(node)
            node = self.g.cond[node](state) if node in self.g.cond else self.g.edges.get(node, END)
        return state
