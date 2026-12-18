import unittest

import numpy as np

from .retention import balanced, extend, init, latest_register, paired, predict, writes


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(33)
        self.x, self.y = balanced(self.rng, [1, 16], "zigzag")

    def test_position_and_delay(self):
        long = extend(self.x, self.rng, "zigzag")
        np.testing.assert_array_equal(long[:-33], self.x[:-1])
        np.testing.assert_array_equal(long[-1], self.x[-1])
        self.assertEqual(len(long), 50)
        np.testing.assert_array_equal(np.argmax(abs(long[1:, :, 0]), axis=0)+1, [1]*4+[16]*4)
        for i, seq in enumerate(long.transpose(1, 0, 2)):
            self.assertEqual(latest_register(seq), self.y[i])
            phase = np.sign(seq[1:-1, 1])*(-1)**np.arange(48)
            self.assertEqual(len(set(phase)-{0}), 1)
        for i in (0, 4):
            np.testing.assert_array_equal(long[1:, i], long[1:, i+2])

    def test_gradient(self):
        for kind in ("write", "pool"):
            w = init(7, kind)
            _, grads = predict(w, self.x, self.y)
            for a, g in zip(w, grads, strict=True):
                for idx in np.ndindex(a.shape):
                    old = a[idx]
                    def loss(delta):
                        a[idx] = old+delta
                        p = predict(w, self.x, self.y)[0]
                        return -np.mean(np.log(np.where(self.y, p, 1-p)))
                    fd = (loss(1e-5)-loss(-1e-5))/2e-5
                    a[idx] = old
                    self.assertAlmostEqual(g[idx], fd, places=8)

    def test_stream(self):
        w = init(41, "write")
        state = np.zeros_like(self.y)
        for event in self.x:
            state = writes(w, event[None], state)[-1][-1]
        np.testing.assert_allclose(state, writes(w, self.x, np.zeros_like(state))[-1][-1],
                                   atol=1e-14, rtol=0)

    def test_paired_bounds(self):
        self.assertEqual(paired([-1]*10), [-10]*3)
        with self.assertRaises(ValueError):
            paired([1]*9)

    def test_all_revision_positions(self):
        x, y = balanced(self.rng, np.arange(1, 49), "corridor", delay=48)
        self.assertEqual(x.shape, (50, 192, 3))
        np.testing.assert_array_equal(np.argmax(abs(x[1:, :, 0]), axis=0)+1, np.repeat(np.arange(1, 49), 4))
        self.assertEqual([latest_register(seq) for seq in x.transpose(1, 0, 2)], y.tolist())
        with self.assertRaises(ValueError):
            balanced(self.rng, [49], "zigzag", delay=48)
