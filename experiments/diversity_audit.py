"""Post hoc quartet residual decomposition on the frozen diversity draws."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .diversity_trial import Q, batches, compute, draw, update, wiring
from .conditioning import mul


def decompose(predictions, targets):
    # Orthogonal signs in the generator's ++, +-, -+, -- row order.
    basis = np.array([[1, 1, 1, 1], [1, 1, -1, -1],
                      [1, -1, 1, -1], [1, -1, -1, 1]])
    residual = (predictions-targets).reshape(-1, 4)
    coeff = residual @ basis.T
    energy = (coeff**2).mean(axis=0)/(16*Q**2)
    return dict(zip(("offset", "x", "y", "interaction"), energy.tolist(), strict=True))


def replay(seed, count, x, y, expected):
    rng = np.random.default_rng(seed+100000)
    e = rng.integers(-Q, Q, (48, 2))
    m = rng.integers(-Q//2, Q//2, (48, 5))
    e[:, 1] = m[:, 4] = 0
    out = np.zeros(49, dtype=np.int64)
    weights = [e, m, out]
    state = [(np.zeros(w.shape), np.zeros(w.shape)) for w in weights]
    idx = wiring(True)
    inputs = np.repeat(x, 24, axis=1)
    for step, rows in enumerate(batches(seed, count), 1):
        _, gradient = compute(inputs[rows], y[rows], weights, indices=idx)
        update(weights, gradient, state, "adam010", step)
    if sha256(e.tobytes()+m.tobytes()+out.tobytes()).hexdigest() != expected["weights"]:
        raise ValueError("different trained model")
    h = np.maximum(0, mul(inputs, e[:, 0])+e[:, 1])
    z = np.maximum(0, mul(h[:, idx], m[:, :4]).sum(2)+m[:, 4])
    pred = mul(z, out[:-1]).sum(1)+out[-1]
    result = {}
    for name, segment in (("fresh", slice(384, 640)), ("corner", slice(640, 896))):
        parts = decompose(pred[segment], y[segment])
        if abs(sum(parts.values())-expected[name]) > 1e-14:
            raise ValueError("MSE reconstruction")
        result[name] = dict(energy=parts, sign_errors=int(np.count_nonzero(
            np.sign(pred[segment]) != np.sign(y[segment]))))
    return result


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1]/"docs"/"DIVERSITY-RESULTS.json"
    if sha256(path.read_bytes()).hexdigest() != "99a48c32db88f052d9aa0eff926fe13752fe672a3f22c5e5ec0bfa5b8b6810a4":
        raise ValueError("archive changed")
    report = {}
    for task, study in json.loads(path.read_bytes()).items():
        for row in study["rows"]:
            seed = row["seed"]
            x, y = draw(seed, task)
            report[seed] = {n: replay(seed, n, x, y, row["linked"+str(n)]) for n in (12, 96)}
    print(json.dumps(report, sort_keys=True, allow_nan=False, separators=(",", ":")))
