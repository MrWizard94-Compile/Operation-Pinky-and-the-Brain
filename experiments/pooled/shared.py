"""Train tied hidden projections and one readout with native group adjoints."""
import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import resource
import subprocess
import tempfile
import time

from train import (GROUPS, SEEDS, WIDTHS, affine_baseline, dataset, mse, population,
                   project, readout, remaining, utilization)
from scaled_neural import (Edge, FOOTER, Layout, Native, Neuron, Q, Snapshot, State, canonical,
                           child_env, load_checkpoint, pack, save_checkpoint, unpack)
from scaling_oracle import oracle_predictions, oracle_update, quantized, trunc


def slot_layout():
    # Checkpoint slot order only. The group pooling rule is bound in the dataset identity.
    hidden = tuple(Neuron(name, "ridge", "linear", name+".center", tuple(
        Edge(name+k, k, name+k) for k in ("x", "y"))) for name in readout().inputs)
    return Layout(("x", "y"), (*hidden, *readout().neurons), ("out",))


def split(bank):
    k = GROUPS*3
    return (State(bank.weights[:k], bank.momentum[:k]),
            State(bank.weights[k:], bank.momentum[k:]))


def join(hidden, head):
    return State(hidden.weights+head.weights, hidden.momentum+head.momentum)


def reference_hidden(hidden, head, sizes, rows, active, predictions):
    gradients = [0]*len(hidden.weights)
    for row, counts, output in zip(rows, active, predictions, strict=True):
        error = output - row.targets[0]
        for i, n in enumerate(sizes):
            delta = trunc(error*head.weights[i]*counts[i], Q*n)
            for j, feature in enumerate((*row.features, Q)):
                gradients[3*i+j] += quantized(delta, feature)
    velocity = tuple(trunc(v, 2)+trunc(g, len(rows)) for v, g in zip(hidden.momentum, gradients))
    return State(tuple(w-trunc(v, 4) for w, v in zip(hidden.weights, velocity)), velocity)


def backward(vm, artifact, hidden, head, sizes, rows, active, predictions, deadline):
    packet = []
    for i, n in enumerate(sizes):
        packet.extend((n, head.weights[i]))
        for k in range(3*i, 3*i+3):
            packet.extend((hidden.weights[k], hidden.momentum[k]))
        packet.extend(counts[i] for counts in active)
    with tempfile.TemporaryDirectory(dir=vm.root) as tmp:
        inp, out = Path(tmp)/"in", Path(tmp)/"out"
        inp.mkdir()
        out.mkdir()
        (inp/"groups.bin").write_bytes(pack(packet))
        (inp/"rows.bin").write_bytes(pack(v for row, prediction in zip(rows, predictions, strict=True)
                                          for v in (*row.features, *row.targets, prediction)))
        run = subprocess.run([str(vm.cli), "run", str(artifact), "--grant-read", str(inp),
                              "--grant-write", str(out)], cwd=tmp, capture_output=True,
                             timeout=min(60, remaining(deadline)), env=child_env())
        if run.returncode or run.stderr or run.stdout.decode().splitlines() != [FOOTER+str(GROUPS*24)]:
            raise RuntimeError(f"backward refused {run.stdout!r} {run.stderr!r}")
        result = unpack((out/"update.bin").read_bytes())
        got = State(result[::2], result[1::2])
        if got != reference_hidden(hidden, head, sizes, rows, active, predictions):
            raise AssertionError("hidden adjoint or optimizer mismatch")
        return got


def trial(vm, forward, reverse, folder, count, seed, workers):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start + 240
    train, valid, hold = dataset(seed)
    rows = train+valid+hold
    groups = population(count, seed)
    sizes = tuple(g[-1] for g in groups)
    identity = sha256(canonical(["tied-midpoint-v1", groups, len(train), len(valid),
                                 [(r.features, r.targets) for r in rows]])).hexdigest()
    weights = tuple(x for g in groups for x in g[:3]) + (0,)*(GROUPS+1)
    initial = Snapshot(slot_layout(), identity, seed, 0, 0, Q//4,
                       (State(weights, (0,)*len(weights)),))
    state = initial
    path = folder / f"shared-{count}-{seed}.bin"
    history = []
    for epoch in range(9):
        hidden, head = split(state.banks[0])
        params = tuple((*hidden.weights[3*i:3*i+3], n) for i, n in enumerate(sizes))
        sample = rows if epoch in (0, 8) else train
        cache, activity, active = project(vm, forward, params, sample, workers, deadline)
        head_snap = replace(state, layout=readout(), banks=(head,))
        _, outputs = vm.execute(head_snap, cache[:32], cache, 0, timeout=remaining(deadline))
        if outputs != oracle_predictions(head_snap.layout, head, cache):
            raise AssertionError("prediction parity")
        history.append(dict(epoch=epoch, train=mse(outputs[:32], train),
                            active_training=sum(activity[:32])))
        if epoch == 8:
            break
        if epoch == 0:
            baseline = mse(outputs[48:], hold)
            fixed, control = vm.execute(head_snap, cache[:32], cache, 8, timeout=remaining(deadline))
            ref = head
            for _ in range(8):
                ref = oracle_update(head_snap.layout, ref, cache[:32], state.rate, 0)
            if fixed.banks != (ref,) or control != oracle_predictions(head_snap.layout, ref, cache):
                raise AssertionError("matched control parity")
        next_hidden = backward(vm, reverse, hidden, head, sizes, train, active[:32],
                               outputs[:32], deadline)
        updated, _ = vm.execute(head_snap, cache[:32], cache[:1], 1, timeout=remaining(deadline))
        if updated.banks[0] != oracle_update(head_snap.layout, head, cache[:32], state.rate, 0):
            raise AssertionError("head update parity")
        state = replace(state, banks=(join(next_hidden, updated.banks[0]),), epoch=epoch+1)
        if state.epoch == 4:
            save_checkpoint(path, state)
            restored = load_checkpoint(path, initial)
            if restored != state:
                raise AssertionError("midpoint restore")
            midpoint = sha256(path.read_bytes()).hexdigest()
            state = restored
    save_checkpoint(path, state)
    if load_checkpoint(path, initial) != state:
        raise AssertionError("final restore")
    final = mse(outputs[48:], hold)
    changes = [a != b for a, b in zip(weights, state.banks[0].weights)]
    moved = sum(changes[:3*GROUPS])
    stats = utilization(usage, time.monotonic()-start)
    return dict(neurons=count, seed=seed, batch=32, workers=workers, epochs=8, history=history,
                initial_heldout=baseline, final_heldout=final, validation=mse(outputs[32:48], valid),
                frozen_heldout=mse(control[48:], hold), affine=affine_baseline(train, hold),
                hidden_trainable=3*GROUPS, hidden_changed=moved, head_trainable=GROUPS+1,
                head_changed=sum(changes[3*GROUPS:]), checkpoint_bytes=path.stat().st_size,
                feature_identity=identity, midpoint_sha256=midpoint,
                final_sha256=sha256(path.read_bytes()).hexdigest(),
                relu_evaluations=(2*len(rows)+7*len(train))*(count-1),
                learning_pass=bool(moved and final<=baseline*0.8),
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
        forward, reverse = vm.root/"features.aeth", vm.root/"backward.aeth"
        for artifact in (forward, reverse):
            source = Path(__file__).resolve().with_name(artifact.stem+".ae")
            subprocess.run([str(vm.cli), 'compile', str(source), '--output', str(artifact)],
                           check=True, stdout=subprocess.DEVNULL, timeout=60, env=child_env())
        for count in WIDTHS:
            if count > args.max_neurons:
                break
            for seed in SEEDS:
                result = trial(vm, forward, reverse, folder, count, seed, args.workers)
                print(canonical(result).decode(), flush=True)
                passed &= result['learning_pass'] and result['resource_pass']
    if not passed:
        raise SystemExit("one or more shared gates failed")


if __name__ == '__main__':
    main()
