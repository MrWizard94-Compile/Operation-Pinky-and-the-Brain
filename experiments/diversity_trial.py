"""N2 data diversity registration. Run python -m experiments.diversity_trial.

Ten paired seeds per task. Compare 12 vs 96 distinct magnitude pairs at
192 updates of 12 sign quartets each. Separate fresh interpolation and
withheld high-high corner. Primary contrast is linked 96 vs linked 12.
Report each task and region independently. Require ten wins and >=5%
median paired MSE reduction in each cell for consistent improvement.
Secondary contrasts against shallow, fixed and reset at 96 pairs use the
same rule. No tuning, retries or N2 promotion. 120 s, 256 MiB per Linux run.
"""
from hashlib import sha256
import json
import statistics

import numpy as np

from .channel_trial import Q, compute, divide, shallow, wiring
from .optimizer_trial import update


def draw(seed, task):
    rng = np.random.default_rng(seed)
    pairs = rng.integers(Q//5, Q+1, (2048, 2))
    corner = (5*pairs > 4*Q).all(axis=1)
    chosen = np.vstack((pairs[~corner][:160], pairs[corner][:64]))
    if chosen.shape != (224, 2) or len(set(map(tuple, chosen))) != 224:
        raise ValueError("incomplete or overlapping splits")
    x = np.repeat(chosen, 4, axis=0)*np.tile([[1, 1], [1, -1], [-1, 1], [-1, -1]], (224, 1))
    a, b = x.T
    if task == "product":
        y = divide(5*a*b, 8*Q)
    elif task == "signed_min":
        y = divide(5*np.sign(a*b)*np.minimum(abs(a), abs(b)), 8)
    else:
        raise ValueError("task")
    return x, y


def batches(seed, count):
    if count not in (12, 96):
        raise ValueError("pair count")
    rng = np.random.default_rng(seed+200000)
    for _ in range(2304//count):
        order = rng.permutation(count)
        for group in order.reshape(-1, 12):
            yield (group[:, None]*4+np.arange(4)).ravel()


def train(x, y, seed, count, kind, *, inspect_model=None):
    rng = np.random.default_rng(seed+100000)
    if kind == "shallow":
        weights = [rng.integers(-Q//2, Q//2, (96, 3)), np.zeros(97, dtype=np.int64)]
        kernel = shallow
    elif kind in ("linked", "fixed"):
        x = np.repeat(x, 24, axis=1)
        weights = [rng.integers(-Q, Q, (48, 2)), rng.integers(-Q//2, Q//2, (48, 5)),
                   np.zeros(49, dtype=np.int64)]
        initial = weights[1][:, 2:4].copy()
        idx = wiring(True)

        def kernel(a, b, w):
            return compute(a, b, w, indices=idx)
    else:
        raise ValueError("architecture")
    for w in weights[:-1]:
        w[:, -1] = 0
    state = [(np.zeros(w.shape), np.zeros(w.shape)) for w in weights]
    for step, rows in enumerate(batches(seed, count), 1):
        _, grads = kernel(x[rows], y[rows], weights)
        if kind == "fixed":
            grads[1][:, 2:4] = 0
        update(weights, grads, state, "adam010", step)
    if kind == "fixed" and not np.array_equal(initial, weights[1][:, 2:4]):
        raise ValueError("fixed link drift")

    def score():
        return {k: kernel(x[l:r], y[l:r], weights)[0] for k, l, r in
                (("train", 0, count*4), ("fresh", 384, 640), ("corner", 640, 896))}

    result = score()
    if inspect_model is not None:
        result["diagnostics"] = inspect_model(x, y, weights, result)
    result["weights"] = sha256(b"".join(w.tobytes() for w in weights)).hexdigest()
    if kind == "linked":
        weights[1][:, 2:4] = initial
        result["reset"] = score()
    return result


def contrast(rows, region, control):
    gains = []
    for row in rows:
        linked = row["linked96"]
        other = linked["reset"] if control == "reset" else row[control]
        gains.append(1-linked[region]/other[region])
    median = statistics.median(gains)
    wins = sum(g > 0 for g in gains)
    return dict(median=median, wins=wins, passed=wins == len(rows) == 10 and median >= .05)


def study(task, first, seen):
    rows = []
    for seed in range(first, first+10):
        x, y = draw(seed, task)
        pairs = set(map(tuple, abs(x[::4])))
        if seen.intersection(pairs):
            raise ValueError("cross-draw overlap")
        seen.update(pairs)
        row = dict(seed=seed)
        for kind in ("linked", "fixed", "shallow"):
            for count in (12, 96):
                row[kind+str(count)] = train(x, y, seed, count, kind)
        rows.append(row)
    metrics = {region: {k: contrast(rows, region, k)
                        for k in ("linked12", "fixed96", "shallow96", "reset")}
               for region in ("fresh", "corner")}
    return dict(rows=rows, metrics=metrics)


if __name__ == "__main__":
    np.seterr(all="raise")
    seen = set()
    report = {task: study(task, start, seen)
              for task, start in (("product", 7101), ("signed_min", 7201))}
    print(json.dumps(report, sort_keys=True, allow_nan=False, separators=(",", ":")))
