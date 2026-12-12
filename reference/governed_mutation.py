"""Governed architectural mutation for admitted heterogeneous graphs.

Edits are candidate data. Validation precedes evaluation. Propose, validate,
select scoring, held-out scoring and publish are separate authority stages.
No unrestricted self-modification, shell, network or THCE privilege.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from conventional_field import MAX_POINTS, MIN_POINTS
from heterogeneous_graph import (
    ADMITTED_KINDS,
    FORBIDDEN_PREFIXES,
    HeterogeneousGraph,
    INPUT_PORTS,
    HeteroNode,
    composition_template,
)
from memory_ledger import DIMENSION, MAX_K
from symbolic_reasoning import MAX_ASSIGNMENTS


ALLOWED_OPS = frozenset({"set_config", "replace_kind", "set_output"})
MAX_EDITS = 3
MAX_NODES = 16
INTEGER_CONFIG = {
    "memory_admit": {
        "k": (1, MAX_K),
        "max_errors": (0, DIMENSION),
        "require_value": (-(2**31), 2**31 - 1),
    },
    "field_admit": {"n_points": (MIN_POINTS, MAX_POINTS)},
    "cnf": {"budget": (1, MAX_ASSIGNMENTS)},
}


@dataclass(frozen=True)
class Edit:
    op: str
    target: str
    payload: tuple = ()


@dataclass(frozen=True)
class MutationCandidate:
    name: str
    edits: tuple[Edit, ...]


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    reason: str
    nodes: tuple[HeteroNode, ...] | None
    output: str | None
    graph: HeterogeneousGraph | None


@dataclass(frozen=True)
class ScoreCard:
    total: int
    correct: int
    mismatches: tuple[str, ...]

    @property
    def exact(self):
        return self.total > 0 and self.correct == self.total


@dataclass(frozen=True)
class AuthorityState:
    stage: str
    candidate: str
    validated: bool
    select: ScoreCard | None
    held_out: ScoreCard | None
    published: bool
    refusals: tuple[str, ...]


def parent_graph():
    """Frozen M5 composition parent."""
    graph = composition_template()
    return graph.nodes, graph.output


def _validate_config(kind, key, value):
    """Validate configuration before it reaches an operator."""
    bounds = INTEGER_CONFIG.get(kind, {}).get(key)
    if bounds is not None:
        if type(value) is int and bounds[0] <= value <= bounds[1]:
            return
    elif kind == "neural_score" and key == "threshold":
        if type(value) in (int, float) and 0 <= value <= 1:
            return
    elif kind == "field_admit":
        if key == "direction" and type(value) is str and value in ("CW", "CCW"):
            return
        if key == "expected_sign" and (value is None or type(value) is int and value in (-1, 1)):
            return
    raise ValueError(f"invalid configuration for {kind}: {key}")


def apply_edits(nodes, output, edits):
    """Apply bounded declarative edits to a trusted parent definition."""
    if type(edits) is not tuple:
        raise ValueError("edits must be a tuple")
    if len(edits) > MAX_EDITS:
        raise ValueError("edit budget exceeded")
    if len(nodes) > MAX_NODES:
        raise ValueError("node budget exceeded")
    current = {node.name: node for node in nodes}
    for edit in edits:
        if type(edit) is not Edit or type(edit.op) is not str or edit.op not in ALLOWED_OPS:
            raise ValueError("unknown edit op")
        if type(edit.target) is not str or edit.target not in current:
            raise ValueError("missing edit target")
        payload_size = {"set_config": 2, "replace_kind": 1, "set_output": 0}[edit.op]
        if type(edit.payload) is not tuple or len(edit.payload) != payload_size:
            raise ValueError(f"{edit.op} payload")
        node = current[edit.target]
        if edit.op == "set_config":
            key, value = edit.payload
            if type(key) is not str:
                raise ValueError("config key must be text")
            _validate_config(node.kind, key, value)
            config = dict(node.config)
            config[key] = value
            current[edit.target] = replace(node, config=tuple(sorted(config.items())))
        elif edit.op == "replace_kind":
            kind = edit.payload[0]
            if type(kind) is not str:
                raise ValueError("kind must be text")
            if kind.startswith(FORBIDDEN_PREFIXES):
                raise ValueError(f"forbidden kind: {kind}")
            if kind not in ADMITTED_KINDS:
                raise ValueError(f"kind not admitted: {kind}")
            if kind != node.kind:
                args = () if kind in INPUT_PORTS else node.args
                current[edit.target] = HeteroNode(node.name, kind, args)
        else:
            output = edit.target
    return tuple(current.values()), output


def validate_candidate(candidate, parent_nodes=None, parent_output=None):
    """Validate a mutation candidate without evaluating graph operators."""
    if (type(candidate) is not MutationCandidate or type(candidate.name) is not str
            or not candidate.name):
        return ValidationResult(False, "invalid candidate", None, None, None)
    if parent_nodes is None or parent_output is None:
        parent_nodes, parent_output = parent_graph()
    try:
        nodes, output = apply_edits(parent_nodes, parent_output, candidate.edits)
        graph = HeterogeneousGraph(nodes, output)
    except ValueError as exc:
        return ValidationResult(False, str(exc), None, None, None)
    return ValidationResult(True, "ok", nodes, output, graph)


class MutationGovernor:
    """Authorize publication using evaluators selected by the trusted host."""

    def __init__(self, evaluate_select, evaluate_held_out, parent_nodes=None, parent_output=None,
                 *, validate=None, restore=HeterogeneousGraph):
        if parent_nodes is None or parent_output is None:
            parent_nodes, parent_output = parent_graph()
        self._parent_nodes = parent_nodes
        self._parent_output = parent_output
        self._validate = validate or validate_candidate
        self._restore = restore
        self._evaluate_select = evaluate_select
        self._evaluate_held_out = evaluate_held_out
        self._candidates = {}
        self._states = {}
        self._validated = {}

    def propose(self, candidate):
        if (type(candidate) is not MutationCandidate or type(candidate.name) is not str
                or not candidate.name):
            raise ValueError("invalid candidate")
        if candidate.name in self._states:
            raise ValueError("candidate name already proposed")
        state = AuthorityState("propose", candidate.name, False, None, None, False, ())
        self._candidates[candidate.name] = candidate
        self._states[candidate.name] = state
        return state

    def validate(self, name):
        state = self._require(name, "propose")
        result = self._validate(
            self._candidates[name], self._parent_nodes, self._parent_output,
        )
        if result.ok:
            self._validated[name] = (result.nodes, result.output)
            state = replace(state, stage="validate", validated=True)
        else:
            state = replace(state, refusals=state.refusals + (result.reason,))
        self._states[name] = state
        return result, state

    def score_select(self, name):
        state = self._require(name, "validate")
        score = self._evaluate_select(self.validated_graph(name))
        self._states[name] = replace(state, stage="score_select", select=score)
        return self._states[name]

    def score_held_out(self, name):
        state = self._require(name, "score_select")
        score = self._evaluate_held_out(self.validated_graph(name))
        self._states[name] = replace(state, stage="score_held_out", held_out=score)
        return self._states[name]

    def publish(self, name):
        state = self._require(name, "score_held_out")
        if not state.select.exact:
            raise ValueError("publish requires exact select score")
        if not state.held_out.exact:
            raise ValueError("publish requires exact held-out score")
        self._states[name] = replace(state, stage="publish", published=True)
        return self._states[name]

    def published_graph(self, name):
        self._require(name, "publish")
        return self.validated_graph(name)

    def state(self, name):
        return self._states[name]

    def validated_graph(self, name):
        if name not in self._validated:
            raise ValueError("not validated")
        return self._restore(*self._validated[name])

    def _require(self, name, expected_stage):
        state = self._states.get(name)
        if state is None:
            raise ValueError("unknown candidate")
        if state.stage != expected_stage:
            raise ValueError(
                f"authority: expected stage {expected_stage}, have {state.stage}")
        return state


def ungoverned_select_only(candidates_exact_on_select, prefer_higher_threshold=True):
    """Contrast policy: promote from select-exact set without held-out.

    When prefer_higher_threshold is set, chooses the candidate whose neu
    threshold config is highest among select-exact survivors. This is the
    intentional overfitting trap for raise_threshold vs parent.
    """
    if not candidates_exact_on_select:
        raise ValueError("empty")
    if not prefer_higher_threshold:
        return candidates_exact_on_select[0][0]
    best_name = None
    best_threshold = float("-inf")
    for name, graph in candidates_exact_on_select:
        threshold = 0.9
        for node in graph.nodes:
            if node.name == "neu" and node.kind == "neural_score":
                threshold = float(dict(node.config).get("threshold", 0.9))
        if threshold > best_threshold:
            best_threshold = threshold
            best_name = name
    return best_name
