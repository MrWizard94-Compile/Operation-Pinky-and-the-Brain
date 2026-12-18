"""Preregistered CPU trials for the Aether sparse neural substrate."""

from __future__ import annotations

import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import random
import sys
import subprocess
import tempfile
import time

from governed_mutation import Edit, MutationCandidate, ScoreCard
from neural_plasticity import neural_governor
from scaled_neural import (
    Edge, Layout, Native, Neuron, PackedBanks, Q, Sample, Snapshot, State,
    canonical, encode_samples, load_checkpoint, save_checkpoint,
)
from scaling_oracle import finite_difference, oracle_predictions, oracle_update

SEEDS = (11, 23, 47)
LADDER = (1_000, 10_000, 100_000, 1_000_000)
RATE = Q // 4


def topology():
    ax, ay = ("x", "y")
    hidden = tuple(
        Neuron(f"h{i}", "features", "relu", f"h{i}.bias",
               tuple(Edge(f"h{i}.{name}", name, f"h{i}.{name}") for name in (ax, ay)))
        for i in range(3)
    )
    readout = Neuron("z", "readout", "linear", "z.bias",
                     tuple(Edge(f"z.{h.id}", h.id, f"z.{h.id}") for h in hidden))
    return Layout((ax, ay), (*hidden, readout), ("z",))


def teaching(x, y):
    return 0.18 + 0.75 * max(0, x + y - 0.25) - 0.7 * max(0, x - y + 0.15) + 0.55 * max(0, -x + y - 0.1)


def dataset(seed):
    rng = random.Random(seed + 8317)
    coords = rng.sample(range((2 * Q + 1) ** 2), 80)
    data = []
    for index in coords:
        x, y = divmod(index, 2 * Q + 1)
        raw = (x - Q, y - Q)
        data.append(Sample(raw, (round(teaching(raw[0] / Q, raw[1] / Q) * Q),)))
    return tuple(data[:32]), tuple(data[32:48]), tuple(data[48:])


def initialize(seed, teachers, neurons):
    model = topology()
    seed_rng = random.Random(seed)
    prior = (0.65, 0.65, -0.15, 0.65, -0.65, 0.1, -0.65, 0.65, -0.05,
             0.1, -0.1, 0.1, 0.0)
    count = len(model.compile().parameters)
    if len(prior) != count or neurons % len(model.neurons):
        raise ValueError("initialization layout")
    states = (
        State(tuple(round((value + seed_rng.uniform(-0.065, 0.065)) * Q) for value in prior),
              (0,) * count)
        for _ in range(neurons // len(model.neurons))
    )
    banks = PackedBanks.build(states, count) if neurons >= 10000 else tuple(states)
    identity = sha256(b"".join(encode_samples(model, split) for split in teachers)).hexdigest()
    return Snapshot(model, identity, seed, 0, 0, RATE, banks)


def mse(predictions, examples):
    repeated = tuple(target for row in examples for target in row.targets)
    return sum(((actual - repeated[i % len(repeated)]) / Q) ** 2
               for i, actual in enumerate(predictions)) / len(predictions)


def affine_baseline(train, eval_rows):
    xs = [(1, *(v / Q for v in row.features), row.targets[0] / Q) for row in train]
    system = [[sum(row[i] * row[j] for row in xs) for j in range(4)] for i in range(3)]
    for k in range(3):
        scale = system[k][k]
        system[k] = [value / scale for value in system[k]]
        for other in range(3):
            if other != k:
                scale = system[other][k]
                system[other] = [a - scale * b for a, b in zip(system[other], system[k])]
    b, u, v = (row[-1] for row in system)
    return sum((b + (u * row.features[0] + v * row.features[1] - row.targets[0]) / Q) ** 2
               for row in eval_rows) / len(eval_rows)


def process_usage(*, children):
    if sys.platform == "win32":
        raise RuntimeError("Native scaling measurements require Unix resource counters")
    import resource
    return resource.getrusage(resource.RUSAGE_CHILDREN if children else resource.RUSAGE_SELF)


def utilization(start_usage, elapsed):
    usage = process_usage(children=True)
    cpu = usage.ru_utime + usage.ru_stime - start_usage.ru_utime - start_usage.ru_stime
    return dict(wall_s=round(elapsed, 4), child_cpu_s=round(cpu, 4),
                child_cpu_equivalent=round(cpu / elapsed, 3), peak_child_rss_kib=usage.ru_maxrss,
                peak_host_rss_kib=process_usage(children=False).ru_maxrss)


def observe(runner, initial, train, evaluation, epochs, workers, deadline):
    return runner.execute(initial, train, evaluation, epochs, workers=workers,
                          timeout=max(0, deadline - time.monotonic()))


def empirical_layout(initial):
    compiled = initial.layout.compile()
    banks = len(initial.banks)
    return dict(input_ports=len(initial.layout.inputs), outputs=len(initial.layout.outputs) * banks,
                neurons=len(initial.layout.neurons) * banks, allocated_banks=banks,
                operators={op: sum(n.operation == op for n in initial.layout.neurons) * banks
                           for op in ("linear", "relu")},
                connections=compiled.connections * banks, trainable_parameters=len(compiled.parameters) * banks,
                parameter_bytes=4 * len(compiled.parameters) * banks)


def scaling(runner, folder, neurons, workers, limit=120):
    start = time.monotonic()
    usage = process_usage(children=True)
    splits = dataset(11)
    initial = initialize(11, splits, neurons)
    train = splits[0][:4] if neurons <= 10_000 else splits[0][:2]
    evaluation = splits[2][:2]
    facts = empirical_layout(initial)
    deadline = start + limit
    try:
        learned, predictions = observe(runner, initial, train, evaluation, 1, workers, deadline)
    except subprocess.TimeoutExpired as error:
        return {**facts, **utilization(usage, time.monotonic() - start), "status": "resource_timeout",
                "completed_banks": runner.completed_banks, "deadline_seconds": limit,
                "per_process_ceiling_seconds": 60, "timeout_seconds": error.timeout}
    except TimeoutError:
        return {**facts, **utilization(usage, time.monotonic() - start), "status": "resource_timeout",
                "completed_banks": runner.completed_banks, "deadline_seconds": limit}
    checkpoint = folder / f"scale-{neurons}.bin"
    save_checkpoint(checkpoint, learned)
    restored = load_checkpoint(checkpoint, initial)
    if restored != learned:
        raise AssertionError("scale state did not round-trip")
    updated = 0
    selected = []
    for index, (old, got) in enumerate(zip(initial.banks, learned.banks)):
        if neurons <= 10_000 or index in (0, len(learned.banks) // 2, len(learned.banks) - 1):
            if got != oracle_update(initial.layout, old, train, initial.rate, initial.loss):
                raise AssertionError(f"native update mismatch in module {index}")
            values = oracle_predictions(initial.layout, got, evaluation)
            at = index * len(values)
            if tuple(predictions[at:at + len(values)]) != values:
                raise AssertionError(f"native prediction mismatch in module {index}")
            selected.append(index)
        updated += sum(a != b for a, b in zip(old.weights, got.weights))
    if updated == 0:
        raise AssertionError("scale rung did not train")
    stats = utilization(usage, time.monotonic() - start)
    return {**facts, **stats, "status": "pass" if stats["wall_s"] <= limit and
            stats["peak_child_rss_kib"] <= 262144 else "resource_limit",
            "exercised_neurons": neurons, "updated_parameters": updated, "checked_banks": len(selected),
            "batch": len(train), "predictions": len(predictions),
            "checkpoint_sha256": sha256(checkpoint.read_bytes()).hexdigest(),
            "checkpoint_bytes": checkpoint.stat().st_size, "workers": workers}


def learning(runner, folder, seed, workers):
    started = time.monotonic()
    usage = process_usage(children=True)
    train, validation, hold = dataset(seed)
    initial = initialize(seed, (train, validation, hold), 1000)
    full_eval = validation + hold
    _, initial_preds = runner.execute(initial, train, full_eval, 0, workers=workers)
    # Selection observes validation only. Held-out opens after the 12-epoch budget.
    split, six_eval = runner.execute(initial, train, validation, 6, workers=workers)
    checkpoint = folder / f"resume-{seed}.bin"
    save_checkpoint(checkpoint, split)
    restored = load_checkpoint(checkpoint, initial)
    final, final_eval = runner.execute(restored, train, full_eval, 6, workers=workers)
    baseline_mse = mse(
        tuple(v for i, v in enumerate(initial_preds) if i % len(full_eval) >= len(validation)), hold,
    )
    heldout = mse(
        tuple(v for i, v in enumerate(final_eval) if i % len(full_eval) >= len(validation)), hold,
    )
    native_final_with_train, training_eval = runner.execute(final, train, train, 0, workers=workers)
    if native_final_with_train != final:
        raise AssertionError("native eval changed learned state")
    if heldout > baseline_mse * 0.8:
        raise AssertionError(f"seed {seed}: held-out target missed {baseline_mse} -> {heldout}")
    if seed == SEEDS[0]:
        uninterrupted, eval_once = runner.execute(initial, train, full_eval, 12, workers=workers)
        if uninterrupted != final or eval_once != final_eval:
            raise AssertionError("native checkpoint/resume differs")
    return dict(seed=seed, epochs=12, batch=len(train), resume_match=True if seed == SEEDS[0] else None,
                splits=[len(train), len(validation), len(hold)], initial_heldout_mse=round(baseline_mse, 9),
                final_heldout_mse=round(heldout, 9), heldout_affine_mse=round(affine_baseline(train, hold), 9),
                epoch6_validation_mse=round(mse(six_eval, validation), 9),
                final_training_mse=round(mse(training_eval, train), 9),
                final_validation_mse=round(mse(
                    tuple(v for i, v in enumerate(final_eval) if i % len(full_eval) < len(validation)),
                    validation), 9),
                weights=distribution(final.banks, "weights"),
                optimizer_momentum=distribution(final.banks, "momentum"),
                **utilization(usage, time.monotonic()-started))


def distribution(banks, field):
    values = tuple(value for bank in banks for value in getattr(bank, field))
    return dict(count=len(values), min=min(values) / Q, max=max(values) / Q,
                mean=round(sum(values) / (len(values) * Q), 8),
                zero=sum(value == 0 for value in values))


def dense_sparse_parity(runner):
    sparse = Layout(("x", "y"), (
        Neuron("hidden", "features", "relu", "hidden.b", (Edge("hx", "x", "hx"),)),
        Neuron("out", "readout", "linear", "out.b", (Edge("oh", "hidden", "oh"),)),
    ), ("out",))
    # The first neuron is dense in the two input features but the added entry is zero.
    dense_first = replace(sparse.neurons[0], edges=(
        *sparse.neurons[0].edges, Edge("hy", "y", "hy"),
    ))
    dense = replace(sparse, neurons=(dense_first, sparse.neurons[1]))
    exact = {"hx": Q, "hy": 0, "hidden.b": Q // 4, "oh": Q // 2, "out.b": -Q // 4}
    examples = dataset(11)[2]
    observations = []
    for layout in (sparse, dense):
        weights = tuple(exact[key] for key in layout.compile().parameters)
        state = State(weights, (0,) * len(weights))
        initial = Snapshot(layout, "dense-sparse", 0, 0, 0, RATE, (state,))
        _, native = runner.execute(initial, examples, examples, 0)
        if native != oracle_predictions(layout, state, examples):
            raise AssertionError("dense or sparse native disagrees with oracle")
        observations.append(native)
    if observations[0] != observations[1]:
        raise AssertionError("dense and sparse predictions differ")
    return dict(predictions=len(observations[0]), sparse_edges=2, dense_edges=3)


def gradients(runner):
    # Tied weights, sparse edges and an interior output receiving downstream gradient.
    model = Layout(("a", "b"), (
        Neuron("middle", "one", "linear", "b0", (Edge("e0", "a", "tied"), Edge("e1", "b", "tied"))),
        Neuron("final", "two", "relu", "b1", (Edge("e2", "middle", "w"),)),
    ), ("middle", "final"))
    state = State((Q // 2, Q // 8, Q // 2, Q // 4), (0,) * 4)
    examples = (Sample((Q // 2, Q // 4), (-2 * Q, Q // 4)),
                Sample((Q // 4, Q // 2), (Q // 2, -2 * Q)))
    result = {}
    for loss in (0, 1):
        snapshot = Snapshot(model, "gradient", 11, 0, loss, RATE, (state,))
        trained, predictions = runner.execute(snapshot, examples, examples, 1)
        want = oracle_update(model, state, examples, RATE, loss)
        finite = finite_difference(model, examples, state, loss)
        max_error = max(abs(native / Q - numeric) for native, numeric in zip(trained.banks[0].momentum, finite))
        if (trained.banks != (want,) or predictions != oracle_predictions(model, want, examples)
                or max_error > 3 / Q):
            raise AssertionError(f"native/finite difference disagreement: {max_error}")
        result["huber" if loss else "squared"] = round(max_error, 9)
    return result


def plasticity(runner):
    splits = dataset(11)
    train, validation, held = splits
    initial = initialize(11, splits, 32)
    trained, _ = runner.execute(initial, train, validation, 4)
    probes = (validation, held)
    expected = tuple(runner.execute(trained, train, split, 0)[1] for split in probes)

    def evaluate(reference, split, candidate):
        _, actual = runner.execute(candidate, train, split, 0)
        misses = tuple(str(i) for i, pair in enumerate(zip(reference, actual)) if pair[0] != pair[1])
        return ScoreCard(len(reference), len(reference) - len(misses), misses)

    def gate(parent):
        return neural_governor(
            parent, lambda candidate: evaluate(expected[0], validation, candidate),
            lambda candidate: evaluate(expected[1], held, candidate),
        )

    def adjudicate(controller, candidate, should_publish):
        controller.propose(candidate)
        validated, _ = controller.validate(candidate.name)
        if not validated.ok:
            raise AssertionError(validated.reason)
        controller.score_select(candidate.name)
        decision = controller.score_held_out(candidate.name)
        try:
            controller.publish(candidate.name)
        except ValueError:
            if should_publish or decision.held_out.exact:
                raise
            return len(decision.held_out.mismatches)
        if not should_publish:
            raise AssertionError("detrimental mutation published")
        return controller.published_graph(candidate.name)

    grow = MutationCandidate("grow", (
        Edit("add_neuron", "new-h", (Neuron("new-h", "specialist", "relu", "new-bias", (
            Edge("new-in", "x", "h0.x"),
        )),)),
        Edit("add_edge", "z", (Edge("new-out", "new-h", "new-weight"),)),
        Edit("set_weight", "new-bias", (Q // 4,)),
    ))
    grown = adjudicate(gate(trained), grow, True)
    old_keys, grown_keys = [state.layout.compile().parameters for state in (trained, grown)]
    preserved = 0
    for original, expanded in zip(trained.banks, grown.banks):
        for key, weight, velocity in zip(old_keys, original.weights, original.momentum):
            i = grown_keys.index(key)
            if (expanded.weights[i], expanded.momentum[i]) != (weight, velocity):
                raise AssertionError("compatible learned state was altered")
            preserved += 1

    prune = MutationCandidate("prune", (
        Edit("remove_edge", "z", ("new-out",)), Edit("remove_neuron", "new-h"),
    ))
    pruned = adjudicate(gate(grown), prune, True)
    if pruned != trained:
        raise AssertionError("pruning did not restore the parent")

    changed = MutationCandidate("damaged-output", (Edit("set_weight", "z.bias", (2 * Q,)),))
    refused = adjudicate(gate(trained), changed, False)
    index = grown_keys.index("new-weight")
    further, predictions = runner.execute(grown, train, held, 2)
    trained_edge = sum(bank.weights[index] != 0 for bank in further.banks)
    if trained_edge == 0:
        raise AssertionError("expanded edge received no native learning signal")
    static, static_predictions = runner.execute(trained, train, held, 2)
    return dict(operations=["add_neuron", "add_edge", "set_weight", "remove_edge", "remove_neuron"],
                initial_neurons=len(trained.layout.neurons) * len(trained.banks),
                expanded_neurons=len(grown.layout.neurons) * len(grown.banks),
                preserved_parameter_and_momentum_pairs=preserved, exact_growth_and_prune=True,
                newly_trained_edges=trained_edge, rejected_heldout_predictions=refused,
                expanded_heldout_mse=round(mse(predictions, held), 9),
                continued_static_heldout_mse=round(mse(static_predictions, held), 9))


def kernel_benchmark(runner, workers):
    splits = dataset(11)
    model = initialize(11, splits, 1000)
    rows = []
    for width in sorted({1, workers}):
        start = time.monotonic()
        usage = process_usage(children=True)
        unchanged, predictions = runner.execute(model, splits[0][:4], splits[2], 0, workers=width)
        elapsed = time.monotonic() - start
        if unchanged != model:
            raise AssertionError("inference altered trainable state")
        rows.append(dict(workers=width, predictions=len(predictions),
                         frames_per_second=round(len(predictions)/elapsed, 3),
                         output_sha256=sha256(canonical(predictions)).hexdigest(),
                         **utilization(usage, elapsed)))
    if len({row["output_sha256"] for row in rows}) != 1:
        raise AssertionError("worker count changed inference")
    return rows


def connected(runner, folder, seed):
    """Exploratory single graph with one loss driving every hidden row."""
    start = time.monotonic()
    usage = process_usage(children=True)
    train, validation, hold = dataset(seed)
    rng = random.Random(seed)
    hidden = tuple(Neuron(str(i), "features", "relu", f"b{i}", (
        Edge(f"x{i}", "x", f"x{i}"), Edge(f"y{i}", "y", f"y{i}"),
    )) for i in range(999))
    output = Neuron("z", "readout", "linear", "bias",
                    tuple(Edge(f"o{n.id}", n.id, f"o{n.id}") for n in hidden))
    layout = Layout(("x", "y"), (*hidden, output), ("z",))
    keys = layout.compile().parameters
    weights = tuple(rng.randint(-160, 160) if key[0] in "xy" else
                    rng.randint(-48, 48) if key[0] == "o" else 0 for key in keys)
    state = State(weights, (0,) * len(keys))
    identity = sha256(b"".join(encode_samples(layout, split)
                               for split in (train, validation, hold))).hexdigest()
    initial = Snapshot(layout, identity, seed, 0, 0, Q // 8, (state,))
    first, predictions = runner.execute(initial, train, validation, 1)
    if (first.banks[0] != oracle_update(layout, state, train, initial.rate, 0)
            or predictions != oracle_predictions(layout, first.banks[0], validation)):
        raise AssertionError("connected graph parity")
    checkpoint = folder / f"connected-{seed}.bin"
    save_checkpoint(checkpoint, first)
    restored = load_checkpoint(checkpoint, initial)
    if restored != first:
        raise AssertionError("connected checkpoint")
    final, output = runner.execute(restored, train, train + validation + hold, 11)
    baseline = oracle_predictions(layout, state, hold)
    if output[-len(hold):] != oracle_predictions(layout, final.banks[0], hold):
        raise AssertionError("connected final inference")
    return dict(**empirical_layout(initial), seed=seed, batch=len(train), epochs=12,
                checkpoint_bytes=checkpoint.stat().st_size,
                updated_parameters=sum(a != b for a, b in zip(weights, final.banks[0].weights)),
                initial_heldout_mse=mse(baseline, hold), final_heldout_mse=mse(output[-32:], hold),
                final_training_mse=mse(output[:32], train), final_validation_mse=mse(output[32:48], validation),
                heldout_affine_mse=affine_baseline(train, hold), **utilization(usage, time.monotonic()-start))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--max-neurons", type=int, choices=LADDER, default=1000)
    parser.add_argument("--ladder-only", action="store_true")
    parser.add_argument("--learning-only", action="store_true")
    parser.add_argument("--checkpoint-dir", type=Path)
    parser.add_argument("--connected-only", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pinky-scaled-neural-") as directory:
        folder = Path(directory)
        runner = Native(args.cli, folder)
        print(canonical(dict(gradients=gradients(runner),
                             dense_sparse=dense_sparse_parity(runner))).decode(), flush=True)
        checkpoints = args.checkpoint_dir or folder
        checkpoints.mkdir(parents=True, exist_ok=True)
        if args.connected_only:
            for seed in SEEDS:
                print(canonical(dict(connected=connected(runner, checkpoints, seed))).decode(), flush=True)
            return
        if not args.learning_only:
            for rung in LADDER:
                if rung > args.max_neurons:
                    break
                result = scaling(runner, checkpoints, rung, args.workers)
                print(canonical(result).decode(), flush=True)
                if result["status"] != "pass":
                    if rung == 1000:
                        raise RuntimeError("S1 capacity gate")
                    break
        if not args.ladder_only:
            print(canonical(dict(inference=kernel_benchmark(runner, args.workers))).decode(), flush=True)
            for seed in SEEDS:
                print(canonical(learning(runner, checkpoints, seed, args.workers)).decode(), flush=True)
            print(canonical(dict(plasticity=plasticity(runner))).decode(), flush=True)


if __name__ == "__main__":
    main()
