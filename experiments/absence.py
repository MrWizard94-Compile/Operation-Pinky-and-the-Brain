"""Presence-aware recall. Zero means absent internally, signs are live values."""
import json
import sys

import numpy as np

from .retention import predict, train
from .selective import encode

SEEDS = tuple(range(9801, 9811))


def generate(rng, n, count):
    # Independent anonymous addresses for each history. The fourth never occurs.
    data = np.empty((n, count, 2), dtype=int)
    for i in range(count):
        live, removed, restored, _ = rng.permutation(4)
        keys = rng.choice([live, removed, restored], n)
        signs = rng.choice([-1, 0, 1], n)
        # Each active key gets two guaranteed events, interleaved randomly.
        keys[:6] = [live, removed, restored]*2
        rng.shuffle(keys)
        for key, ending in ((live, [1, 1]), (removed, [1, 0]), (restored, [0, 1])):
            indices = np.flatnonzero(keys == key)[-2:]
            signs[indices] = rng.choice([-1, 1], 2)*ending
        data[:, i] = np.column_stack((keys, signs))
    return data


def oracle(data):
    labels, categories = [], []
    for events in data.transpose(1, 0, 2):
        history = [[] for _ in range(4)]
        for k, v in events:
            history[k].append(v)
        labels.append([h[-1] if h else 0 for h in history])
        categories.append(["never" if not h else "deleted" if not h[-1] else
                           "restored" if len(h)>1 and h[-2] == 0 else "live" for h in history])
    return np.array(labels), np.array(categories)


def features(data, shared=False):
    sign = encode(data, 4, shared)
    present = sign.copy()
    present[:, :, 0] = np.where(sign[:, :, 0] == 0, -1., 1.)
    return sign, present


def fit(seed):
    rng = np.random.default_rng(seed)
    batches = [[], []]
    for _ in range(64):
        for n in (6, 9, 12):
            data = generate(rng, n, 8)
            labels = oracle(data)[0].ravel()
            for arm, x, y in zip(batches, features(data), (labels > 0, labels != 0), strict=True):
                arm.append((x, y.astype(float)))
    return [train(seed+i*10000, "write", batch) for i, batch in enumerate(batches)]


def classify(models, data, shared=False):
    p, q = [predict(w, x, np.zeros(x.shape[1]))[0].reshape(-1, 4)
            for w, x in zip(models, features(data, shared), strict=True)]
    if not (np.isfinite(p).all() and np.isfinite(q).all()):
        raise ValueError("invalid prediction")
    signs = np.where(p >= .5, 1, -1)
    return np.where(q >= .5, signs, 0), signs


def trial(seed):
    models = fit(seed)
    rng = np.random.default_rng(seed+100000)
    result = {}
    for n in (16, 48):
        data = generate(rng, n, 64)
        y, groups = oracle(data)
        both, forced = classify(models, data)
        shared, _ = classify(models, data, True)
        stale = np.zeros_like(y)
        for events in data:
            for i, (k, v) in enumerate(events):
                if v:
                    stale[i, k] = v
        result[str(n)] = {name: {g: int(np.sum((pred == y) & (groups == g)))
                                for g in ("never", "deleted", "restored", "live")}
                          for name, pred in (("dual", both), ("forced", forced),
                                             ("shared", shared), ("ignore_delete", stale))}
    return result


def score(rows):
    if tuple(sorted(rows)) != SEEDS:
        raise ValueError("missing seed")
    totals = {}
    for n in ("16", "48"):
        counts = {m: {g: sum(row[n][m][g] for row in rows.values())
                      for g in ("never", "deleted", "restored", "live")}
                  for m in ("dual", "forced", "shared", "ignore_delete")}
        d = counts["dual"]
        totals[n] = dict(counts=counts, passed=min(d["never"], d["deleted"]) >= 608
                         and min(d["live"], d["restored"]) >= 576)
    return totals


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in SEEDS:
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=score(rows)), sort_keys=True, separators=(",", ":")))
