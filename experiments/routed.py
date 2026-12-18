"""Follow-up: apply the existing sign gate only at addressed events.

Ten new seeds 10201..10210, same training and 16 histories per size at
4 and 8 slots as delivery.py. One supplemental 16-slot stress set per seed.
32 chronological events each. Same known addresses and presence masks.
Compare paired dense and routed sign accuracy on active slots per size.
Require >=95% active accuracy and >=5 points above dense at eight slots,
with positive lower 95% paired seed bootstrap bound. Require <=2 points
regression at four. No promotion. Linux 120 seconds, 256 MiB, one worker.
"""
import json
import sys

import numpy as np
from .absence import fit
from .delivery import answer, latest
from .retention import paired, writes
from .selective import encode

SEEDS = tuple(range(10201, 10211))


def routed(weights, data, active):
    keys = active.shape[1]
    h = np.zeros(active.size)
    for events in encode(data, keys):
        selected = events[:, 1] == 1
        h[selected] = writes(weights, events[None, selected], h[selected])[-1][-1]
    if not np.isfinite(h).all():
        raise ValueError("invalid state")
    return np.where(active, np.where(h.reshape(active.shape) >= 0, 1, -1), 0)


def trial(seed):
    weights = fit(seed)[0]
    rng = np.random.default_rng(seed+200000)
    row = {}
    for k in (4, 8, 16):
        data = np.stack([np.column_stack((rng.integers(0, k, 32), rng.choice([-1, 0, 1], 32)))
                         for _ in range(16)], axis=1)
        y = np.stack([latest(seq, k) for seq in data.transpose(1, 0, 2)])
        mask = y != 0
        dense = answer(weights, data.transpose(1, 0, 2), k, mask)
        sparse = routed(weights, data, mask)
        row[str(k)] = [int(mask.sum()), int(((dense == y) & mask).sum()),
                       int(((sparse == y) & mask).sum())]
    return row


def summarize(rows):
    if tuple(sorted(rows)) != SEEDS:
        raise ValueError("seed set")
    report = {}
    for k in ("4", "8", "16"):
        counts = [r[k] for r in rows.values()]
        # Equal seed weighting for rates. Paired returns sums of ten observations.
        dense = np.array([d/n for n,d,s in counts])
        sparse = np.array([s/n for n,d,s in counts])
        gains = np.rint((sparse-dense)*1000000).astype(int)
        delta = paired(gains.tolist())
        report[k] = dict(counts=np.sum(counts, axis=0).tolist(),
                         rate_ppm=int(round(sparse.mean()*1000000)), gain_sum_ppm=delta)
    main = report["8"]
    return dict(cells=report, passed=bool(main["rate_ppm"] >= 950000 and
        main["gain_sum_ppm"][0] >= 500000 and main["gain_sum_ppm"][1] > 0
        and report["4"]["gain_sum_ppm"][0] >= -200000))


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in SEEDS:
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True, separators=(",", ":")))
