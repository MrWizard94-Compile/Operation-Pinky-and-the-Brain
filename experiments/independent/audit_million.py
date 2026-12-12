"""Optional NumPy integer oracle. No output from this audit is used in training."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import time

import numpy as np

from million import packed
from neural_scaling_experiment import dataset, mse, affine_baseline
from scaled_neural import canonical, load_checkpoint


def div(a, b=4096):
    return np.sign(a) * (np.abs(a) // b)


def pages(n):
    for i in range(0, n, 64):
        yield slice(i, min(n, i+64))


def activations(w, x):
    hidden = w[:, :288].reshape(-1, 96, 3)
    values = div(hidden[:, None, :, 0] * x[None, :, None, 0])
    values += div(hidden[:, None, :, 1] * x[None, :, None, 1])
    return np.maximum(0, values + hidden[:, None, :, 2])


def predict(states, x):
    totals = np.zeros(len(x), dtype=np.int64)
    for page in pages(len(states)):
        w = states[page, 0].astype(np.int64)
        h = activations(w, x)
        totals += div(h*w[:, None, 288:384]).sum(axis=(0, 2)) + w[:, 384].sum()
    return div(totals, len(states))


def update(states, x, residual):
    changed = nonzero = maximum = 0
    for page in pages(len(states)):
        w, v = states[page].astype(np.int64).transpose(1, 0, 2)
        h = activations(w, x)
        err = residual[None, :, None]
        delta = div(err*w[:, None, 288:384]) * (h > 0)
        g = np.empty_like(w)
        g[:, :288:3] = div(delta*x[None, :, None, 0]).sum(axis=1)
        g[:, 1:288:3] = div(delta*x[None, :, None, 1]).sum(axis=1)
        g[:, 2:288:3] = delta.sum(axis=1)
        g[:, 288:384] = div(h*err).sum(axis=1)
        g[:, 384] = residual.sum()
        avg = div(g, len(x))
        velocity = div(v, 2) + avg
        step = div(velocity, 4)
        nonzero += np.count_nonzero(avg)
        maximum = max(maximum, int(np.abs(avg).max()))
        changed += np.count_nonzero(step)
        for i, values in enumerate((w-step, velocity)):
            if values.min() < -(2**31) or values.max() >= 2**31:
                raise OverflowError('oracle cell outside int32')
            states[page, i] = values
    return dict(nonzero_gradients=int(nonzero), peak_abs_gradient_q12=maximum, updates=int(changed))


def audit(record, directory):
    start = time.monotonic()
    n = record['blocks']
    train, valid, hold = dataset(331)
    train = train[:16]
    fresh = dataset(359)[0]
    if {r.features for r in fresh} & {r.features for r in train+valid+hold}:
        raise AssertionError('fresh rows overlap')
    parent = packed(331, n, (train, valid, hold))
    states = np.frombuffer(parent.banks.data, dtype='<i4').reshape(n, 2, 385).copy()
    x = np.array([s.features for s in train], dtype=np.int64)
    labels = np.array([s.targets[0] for s in train], dtype=np.int64)
    history = []
    for epoch in range(5):
        scores = predict(states, x)
        if mse(scores.tolist(), train) != record['training'][epoch]:
            raise AssertionError(('loss', epoch))
        if epoch in (2, 4):
            path = directory / f's4-{n}-{epoch}.bin'
            state = load_checkpoint(path, parent)
            expected = record['checkpoints'][epoch//2-1]
            if (state.epoch != epoch or sha256(path.read_bytes()).hexdigest() != expected['sha256']
                    or states.tobytes() != state.banks.data):
                raise AssertionError(('full checkpoint parity', epoch))
            del state
        if epoch < 4:
            history.append(update(states, x, scores-labels))
    results = {}
    for name, rows in [('validation', valid), ('heldout', hold), ('fresh', fresh)]:
        scores = predict(states, np.array([s.features for s in rows], dtype=np.int64))
        results[name] = mse(scores.tolist(), rows)
        if name != 'fresh' and results[name] != record[name]:
            raise AssertionError(name)
    return dict(numpy=np.__version__, blocks=n, gradients=history, **results,
                fresh_affine=affine_baseline(train, fresh), checked_cells_per_checkpoint=states.size,
                wall_s=time.monotonic()-start, peak_host_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('record', type=Path)
    args = parser.parse_args()
    print(canonical(audit(json.loads(args.record.read_text()), args.directory)).decode())
