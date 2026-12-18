"""Selective recall v1. See SELECTIVE-PROTOCOL.md."""
import json
import sys

import numpy as np

from .retention import paired, predict, train, writes

SEEDS = tuple(range(9601, 9611))


def stream(rng, keys, length, groups):
    # Every key appears in the prefix. All 2**keys final value assignments
    # share one history, with an independent bit per key and no label input.
    histories = []
    for _ in range(groups):
        ids = np.concatenate((rng.permutation(keys), rng.integers(0, keys, length-keys)))
        values = rng.choice([-1., 1.], length)
        last = [length-1-np.argmax(ids[::-1] == k) for k in range(keys)]
        group = np.tile(np.stack((ids, values), axis=1)[:, None, :], (1, 2**keys, 1))
        for k, index in enumerate(last):
            group[index, :, 1] = 2*((np.arange(2**keys) >> k) & 1)-1
        histories.append(group)
    return np.concatenate(histories, axis=1)


def encode(events, keys, shared=False):
    n, batch, _ = events.shape
    target = np.arange(keys)
    matches = events[:, :, 0, None] == target
    if shared:
        matches = np.ones_like(matches)
    signs = np.broadcast_to(events[:, :, 1, None], matches.shape)
    features = np.stack((signs, matches, np.zeros_like(signs)), axis=-1)
    return features.reshape(n, batch*keys, 3)


def oracle(events, keys):
    labels = []
    for history in events.transpose(1, 0, 2):
        latest = {}
        for key, sign in history:
            if key not in range(keys) or sign not in (-1, 1):
                raise ValueError("invalid update")
            latest[int(key)] = int(sign > 0)
        if len(latest) != keys:
            raise ValueError("unassigned key")
        labels.append([latest[k] for k in range(keys)])
    return np.array(labels, dtype=float)


def fit(seed):
    rng = np.random.default_rng(seed)
    batches = []
    for _ in range(96):
        for keys, length, groups in ((2, 6, 3), (3, 12, 1)):
            events = stream(rng, keys, length, groups)
            batches.append((encode(events, keys), oracle(events, keys).ravel()))
    return train(seed, "write", batches)


def evaluate(w, events):
    y = oracle(events, 4)
    x = encode(events, 4)
    state = writes(w, x, np.zeros(y.size))[-1][-1].reshape(y.shape)
    shared = predict(w, encode(events, 4, True), y.ravel())[0].reshape(y.shape)
    mask = events[-1, :, 0, None] != np.arange(4)
    if not np.isfinite(state).all() or not np.isfinite(shared).all():
        raise ValueError("nonfinite state")
    results = {}
    for label, decision in (("learned", state >= 0), ("shared", shared >= .5),
                            ("wrong_key", np.roll(state, 1, axis=1) >= 0),
                            ("last", events[-1, :, 1, None] > 0)):
        ok = decision == y
        results[label] = [int(ok.sum()), int(ok[mask].sum()), int(ok.all(1).sum())]
    return results


def summarize(rows):
    if sorted(rows) != list(SEEDS):
        raise ValueError("incomplete draws")
    report = {}
    for length in ("16", "48"):
        cells = [r[length] for r in rows.values()]
        totals = {m: [sum(c[m][i] for c in cells) for i in range(3)]
                  for m in ("learned", "shared", "wrong_key", "last")}
        delta = paired([c["learned"][1]-c["last"][1] for c in cells])
        correct, competing, exact = totals["learned"]
        report[length] = dict(counts=totals, delta=delta, passed=correct >= 4608 and
                              competing >= 3456 and exact >= 1024 and delta[0] >= 384 and delta[1] > 0)
    return report


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in SEEDS:
        weights = fit(seed)
        test = np.random.default_rng(seed+100000)
        rows[seed] = {str(n): evaluate(weights, stream(test, 4, n, 8)) for n in (16, 48)}
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True, separators=(",", ":")))
