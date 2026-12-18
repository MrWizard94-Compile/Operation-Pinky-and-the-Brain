"""N2 optimizer registration, offline Linux CPU, 120 s and 256 MiB RSS per run.

Per task and architecture select lowest median validation MSE over five draws
(product 5101..5105, signed_min 5201..5205), breaking ties in grid order.
Score ten fresh draws starting at 6101 and 6201 only after selection. Retain
original carry comparison and same-recipe fixed-link and reset controls.
N2 screen requires all ten wins and >=5% median paired reduction vs each
tuned comparator, matched fixed and reset on each task. No trial replacement.
"""
from hashlib import sha256
import json
import statistics

import numpy as np

from .channel_trial import Q, compute, divide, examples, mul, shallow, wiring

GRID = ("carry", "adam001", "adam003", "adam010")
KINDS = ("linked", "fixed", "isolated", "shallow")


def rms(a):
    return float(np.sqrt(np.mean((a / Q)**2)))


def signal(features):
    # Rows within each quartet are ++,+-,-+,--. Additive features cancel.
    a, b, c, d = features.reshape(-1, 4, features.shape[1]).transpose(1, 0, 2)
    return dict(active=int((features > 0).any(axis=0).sum()),
                interaction=rms((a-b-c+d)/4), amplitude=rms(features))


def observe(x, weights, idx, grads, loss):
    if idx is None:
        w = weights[0]
        layers = [np.maximum(0, mul(x[:, :1], w[:, 0])+mul(x[:, 1:], w[:, 1])+w[:, 2])]
    else:
        e, m, _ = weights
        h = np.maximum(0, mul(x, e[:, 0])+e[:, 1])
        layers = [h, np.maximum(0, mul(h[:, idx], m[:, :4]).sum(2)+m[:, 4])]
    return dict(loss=loss, layers=list(map(signal, layers)), gradients=list(map(rms, grads)))


def update(weights, grads, buffers, recipe, step):
    for w, g, (m, v) in zip(weights, grads, buffers, strict=True):
        if recipe == "carry":
            numerator = g+m
            delta = divide(numerator, 16)
            m[:] = numerator-16*delta
        else:
            rate = {"adam001": .001, "adam003": .003, "adam010": .01}[recipe]
            grad = g/Q
            m[:] = .9*m+.1*grad
            v[:] = .999*v+.001*grad**2
            change = (m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8)
            delta = np.rint(Q*rate*change).astype(np.int64)
        w -= delta


def run(task, seed, kind, recipe, trace=False):
    if kind not in KINDS or recipe not in GRID:
        raise ValueError("unknown arm")
    x, y = examples(seed, task)
    rng = np.random.default_rng(seed+100000)
    if kind == "shallow":
        weights = [rng.integers(-Q//2, Q//2, (96, 3)), np.zeros(97, dtype=np.int64)]
        idx = None
        kernel = shallow
    else:
        x = np.repeat(x, 24, axis=1)
        weights = [rng.integers(-Q, Q, (48, 2)), rng.integers(-Q//2, Q//2, (48, 5)),
                   np.zeros(49, dtype=np.int64)]
        original = weights[1][:, 2:4].copy()
        idx = wiring(kind != "isolated")

        def kernel(a, b, w):
            return compute(a, b, w, indices=idx)
    for w in weights[:-1]:
        w[:, -1] = 0
    dtype = np.int64 if recipe == "carry" else np.float64
    buffers = [(np.zeros_like(w, dtype=dtype), np.zeros_like(w, dtype=dtype)) for w in weights]
    history = {}
    for step in range(193):
        loss, grads = kernel(x[:48], y[:48], weights)
        if trace and step in (0, 1, 16, 64, 192):
            history[step] = observe(x[:48], weights, idx, grads, loss)
        if step == 192:
            break
        if kind == "fixed":
            grads[1][:, 2:4] = 0
        update(weights, grads, buffers, recipe, step+1)
    result = dict(mse=kernel(x[48:], y[48:], weights)[0], train=loss)
    if trace:
        result["trace"] = history
    if kind == "fixed" and not np.array_equal(weights[1][:, 2:4], original):
        raise ValueError("frozen link drift")
    result["weights"] = sha256(b"".join(w.tobytes() for w in weights)).hexdigest()
    if kind == "linked":
        weights[1][:, 2:4] = original
        result["reset"] = kernel(x[48:], y[48:], weights)[0]
    return result


def select(task, start):
    scores = {}
    chosen = {}
    for kind in KINDS:
        scores[kind] = {r: [run(task, s, kind, r)["mse"] for s in range(start, start+5)]
                        for r in GRID}
        chosen[kind] = min(GRID, key=lambda r: statistics.median(scores[kind][r]))
    return dict(validation=scores, chosen=chosen)


def evaluate(task, start, chosen):
    rows = []
    for seed in range(start, start+10):
        row = dict(seed=seed)
        for kind in KINDS:
            row[kind] = run(task, seed, kind, chosen[kind], trace=kind in ("linked", "shallow"))
        row["matched"] = run(task, seed, "fixed", chosen["linked"])
        row["carry"] = run(task, seed, "linked", "carry", trace=True)
        rows.append(row)
    return rows


def summarize(rows):
    result = {}
    for key in ("fixed", "isolated", "shallow", "matched", "reset", "carry"):
        gains = [1-row["linked"]["mse"]/(row["linked"]["reset"] if key == "reset"
                                         else row[key]["mse"]) for row in rows]
        result[key] = dict(median=statistics.median(gains), wins=sum(g > 0 for g in gains))
    passed = all(m["median"] >= .05 and m["wins"] == 10 for k, m in result.items() if k != "carry")
    return dict(comparisons=result, passed=passed)


if __name__ == "__main__":
    np.seterr(all="raise")
    tasks = {"product": 5101, "signed_min": 5201}
    studies = {t: select(t, s) for t, s in tasks.items()}
    for task, study in studies.items():
        rows = evaluate(task, tasks[task]+1000, study["chosen"])
        study.update(summarize(rows))
        study["rows"] = rows
    print(json.dumps(studies, sort_keys=True, allow_nan=False, separators=(",", ":")))
