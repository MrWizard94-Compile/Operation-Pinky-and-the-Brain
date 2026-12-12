"""Preregistered M5 heterogeneous composition vs homogeneous baselines.

Technical gates only. Scientific superiority is not claimed from this finite table.
"""
from __future__ import annotations

import json
import time

from conventional_field import analytic_phase_field, zero_amplitude_field
from heterogeneous_graph import (
    HeterogeneousGraph,
    HeteroNode,
    composition_template,
    default_neural_graph,
    high_score_parameters,
)
from memory_ledger import Record


SEEDS = (11, 23, 47)
PATTERN = bytes([1, 0, 1, 0] + [0] * 28)  # high neural score under fixed params
LOW_PATTERN = bytes([0, 1, 0, 1] + [0] * 28)  # low neural score
PARTIAL = bytes([2] * 8 + list(PATTERN[8:]))
CORRUPT = bytes([0]) + PATTERN[1:]


def _field_bundle(seed, charge=1, width=16, noise=True):
    field, center, radius = analytic_phase_field(width, charge, seed, noise=noise)
    return {"field": field, "center": center, "radius": radius}


def _zero_field_bundle(width=16):
    field = zero_amplitude_field(width)
    center = ((width - 1) / 2, (width - 1) / 2)
    return {"field": field, "center": center, "radius": width / 4}


def fixtures(seed):
    """Finite labeled cases. expected=True only when all three mechanisms admit."""
    good_records = (Record(1, PATTERN, 0),)
    neural = {"graph": default_neural_graph(), "parameters": high_score_parameters()}
    good_field = _field_bundle(seed, charge=1)
    cases = [
        ("valid", PATTERN, good_records, good_field, neural, True),
        ("partial-cue", PARTIAL, good_records, good_field, neural, False),
        ("corrupt-cue", CORRUPT, good_records, good_field, neural, False),
        ("ambiguous-memory", PATTERN, (Record(1, PATTERN, 0), Record(2, PATTERN, 0)),
         good_field, neural, False),
        ("wrong-memory-value", PATTERN, (Record(1, PATTERN, 8),), good_field, neural, False),
        ("low-neural", LOW_PATTERN, (Record(1, LOW_PATTERN, 0),), good_field, neural, False),
        ("zero-field", PATTERN, good_records, _zero_field_bundle(), neural, False),
        ("wrong-charge", PATTERN, good_records, _field_bundle(seed + 100, charge=-1), neural, False),
    ]
    return cases


def case_bindings(case):
    _, cue, records, field, neural, _ = case
    return {
        "cue": cue,
        "neural_bundle": neural,
        "field_bundle": field,
        "_records": records,
    }


def run_hetero(case):
    label, *_, expected = case
    result = composition_template().evaluate(case_bindings(case))
    if result.eligible != expected:
        raise AssertionError(f"{label}: hetero eligible={result.eligible} expected={expected}")
    return result


def baseline_neural_only(case):
    label, cue, records, field, neural, expected = case
    graph = HeterogeneousGraph((
        HeteroNode("cue", "input_bytes"),
        HeteroNode("neural_bundle", "input_graph"),
        HeteroNode("neu", "neural_score", ("neural_bundle", "cue"), (("threshold", 0.9),)),
    ), "neu")
    return graph.evaluate({
        "cue": cue, "neural_bundle": neural, "_records": records,
    }).eligible


def baseline_memory_only(case):
    label, cue, records, field, neural, expected = case
    graph = HeterogeneousGraph((
        HeteroNode("cue", "input_bytes"),
        HeteroNode("mem", "memory_admit", ("cue",),
                  (("k", 2), ("max_errors", 0), ("require_value", 0))),
    ), "mem")
    return graph.evaluate({"cue": cue, "_records": records}).eligible


def baseline_field_only(case):
    label, cue, records, field, neural, expected = case
    graph = HeterogeneousGraph((
        HeteroNode("field_bundle", "input_field"),
        HeteroNode("fld", "field_admit", ("field_bundle",),
                  (("direction", "CCW"), ("n_points", 64), ("expected_sign", 1))),
    ), "fld")
    return graph.evaluate({"field_bundle": field, "_records": records}).eligible


def baseline_symbolic_only(case):
    """Homogeneous symbolic: assumes all three facts without consulting sources."""
    label, cue, records, field, neural, expected = case
    graph = HeterogeneousGraph((
        HeteroNode("a", "input_bool"),
        HeteroNode("b", "input_bool"),
        HeteroNode("c", "input_bool"),
        HeteroNode("gate", "horn", ("a", "b", "c")),
    ), "gate")
    # This baseline receives constant facts and does not consult the mechanisms.
    return graph.evaluate({"a": True, "b": True, "c": True, "_records": records}).eligible


BASELINES = {
    "neural_only": baseline_neural_only,
    "memory_only": baseline_memory_only,
    "field_only": baseline_field_only,
    "symbolic_only": baseline_symbolic_only,
}


def direct_conjunction_graph():
    parent = composition_template()
    inputs = parent.nodes[-2].args
    return HeterogeneousGraph(parent.nodes[:-2] + (HeteroNode("gate", "and", inputs),), "gate")


def experiment():
    start = time.perf_counter()
    rows = []
    baseline_mistakes = {name: 0 for name in BASELINES}
    control = direct_conjunction_graph()
    direct_correct = 0
    hetero_correct = 0
    total = 0
    for seed in SEEDS:
        for case in fixtures(seed):
            total += 1
            label = case[0]
            expected = case[5]
            result = run_hetero(case)
            hetero_correct += int(result.eligible == expected)
            direct_vote = control.evaluate(case_bindings(case)).eligible
            direct_correct += int(direct_vote == expected)
            baseline_votes = {}
            for name, fn in BASELINES.items():
                vote = fn(case)
                baseline_votes[name] = vote
                if vote != expected:
                    baseline_mistakes[name] += 1
            row = dict(
                seed=seed,
                case=label,
                expected=expected,
                hetero=result.eligible,
                direct_conjunction=direct_vote,
                refused=list(result.refused),
                baselines=baseline_votes,
                trace=list(result.trace),
            )
            rows.append(row)
            print(json.dumps(row, sort_keys=True), flush=True)
    if hetero_correct != total:
        raise AssertionError(f"hetero mismatches: {hetero_correct}/{total}")
    # Composition necessity on this finite table: each baseline errs at least once.
    for name, mistakes in baseline_mistakes.items():
        if mistakes < 1:
            raise AssertionError(f"{name} never differed from ground truth")
    # Valid case must be uniquely accepted by hetero among designed positives:
    positives = [r for r in rows if r["expected"]]
    if len(positives) != len(SEEDS) or any(not r["hetero"] for r in positives):
        raise AssertionError("positive fixture failure")
    summary = dict(
        cases=total,
        hetero_correct=hetero_correct,
        direct_conjunction_correct=direct_correct,
        baseline_mistakes=baseline_mistakes,
        wall_seconds=round(time.perf_counter() - start, 6),
        seeds=list(SEEDS),
        thce_in_composition=False,
        claim="finite eligibility comparison with an information-matched conjunction control",
    )
    print(json.dumps(summary, sort_keys=True), flush=True)
    print(
        f"PASS M5 composition: {hetero_correct}/{total} hetero exact; "
        f"direct conjunction {direct_correct}/{total}; baseline mistakes {baseline_mistakes}",
        flush=True,
    )
    return rows, summary


def reject_thce_kind():
    try:
        HeterogeneousGraph((HeteroNode("x", "thce_winding"),), "x")
    except ValueError as exc:
        if "not admitted" not in str(exc) and "forbidden" not in str(exc):
            # kind not in ADMITTED_KINDS raises "kind not admitted"
            raise
        return True
    raise AssertionError("thce kind was admitted")


if __name__ == "__main__":
    reject_thce_kind()
    experiment()
