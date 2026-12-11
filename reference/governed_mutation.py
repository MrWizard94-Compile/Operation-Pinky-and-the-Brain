"""Governed architectural mutation for admitted heterogeneous graphs.

Edits are candidate data. Validation precedes evaluation. Propose, validate,
select scoring, held-out scoring and publish are separate authority stages.
No unrestricted self-modification, shell, network or THCE privilege.
"""
from __future__ import annotations

from dataclasses import dataclass

from heterogeneous_graph import (
    ADMITTED_KINDS,
    FORBIDDEN_PREFIXES,
    HeterogeneousGraph,
    HeteroNode,
    composition_template,
)


ALLOWED_OPS = frozenset({"set_config", "replace_kind", "set_output"})
MAX_EDITS = 3
MAX_NODES = 16
STAGES = ("propose", "validate", "score_select", "score_held_out", "publish")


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


def apply_edits(nodes, output, edits):
    """Apply declarative edits. Does not enforce admission; caller validates."""
    if type(edits) is not tuple:
        raise ValueError("edits")
    if len(edits) > MAX_EDITS:
        raise ValueError("edit budget exceeded")
    current = list(nodes)
    current_output = output
    for edit in edits:
        if type(edit) is not Edit or edit.op not in ALLOWED_OPS:
            raise ValueError(f"unknown edit op: {getattr(edit, 'op', edit)}")
        if edit.op == "set_config":
            if len(edit.payload) != 2:
                raise ValueError("set_config payload")
            key, value = edit.payload
            found = False
            for i, node in enumerate(current):
                if node.name != edit.target:
                    continue
                cfg = dict(node.config)
                cfg[key] = value
                current[i] = HeteroNode(
                    node.name, node.kind, node.args, tuple(sorted(cfg.items())))
                found = True
                break
            if not found:
                raise ValueError(f"missing target {edit.target}")
        elif edit.op == "replace_kind":
            if len(edit.payload) != 1:
                raise ValueError("replace_kind payload")
            new_kind = edit.payload[0]
            found = False
            for i, node in enumerate(current):
                if node.name != edit.target:
                    continue
                current[i] = HeteroNode(node.name, new_kind, node.args, node.config)
                found = True
                break
            if not found:
                raise ValueError(f"missing target {edit.target}")
        elif edit.op == "set_output":
            if edit.payload:
                raise ValueError("set_output payload")
            current_output = edit.target
        else:
            raise ValueError(f"unhandled op {edit.op}")
    if len(current) > MAX_NODES:
        raise ValueError("node budget exceeded")
    return tuple(current), current_output


def validate_candidate(candidate, parent_nodes=None, parent_output=None):
    """Validate a mutation candidate without executing mechanism I/O."""
    if type(candidate) is not MutationCandidate or not candidate.name:
        return ValidationResult(False, "invalid candidate", None, None, None)
    if parent_nodes is None or parent_output is None:
        parent_nodes, parent_output = parent_graph()
    if len(candidate.edits) > MAX_EDITS:
        return ValidationResult(False, "edit budget exceeded", None, None, None)
    for edit in candidate.edits:
        if type(edit) is not Edit or edit.op not in ALLOWED_OPS:
            return ValidationResult(False, f"unknown edit op: {edit}", None, None, None)
        if edit.op == "replace_kind":
            kind = edit.payload[0] if edit.payload else ""
            if any(str(kind).startswith(p) for p in FORBIDDEN_PREFIXES):
                return ValidationResult(False, f"forbidden kind: {kind}", None, None, None)
            if kind not in ADMITTED_KINDS:
                return ValidationResult(False, f"kind not admitted: {kind}", None, None, None)
    try:
        nodes, output = apply_edits(parent_nodes, parent_output, candidate.edits)
        graph = HeterogeneousGraph(nodes, output)
    except ValueError as exc:
        return ValidationResult(False, str(exc), None, None, None)
    return ValidationResult(True, "ok", nodes, output, graph)


class MutationGovernor:
    """Enforces propose→validate→score_select→score_held_out→publish."""

    def __init__(self, parent_nodes=None, parent_output=None):
        if parent_nodes is None or parent_output is None:
            parent_nodes, parent_output = parent_graph()
        self.parent_nodes = parent_nodes
        self.parent_output = parent_output
        self._states = {}

    def propose(self, candidate):
        if type(candidate) is not MutationCandidate:
            raise ValueError("candidate")
        state = AuthorityState(
            stage="propose",
            candidate=candidate.name,
            validated=False,
            select=None,
            held_out=None,
            published=False,
            refusals=(),
        )
        self._states[candidate.name] = (candidate, state)
        return state

    def validate(self, name):
        candidate, state = self._require(name, "propose")
        result = validate_candidate(candidate, self.parent_nodes, self.parent_output)
        if not result.ok:
            refused = AuthorityState(
                stage="propose",
                candidate=name,
                validated=False,
                select=None,
                held_out=None,
                published=False,
                refusals=state.refusals + (result.reason,),
            )
            self._states[name] = (candidate, refused)
            return result, refused
        advanced = AuthorityState(
            stage="validate",
            candidate=name,
            validated=True,
            select=None,
            held_out=None,
            published=False,
            refusals=state.refusals,
        )
        self._states[name] = (candidate, advanced)
        return result, advanced

    def score_select(self, name, score):
        candidate, state = self._require(name, "validate")
        if type(score) is not ScoreCard:
            raise ValueError("score")
        advanced = AuthorityState(
            stage="score_select",
            candidate=name,
            validated=True,
            select=score,
            held_out=None,
            published=False,
            refusals=state.refusals,
        )
        self._states[name] = (candidate, advanced)
        return advanced

    def score_held_out(self, name, score):
        candidate, state = self._require(name, "score_select")
        if type(score) is not ScoreCard:
            raise ValueError("score")
        advanced = AuthorityState(
            stage="score_held_out",
            candidate=name,
            validated=True,
            select=state.select,
            held_out=score,
            published=False,
            refusals=state.refusals,
        )
        self._states[name] = (candidate, advanced)
        return advanced

    def publish(self, name):
        candidate, state = self._require(name, "score_held_out")
        if not state.select or not state.select.exact:
            raise ValueError("publish requires exact select score")
        if not state.held_out or not state.held_out.exact:
            raise ValueError("publish requires exact held-out score")
        advanced = AuthorityState(
            stage="publish",
            candidate=name,
            validated=True,
            select=state.select,
            held_out=state.held_out,
            published=True,
            refusals=state.refusals,
        )
        self._states[name] = (candidate, advanced)
        return advanced

    def state(self, name):
        return self._states[name][1]

    def validated_graph(self, name):
        candidate, state = self._states[name]
        if not state.validated:
            raise ValueError("not validated")
        result = validate_candidate(candidate, self.parent_nodes, self.parent_output)
        if not result.ok or result.graph is None:
            raise ValueError(result.reason)
        return result.graph

    def _require(self, name, expected_stage):
        if name not in self._states:
            raise ValueError("unknown candidate")
        candidate, state = self._states[name]
        if state.stage != expected_stage:
            raise ValueError(
                f"authority: expected stage {expected_stage}, have {state.stage}")
        return candidate, state


def score_graph(graph, cases, bind_case):
    """Score a validated graph on a finite case list. bind_case(case)->bindings."""
    mismatches = []
    correct = 0
    for case in cases:
        label = case[0]
        expected = case[-1]
        bindings = bind_case(case)
        result = graph.evaluate(bindings)
        if result.eligible == expected:
            correct += 1
        else:
            mismatches.append(label)
    return ScoreCard(len(cases), correct, tuple(mismatches))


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
