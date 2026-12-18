"""Run with python -m unittest experiments.test_optimizer_trial."""
import unittest
import numpy as np

from .channel_trial import arm, examples
from .optimizer_trial import GRID, KINDS, Q, run, signal, summarize, update


class Optimizers(unittest.TestCase):
    def test_carry_matches_preregistered_predecessor(self):
        x, y = examples(4201, "product")
        for kind in KINDS:
            before = arm(x, y, 4201, kind)
            after = run("product", 4201, kind, "carry", trace=True)
            self.assertEqual(before["mse"], after["mse"])
            if kind == "linked":
                self.assertEqual(before["reset"], after["reset"])
            self.assertTrue(all(g == 0 for g in after["trace"][0]["gradients"][:-1]))

    def test_interaction_contrast(self):
        additive = np.array([[4], [3], [2], [1]])*Q
        self.assertEqual(signal(additive)["interaction"], 0)
        self.assertEqual(signal(np.array([[Q], [0], [0], [Q]]))["interaction"], .5)

    def test_adam_two_steps(self):
        for rate, recipe in zip((.001, .003, .01), GRID[1:], strict=True):
            w = np.zeros(3, dtype=np.int64)
            buffers = [(np.zeros(3), np.zeros(3))]
            for t in (1, 2):
                update([w], [np.array([Q, -Q, 0])], buffers, recipe, t)
            n = 2*round(rate*Q/(1+1e-8))
            np.testing.assert_array_equal(w, [-n, n, 0])

    def test_one_failed_reset_blocks_gate(self):
        row = {k: dict(mse=2) for k in ("fixed", "isolated", "shallow", "matched", "carry")}
        row["linked"] = dict(mse=1, reset=2)
        self.assertTrue(summarize([row]*10)["passed"])
        bad = dict(row, linked=dict(mse=1, reset=1))
        self.assertFalse(summarize([row]*9+[bad])["passed"])
