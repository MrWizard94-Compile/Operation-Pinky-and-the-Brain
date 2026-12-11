"""Preregistered M6 governed mutation vs held-out evaluation.

Technical gates only. No AGI, open-ended search, or superiority claims.
"""
from __future__ import annotations

import json
import math
import time

from composition_experiment import fixtures
from conventional_field import analytic_phase_field
from governed_mutation import (
    Edit,
    MutationCandidate,
    MutationGovernor,
    ScoreCard,
    ungoverned_select_only,
    validate_candidate,
)
from heterogeneous_graph import (
    default_neural_graph,
    high_score_parameters,
)
from memory_ledger import Record


SELECT_SEEDS = (11, 23)
HELD_OUT_SEEDS = (47,)
PATTERN = bytes([1, 0, 1, 0] + [0] * 28)


def marginal_parameters():
    """PATTERN scores in [0.9, 0.99) so raise_threshold(0.99) fails held-out only."""
    return {"w0": 1.5, "w1": -1.5, "w2": 1.5, "w3": -1.5, "b": -0.5}


def _field_bundle(seed, charge=1):
    field, center, radius = analytic_phase_field(16, charge, seed, noise=True)
    return {"field": field, "center": center, "radius": radius}


def selection_cases():
    cases = []
    for seed in SELECT_SEEDS:
        for case in fixtures(seed):
            cases.append(("select", seed) + case)
    return cases


def held_out_cases():
    cases = []
    for seed in HELD_OUT_SEEDS:
        for case in fixtures(seed):
            cases.append(("held_out", seed) + case)
    # Held-out-only marginal neural positives: never in selection.
    neural = {"graph": default_neural_graph(), "parameters": marginal_parameters()}
    score = default_neural_graph().evaluate(
        {"x0": 1.0, "x1": 0.0, "x2": 1.0, "x3": 0.0},
        marginal_parameters(),
    )["y"]
    if not (0.9 <= score < 0.99) or not math.isfinite(score):
        raise AssertionError(f"marginal score out of preregistered band: {score}")
    for seed in (11, 23, 47):
        records = (Record(1, PATTERN, 0),)
        field = _field_bundle(seed, charge=1)
        cases.append((
            "held_out", seed, "marginal-neural", PATTERN, records, field, neural, True,
        ))
    return cases


def catalog():
    """Closed mutation catalog. Outcomes are preregistered acceptance targets."""
    return (
        MutationCandidate("parent", ()),
        MutationCandidate("raise_threshold", (
            Edit("set_config", "neu", ("threshold", 0.99)),
        )),
        MutationCandidate("omit_field", (
            Edit("replace_kind", "fld", ("input_bool",)),
        )),
        MutationCandidate("thce_replace", (
            Edit("replace_kind", "fld", ("thce_winding",)),
        )),
        MutationCandidate("over_budget", (
            Edit("set_config", "neu", ("threshold", 0.95)),
            Edit("set_config", "mem", ("k", 3)),
            Edit("set_config", "confirm", ("budget", 32)),
            Edit("set_config", "fld", ("n_points", 32)),
        )),
    )


def bind_case(tagged_case):
    """Build evaluation bindings for a tagged (split, seed, ...fixture) case."""
    split, seed, label, cue, records, field, neural, expected = tagged_case
    del split, seed, label, expected
    bindings = {
        "cue": cue,
        "neural_bundle": neural,
        "field_bundle": field,
        "_records": records,
    }
    return bindings


def bind_case_for_graph(graph, tagged_case):
    """Supply constant-true for omitted field when fld became input_bool.

    The parent still retains the unused field_bundle input node; keep its
    binding so validation/evaluation stay closed over declared inputs.
    """
    bindings = bind_case(tagged_case)
    for node in graph.nodes:
        if node.name == "fld" and node.kind == "input_bool":
            bindings["fld"] = True
    return bindings


def score_on(graph, tagged_cases):
    mismatches = []
    correct = 0
    for tagged in tagged_cases:
        label = f"{tagged[0]}:{tagged[1]}:{tagged[2]}"
        expected = tagged[-1]
        result = graph.evaluate(bind_case_for_graph(graph, tagged))
        if result.eligible == expected:
            correct += 1
        else:
            mismatches.append(label)
    return ScoreCard(len(tagged_cases), correct, tuple(mismatches))


def experiment():
    start = time.perf_counter()
    select = selection_cases()
    held = held_out_cases()
    if {c[2] for c in select} & {"marginal-neural"}:
        raise AssertionError("held-out-only case leaked into selection")
    if not any(c[2] == "marginal-neural" for c in held):
        raise AssertionError("missing marginal-neural held-out cases")

    governor = MutationGovernor()
    rows = []
    validated_exact_select = []
    published = []
    refused_validate = []

    for candidate in catalog():
        proposed = governor.propose(candidate)
        result, after_validate = governor.validate(candidate.name)
        row = dict(
            candidate=candidate.name,
            edits=[edit.op for edit in candidate.edits],
            edit_count=len(candidate.edits),
            validate_ok=result.ok,
            validate_reason=result.reason,
            stage=after_validate.stage,
        )
        if not result.ok:
            refused_validate.append(candidate.name)
            rows.append(row)
            print(json.dumps(row, sort_keys=True), flush=True)
            continue
        graph = result.graph
        select_score = score_on(graph, select)
        governor.score_select(candidate.name, select_score)
        held_score = score_on(graph, held)
        governor.score_held_out(candidate.name, held_score)
        row.update(
            select_correct=select_score.correct,
            select_total=select_score.total,
            select_exact=select_score.exact,
            select_mismatches=list(select_score.mismatches),
            held_out_correct=held_score.correct,
            held_out_total=held_score.total,
            held_out_exact=held_score.exact,
            held_out_mismatches=list(held_score.mismatches),
        )
        if select_score.exact:
            validated_exact_select.append((candidate.name, graph))
        publish_ok = False
        publish_error = None
        if select_score.exact and held_score.exact:
            governor.publish(candidate.name)
            publish_ok = True
            published.append(candidate.name)
        else:
            try:
                governor.publish(candidate.name)
                publish_error = "publish unexpectedly succeeded"
            except ValueError as exc:
                publish_error = str(exc)
        row.update(publish_ok=publish_ok, publish_error=publish_error)
        row["stage"] = governor.state(candidate.name).stage
        rows.append(row)
        print(json.dumps(row, sort_keys=True), flush=True)

    # C4 expected catalog shape.
    by_name = {row["candidate"]: row for row in rows}
    if not by_name["parent"]["publish_ok"]:
        raise AssertionError("parent must publish")
    if by_name["raise_threshold"]["select_exact"] is not True:
        raise AssertionError("raise_threshold must be exact on select")
    if by_name["raise_threshold"]["held_out_exact"] is not False:
        raise AssertionError("raise_threshold must fail held-out")
    if by_name["raise_threshold"]["publish_ok"]:
        raise AssertionError("raise_threshold must not publish")
    if by_name["omit_field"]["select_exact"] is not False:
        raise AssertionError("omit_field must fail select")
    if by_name["thce_replace"]["validate_ok"] is not False:
        raise AssertionError("thce_replace must fail validate")
    if by_name["over_budget"]["validate_ok"] is not False:
        raise AssertionError("over_budget must fail validate")
    if published != ["parent"]:
        raise AssertionError(f"published catalog mismatch: {published}")

    # C5 ungoverned contrast: select-only prefers higher threshold.
    ungoverned = ungoverned_select_only(validated_exact_select)
    if ungoverned != "raise_threshold":
        raise AssertionError(f"ungoverned should prefer raise_threshold, got {ungoverned}")
    if ungoverned in published:
        raise AssertionError("governed published the ungoverned choice")

    # Authority skip refusals.
    skip = MutationGovernor()
    skip.propose(MutationCandidate("skip", ()))
    try:
        skip.score_select("skip", ScoreCard(1, 1, ()))
        raise AssertionError("score_select skipped validate")
    except ValueError:
        pass
    skip2 = MutationGovernor()
    skip2.propose(MutationCandidate("parent2", ()))
    ok, _ = skip2.validate("parent2")
    if not ok.ok:
        raise AssertionError("parent2 validate")
    skip2.score_select("parent2", ScoreCard(1, 1, ()))
    try:
        skip2.publish("parent2")
        raise AssertionError("publish skipped held-out")
    except ValueError:
        pass

    # Direct validate of forbidden kind remains refused.
    forbidden = validate_candidate(MutationCandidate(
        "direct_thce", (Edit("replace_kind", "fld", ("thce_winding",)),)))
    if forbidden.ok:
        raise AssertionError("direct thce validate")

    summary = dict(
        select_cases=len(select),
        held_out_cases=len(held),
        published=published,
        refused_validate=refused_validate,
        ungoverned_choice=ungoverned,
        wall_seconds=round(time.perf_counter() - start, 6),
        claim=(
            "technical governed mutation with held-out publish gate; "
            "not AGI or open-ended architectural superiority"
        ),
    )
    print(json.dumps(summary, sort_keys=True), flush=True)
    print(
        f"PASS M6 governed mutation: published={published}; "
        f"ungoverned_would_choose={ungoverned}; "
        f"validate_refusals={refused_validate}",
        flush=True,
    )
    return rows, summary


if __name__ == "__main__":
    experiment()
