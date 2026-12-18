import json
import math
import subprocess
import sys
import unittest

import numpy as np

from .temporal import (CROSS, episodes, fit, gradients, history, infer, initialize,
                       register, restore, snapshot, summarize)


def scalar(weights, events, parameter, index):
    # Independent forward derivative of one positive example's log loss.
    u, w, v = weights
    h, tangent = [0.]*12, [0.]*12
    for event in events:
        z, dz = [], []
        for j in range(12):
            a = sum(event[i]*u[i, j] for i in range(3))+sum(h[i]*w[i, j] for i in range(12))
            da = sum(tangent[i]*w[i, j] for i in range(12))
            if parameter < 2 and index[1] == j:
                da += (event if parameter == 0 else h)[index[0]]
            z.append(math.tanh(a))
            dz.append((1-z[-1]**2)*da)
        h, tangent = z, dz
    logit = sum(h[i]*v[i] for i in range(12))
    slope = sum(tangent[i]*v[i] for i in range(12))
    if parameter == 2:
        slope += h[index[0]]
    return (1/(1+math.exp(-logit))-1)*slope


class TemporalTests(unittest.TestCase):
    def setUp(self):
        self.x, self.y = episodes(np.random.default_rng(3), 2, 3, "corridor")
        self.w = initialize(1, "exchange")

    def test_pair_and_history(self):
        for d in (2, 4, 8, 12, 16):
            x, y = episodes(np.random.default_rng(7), d, 4, "zigzag")
            self.assertEqual(x[1:, ::2].tobytes(), x[1:, 1::2].tobytes())
            self.assertEqual([register(s) for s in x.transpose(1, 0, 2)], y.tolist())
            padded = history(x).reshape(8, 18, 3)
            np.testing.assert_array_equal(padded[:, :d+2], x.transpose(1, 0, 2))
            self.assertFalse(padded[:, d+2:].any())
            with self.assertRaises(ValueError):
                register(x[1:, 0])

    def test_derivatives(self):
        x, y = self.x[:, 1:2], self.y[1:2]
        _, g = gradients(self.w, x, y)
        for k, w in enumerate(self.w):
            for idx in np.ndindex(w.shape):
                self.assertAlmostEqual(g[k][idx], scalar(self.w, x[:, 0], k, idx), places=11)
                old = w[idx]
                def loss(delta):
                    w[idx] = old+delta
                    return -math.log(infer(self.w, x)[1][0])
                fd = (loss(1e-5)-loss(-1e-5))/2e-5
                w[idx] = old
                self.assertAlmostEqual(g[k][idx], fd, places=8)

    def test_new_process(self):
        h, _ = infer(self.w, self.x[:-1])
        code = """import sys,json
from experiments.temporal import initialize,restore,step,np,FORK
w=initialize(1,'exchange')
h=restore(w,sys.stdin.read(),6)
print(json.dumps([a.tolist() for a in step(w,h,np.tile(FORK,(6,1)).astype(float))]))"""
        data = snapshot(self.w, h)
        result = subprocess.check_output([sys.executable, "-B", "-W", "error", "-c", code],
                                         input=data, text=True, timeout=15)
        for actual, expected in zip(json.loads(result), infer(self.w, self.x), strict=True):
            np.testing.assert_array_equal(actual, expected)
        with self.assertRaises(ValueError):
            restore(initialize(2, "exchange"), data, 6)
        for bad in (data.replace("[1,", "[2,", 1), snapshot(self.w, h+3)):
            with self.assertRaises(ValueError):
                restore(self.w, bad, 6)

    def test_controls(self):
        for kind in ("isolated", "fixed", "exchange"):
            w = fit(1, kind, [(self.x, self.y)]*3)
            same = np.array_equal(w[1][CROSS], initialize(1, kind)[1][CROSS])
            self.assertEqual(same, kind != "exchange")
        with self.assertRaises(ValueError):
            gradients(self.w, np.tile(self.x, (5, 1, 1)), self.y)

    def test_no_credit_for_tie(self):
        rows = {s: {f"{layout}-{d}": {"exchange":[128], "shallow":[128], "cleared":[64]}
                    for layout in ("corridor","zigzag") for d in (12,16)}
                for s in range(9101,9111)}
        self.assertFalse(any(v["passed"] for v in summarize(rows).values()))
        del rows[9101]
        with self.assertRaises(ValueError):
            summarize(rows)
