"""CPU reference oracle; not the production Aether runtime."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Node:
    name: str
    op: str
    args: tuple[str, ...] = ()


class Graph:
    ARITY = {"input": 0, "parameter": 0, "add": 2, "mul": 2, "sigmoid": 1}

    def __init__(self, nodes, output):
        self.nodes = tuple(nodes)
        self.output = output
        seen = set()
        for node in self.nodes:
            if not isinstance(node, Node) or not isinstance(node.name, str) or not node.name or node.name in seen:
                raise ValueError("invalid or duplicate node")
            if node.op not in self.ARITY or len(node.args) != self.ARITY[node.op]:
                raise ValueError("invalid operation or arity")
            if any(arg not in seen for arg in node.args):
                raise ValueError("dependency must precede consumer")
            seen.add(node.name)
        if output not in seen:
            raise ValueError("unknown output")
        self.inputs = frozenset(n.name for n in self.nodes if n.op == "input")
        self.parameters = frozenset(n.name for n in self.nodes if n.op == "parameter")

    @staticmethod
    def _scalar(x):
        if type(x) not in (int, float) or not math.isfinite(x):
            raise ValueError("expected finite real scalar")
        return float(x)

    def evaluate(self, inputs, parameters):
        if set(inputs) != self.inputs or set(parameters) != self.parameters:
            raise ValueError("binding names do not match graph")
        v = {}
        for n in self.nodes:
            if n.op in ("input", "parameter"):
                x = (inputs if n.op == "input" else parameters)[n.name]
            elif n.op == "add":
                x = v[n.args[0]] + v[n.args[1]]
            elif n.op == "mul":
                x = v[n.args[0]] * v[n.args[1]]
            else:
                z = v[n.args[0]]
                e = math.exp(-abs(z))
                x = 1 / (1 + e) if z >= 0 else e / (1 + e)
            v[n.name] = self._scalar(x)
        return v

    def differentiate(self, inputs, parameters):
        """Return output and derivatives with respect to all bound leaves."""
        v = self.evaluate(inputs, parameters)
        g = dict.fromkeys(v, 0.0)
        g[self.output] = 1.0
        for n in reversed(self.nodes):
            if n.op == "add":
                terms = ((a, g[n.name]) for a in n.args)
            elif n.op == "mul":
                a, b = n.args
                terms = ((a, g[n.name] * v[b]), (b, g[n.name] * v[a]))
            elif n.op == "sigmoid":
                y = v[n.name]
                terms = ((n.args[0], g[n.name] * y * (1 - y)),)
            else:
                continue
            for a, delta in terms:
                g[a] = self._scalar(g[a] + delta)
        return v[self.output], {n.name: g[n.name] for n in self.nodes if n.op in ("input", "parameter")}
