"""Frozen follow-up. Latest visible delivery instruction wins.

Seeds 9201..9210. Same models, budgets, matched batches and score units as
temporal.json. Every group has all four initial/latest sign combinations.
One replacement at a random inner position, including confirmations. Report
changed and confirmed separately. Gate per layout, delay and subset: pooled
exchange accuracy >=90%, >=10 points over full-history shallow and cleared.
No retuning or scaling. Linux one worker 120 s, 256 MiB. Journal on failure.
"""
import json
import sys

import numpy as np

from .temporal import FORK, episodes, fit, gradients, infer, metric, restore, snapshot


def revised(rng, delay, groups, layout):
    if delay < 2 or groups < 1:
        raise ValueError("need distractors and groups")
    base, _ = episodes(rng, delay, groups, layout)
    x = base[:, ::2].repeat(4, axis=1)
    x[0, :, 0] = np.tile([-1, -1, 1, 1], groups)
    latest = np.tile([-1, 1, -1, 1], groups)
    positions = rng.integers(1, delay+1, groups).repeat(4)
    x[positions, np.arange(4*groups)] = np.column_stack((latest, np.zeros((4*groups, 2))))
    return x, (latest+1)/2


def latest_register(sequence):
    goal = None
    for i, (cue, noise, fork) in enumerate(sequence):
        if fork:
            if (cue, noise, fork) != FORK or i != len(sequence)-1 or goal is None:
                raise ValueError("invalid decision")
            return goal
        if cue:
            if cue not in (-1, 1) or noise:
                raise ValueError("invalid cue")
            goal = int(cue > 0)
    raise ValueError("missing decision")


def evaluate(models, x, y):
    expected = np.array([latest_register(s) for s in x.transpose(1, 0, 2)])
    if not np.array_equal(expected, y):
        raise ValueError("goal mismatch")
    w = models["exchange"]
    prior, _ = infer(w, x[:-1])
    cold = restore(w, snapshot(w, prior), len(y))
    h, p = infer(w, x)
    restarted, q = infer(w, x[-1:], cold)
    if not np.array_equal(h, restarted) or not np.array_equal(p, q):
        raise ValueError("state mismatch")
    predictions = {name: gradients(weights, x, y)[0] for name, weights in models.items()}
    predictions.update(register=expected, cleared=infer(w, x[-1:])[1],
                       first=(x[0, :, 0]+1)/2)
    changed = (x[0, :, 0] > 0) != y
    return {key: {name: metric(values[mask], y[mask]) for name, values in predictions.items()}
            for key, mask in (("changed", changed), ("confirmed", ~changed))}


def trial(seed):
    train, test = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(2))
    batches = [revised(train, d, 8, "corridor") for _ in range(64) for d in (2, 4, 8)]
    models = {k: fit(seed, k, batches) for k in ("exchange", "isolated", "fixed", "shallow")}
    return {f"{layout}-{d}": evaluate(models, *revised(test, d, 32, layout))
            for d in (12, 16) for layout in ("corridor", "zigzag")}


def summarize(rows):
    if sorted(rows) != list(range(9201, 9211)):
        raise ValueError("incomplete runs")
    result = {}
    for layout in ("corridor", "zigzag"):
        for d in (12, 16):
            for subset in ("changed", "confirmed"):
                cell = f"{layout}-{d}"
                scores = {m: sum(r[cell][subset][m][0] for r in rows.values()) for m in
                          ("exchange", "shallow", "isolated", "fixed", "register", "first", "cleared")}
                n = scores["exchange"]
                result[cell+"-"+subset] = dict(counts=scores, passed=n >= 576 and
                    n-max(scores["shallow"], scores["cleared"]) >= 64)
    return result


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in range(9201, 9211):
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True,
                     separators=(",", ":"), allow_nan=False))
