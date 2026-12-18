"""Matched delivery study. See DELIVERY-PROTOCOL.md."""
import json
import sys

import numpy as np

from .absence import fit
from .selective import encode, writes

SEEDS = tuple(range(10101, 10111))


def packet(events, order):
    frames = []
    for i in order:
        k, value = events[i]
        frames.append(bytes([int(i), int(k)]) + {-1:b"\x00\x00", 1:b"\x01\x00", 0:b"\xff\xff"}[value])
    return bytes([len(events)]) + b"".join(frames)


def restore(raw):
    if not raw or raw[0] > 128 or len(raw) != 1+4*raw[0]:
        raise ValueError("shape")
    frames = sorted(raw[i:i+4] for i in range(1, len(raw), 4))
    if any(frame[0] != i for i, frame in enumerate(frames)):
        raise ValueError("ordinal")
    return b"".join(frame[1:] for frame in frames)


def decode(raw, keys):
    if not raw or len(raw) % 3:
        raise ValueError("incomplete")
    events = []
    for i in range(0, len(raw), 3):
        value = int.from_bytes(raw[i+1:i+3], "little")
        if raw[i] >= keys or value not in (0, 1, 65535):
            raise ValueError("event")
        events.append((raw[i], {0:-1, 1:1, 65535:0}[value]))
    return np.array(events)


def answer(weights, histories, keys, membership):
    x = encode(np.stack(histories, axis=1), keys)
    state = writes(weights, x, np.zeros(len(histories)*keys))[-1][-1]
    if not np.isfinite(state).all():
        raise ValueError("invalid memory")
    return np.where(membership, np.where(state.reshape(-1, keys) >= 0, 1, -1), 0)


def latest(events, keys):
    out = np.zeros(keys, dtype=int)
    for k, value in events:
        out[k] = value
    return out


def trial(seed, transport=None):
    weights = fit(seed)[0]
    rng = np.random.default_rng(seed+200000)
    results = {}
    for keys in (4, 8):
        original, shuffled, recovered, truth, membership = [], [], [], [], []
        for _ in range(16):
            seq = np.column_stack((rng.integers(0, keys, 32), rng.choice([-1, 0, 1], 32)))
            order = rng.permutation(len(seq))
            delivery = packet(seq, order)
            if transport is None:
                restored = decode(restore(delivery), keys)
                active = latest(restored, keys) != 0
            else:
                restored, active = transport(delivery, keys)
            if not np.array_equal(restored, seq):
                raise ValueError("incorrect recovery")
            original.append(seq)
            shuffled.append(seq[order])
            recovered.append(restored)
            truth.append(latest(seq, keys))
            membership.append(active)
        target = np.stack(truth)
        arrival = np.stack([latest(s, keys) for s in shuffled])
        clean = answer(weights, original, keys, target != 0)
        repaired = answer(weights, recovered, keys, np.stack(membership))
        if not np.array_equal(clean, repaired):
            raise ValueError("decision drift")
        scores = {}
        for name, pred in (("clean", clean), ("recovered", repaired),
                           ("arrival", answer(weights, shuffled, keys, arrival != 0)),
                           ("arrival_register", arrival)):
            scores[name] = [int((pred == target).sum()), int(((pred != 0) & (target == 0)).sum()),
                            int(((pred == target) & (target != 0)).sum())]
        results[str(keys)] = dict(active=int((target != 0).sum()), scores=scores)
    return results


def summarize(rows):
    if tuple(sorted(rows)) != SEEDS:
        raise ValueError("incomplete results")
    report = {}
    for k in ("4", "8"):
        cells = [row[k] for row in rows.values()]
        scores = {name: [sum(c["scores"][name][i] for c in cells) for i in range(3)]
                  for name in ("clean","recovered","arrival","arrival_register")}
        total = int(k)*160
        n, stale, _ = scores["recovered"]
        report[k] = dict(scores=scores, active=sum(c["active"] for c in cells),
                         passed=n*100 >= 95*total and stale == 0 and
                         (n-scores["arrival"][0])*10 >= total)
    return report


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in SEEDS:
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True, separators=(",", ":")))
