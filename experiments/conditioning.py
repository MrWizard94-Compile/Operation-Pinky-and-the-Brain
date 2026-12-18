"""N0 archived score audit and N1 offline development probe. Python 3.12, NumPy 2.3.5.

Registration before running training. Five paired seeds 3101..3105, 97 neurons,
48 product training and 128 development rows per seed, 48 full-batch updates.
Compare Q20 truncation with carried step remainder at identical rate 1/128.
Primary exploratory criterion: all five lower development MSE and median
relative gain >=5%. More moving links alone cannot pass. No primary holdout.
CPU only, single process, 60s elapsed and 256 MiB RSS on Linux.
"""
import hashlib
import json
from pathlib import Path
import statistics
import tempfile

import numpy as np

DOCS = Path(__file__).resolve().parents[1] / "docs"
Q = 2**20


def audit():
    output = {}
    for file, digest, arms, seeds, offset in (
        ("FRESH", "a8999b1a239d2dc636fce647a6a8566024fc1017093c2a913e88925bd03858aa",
         ("small", "large"), [457, 461, 463], 0),
        ("EXCHANGE", "6048e94b7c26724ac538fc7d50ab88c5bc2e0ac18a88c1fad6e4243177b53a8a",
         ("shallow", "linked", "isolated"), [2027, 2039, 2053], 48),
    ):
        raw = (DOCS / (file + "-RESULTS.json")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(file + " evidence changed")
        data = json.loads(raw)
        rows = data["runs"][:3]
        if [r["seed"] for r in rows] != seeds:
            raise ValueError("seed mismatch")
        gains = []
        for row in rows:
            examples = row["examples"] if offset else data["examples"]["teacher"]
            if offset and row["task"] != "product":
                raise ValueError("unexpected task")
            targets = [r[2] for r in examples[offset:]]
            scores = []
            for arm in arms:
                preds = row[arm]["predictions"]
                score = sum((p-y)**2 for p, y in zip(preds, targets, strict=True))
                scores.append(score / (len(targets) * 4096**2))
                if abs(scores[-1] - row[arm]["mse"]) > 1e-14:
                    raise ValueError("archived score disagreement")
            gains.append(1 - scores[1]/scores[0])
        output[file] = decision(gains)
    return output


def decision(gains):
    median = statistics.median(gains)
    return dict(gains=gains, median=median, wins=sum(g > 0 for g in gains),
                passed=min(gains) > 0 and median >= .05)


# Historical global wrap crosses channel boundaries. Preserve for archive replay.
IDX = (np.arange(48)[:, None] + [0, 1, 26, 27]) % 48


def divide(a, d):
    return np.sign(a) * (np.abs(a) // d)


def mul(a, b):
    # Operands are checked before multiplication. At most 48 products per sum.
    if np.max(np.abs(a)) > 128*Q or np.max(np.abs(b)) > 128*Q:
        raise OverflowError("outside bounded kernel")
    return divide(a*b, Q)


def compute(x, y, params, *, indices=IDX):
    """Default indices preserve the original mixed-boundary experiment."""
    if indices is not IDX:
        if indices.shape != (48, 4) or not np.issubdtype(indices.dtype, np.integer) or not np.all(
                np.sort(indices, axis=0) == np.arange(48)[:, None]):
            raise ValueError("each source column must be a permutation")
    enc, mix, out = params
    h = np.maximum(0, mul(x, enc[:, 0]) + enc[:, 1])
    inputs = h[:, indices]
    z = np.maximum(0, mul(inputs, mix[:, :4]).sum(2) + mix[:, 4])
    pred = mul(z, out[:-1]).sum(1) + out[-1]
    err = pred - y
    dz = mul(err[:, None], out[:-1]) * (z > 0)
    dh = np.zeros_like(h)
    for i in range(4):
        dh[:, indices[:, i]] += mul(dz, mix[:, i])
    dh *= h > 0
    de = np.stack((mul(dh, x), dh), axis=2)
    dm = np.concatenate((mul(dz[:, :, None], inputs), dz[:, :, None]), axis=2)
    do = np.column_stack((mul(err[:, None], z), err))
    return float(np.mean((err/Q)**2)), [divide(g.sum(0), len(x)) for g in (de, dm, do)]


def trial(seed, carry, resume=False, *, centered=False, divisor=128):
    rng = np.random.default_rng(seed)
    a, b = rng.integers(Q//5, Q+1, (2, 44))
    if len(set(zip(a, b))) != 44:
        raise ValueError("duplicate magnitude")
    u = np.repeat(a, 4)*np.tile([1, 1, -1, -1], 44)
    v = np.repeat(b, 4)*np.tile([1, -1, 1, -1], 44)
    x = np.repeat(np.column_stack((u, v)), 24, axis=1)
    y = divide(5*u*v, 8*Q)
    params = [rng.integers(-Q, Q, (48, 2)), rng.integers(-Q//2, Q//2, (48, 5)),
              np.zeros(49, dtype=np.int64)]
    if centered:
        params[0][:, 1] = 0
        params[1][:, 4] = 0
    initial = params[1][:, 2:4].copy()
    residual = [np.zeros_like(w) for w in params]
    for step in range(48):
        _, grads = compute(x[:48], y[:48], params)
        for w, r, g in zip(params, residual, grads, strict=True):
            numerator = g + r
            delta = divide(numerator, divisor)
            w -= delta
            if carry:
                r[:] = numerator - delta*divisor
        if resume and step == 23:
            with tempfile.TemporaryFile() as f:
                np.savez(f, *params, *residual)
                f.seek(0)
                with np.load(f, allow_pickle=False) as saved:
                    arrays = [saved[k] for k in saved.files]
                params, residual = arrays[:3], arrays[3:]
    digest = hashlib.sha256(b"".join(w.tobytes() for w in params+residual)).hexdigest()
    changed = int(np.count_nonzero(params[1][:, 2:4] != initial))
    trained = params[1][:, 2:4].copy()
    params[1][:, 2:4] = initial
    reset = compute(x[48:], y[48:], params)[0]
    params[1][:, 2:4] = trained
    return dict(mse=compute(x[48:], y[48:], params)[0], reset_mse=reset,
                changed_cross=changed, digest=digest)


def factorial():
    """Second development registration. Same rows, carry enabled throughout.
    Cross zero vs random hidden biases with 1/128 vs 1/16 steps.
    Primary comparison zero biases + 1/16 vs original carry, all five wins
    and >=5% median. Single-factor arms diagnose interaction. No selection.
    """
    rows = []
    for seed in range(3101, 3106):
        row = dict(seed=seed)
        for name, centered, divisor in (("base", False, 128), ("zero", True, 128),
                                         ("faster", False, 16), ("both", True, 16)):
            args = dict(centered=centered, divisor=divisor)
            row[name] = trial(seed, True, **args)
            if row[name] != trial(seed, True, True, **args):
                raise ValueError("factorial state mismatch")
        rows.append(row)
    return dict(rows=rows, decision=decision([1-r["both"]["mse"]/r["base"]["mse"]
                                             for r in rows]))


def main():
    rows = []
    for seed in range(3101, 3106):
        row = dict(seed=seed)
        for name, carry in (("truncate", False), ("carry", True)):
            row[name] = trial(seed, carry)
            if row[name] != trial(seed, carry, True):
                raise ValueError("midpoint state mismatch")
        rows.append(row)
    gains = [1-r["carry"]["mse"]/r["truncate"]["mse"] for r in rows]
    print(json.dumps(dict(archive=audit(), trials=rows, probe=decision(gains),
                          factorial=factorial()),
                     sort_keys=True, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
