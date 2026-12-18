"""Frozen follow-up, seeds 9401..9410. Same limits and optimizer as retention.

Compare learned write and fixed recency pool for 192 batches each under
short, covered, and mixed (48 cycles of 2,4,8,16) training. At length 48
balance all 48 revision positions and both layouts. Separate early (1..16)
from new (17..48) positions. Each half of every goal pair is scored.
Require mixed write >=90% and >=10 points above BOTH matched write controls
with positive lower paired bootstrap bounds in both regions. Report pool
and register independently. No retries, selection or promotion.
"""
import json
import sys

import numpy as np

from .retention import balanced, latest_register, paired, predict, revised, train


def trial(seed):
    short, full, test = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(3))
    a = [revised(short, d, 8, "corridor") for _ in range(64) for d in (2, 4, 8)]
    b = [balanced(full, pos, "corridor") for _ in range(96)
         for pos in full.permutation(np.arange(1, 17)).reshape(2, 8)]
    mixed = [batch for i in range(48) for batch in (*a[3*i:3*i+3], b[i])]
    models = {name+"_"+kind: train(seed, kind, batches)
              for name, batches in (("short", a), ("covered", b), ("mixed", mixed))
              for kind in ("write", "pool")}
    row = {}
    for layout in ("corridor", "zigzag"):
        x, y = balanced(test, np.arange(1, 49), layout, delay=48)
        oracle = np.array([latest_register(s) for s in x.transpose(1, 0, 2)])
        if not np.array_equal(oracle, y):
            raise ValueError("oracle mismatch")
        out = {key: predict(w, x, y)[0] for key, w in models.items()}
        out["register"] = oracle
        if any(not np.isfinite(p).all() for p in out.values()):
            raise ValueError("invalid probability")
        for region, sl in (("early", slice(64)), ("late", slice(64, None))):
            row[layout+"_"+region] = {k: int(np.sum((p[sl] >= .5) == y[sl])) for k,p in out.items()}
    return row


def summarize(rows):
    if sorted(rows) != list(range(9401, 9411)):
        raise ValueError("seed set")
    result = {}
    for region, total in (("early", 1280), ("late", 2560)):
        def counts(name):
            return [sum(r[l+"_"+region][name] for l in ("zigzag", "corridor")) for r in rows.values()]
        correct = {k: sum(counts(k)) for k in rows[9401]["zigzag_early"]}
        delta = {k: paired([m-v for m,v in zip(counts("mixed_write"), counts(k), strict=True)])
                 for k in ("short_write", "covered_write")}
        result[region] = dict(correct=correct, delta=delta, passed=correct["mixed_write"]*10 >= total*9
            and all(d[0]*10 >= total and d[1] > 0 for d in delta.values()))
    return result


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in range(9401, 9411):
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True, separators=(",", ":")))
