"""Independent scalar check of the 97-neuron probe and archived regression."""
import json
import subprocess
import sys
import unittest

import numpy as np

from experiments import conditioning as c


def scalar(x, y, params):
    """Accumulate half-squared-error derivatives one example and edge at a time."""
    enc, mix, out = [a.tolist() for a in params]
    de, dm, do = [np.zeros_like(a).tolist() for a in params]
    q = 1048576

    def trunc(v, d=q):
        return v // d if v >= 0 else -((-v) // d)

    loss = 0
    for row, target in zip(x.tolist(), y.tolist(), strict=True):
        h = [max(0, trunc(w*u) + b) for (w, b), u in zip(enc, row, strict=True)]
        z, sources = [], []
        for i, weights in enumerate(mix):
            local = [i, (i+1) % 48]
            remote = [(i+2) % 48, (i+3) % 48]
            indices = local + [(j+24) % 48 for j in remote]
            sources.append(indices)
            z.append(max(0, weights[4]+sum(trunc(weights[k]*h[j])
                                           for k, j in enumerate(indices))))
        err = out[48] - target + sum(trunc(out[i]*a) for i, a in enumerate(z))
        loss += err**2
        do[48] += err
        for i, a in enumerate(z):
            if a == 0:
                continue
            do[i] += trunc(err*a)
            dz = trunc(err*out[i])
            dm[i][4] += dz
            for k, j in enumerate(sources[i]):
                dm[i][k] += trunc(dz*h[j])
                if h[j]:
                    de[j][1] += trunc(dz*mix[i][k])
        # Encoder gradients multiply the sum of incoming derivatives once.
        for j in range(48):
            if h[j]:
                total = sum(trunc(trunc(err*out[i])*mix[i][s.index(j)])
                            for i, s in enumerate(sources) if z[i] and j in s)
                de[j][0] += trunc(total*row[j])
    return loss/(q*q*len(x)), [np.vectorize(lambda v: trunc(v, len(x)))(a)
                               for a in (de, dm, do)]


class Conditioning(unittest.TestCase):
    def test_all_gradients(self):
        rng = np.random.default_rng(77)
        for _ in range(5):
            x, y, *params = [rng.integers(-c.Q, c.Q, size=shape, dtype=np.int64)
                             for shape in ((7, 48), 7, (48, 2), (48, 5), 49)]
            expected, grads = scalar(x, y, params)
            loss, actual = c.compute(x, y, params)
            self.assertEqual(expected, loss)
            for a, b in zip(grads, actual, strict=True):
                np.testing.assert_array_equal(a, b)

    def test_directional_derivatives(self):
        # Central differences of the continuous half-MSE on each parameter.
        # Reject fixtures that cross a ReLU boundary inside the interval.
        rng = np.random.default_rng(321)
        x, y, *params = [rng.integers(-c.Q//2, c.Q//2, size=s, dtype=np.int64)
                         for s in ((8, 48), 8, (48, 2), (48, 5), 49)]
        _, grads = c.compute(x, y, params)
        weights = [a/c.Q for a in params]

        def loss():
            e, m, o = weights
            h = (x/c.Q)*e[:, 0] + e[:, 1]
            z = (np.maximum(h, 0)[:, c.IDX]*m[:, :4]).sum(2) + m[:, 4]
            error = np.maximum(z, 0) @ o[:-1] + o[-1] - y/c.Q
            return np.mean(error**2)/2, (h > 0).tobytes() + (z > 0).tobytes()

        eps = 2**-22
        for w, g in zip(weights, grads, strict=True):
            for i in np.ndindex(w.shape):
                original = w[i]
                w[i] = original + eps
                plus, mask = loss()
                w[i] = original - eps
                minus, other = loss()
                w[i] = original
                self.assertEqual(mask, other)
                self.assertAlmostEqual((plus-minus)/(2*eps), g[i]/c.Q,
                                       delta=32/c.Q)

    def test_bounds_and_threshold(self):
        with self.assertRaises(OverflowError):
            c.mul(np.array([129*c.Q]), np.array([1]))
        self.assertFalse(c.decision([.2, .2, 0])["passed"])
        self.assertFalse(c.decision([.01]*5)["passed"])
        self.assertTrue(c.decision([.05]*5)["passed"])

    def test_replay(self):
        raw = subprocess.check_output([sys.executable, "-B", "-W", "error",
                                       "-m", "experiments.conditioning"], timeout=60,
                                      cwd=c.DOCS.parent)
        self.assertEqual(json.loads(raw), json.loads((c.DOCS/"CONDITIONING-RESULTS.json").read_bytes()))
