"""Structural and behavioral controls for the channel experiment."""
import unittest
import numpy as np
from .channel_trial import Q, arm, compute, examples, shallow, wiring
from .conditioning import IDX


class Channels(unittest.TestCase):
    def test_ownership(self):
        for linked in (True, False):
            ids = wiring(linked)
            for i, row in enumerate(ids):
                self.assertEqual(len(set(row)), 4)
                for slot, src in enumerate(row):
                    self.assertEqual(i//24 != src//24, linked and slot >= 2)
            np.testing.assert_array_equal(np.bincount(ids.ravel()), np.full(48, 4))
        self.assertEqual(np.count_nonzero(IDX//24 != wiring(True)//24), 12)

    def test_actual_information_path(self):
        x = np.zeros((1, 48), dtype=np.int64)
        x[:, 24:] = Q
        weights = [np.tile([Q, 0], (48, 1)), np.tile([0, 0, Q, 0, 0], (48, 1)),
                   np.zeros(49, dtype=np.int64)]
        for i in range(24):
            weights[2][i] = Q
            for linked in (False, True):
                loss, _ = compute(x, np.zeros(1, dtype=np.int64), weights,
                                  indices=wiring(linked))
                self.assertEqual(loss, float(linked))
            weights[2][i] = 0
        with self.assertRaises(ValueError):
            compute(x, np.zeros(1), weights, indices=np.zeros((48, 4), dtype=int))

    def test_shallow_gradient(self):
        x = np.array([[Q, -Q]])
        loss, (dh, do) = shallow(x, np.array([0]), [np.array([[Q, 0, 0]]), np.array([Q, 0])])
        self.assertEqual(loss, 1)
        np.testing.assert_array_equal(dh, [[Q, -Q, Q]])
        np.testing.assert_array_equal(do, [Q, Q])

    def test_split_and_freeze(self):
        for task, seed in (("product", 4201), ("signed_min", 4301)):
            x, y = examples(seed, task)
            self.assertTrue(set(map(tuple, abs(x[:48]))).isdisjoint(map(tuple, abs(x[48:]))))
            self.assertEqual(arm(x, y, seed, "fixed")["changed"], 0)
