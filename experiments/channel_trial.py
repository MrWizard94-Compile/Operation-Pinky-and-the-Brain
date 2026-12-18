"""N2 development registration. Run with python -m experiments.channel_trial.

Two synthetic tasks, ten paired draws each, 192 full batches of 48 examples,
128 evaluation examples. All signs of each magnitude pair stay together.
Q20 carry, zero biases, 1/16 step. Report every arm. Require >=5% median
MSE reduction against each trained comparator AND resetting cross weights,
with all ten paired gains positive per task. Stop on arithmetic failure.
Linux CPU, one process, 120 seconds, 256 MiB RSS. No model selection.
"""
from hashlib import sha256
import json
import statistics

import numpy as np

from .conditioning import Q, compute, divide, mul


def wiring(linked):
    row = np.arange(48)[:, None]
    groups = (row // 24) ^ np.array([0, 0, int(linked), int(linked)])
    return groups * 24 + (row + np.arange(4)) % 24


def examples(seed, task):
    rng = np.random.default_rng(seed)
    a, b = rng.integers(Q//5, Q+1, (2, 44))
    if len(set(zip(a, b))) != 44:
        raise ValueError("duplicate pair")
    u = np.repeat(a, 4)*np.tile([1, 1, -1, -1], 44)
    v = np.repeat(b, 4)*np.tile([1, -1, 1, -1], 44)
    if task == "product":
        y = divide(5*u*v, 8*Q)
    elif task == "signed_min":
        y = np.sign(u*v)*divide(5*np.minimum(abs(u), abs(v)), 8)
    else:
        raise ValueError("task")
    return np.column_stack((u, v)), y


def shallow(x, y, params):
    hidden, out = params
    z = np.maximum(0, mul(x[:, :1], hidden[:, 0]) +
                   mul(x[:, 1:], hidden[:, 1]) + hidden[:, 2])
    err = mul(z, out[:-1]).sum(1) + out[-1] - y
    dz = mul(err[:, None], out[:-1]) * (z > 0)
    dh = np.stack((mul(dz, x[:, :1]), mul(dz, x[:, 1:]), dz), axis=2)
    do = np.column_stack((mul(err[:, None], z), err))
    return float(np.mean((err/Q)**2)), [divide(g.sum(0), len(x)) for g in (dh, do)]


def arm(x, y, seed, kind):
    rng = np.random.default_rng(seed + 100000)
    if kind == "shallow":
        params = [rng.integers(-Q//2, Q//2, (96, 3)), np.zeros(97, dtype=np.int64)]
        kernel = shallow
    elif kind in ("linked", "fixed", "isolated"):
        x = np.repeat(x, 24, axis=1)
        params = [rng.integers(-Q, Q, (48, 2)), rng.integers(-Q//2, Q//2, (48, 5)),
                  np.zeros(49, dtype=np.int64)]
        initial = params[1][:, 2:4].copy()
        idx = wiring(kind != "isolated")

        def kernel(inputs, targets, weights):
            return compute(inputs, targets, weights, indices=idx)
    else:
        raise ValueError("arm")
    for w in params[:-1]:
        w[:, -1] = 0
    residual = [np.zeros_like(w) for w in params]
    if sum(w.size for w in params) != 385:
        raise ValueError("slot count")
    for _ in range(192):
        _, grads = kernel(x[:48], y[:48], params)
        if kind == "fixed":
            grads[1][:, 2:4] = 0
        for w, r, g in zip(params, residual, grads, strict=True):
            numerator = g+r
            delta = divide(numerator, 16)
            w -= delta
            r[:] = numerator - 16*delta
    result = dict(mse=kernel(x[48:], y[48:], params)[0],
                  state=sha256(b"".join(w.tobytes() for w in params+residual)).hexdigest())
    if kind in ("linked", "fixed"):
        cross = params[1][:, 2:4]
        result["changed"] = int(np.count_nonzero(cross != initial))
        if kind == "fixed" and result["changed"]:
            raise ValueError("frozen weights changed")
        if kind == "linked":
            cross[:] = initial
            result["reset"] = kernel(x[48:], y[48:], params)[0]
    return result


def study(task, start):
    rows = []
    for seed in range(start, start+10):
        x, y = examples(seed, task)
        row = dict(seed=seed, zero=float(np.mean((y[48:]/Q)**2)))
        for name in ("linked", "fixed", "isolated", "shallow"):
            row[name] = arm(x, y, seed, name)
        rows.append(row)
    metrics = {}
    for name in ("fixed", "isolated", "shallow", "reset"):
        gains = [1-r["linked"]["mse"]/(r["linked"]["reset"] if name == "reset"
                                      else r[name]["mse"]) for r in rows]
        metrics[name] = dict(median=statistics.median(gains), wins=sum(g > 0 for g in gains),
                             passed=min(gains) > 0 and statistics.median(gains) >= .05)
    return dict(rows=rows, metrics=metrics, passed=all(v["passed"] for v in metrics.values()))


if __name__ == "__main__":
    print(json.dumps(dict(product=study("product", 4201), signed_min=study("signed_min", 4301)),
                     sort_keys=True, allow_nan=False, separators=(",", ":")))
