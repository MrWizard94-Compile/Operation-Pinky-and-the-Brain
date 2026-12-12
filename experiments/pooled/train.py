"""Native frozen ridge population plus a trainable Aether readout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import random
import resource
import subprocess
import tempfile
import time

from neural_scaling_experiment import affine_baseline, dataset, mse, utilization
from scaled_neural import (Edge, FOOTER, Layout, Native, Neuron, Q, Sample, Snapshot, State,
                           canonical, child_env, encode_samples, load_checkpoint, pack,
                           save_checkpoint, unpack)
from scaling_oracle import oracle_predictions, oracle_update

GROUPS = 96
WIDTHS = (1000, 100000, 1000000)
SEEDS = (101, 103, 107)
STEPS = 48
SPAN = 256 * Q


def population(count, seed):
    if count <= GROUPS:
        raise ValueError("empty group")
    rng = random.Random(seed)
    base, extra = divmod(count - 1, GROUPS)
    return tuple((rng.randint(-1400, 1400), rng.randint(-1400, 1400),
                  rng.randint(-640, 640), base + (i < extra)) for i in range(GROUPS))


def expected(group, sample):
    """Closed form over the positive suffix of an arithmetic sequence."""
    u, v, center, n = group
    x, y = sample.features
    last = (u*x + v*y + Q*center + SPAN)*n - SPAN
    active = max(0, min(n, (last + 2*SPAN - 1)//(2*SPAN)))
    total = active * (last - (active - 1)*SPAN)
    return total // (Q*n*n), active


def remaining(deadline):
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise TimeoutError("trial wall limit")
    return seconds


def project(vm, artifact, groups, rows, workers, deadline):
    body = pack(v for group in groups for v in group)

    def tile(chunk):
        with tempfile.TemporaryDirectory(dir=vm.root) as tmp:
            root = Path(tmp)
            inp, out = root/'input', root/'output'
            inp.mkdir()
            out.mkdir()
            (inp/'groups.bin').write_bytes(body)
            (inp/'samples.bin').write_bytes(pack(x for row in chunk for x in row.features))
            run = subprocess.run([str(vm.cli), 'run', str(artifact), '--grant-read', str(inp),
                                  '--grant-write', str(out)], cwd=root, capture_output=True,
                                 timeout=min(60, remaining(deadline)), env=child_env())
            size = 8*len(groups)*len(chunk)
            if run.returncode or run.stderr or run.stdout.decode().splitlines() != [FOOTER+str(size)]:
                raise RuntimeError(f"projection rejected {run.stdout!r} {run.stderr!r}")
            raw = (out/'features.bin').read_bytes()
            if len(raw) != size:
                raise ValueError("projection frame size")
            return unpack(raw)

    chunks = [rows[i:i+5] for i in range(0, len(rows), 5)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        payload = tuple(v for result in pool.map(tile, chunks) for v in result)
    cache, active, counts = [], [], []
    for i, row in enumerate(rows):
        start = i * 2 * len(groups)
        values = payload[start:start+2*len(groups)]
        if values != tuple(v for g in groups for v in expected(g, row)):
            raise AssertionError(f"population mismatch at example {i}")
        cache.append(Sample(values[::2], row.targets))
        counts.append(values[1::2])
        active.append(sum(values[1::2]))
    return tuple(cache), active, counts


def readout():
    names = tuple(f"pool-{i}" for i in range(GROUPS))
    edges = tuple(Edge(name, name, name) for name in names)
    return Layout(names, (Neuron("out", "head", "linear", "bias", edges),), ("out",))


def trial(vm, artifact, folder, count, seed, workers):
    start = time.monotonic()
    deadline = start + 240
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    train, valid, hold = dataset(seed)
    rows = train + valid + hold
    groups = population(count, seed)
    cached, active, _ = project(vm, artifact, groups, rows, workers, deadline)
    projected_s = time.monotonic() - start
    layout = readout()
    identity = sha256(canonical(['ridge-midpoint-v1', groups, [len(train), len(valid), len(hold)]])
                      + pack(x for row in rows for x in row.features)
                      + encode_samples(layout, cached)).hexdigest()
    training = cached[:len(train)]
    zeros = (0,)*(GROUPS+1)
    initial = Snapshot(layout, identity, seed, 0, 0, Q//4, (State(zeros, zeros),))
    reference = initial.banks[0]
    state = initial
    history = []
    path = folder / f"pool-{count}-{seed}.bin"
    for epoch in (0, 12, 24, 36, 48):
        steps = epoch - state.epoch
        state, outputs = vm.execute(state, training, cached, steps, timeout=remaining(deadline))
        for _ in range(steps):
            reference = oracle_update(layout, reference, training, initial.rate, 0)
        if state.banks != (reference,) or outputs != oracle_predictions(layout, reference, cached):
            raise AssertionError(f"readout mismatch at {epoch}")
        history.append(dict(epoch=epoch, train=mse(outputs[:32], train), validation=mse(outputs[32:48], valid)))
        if epoch == 0:
            baseline = mse(outputs[48:], hold)
        if epoch == STEPS//2:
            save_checkpoint(path, state)
            restored = load_checkpoint(path, initial)
            if restored != state:
                raise AssertionError("resume failed")
            state = restored
            midpoint = sha256(path.read_bytes()).hexdigest()
    if seed == SEEDS[0]:
        direct, direct_outputs = vm.execute(initial, training, cached, STEPS, timeout=remaining(deadline))
        if direct != state or direct_outputs != outputs:
            raise AssertionError("interrupted trajectory")
    final = mse(outputs[48:], hold)
    save_checkpoint(path, state)
    if load_checkpoint(path, initial) != state:
        raise AssertionError("final checkpoint")
    stats = utilization(usage, time.monotonic()-start)
    return dict(neurons=count, seed=seed, workers=workers, batch=len(train), epochs=STEPS,
                hidden=count-1, input_edges=2*(count-1), pooling_edges=count-1,
                readout_edges=GROUPS, frozen_descriptors=len(groups), trainable=GROUPS+1,
                changed=sum(v != 0 for v in reference.weights), cache_bytes=len(cached)*GROUPS*4,
                exercised_relu_evaluations=len(rows)*(count-1), positive_relu_evaluations=sum(active),
                active_range=[min(active), max(active)], checked_pools=len(rows)*GROUPS,
                history=history, initial_heldout=baseline, final_heldout=final,
                affine=affine_baseline(train, hold), checkpoint_bytes=path.stat().st_size,
                midpoint_sha256=midpoint, final_sha256=sha256(path.read_bytes()).hexdigest(),
                feature_identity=identity, uninterrupted_match=True if seed==SEEDS[0] else None,
                projection_and_check_s=round(projected_s,4), learning_pass=final<=baseline*0.8,
                resource_pass=stats["wall_s"]<=240 and stats["peak_child_rss_kib"]<=262144, **stats)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', required=True, type=Path)
    parser.add_argument('--workers', type=int, choices=range(1,9), default=8)
    parser.add_argument('--max-neurons', choices=WIDTHS, type=int, default=1000)
    parser.add_argument('--checkpoint-dir', type=Path)
    args = parser.parse_args()
    passed = True
    with tempfile.TemporaryDirectory() as tmp:
        vm = Native(args.cli, Path(tmp))
        folder = args.checkpoint_dir or vm.root
        folder.mkdir(exist_ok=True, parents=True)
        artifact = vm.root/'features.aeth'
        subprocess.run([str(vm.cli), 'compile', str(Path(__file__).with_name('features.ae').resolve()),
                        '--output', str(artifact)], check=True, stdout=subprocess.DEVNULL,
                       timeout=60, env=child_env())
        for count in WIDTHS:
            if count > args.max_neurons:
                break
            for seed in SEEDS:
                result = trial(vm, artifact, folder, count, seed, args.workers)
                print(canonical(result).decode(), flush=True)
                passed &= result['learning_pass'] and result['resource_pass']
    if not passed:
        raise SystemExit("one or more pool gates failed")


if __name__ == '__main__':
    main()
