"""One mean prediction and one common residual across independently weighted Aether blocks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from dataclasses import replace
from hashlib import sha256
from itertools import islice
from pathlib import Path
import random
import resource
import subprocess
import tempfile
import time

from coupled import block_layout
from neural_scaling_experiment import affine_baseline, dataset, mse, utilization
from scaled_neural import (FOOTER, Native, Q, Sample, Snapshot, State, canonical, child_env,
                           encode_samples, load_checkpoint, pack, save_checkpoint, unpack)
from scaling_oracle import graph_forward, oracle_predictions, oracle_update, quantized, trunc

WIDTH = 96
COUNTS = (1, 16, 128)
SEEDS = (307, 311, 313)


def initial(seed, count, splits):
    layout = block_layout(WIDTH)
    rng = random.Random(seed)
    keys = layout.compile().parameters

    def bank():
        weights = tuple(rng.randint(-1400, 1400) if k[0] in 'xy' else
                        rng.randint(-640, 640) if k.startswith('b') and k != 'bias' else 0
                        for k in keys)
        return State(weights, (0,)*len(keys))

    identity = sha256(b'mean-v1' + canonical([len(s) for s in splits]) +
                      b''.join(encode_samples(layout, s) for s in splits)).hexdigest()
    return Snapshot(layout, identity, seed, 0, 0, Q//4, tuple(bank() for _ in range(count)))


def remaining(deadline):
    budget = deadline - time.monotonic()
    if budget <= 0:
        raise TimeoutError("trial deadline")
    return budget


class Engine:
    def __init__(self, cli, root, workers):
        self.vm = Native(cli, root)
        self.workers = workers
        self.artifact = self.vm.root / "reduce.aeth"
        src = Path(__file__).resolve().with_name("reduce.ae")
        subprocess.run([str(self.vm.cli), "compile", str(src), "--output", str(self.artifact)],
                       timeout=60, env=child_env(), stdout=subprocess.DEVNULL, check=True)

    def reduce(self, parts, rows, deadline):
        count = len(parts)
        if not count or not rows or any(len(block) != len(rows) for block in parts):
            raise ValueError("partial prediction shape")
        means, targets = [], []
        # Keep immutable guest byte buffers small, including on wide inputs.
        stride = 1+count
        for start in range(0, len(rows), 16):
            chunk = rows[start:start+16]
            cells = [count]
            for j, row in enumerate(chunk, start):
                cells.append(row.targets[0])
                cells.extend(block[j] for block in parts)
            with tempfile.TemporaryDirectory(dir=self.vm.root) as tmp:
                inp, out = Path(tmp)/"input", Path(tmp)/"output"
                inp.mkdir()
                out.mkdir()
                (inp/"parts.bin").write_bytes(pack(cells))
                size = 4*len(chunk)*stride
                run = subprocess.run([str(self.vm.cli), "run", str(self.artifact),
                                      "--grant-read", str(inp), "--grant-write", str(out)],
                                     cwd=tmp, env=child_env(), capture_output=True,
                                     timeout=min(60, remaining(deadline)))
                if run.returncode or run.stderr or run.stdout.decode().splitlines() != [FOOTER+str(size)]:
                    raise RuntimeError(f"reduction rejected {run.stderr!r} {run.stdout!r}")
                data = unpack((out/"means.bin").read_bytes())
                if len(data)*4 != size:
                    raise ValueError("reduction frame")
            for j, row in enumerate(chunk):
                offset = j*stride
                mean = data[offset]
                local = data[offset+1:offset+stride]
                values = cells[offset+2:offset+stride+1]
                if mean != trunc(sum(values), count) or any(
                        p-t != mean-row.targets[0] for p,t in zip(values, local, strict=True)):
                    raise AssertionError("mean or common residual mismatch")
                means.append(mean)
                targets.append(local)
        return tuple(means), tuple(targets)

    def infer(self, state, rows, deadline):
        unchanged, raw = self.vm.execute(state, rows[:1], rows, 0, tile=2,
                                         workers=self.workers, timeout=remaining(deadline))
        if unchanged != state:
            raise AssertionError("inference modified optimizer")
        parts = tuple(raw[i:i+len(rows)] for i in range(0, len(raw), len(rows)))
        for bank, part in zip(state.banks, parts, strict=True):
            if part != oracle_predictions(state.layout, bank, rows):
                raise AssertionError("block prediction mismatch")
        return self.reduce(parts, rows, deadline)

    def step(self, state, train, targets, evaluation, deadline):
        if len(targets) != len(train) or any(len(t) != len(state.banks) for t in targets):
            raise ValueError("target shape")

        def dispatch(i):
            bank = state.banks[i]
            local = replace(state, banks=(bank,))
            batch = tuple(Sample(r.features, (t[i],)) for r,t in zip(train, targets))
            # Each wrapper has a private completion counter. Artifacts are immutable.
            after, predictions = copy(self.vm).execute(local, batch, evaluation, 1,
                                                       timeout=remaining(deadline))
            expected = oracle_update(state.layout, bank, batch, state.rate, state.loss)
            if after.banks != (expected,) or predictions != oracle_predictions(state.layout, expected, evaluation):
                raise AssertionError(f"block {i} parameter, velocity or prediction mismatch")
            return after.banks[0], predictions

        banks, parts = [], []
        indices = iter(range(len(state.banks)))
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while window := tuple(islice(indices, self.workers)):
                for bank, scores in pool.map(dispatch, window):
                    banks.append(bank)
                    parts.append(scores)
        return replace(state, epoch=state.epoch+1, banks=tuple(banks)), self.reduce(parts, evaluation, deadline)


def trial(engine, folder, seed, count):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start+240
    train, valid, hold = splits = dataset(seed)
    parent = state = initial(seed, count, splits)
    scores, targets = engine.infer(parent, train+valid+hold, deadline)
    baseline = mse(scores[48:], hold)
    losses = [mse(scores[:32], train)]
    path = folder/f"mean-{count}-{seed}.bin"
    for epoch in range(1, 9):
        evaluation = train if epoch < 8 else train+valid+hold
        state, (scores, targets) = engine.step(state, train, targets[:32], evaluation, deadline)
        losses.append(mse(scores[:32], train))
        if epoch in (4, 8):
            save_checkpoint(path, state)
            restored = load_checkpoint(path, parent)
            if restored != state:
                raise AssertionError("checkpoint parity")
            state = restored
            if epoch == 4:
                midpoint = sha256(path.read_bytes()).hexdigest()
                # Regenerate residuals after the interruption with no in-memory activations.
                replay, targets = engine.infer(restored, train, deadline)
                if replay != scores:
                    raise AssertionError("reloaded predictions")
    model = state.layout.compile()
    hidden, head, positive = 0, 0, 0
    for old, new in zip(parent.banks, state.banks):
        changed = [a != b for a,b in zip(old.weights, new.weights)]
        hidden += sum(changed[:3*WIDTH])
        head += sum(changed[3*WIDTH:])
        weights = dict(zip(model.parameters, new.weights))
        for row in train:
            values = graph_forward(state.layout, row.features, weights, quantized)
            positive += sum(values[node.id] > 0 for node in state.layout.neurons[:-1])
    final = mse(scores[48:], hold)
    stats = utilization(usage, time.monotonic()-start)
    record = dict(seed=seed, blocks=count, neurons=count*(WIDTH+1), connections=count*model.connections,
                  reduction_inputs=count, trainable=count*len(model.parameters), workers=engine.workers,
                  hidden_changed=hidden, output_changed=head, positive_final_train=positive,
                  relu_final_train=WIDTH*count*len(train), training_mse=losses,
                  validation_mse=mse(scores[32:48], valid), initial_mse=baseline, heldout_mse=final,
                  affine_mse=affine_baseline(train, hold), midpoint_sha256=midpoint,
                  checkpoint_sha256=sha256(path.read_bytes()).hexdigest(), checkpoint_bytes=path.stat().st_size,
                  passed=bool(hidden and head and final<=0.8*baseline and stats["wall_s"]<=240
                              and stats["peak_child_rss_kib"]<=262144), **stats)
    return record, state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", required=True, type=Path)
    parser.add_argument("--workers", type=int, choices=range(1,9), default=8)
    parser.add_argument("--max-blocks", type=int, choices=COUNTS, default=16)
    parser.add_argument("--checkpoint-dir", type=Path)
    args = parser.parse_args()
    passed = True
    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(args.cli, Path(tmp), args.workers)
        folder = args.checkpoint_dir or Path(tmp)
        folder.mkdir(parents=True, exist_ok=True)
        for count in COUNTS:
            if count > args.max_blocks:
                break
            for seed in SEEDS:
                record, _ = trial(engine, folder, seed, count)
                print(canonical(record).decode(), flush=True)
                passed &= record['passed']
    if not passed:
        raise SystemExit("one or more independent training gates failed")


if __name__ == "__main__":
    main()
