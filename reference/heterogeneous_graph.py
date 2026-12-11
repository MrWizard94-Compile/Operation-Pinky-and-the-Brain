"""Typed heterogeneous composition of admitted M1–M4 mechanisms.

Kinds admitted in this milestone:
  memory_admit  — M2 exact unique cue admission (value must be 0)
  neural_score  — M1 scalar DAG score vs threshold
  field_admit   — conventional guarded winding (not THCE)
  horn          — M3 Horn closure; eligibility atom required
  cnf           — M3 CNF over explicit admission flags
  and           — Boolean conjunction of upstream bool ports

Rejected kinds include thce_* and any unknown operator. Composite subgraphs
expose the same bool/scalar ports as primitives. Host I/O owns durable memory;
this module never opens network or shell capabilities.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from conventional_field import FieldFeature, field_feature
from memory_ledger import choose
from reference_graph import Graph, Node
from symbolic_reasoning import CNF, Horn, infer, solve


ADMITTED_KINDS = frozenset({
    "input_bool", "input_bytes", "input_field", "input_graph",
    "memory_admit", "neural_score", "field_admit", "horn", "cnf", "and",
})
FORBIDDEN_PREFIXES = ("thce",)


@dataclass(frozen=True)
class HeteroNode:
    name: str
    kind: str
    args: tuple[str, ...] = ()
    config: tuple[tuple[str, object], ...] = ()


@dataclass(frozen=True)
class PortValue:
    name: str
    kind: str
    value: object


@dataclass(frozen=True)
class CompositionResult:
    ports: dict[str, PortValue]
    eligible: bool
    refused: tuple[str, ...]
    trace: tuple[str, ...]


def _cfg(node):
    return dict(node.config)


def _require_bool(port, name):
    if port.kind != "bool" or type(port.value) is not bool:
        raise ValueError(f"{name}: expected bool port")
    return port.value


class HeterogeneousGraph:
    """Ordered typed DAG. Nodes may only consume earlier ports."""

    def __init__(self, nodes, output):
        if type(nodes) is not tuple or not nodes:
            raise ValueError("nodes")
        if type(output) is not str or not output:
            raise ValueError("output")
        seen = set()
        for node in nodes:
            if type(node) is not HeteroNode or not node.name or node.name in seen:
                raise ValueError("invalid or duplicate node")
            if node.kind not in ADMITTED_KINDS:
                raise ValueError(f"kind not admitted: {node.kind}")
            if any(node.kind.startswith(p) for p in FORBIDDEN_PREFIXES):
                raise ValueError(f"forbidden kind: {node.kind}")
            if any(arg not in seen for arg in node.args):
                raise ValueError("dependency must precede consumer")
            seen.add(node.name)
        if output not in seen:
            raise ValueError("unknown output")
        self.nodes = nodes
        self.output = output

    def evaluate(self, bindings):
        """Evaluate with closed bindings keyed by input node name."""
        if type(bindings) is not dict:
            raise ValueError("bindings")
        ports = {}
        refused = []
        trace = []
        for node in self.nodes:
            cfg = _cfg(node)
            if node.kind == "input_bool":
                if node.name not in bindings or type(bindings[node.name]) is not bool:
                    raise ValueError(f"missing bool input {node.name}")
                ports[node.name] = PortValue(node.name, "bool", bindings[node.name])
                trace.append(f"{node.name}:input_bool")
            elif node.kind == "input_bytes":
                value = bindings.get(node.name)
                if type(value) is not bytes:
                    raise ValueError(f"missing bytes input {node.name}")
                ports[node.name] = PortValue(node.name, "bytes", value)
                trace.append(f"{node.name}:input_bytes")
            elif node.kind == "input_field":
                value = bindings.get(node.name)
                if type(value) is not dict or not {"field", "center", "radius"} <= set(value):
                    raise ValueError(f"missing field input {node.name}")
                ports[node.name] = PortValue(node.name, "field", value)
                trace.append(f"{node.name}:input_field")
            elif node.kind == "input_graph":
                value = bindings.get(node.name)
                if type(value) is not dict or "graph" not in value or "parameters" not in value:
                    raise ValueError(f"missing graph input {node.name}")
                if type(value["graph"]) is not Graph:
                    raise ValueError("neural graph binding")
                ports[node.name] = PortValue(node.name, "graph", value)
                trace.append(f"{node.name}:input_graph")
            elif node.kind == "memory_admit":
                records = bindings.get("_records")
                if type(records) is not tuple:
                    raise ValueError("memory records binding")
                cue = ports[node.args[0]].value
                k = int(cfg.get("k", 2))
                max_errors = int(cfg.get("max_errors", 0))
                require_value = int(cfg.get("require_value", 0))
                ranked = choose(records, cue, k, max_errors)
                hits = tuple(ranked["hits"])
                # Exact unique full-key hit only; partial/ambiguous never become truth.
                admitted = (
                    cue.count(2) == 0
                    and len(hits) == 1
                    and hits[0].distance == 0
                    and hits[0].value == require_value
                )
                if not admitted:
                    refused.append(node.name)
                ports[node.name] = PortValue(
                    node.name, "bool", admitted)
                ports[node.name + ".hits"] = PortValue(
                    node.name + ".hits", "hits", hits)
                trace.append(f"{node.name}:memory_admit={admitted}")
            elif node.kind == "neural_score":
                graph_port = ports[node.args[0]]
                cue = ports[node.args[1]].value
                bundle = graph_port.value
                graph = bundle["graph"]
                parameters = bundle["parameters"]
                input_names = sorted(graph.inputs)
                if len(input_names) > len(cue):
                    raise ValueError("cue shorter than neural inputs")
                inputs = {name: float(cue[i]) for i, name in enumerate(input_names)}
                values = graph.evaluate(inputs, parameters)
                score = values[graph.output]
                threshold = float(cfg.get("threshold", 0.9))
                if not math.isfinite(score) or not math.isfinite(threshold):
                    raise ValueError("nonfinite neural score/threshold")
                admitted = score >= threshold
                if not admitted:
                    refused.append(node.name)
                ports[node.name] = PortValue(node.name, "bool", admitted)
                ports[node.name + ".score"] = PortValue(
                    node.name + ".score", "scalar", float(score))
                trace.append(f"{node.name}:neural_score={score:.6f}>={threshold}=>{admitted}")
            elif node.kind == "field_admit":
                field_port = ports[node.args[0]].value
                expected = cfg.get("expected_sign")
                feature = field_feature(
                    field_port["field"],
                    field_port["center"],
                    field_port["radius"],
                    direction=str(cfg.get("direction", "CCW")),
                    n_points=int(cfg.get("n_points", 64)),
                    expected_sign=None if expected is None else int(expected),
                )
                if type(feature) is not FieldFeature:
                    raise ValueError("field feature")
                if not feature.admitted:
                    refused.append(node.name)
                ports[node.name] = PortValue(node.name, "bool", feature.admitted)
                ports[node.name + ".feature"] = PortValue(
                    node.name + ".feature", "field_feature", feature)
                trace.append(f"{node.name}:field_admit={feature.admitted}:{feature.reason}")
            elif node.kind == "and":
                flags = [_require_bool(ports[arg], arg) for arg in node.args]
                value = all(flags)
                if not value:
                    refused.append(node.name)
                ports[node.name] = PortValue(node.name, "bool", value)
                trace.append(f"{node.name}:and={value}")
            elif node.kind == "horn":
                flags = [_require_bool(ports[arg], arg) for arg in node.args]
                n = len(flags)
                facts = tuple(i for i, flag in enumerate(flags) if flag)
                # Chain: each consecutive pair derives the next atom; final atom = n.
                rules = tuple(
                    ((i, i + 1), i + 2) if i + 1 < n else ((i,), i + 1)
                    for i in range(0, n, 2)
                )
                # Explicit closed rule set for three admission ports → eligibility atom 3.
                if n == 3:
                    rules = (((0, 1), 3), ((2, 3), 4))
                    problem = Horn(5, facts, rules)
                    target = 4
                else:
                    raise ValueError("horn arity for this composition must be 3")
                result = infer(problem)
                eligible = target in result.known
                if not eligible:
                    refused.append(node.name)
                ports[node.name] = PortValue(node.name, "bool", eligible)
                ports[node.name + ".known"] = PortValue(
                    node.name + ".known", "atoms", result.known)
                ports[node.name + ".steps"] = PortValue(
                    node.name + ".steps", "proof", result.steps)
                trace.append(f"{node.name}:horn={eligible}")
            elif node.kind == "cnf":
                flags = [_require_bool(ports[arg], arg) for arg in node.args]
                # Require every admission flag true via unit clauses.
                clauses = tuple((i if flag else -i,) for i, flag in enumerate(flags, 1))
                clauses = clauses + tuple((i,) for i in range(1, len(flags) + 1))
                budget = int(cfg.get("budget", 1 << len(flags)))
                problem = CNF(len(flags), clauses, budget)
                decision = solve(problem)
                admitted = decision.status == "SAT"
                if not admitted:
                    refused.append(node.name)
                ports[node.name] = PortValue(node.name, "bool", admitted)
                ports[node.name + ".status"] = PortValue(
                    node.name + ".status", "cnf_status", decision.status)
                trace.append(f"{node.name}:cnf={decision.status}")
            else:
                raise ValueError(f"unhandled kind {node.kind}")
        out = ports[self.output]
        if out.kind != "bool" or type(out.value) is not bool:
            raise ValueError("output must be bool")
        return CompositionResult(
            ports=ports,
            eligible=out.value,
            refused=tuple(refused),
            trace=tuple(trace),
        )


def default_neural_graph():
    """Fixed 4-input score DAG used by the composition fixtures."""
    nodes = (
        Node("x0", "input"), Node("x1", "input"), Node("x2", "input"), Node("x3", "input"),
        Node("w0", "parameter"), Node("w1", "parameter"), Node("w2", "parameter"), Node("w3", "parameter"),
        Node("b", "parameter"),
        Node("t0", "mul", ("x0", "w0")), Node("t1", "mul", ("x1", "w1")),
        Node("t2", "mul", ("x2", "w2")), Node("t3", "mul", ("x3", "w3")),
        Node("s01", "add", ("t0", "t1")), Node("s23", "add", ("t2", "t3")),
        Node("sumw", "add", ("s01", "s23")), Node("z", "add", ("sumw", "b")),
        Node("y", "sigmoid", ("z",)),
    )
    return Graph(nodes, "y")


def high_score_parameters():
    # With inputs near 1,0,1,0 this lands above 0.9; low pattern stays below.
    return {"w0": 3.0, "w1": -3.0, "w2": 3.0, "w3": -3.0, "b": -1.0}


def composition_template():
    """Canonical M5 hetero graph: memory ∧ neural ∧ field → Horn → CNF."""
    nodes = (
        HeteroNode("cue", "input_bytes"),
        HeteroNode("neural_bundle", "input_graph"),
        HeteroNode("field_bundle", "input_field"),
        HeteroNode("mem", "memory_admit", ("cue",), (("k", 2), ("max_errors", 0), ("require_value", 0))),
        HeteroNode("neu", "neural_score", ("neural_bundle", "cue"), (("threshold", 0.9),)),
        HeteroNode("fld", "field_admit", ("field_bundle",),
                  (("direction", "CCW"), ("n_points", 64), ("expected_sign", 1))),
        HeteroNode("gate", "horn", ("mem", "neu", "fld")),
        HeteroNode("confirm", "cnf", ("mem", "neu", "fld", "gate"), (("budget", 16),)),
    )
    return HeterogeneousGraph(nodes, "confirm")
