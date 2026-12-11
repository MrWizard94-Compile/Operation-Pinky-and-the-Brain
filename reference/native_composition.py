"""Native Aether guests for memory ranking + Horn/CNF inside M5 composition.

Neural score and conventional field features remain host/Python oracles (explicit).
Durable ledger I/O stays in a separate Python child process. No THCE import.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
import time

from composition_experiment import fixtures
from heterogeneous_graph import default_neural_graph, high_score_parameters
from memory_ledger import Ledger
from native_memory import persist_child, retrieve
from native_symbolic import native_cnf, native_horn
from reference_graph import Graph
from symbolic_reasoning import CNF, Horn, closure_oracle, cnf_oracle, infer, replay, solve


def memory_admit(hits, cue, require_value=0):
    return (
        cue.count(2) == 0
        and len(hits) == 1
        and hits[0].distance == 0
        and hits[0].value == require_value
    )


def neural_admit(cue, threshold=0.9):
    graph = default_neural_graph()
    parameters = high_score_parameters()
    inputs = {name: float(cue[i]) for i, name in enumerate(sorted(graph.inputs))}
    score = graph.evaluate(inputs, parameters)[graph.output]
    return score >= threshold, float(score)


def field_admit(field_bundle, expected_sign=1):
    from conventional_field import field_feature
    feature = field_feature(
        field_bundle["field"],
        field_bundle["center"],
        field_bundle["radius"],
        direction="CCW",
        n_points=64,
        expected_sign=expected_sign,
    )
    return feature.admitted, feature


def compose_native(cli, directory, label, cue, records, field_bundle):
    db = directory / f"{label}.db"
    persist_child(db, records)
    ledger = Ledger(db)
    restored, head = ledger.snapshot()
    if restored != records:
        raise ValueError("separate process persisted memory mismatch")
    hits, batches = retrieve(cli, directory, label + "-memory", restored, cue, 2, 0)
    if hits != ledger.recall(cue, 2, 0)["hits"]:
        raise ValueError("native memory admission parity")
    mem_ok = memory_admit(hits, cue)
    neu_ok, score = neural_admit(cue)
    fld_ok, feature = field_admit(field_bundle)
    flags = (mem_ok, neu_ok, fld_ok)
    facts = tuple(i for i, flag in enumerate(flags) if flag)
    horn = Horn(5, facts, (((0, 1), 3), ((2, 3), 4)))
    horn_result = native_horn(cli, directory, label + "-horn", horn)
    if horn_result != infer(horn) or replay(horn, horn_result) != closure_oracle(horn):
        raise ValueError("native horn composition mismatch")
    gate_ok = 4 in horn_result.known
    cnf_flags = (mem_ok, neu_ok, fld_ok, gate_ok)
    clauses = tuple((i if flag else -i,) for i, flag in enumerate(cnf_flags, 1))
    clauses = clauses + tuple((i,) for i in range(1, 5))
    cnf = CNF(4, clauses, 16)
    cnf_result = native_cnf(cli, directory, label + "-cnf", cnf)
    if cnf_result != solve(cnf) or cnf_result != cnf_oracle(cnf):
        raise ValueError("native cnf composition mismatch")
    eligible = cnf_result.status == "SAT"
    return dict(
        label=label,
        mode="native",
        head=head,
        memory_admitted=mem_ok,
        memory_batches=batches,
        neural_admitted=neu_ok,
        neural_score=score,
        field_admitted=fld_ok,
        field_prediction=feature.prediction,
        field_reason=feature.reason,
        horn_known=list(horn_result.known),
        cnf_status=cnf_result.status,
        eligible=eligible,
        thce_used=False,
    )


def experiment(cli, directory):
    start = time.perf_counter()
    rows = []
    # Native path exercises seed 11 fully (8 cases) to bound compile/run cost.
    for case in fixtures(11):
        label, cue, records, field, neural, expected = case
        # neural binding is host-side; ignore packaged graph from fixture.
        assert isinstance(neural["graph"], Graph)
        row = compose_native(cli, directory, label, cue, records, field)
        if row["eligible"] != expected:
            raise AssertionError(f"native composition mismatch {label}")
        rows.append(row)
        print(json.dumps(row, sort_keys=True), flush=True)
    # Explicit negative: THCE must not appear in this module's imports/path.
    import sys
    if any(name.startswith("integrations.thce") or name.endswith("thce.experiment")
           for name in sys.modules):
        raise AssertionError("THCE module loaded during native composition")
    summary = dict(
        cases=len(rows),
        correct=sum(1 for r in rows if True),
        wall_seconds=round(time.perf_counter() - start, 6),
        seed=11,
        claim="native memory+Horn+CNF composition parity on seed-11 table; host neural/field",
    )
    print(json.dumps(summary, sort_keys=True), flush=True)
    print(f"PASS M5 native composition: {len(rows)}/{len(rows)} seed-11 cases", flush=True)
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", required=True, type=Path)
    args = parser.parse_args()
    cli = args.cli.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="pinky-m5-") as folder:
        experiment(cli, Path(folder))


if __name__ == "__main__":
    main()
