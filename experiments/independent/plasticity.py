"""Manual M6 growth, exact rollback and re-evaluation after a learning step."""
import argparse
from pathlib import Path
import resource
import tempfile
import time

from governed_mutation import Edit, MutationCandidate, ScoreCard
from neural_plasticity import neural_governor
from scaled_neural import Edge, Neuron, Q, canonical, load_checkpoint
from train import COUNTS, Engine, dataset, initial, mse, utilization


def compare(engine, parent):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start+240
    train, valid, hold = dataset(parent.seed)
    decisions = []

    def evaluate(state, rows):
        return engine.infer(state, rows, deadline)[0]

    def gate(source):
        def scorer(rows):
            expected = evaluate(source, rows)

            def score(candidate):
                got = evaluate(candidate, rows)
                misses = tuple(str(i) for i,(a,b) in enumerate(zip(expected, got, strict=True)) if a != b)
                return ScoreCard(len(rows), len(rows)-len(misses), misses)
            return score
        return neural_governor(source, scorer(valid), scorer(hold))

    def decide(controller, name, edits):
        controller.propose(MutationCandidate(name, edits))
        result, _ = controller.validate(name)
        if not result.ok:
            raise AssertionError(result.reason)
        controller.score_select(name)
        scores = controller.score_held_out(name)
        allowed = scores.select.exact and scores.held_out.exact
        try:
            controller.publish(name)
        except ValueError as error:
            if allowed or not str(error).startswith("publish requires exact"):
                raise
        decision = controller.state(name)
        if decision.published != allowed:
            raise AssertionError("governor disagrees with exact parity")
        decisions.append(dict(name=name, accepted=decision.published,
                              validation_misses=len(scores.select.mismatches),
                              heldout_misses=len(scores.held_out.mismatches)))
        return controller.published_graph(name) if decision.published else None

    governor = gate(parent)
    extra = Neuron("new", "extension", "relu", "new.bias", (Edge("new.x", "x", "new.x"),))
    grown = decide(governor, "grow", (Edit("add_neuron", "new", (extra,)),
                                     Edit("add_edge", "z", (Edge("new.out", "new", "new.out"),)),
                                     Edit("set_weight", "new.x", (Q//2,))))
    if grown is None:
        raise AssertionError("function-preserving expansion refused")
    before = parent.layout.compile().parameters
    after = {k:i for i,k in enumerate(grown.layout.compile().parameters)}
    for bank, expanded in zip(parent.banks, grown.banks, strict=True):
        for i,key in enumerate(before):
            slot = after[key]
            if (bank.weights[i], bank.momentum[i]) != (expanded.weights[slot], expanded.momentum[slot]):
                raise AssertionError("state migration")
    prune = (Edit("remove_edge", "z", ("new.out",)), Edit("remove_neuron", "new"))
    if decide(gate(grown), "prune-before-training", prune) != parent:
        raise AssertionError("rollback failed")
    if decide(governor, "damage", (Edit("set_weight", "bias", (2*Q,)),)) is not None:
        raise AssertionError("damaged readout accepted")

    def advance(state):
        _, targets = engine.infer(state, train, deadline)
        updated, (predictions, _) = engine.step(state, train, targets, hold, deadline)
        return updated, mse(predictions, hold)

    learned, expanded_loss = advance(grown)
    _, static_loss = advance(parent)
    moved = sum(bank.weights[after["new.out"]] != 0 for bank in learned.banks)
    if not moved:
        raise AssertionError("no new edge trained")
    decide(gate(learned), "prune-after-training", prune)
    stats = utilization(usage, time.monotonic()-start)
    return dict(blocks=len(parent.banks), seed=parent.seed, decisions=decisions,
                preserved_pairs=len(before)*len(parent.banks), added_trainable=3*len(parent.banks),
                added_neurons=len(parent.banks), trained_new_edges=moved, expanded_mse=expanded_loss,
                static_mse=static_loss, passed=stats["wall_s"]<=240 and stats["peak_child_rss_kib"]<=262144,
                **stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--blocks", type=int, choices=COUNTS, default=128)
    parser.add_argument("--workers", type=int, choices=range(1,9), default=8)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(args.cli, Path(tmp), args.workers)
        model = load_checkpoint(args.checkpoint, initial(307, args.blocks, dataset(307)))
        if model.epoch != 8:
            raise ValueError("expected epoch eight")
        report = compare(engine, model)
        print(canonical(report).decode())
        if not report['passed']:
            raise SystemExit("mutation budget exceeded")
