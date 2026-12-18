"""Registered paired sampling experiment. See boundary.json and DEVELOPMENT.md."""
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import sys

import numpy as np

from .conditioning import mul
from .diversity_audit import decompose
from .diversity_trial import Q, batches, divide, train, wiring

PLAN = Path(__file__).with_suffix(".json")
DIGEST = "57b88bec3e2afa73045abb13c46c6d9060b58ab9492f10e694d43f664171bfea"
REGIONS = ("fresh", "corner")
SIGNS = np.array([[1, 1], [1, -1], [-1, 1], [-1, -1]])


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def register(plan):
    # Bind every field to the reviewed runner, including optimizer and control arms.
    if sha256(canonical(plan).encode()).hexdigest() != DIGEST:
        raise ValueError("registration changed")
    return [(task, seed) for task, seeds in sorted(plan["families"].items()) for seed in seeds]


def draw(seed, seen):
    rng = np.random.default_rng(seed)
    pool = rng.integers(Q//5, Q+1, (4096, 2))
    high = 5*pool > 4*Q
    corner = high.all(axis=1)
    ordinary = pool[~corner][:160]
    extra = pool[~corner][160:]
    edge = (10*extra > 7*Q) & (5*extra <= 4*Q)
    sides = [extra[edge[:, i] & (5*extra[:, 1-i] > 4*Q)][:12] for i in (0, 1)]
    groups = np.vstack([ordinary, pool[corner][:64], *sides])
    keys = set(map(tuple, groups))
    if len(keys) != 248 or keys & seen:
        raise ValueError("incomplete or overlapping magnitude groups")
    seen.update(keys)
    uniform = groups[:224]
    boundary = uniform.copy()
    boundary[72:96] = groups[224:]
    return {"uniform": uniform, "boundary": boundary}


def examples(pairs, task):
    x = (pairs[:, None, :]*SIGNS).reshape(-1, 2)
    a, b = x.T
    if task == "product":
        return x, divide(5*a*b, 8*Q)
    if task == "signed_min":
        return x, divide(5*np.sign(a*b)*np.minimum(abs(a), abs(b)), 8)
    raise ValueError("unknown family")


def diagnostics(x, y, weights, scores):
    hidden, out = weights[-2:]
    if len(weights) == 2:
        z = np.maximum(0, mul(x[:, :1], hidden[:, 0]) +
                       mul(x[:, 1:], hidden[:, 1]) + hidden[:, 2])
    else:
        e = weights[0]
        h = np.maximum(0, mul(x, e[:, 0])+e[:, 1])
        z = np.maximum(0, mul(h[:, wiring(True)], hidden[:, :4]).sum(2)+hidden[:, 4])
    pred = mul(z, out[:-1]).sum(1)+out[-1]
    result = {}
    for region, sl in zip(REGIONS, (slice(384, 640), slice(640, 896)), strict=True):
        energy = decompose(pred[sl], y[sl])
        if abs(sum(energy.values())-scores[region]) > 1e-14:
            raise ValueError("residual reconstruction")
        result[region] = dict(interaction=energy["interaction"],
                              sign_errors=int(np.count_nonzero(np.sign(pred[sl]) != np.sign(y[sl]))))
    return result


def validate(arm, linked):
    keys = {"train", *REGIONS, "weights", "diagnostics"}
    if set(arm) != (keys | {"reset"} if linked else keys):
        raise ValueError("incomplete model trace")
    if len(bytes.fromhex(arm["weights"])) != 32 or set(arm["diagnostics"]) != set(REGIONS):
        raise ValueError("model identity or diagnostics")
    for scores in ([arm, arm["reset"]] if linked else [arm]):
        for key in ("train", *REGIONS):
            v = scores[key]
            if type(v) is not float or not math.isfinite(v) or v <= 0:
                raise ValueError("invalid or zero MSE, review absolute differences")
    for key, diag in arm["diagnostics"].items():
        n, e = diag["sign_errors"], diag["interaction"]
        if type(n) is not int or not 0 <= n <= 256 or not 0 <= e <= arm[key]+1e-14:
            raise ValueError("invalid residual")


def contrast(rows, region, model, control):
    ratios = [(r["boundary"][model][region]/control(r)[region], r["seed"]) for r in rows]
    worst, seed = max(ratios)
    wins = sum(v < 1 for v, _ in ratios)
    gain = statistics.median(1-v for v, _ in ratios)
    return dict(wins=wins, median_gain=gain, worst_ratio=worst, worst_seed=seed,
                passed=len(rows) == wins == 10 and gain >= .05)


def score(plan, rows):
    if [(r["family"], r["seed"]) for r in rows] != register(plan):
        raise ValueError("missing, repeated or unexpected draw")
    for row in rows:
        if set(row) != {"family", "seed", *plan["training"]}:
            raise ValueError("sampling arms")
        for name in plan["training"]:
            if set(row[name]) != set(plan["models"]):
                raise ValueError("model controls")
            for model, arm in row[name].items():
                validate(arm, model == "linked")
    report = {}
    for task in plan["families"]:
        subset = [r for r in rows if r["family"] == task]
        report[task] = {}
        for region in REGIONS:
            results = {m: contrast(subset, region, m, lambda r: r["uniform"][m])
                       for m in plan["models"]}
            for m in ("fixed", "shallow", "reset"):
                def control(r):
                    b = r["boundary"]
                    return b["linked"]["reset"] if m == "reset" else b[m]
                results["linked_vs_"+m] = contrast(subset, region, "linked", control)
            report[task][region] = results
    return report


def run(plan, checkpoint=None):
    seen, rows = set(), []
    for task, seed in register(plan):
        row = dict(family=task, seed=seed)
        schedule = list(batches(seed, 96))
        if len(schedule) != plan["updates"] or any(len(b) != plan["batch_rows"] for b in schedule):
            raise ValueError("budget mismatch")
        for name, pairs in draw(seed, seen).items():
            x, y = examples(pairs, task)
            row[name] = {m: train(x, y, seed, 96, m, inspect_model=diagnostics)
                         for m in plan["models"]}
        rows.append(row)
        if checkpoint:
            print(canonical(row), file=checkpoint, flush=True)
    return dict(registration=DIGEST, metrics=score(plan, rows), rows=rows)


if __name__ == "__main__":
    np.seterr(all="raise")
    print(canonical(run(json.loads(PLAN.read_text()), sys.stderr if "--journal" in sys.argv else None)))
