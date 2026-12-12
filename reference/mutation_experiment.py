"""Preregistered M6 governed mutation vs held-out evaluation.

Technical gates only. No AGI, open-ended search, or superiority claims.
"""
from __future__ import annotations

import json
import math
import time
from functools import partial

from composition_experiment import case_bindings, fixtures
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


def bind_case_for_graph(graph, tagged_case):
    """Supply constant-true for omitted field when fld became input_bool.

    The parent still retains the unused field_bundle input node; keep its
    binding so validation/evaluation stay closed over declared inputs.
    """
    bindings = case_bindings(tagged_case[2:])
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


def fixture_governor(select, held_out):
    """Bind the independent M6 fixture splits to their host scoring stages."""
    return MutationGovernor(
        partial(score_on, tagged_cases=select),
        partial(score_on, tagged_cases=held_out),
    )


def experiment():
    start = time.perf_counter()
    select = selection_cases()
    held = held_out_cases()
    if {c[2] for c in select} & {"marginal-neural"}:
        raise AssertionError("held-out-only case leaked into selection")
    if not any(c[2] == "marginal-neural" for c in held):
        raise AssertionError("missing marginal-neural held-out cases")

    governor = fixture_governor(select, held)
    rows = []
    validated_exact_select = []
    published = []
    refused_validate = []

    for candidate in catalog():
        governor.propose(candidate)
        result, after_validate = governor.validate(candidate.name)
        row = dict(
            candidate=candidate.name,
            edits=[edit.op for edit in candidate.edits],
            edit_count=len(candidate.edits),
            validate_ok=result.ok,
            validate_reason=result.reason,
            stage=after_validate.stage,
        )
        rows.append(row)
        if not result.ok:
            refused_validate.append(candidate.name)
            continue
        select_score = governor.score_select(candidate.name).select
        row.update(
            select_correct=select_score.correct,
            select_total=select_score.total,
            select_exact=select_score.exact,
            select_mismatches=list(select_score.mismatches),
        )
        if select_score.exact:
            validated_exact_select.append((candidate.name, governor.validated_graph(candidate.name)))

    # Make the select-only contrast decision before any held-out scoring.
    ungoverned = ungoverned_select_only(validated_exact_select)
    for row in rows:
        name = row["candidate"]
        if row["validate_ok"]:
            held_score = governor.score_held_out(name).held_out
            try:
                state = governor.publish(name)
            except ValueError as exc:
                row.update(publish_ok=False, publish_error=str(exc))
            else:
                row.update(publish_ok=state.published, publish_error=None)
                published.append(name)
            row.update(
                held_out_correct=held_score.correct,
                held_out_total=held_score.total,
                held_out_exact=held_score.exact,
                held_out_mismatches=list(held_score.mismatches),
                stage=governor.state(name).stage,
            )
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
    if ungoverned != "raise_threshold":
        raise AssertionError(f"ungoverned should prefer raise_threshold, got {ungoverned}")
    if ungoverned in published:
        raise AssertionError("governed published the ungoverned choice")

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
