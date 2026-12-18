"""Delayed instruction pilot. All state is passed explicitly, with no implicit carry."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

PLAN = Path(__file__).with_suffix(".json")
CROSS = (np.arange(12)[:, None] // 6 != np.arange(12) // 6)
FORK = (0, 0, 1)


def episodes(rng, delay, pairs, layout):
    # Each nuisance channel is independent of the instruction. Pair before splitting.
    noise = rng.integers(1, 1025, size=(pairs, delay)) / 1024.
    if layout == "corridor":
        noise *= rng.choice([-1, 1], noise.shape)
    elif layout == "zigzag":
        noise *= rng.choice([-1, 1], (pairs, 1)) * (-1)**np.arange(delay)
    else:
        raise ValueError("layout")
    x = np.zeros((delay+2, 2*pairs, 3))
    x[0, :, 0] = np.tile([-1, 1], pairs)
    x[1:-1, :, 1] = noise.T.repeat(2, axis=1)
    x[-1] = FORK
    if x[1:, ::2].tobytes() != x[1:, 1::2].tobytes():
        raise ValueError("paired suffix mismatch")
    return x, np.tile([0., 1.], pairs)


def register(sequence):
    """Read the visible events in order, independently of the generator labels."""
    direction = None
    for i, (cue, distractor, fork) in enumerate(sequence):
        if fork:
            if (cue, distractor, fork) != FORK or direction is None or i != len(sequence)-1:
                raise ValueError("invalid fork")
            return int(direction == 1)
        if cue:
            if cue not in (-1, 1) or i or distractor:
                raise ValueError("invalid instruction")
            direction = cue
    raise ValueError("missing fork")


def initialize(seed, kind):
    rng = np.random.default_rng(seed)
    if kind == "shallow":
        return [rng.normal(0, .25, (54, 4)), rng.normal(0, .25, 4)]
    if kind not in ("isolated", "fixed", "exchange"):
        raise ValueError("model")
    w = rng.normal(0, .08, (12, 12)) + .8*np.eye(12)
    if kind == "isolated":
        w[CROSS] = 0
    return [rng.normal(0, .25, (3, 12)), w, rng.normal(0, .25, 12)]


def reset(batch):
    return np.zeros((batch, 12))


def step(weights, state, event):
    u, w, v = weights
    h = np.tanh(event @ u + state @ w)
    return h, 1/(1+np.exp(-(h @ v)))


def snapshot(weights, state):
    digest = sha256(b"".join(w.astype("<f8").tobytes() for w in weights)).hexdigest()
    return json.dumps([1, digest, state.tolist()], allow_nan=False)


def restore(weights, data, batch):
    version, digest, values = json.loads(data)
    h = np.asarray(values, dtype=float)
    if h.shape != (batch, 12) or not np.all(np.abs(h) <= 1):
        raise ValueError("invalid recurrent state")
    if version != 1 or digest != json.loads(snapshot(weights, h))[1]:
        raise ValueError("snapshot version or model mismatch")
    return h


def history(x):
    # Keep the first instruction at the same input position at all delays.
    return np.pad(x.transpose(1, 0, 2), ((0, 0), (0, 18-len(x)), (0, 0))).reshape(x.shape[1], 54)


def gradients(weights, x, y):
    if not 1 <= len(x) <= 18:
        raise ValueError("horizon")
    if len(weights) == 2:
        u, v = weights
        inputs = history(x)
        h = np.tanh(inputs @ u)
        p = 1/(1+np.exp(-(h @ v)))
        error = (p-y)/len(y)
        return p, [inputs.T @ ((error[:, None]*v)*(1-h*h)), h.T @ error]
    u, w, v = weights
    states = [reset(len(y))]
    for event in x:
        h, p = step(weights, states[-1], event)
        states.append(h)
    error = (p-y)/len(y)
    dh = error[:, None]*v
    du, dw = np.zeros_like(u), np.zeros_like(w)
    for i in reversed(range(len(x))):
        delta = dh*(1-states[i+1]**2)
        du += x[i].T @ delta
        dw += states[i].T @ delta
        dh = delta @ w.T
    return p, [du, dw, states[-1].T @ error]


def fit(seed, kind, batches):
    weights = initialize(seed, kind)
    m, v = [[np.zeros_like(w) for w in weights] for _ in range(2)]
    for t, (x, y) in enumerate(batches, 1):
        _, grads = gradients(weights, x, y)
        if kind in ("isolated", "fixed"):
            grads[1][CROSS] = 0
        for i, g in enumerate(grads):
            m[i] = .9*m[i] + .1*g
            v[i] = .999*v[i] + .001*g*g
            weights[i] -= .01*(m[i]/(1-.9**t))/(np.sqrt(v[i]/(1-.999**t))+1e-8)
    return weights


def infer(weights, x, state=None):
    h = reset(x.shape[1]) if state is None else state
    for event in x:
        h, p = step(weights, h, event)
    return h, p


def metric(p, y):
    if p.shape != y.shape or not np.all((p >= 0) & (p <= 1)):
        raise ValueError("invalid prediction")
    correct = (p >= .5) == y
    return [int(correct.sum()), int(correct.reshape(-1, 2).all(1).sum()),
            round(float(np.mean((p-y)**2)), 6)]


def evaluate(models, seed, x, y, rng):
    decisions = np.array([register(s) for s in x.transpose(1, 0, 2)])
    if not np.array_equal(decisions, y):
        raise ValueError("oracle mismatch")
    w = models["exchange"]
    prior, _ = infer(w, x[:-1])
    original, p = step(w, prior, x[-1])
    loaded = restore(w, snapshot(w, prior), len(y))
    restored, action = step(w, loaded, x[-1])
    if not np.array_equal(original, restored) or not np.array_equal(action, p):
        raise ValueError("cold restore mismatch")
    shuffled = x.copy()
    shuffled[0] = x[0, rng.permutation(len(y))]
    ablated = [a.copy() for a in w]
    ablated[1][CROSS] = initialize(seed, "exchange")[1][CROSS]
    # Independently generated previous episodes, randomized before carry.
    previous, _ = episodes(rng, len(x)-2, len(y)//2, "corridor")
    carry, _ = infer(w, previous[:, rng.permutation(len(y))])
    predictions = dict(exchange=p, current=np.full_like(y, .5), register=decisions,
                       cleared=infer(w, x[-1:])[1], shuffled=infer(w, shuffled)[1],
                       carried=infer(w, x, carry)[1], reset_links=infer(ablated, x)[1])
    for name in ("isolated", "fixed", "shallow"):
        predictions[name] = gradients(models[name], x, y)[0]
    return {k: metric(v, y) for k, v in predictions.items()}


def trial(seed):
    train_rng, test_rng = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(2))
    batches = [episodes(train_rng, d, 16, "corridor") for _ in range(64) for d in (2, 4, 8)]
    models = {k: fit(seed, k, batches) for k in ("isolated", "fixed", "exchange", "shallow")}
    rows = {}
    for d in (12, 16):
        for layout in ("corridor", "zigzag"):
            x, y = episodes(test_rng, d, 64, layout)
            rows[f"{layout}-{d}"] = evaluate(models, seed, x, y, test_rng)
    return rows


def summarize(rows):
    if sorted(rows) != list(range(9101, 9111)):
        raise ValueError("incomplete seeds")
    report = {}
    for key in ("corridor-12", "corridor-16", "zigzag-12", "zigzag-16"):
        counts = {m: sum(r[key][m][0] for r in rows.values()) for m in
                  ("exchange", "shallow", "cleared")}
        n = counts["exchange"]
        report[key] = dict(counts=counts, passed=n >= 1152 and n-counts["shallow"] >= 128
                           and n-counts["cleared"] >= 128)
    return report


if __name__ == "__main__":
    np.seterr(all="raise")
    plan = json.loads(PLAN.read_text())
    if sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest() != "249ec661b590e0fb2a5f9075a05aa4592c7a036ad0fa95ee04294ba430a5d3b7":
        raise ValueError("registration changed")
    rows = {}
    for seed in plan["seeds"]:
        rows[seed] = trial(seed)
        if "--journal" in sys.argv:
            print(json.dumps({seed: rows[seed]}), file=sys.stderr, flush=True)
    print(json.dumps(dict(rows=rows, metrics=summarize(rows)), sort_keys=True,
                     separators=(",", ":"), allow_nan=False))
