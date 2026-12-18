"""Retention replication and learned write gate. See RETENTION-PROTOCOL.md."""
import json
import sys

import numpy as np

from .revision import latest_register, revised
from .temporal import episodes, fit, gradients, infer

SEEDS = tuple(range(9301, 9311))
MODELS = ("shallow", "exchange", "isolated", "pool", "write")


def balanced(rng, positions, layout, delay=16):
    if not all(1 <= p <= delay for p in positions):
        raise ValueError("revision position")
    x, _ = episodes(rng, delay, len(positions), layout)
    x = x.repeat(2, axis=1)
    labels = np.tile([0., 1., 0., 1.], len(positions))
    x[np.repeat(positions, 4), np.arange(len(labels))] = np.column_stack(
        (2*labels-1, np.zeros((len(labels), 2))))
    return x, labels


def extend(x, rng, layout):
    # Preserve every pre-fork event, changing only the wait after the last cue.
    extra, _ = episodes(rng, 32, x.shape[1]//4, layout)
    tail = extra[1:-1].repeat(2, axis=1)
    if layout == "zigzag":
        # Recover phase from a non-cue among the first two positions.
        phase = np.sign(np.where(x[1, :, 1] != 0, x[1, :, 1], -x[2, :, 1]))
        tail[:, :, 1] = abs(tail[:, :, 1])*phase*(-1)**np.arange(32)[:, None]
    return np.concatenate((x[:-1], tail, x[-1:]))


def init(seed, kind):
    width = {"write": 32, "pool": 38}[kind]
    rng = np.random.default_rng(seed)
    return [rng.normal(0, .25, (4, width)), rng.normal(0, .25, width),
            *([rng.normal(0, .25, width)] if kind == "write" else [])]


def encode(weights, x):
    events = np.concatenate((x, np.ones((*x.shape[:-1], 1))), axis=-1)
    features = np.tanh(events @ weights[0])
    return events, features, features @ weights[1]


def writes(weights, x, initial):
    events, h, values = encode(weights, x)
    gates = 1/(1+np.exp(-(h @ weights[2])))
    state = [initial]
    for gate, value in zip(gates, values, strict=True):
        state.append(state[-1]+gate*(value-state[-1]))
    return events, h, values, gates, np.stack(state)


def predict(weights, x, y):
    if len(weights) == 2:
        events, h, values = encode(weights, x)
        decay = .90**np.arange(len(x)-1, -1, -1)[:, None]
        logit = (values*decay).sum(axis=0)
    else:
        events, h, values, gates, state = writes(weights, x, np.zeros_like(y))
        logit = state[-1]
    p = 1/(1+np.exp(-logit))
    error = (p-y)/len(y)
    if len(weights) == 2:
        dv = decay*error
        dh = dv[..., None]*weights[1]
        extra = []
    else:
        # Derivative through all later retention factors, excluding this write.
        future = np.ones_like(gates)
        future[:-1] = np.cumprod(1-gates[:0:-1], axis=0)[::-1]
        dv = error*future*gates
        dg = dv*(values-state[:-1])*(1-gates)
        dh = dv[..., None]*weights[1]+dg[..., None]*weights[2]
        extra = [np.einsum("tbh,tb->h", h, dg)]
    du = np.einsum("tbi,tbh->ih", events, dh*(1-h*h))
    return p, [du, np.einsum("tbh,tb->h", h, dv), *extra]


def train(seed, kind, batches):
    if kind not in ("write", "pool"):
        return fit(seed, kind, batches)
    weights = init(seed, kind)
    m, v = [[np.zeros_like(w) for w in weights] for _ in range(2)]
    for t, (x, y) in enumerate(batches, 1):
        _, grads = predict(weights, x, y)
        for i, g in enumerate(grads):
            m[i] = .9*m[i]+.1*g
            v[i] = .999*v[i]+.001*g*g
            weights[i] -= .01*(m[i]/(1-.9**t))/(np.sqrt(v[i]/(1-.999**t))+1e-8)
    return weights


def evaluate(models, x, y):
    oracle = np.array([latest_register(seq) for seq in x.transpose(1, 0, 2)])
    if not np.array_equal(oracle, y):
        raise ValueError("oracle disagreement")
    out = {"register": oracle}
    for kind, w in models.items():
        if kind == "shallow":
            if len(x) == 18:
                out[kind] = gradients(w, x, y)[0]
        elif kind in ("pool", "write"):
            out[kind] = predict(w, x, y)[0]
        else:
            out[kind] = infer(w, x)[1]
    w = models["write"]
    out["clear"] = predict(w, x[-1:], y)[0]
    if any(not np.isfinite(p).all() for p in out.values()):
        raise ValueError("nonfinite")
    change = (x[0, :, 0] > 0) != y
    return {key: {k: int(np.count_nonzero((p[mask] >= .5) == y[mask]))
                  for k, p in out.items()} for key, mask in (("change", change), ("confirm", ~change))}


def trial(seed):
    short, full, test = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(3))
    original = [revised(short, d, 8, "corridor") for _ in range(64) for d in (2, 4, 8)]
    covered = [balanced(full, pos, "corridor") for _ in range(96)
               for pos in full.permutation(np.arange(1, 17)).reshape(2, 8)]
    samples = {}
    for layout in ("corridor", "zigzag"):
        x, y = balanced(test, np.tile(np.arange(1, 17), 2), layout)
        samples[layout+"16"] = (x, y)
        samples[layout+"48"] = (extend(x, test, layout), y)
    row = {}
    for label, batches in (("short", original), ("covered", covered)):
        models = {k: train(seed, k, batches) for k in MODELS}
        row[label] = {key: evaluate(models, *sample) for key, sample in samples.items()}
    return row


def paired(deltas):
    # Deterministic paired seed bootstrap, one draw keeps all dependent episodes.
    if len(deltas) != 10:
        raise ValueError("incomplete seed set")
    draws = np.random.default_rng(859).choice(deltas, size=(10000, 10)).sum(1)
    return [sum(deltas), *map(int, np.sort(draws)[[249, 9749]])]


def summarize(rows):
    if tuple(sorted(rows)) != SEEDS:
        raise ValueError("unexpected seeds")
    result = {}
    for arm in ("short", "covered"):
        for delay in (16, 48):
            def counts(model):
                return [sum(row[arm][layout+str(delay)][subset][model]
                            for layout in ("corridor", "zigzag") for subset in ("change", "confirm"))
                        for row in rows.values()]
            models = [m for m in (*MODELS, "register", "clear") if delay == 16 or m != "shallow"]
            totals = {m: sum(counts(m)) for m in models}
            target, control = ("exchange", "shallow") if delay == 16 else ("write", "exchange")
            delta = paired([x-y for x, y in zip(counts(target), counts(control), strict=True)])
            result[arm+str(delay)] = dict(correct=totals, delta=delta,
                passed=totals[target] >= 2304 and delta[0] >= 256 and delta[1] > 0)
    return result


if __name__ == "__main__":
    np.seterr(all="raise")
    rows = {}
    for seed in SEEDS:
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True, separators=(",", ":")))
