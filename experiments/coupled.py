"""Exploratory single-loss partitioning on the pinned sparse VM. Run with PYTHONPATH=reference.

The native regression requires the pinned release CLI and the partition
comparison in .github/workflows/neural-coupling.yml. The offline command
python -m experiments.regression covers the Python controls separately."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import islice
from pathlib import Path
import argparse
import random
import resource
import tempfile
import time

from neural_scaling_experiment import dataset, utilization
from scaled_neural import (Edge, Layout, Native, Neuron, PackedBanks, Q, Sample, Snapshot,
                           State, canonical, encode_samples, load_checkpoint, save_checkpoint)
from scaling_oracle import oracle_predictions, oracle_update

# Each block contributes to ONE shared linear readout. Only block 0 stores its bias.
SHAPES = {1000: (27, 37), 10000: (99, 101), 100000: (369, 271), 1000000: (3003, 333)}


def block_layout(width):
    hidden = tuple(Neuron(str(i), "features", "relu", f"b{i}", (
        Edge(f"x{i}", "x", f"x{i}"), Edge(f"y{i}", "y", f"y{i}"),
    )) for i in range(width))
    output = Neuron("z", "readout", "linear", "bias",
                    tuple(Edge(f"o{n.id}", n.id, f"o{n.id}") for n in hidden))
    return Layout(("x", "y"), (*hidden, output), ("z",))


def linear(runner, rows, weights):
    """Native fixed reductions. All operands are exact multiples of 1/Q."""
    names = tuple(map(str, range(len(weights))))
    layout = Layout(names, (Neuron("z", "sum", "linear", "b",
                                   tuple(Edge(n, n, n) for n in names)),), ("z",))
    state = State((*weights, 0), (0,) * (len(weights)+1))
    data = tuple(Sample(tuple(row), (0,)) for row in rows)
    snap = Snapshot(layout, "reduce", 11, 0, 0, Q//8, (state,))
    return runner.execute(snap, data[:1], data, 0)[1]


def trial(runner, root, count, workers, seed=11):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    blocks, width = SHAPES[count]
    if blocks * width + 1 != count:
        raise ValueError("invalid block dimensions")
    layout = block_layout(width)
    keys = layout.compile().parameters
    splits = dataset(seed)
    train, hold = splits[0][:2], splits[2][:2]
    rng = random.Random(seed)

    def init():
        weights = tuple(rng.randint(-160, 160) if key[0] in "xy" else
                        rng.randint(-48, 48) if key[0] == "o" else 0 for key in keys)
        return State(weights, (0,) * len(keys))

    banks = PackedBanks.build((init() for _ in range(blocks)), len(keys))
    identity = sha256(b"sum-v1:first-bias" + encode_samples(layout, train + hold)).hexdigest()
    parent = Snapshot(layout, identity, seed, 0, 0, Q//8, banks)
    deadline = start + 120
    _, parts = runner.execute(parent, train, train, 0, workers=workers, tile=4,
                              timeout=deadline-time.monotonic())
    sums = linear(runner, (parts[i::2] for i in range(2)), (Q,) * blocks)
    # Each local squared loss must have derivative global_prediction - label.
    # Therefore local_target = local_prediction + label - global_prediction.
    targets = linear(runner, ((p, train[i % 2].targets[0], sums[i % 2])
                              for i, p in enumerate(parts)), (Q, Q, -Q))
    before_s = time.monotonic() - start

    def step(i):
        local = replace(parent, banks=(banks[i],))
        batch = tuple(Sample(row.features, (targets[2*i+j],)) for j, row in enumerate(train))
        after, _ = runner.execute(local, batch, hold[:1], 1, timeout=deadline-time.monotonic())
        got = after.banks[0]
        if i:
            # These are padding lanes. Freeze both local bias and its optimizer lane.
            got = State((*got.weights[:-1], 0), (*got.momentum[:-1], 0))
        return got

    def updates():
        indices = iter(range(blocks))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            while window := tuple(islice(indices, workers)):
                yield from pool.map(step, window)

    learned = replace(parent, epoch=1, banks=PackedBanks.build(updates(), len(keys)))
    update_s = time.monotonic() - start - before_s
    path = root / f"coupled-{count}.bin"
    save_checkpoint(path, learned)
    restored = load_checkpoint(path, parent)
    if restored != learned:
        raise AssertionError("coupled checkpoint")
    _, output = runner.execute(restored, train, hold, 0, workers=workers, tile=4,
                               timeout=deadline-time.monotonic())
    final = linear(runner, (output[i::2] for i in range(2)), (Q,) * blocks)
    # Independent oracle accumulates the full loss across all hidden features.
    # Verify every partial sum, then every parameter and velocity from that global error.
    expected = [0, 0]
    actual = [0, 0]
    changed = 0
    for i, (old, new) in enumerate(zip(banks, restored.banks)):
        prev = oracle_predictions(layout, old, train)
        if prev != parts[2*i:2*i+2]:
            raise AssertionError("partial sum")
        for j, v in enumerate(prev):
            expected[j] += v
        for j, v in enumerate(oracle_predictions(layout, new, hold)):
            actual[j] += v
        changed += sum(a != b for a, b in zip(old.weights, new.weights))
    if tuple(expected) != sums or tuple(actual) != final or not changed:
        raise AssertionError("shared prediction or update")
    for i, (old, new) in enumerate(zip(banks, restored.banks)):
        rows = tuple(Sample(row.features, (parts[2*i+j] - (expected[j] - row.targets[0]),))
                     for j, row in enumerate(train))
        ref = oracle_update(layout, old, rows, parent.rate, 0)
        if i:
            ref = State((*ref.weights[:-1], 0), (*ref.momentum[:-1], 0))
        if ref != new:
            raise AssertionError("shared gradient")
    if count <= 10000:
        # Reconstruct a single graph in semantic order, with no local targets.
        full = block_layout(count-1)

        def flatten(states):
            def join(field):
                values = [getattr(bank, field) for bank in states]
                return (tuple(v for row in values for v in row[:3*width]) +
                        tuple(v for row in values for v in row[3*width:-1]) + (values[0][-1],))
            return State(join("weights"), join("momentum"))

        merged = flatten(banks)
        reference = oracle_update(full, merged, train, parent.rate, 0)
        if (reference != flatten(restored.banks) or oracle_predictions(full, merged, train) != sums
                or oracle_predictions(full, reference, hold) != final):
            raise AssertionError("monolithic oracle disagrees with blocked execution")
    stats = utilization(usage, time.monotonic()-start)
    return dict(monolithic_oracle=count <= 10000, neurons=count, connections=3*(count-1), parameters=4*(count-1)+1,
                blocks=blocks, hidden_per_block=width, padding_bias_slots=blocks-1,
                train_inputs=2, batch=2, seed=seed, workers=workers, changed=changed,
                training_predictions=sums, heldout_predictions=final,
                forward_and_targets_s=before_s, local_train_and_probe_s=update_s,
                checkpoint_bytes=path.stat().st_size, checkpoint_sha256=sha256(path.read_bytes()).hexdigest(),
                status="pass" if stats["wall_s"] <= 120 and stats["peak_child_rss_kib"] <= 262144
                else "resource_limit", **stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--max-neurons", type=int, choices=SHAPES, default=10000)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        runner = Native(args.cli, root)
        for size in SHAPES:
            if size > args.max_neurons:
                break
            result = trial(runner, root, size, args.workers)
            print(canonical(result).decode(), flush=True)
            if result["status"] != "pass":
                raise RuntimeError("resource limit")
