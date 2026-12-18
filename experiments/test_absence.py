import unittest
import numpy as np
from .absence import features, generate, oracle, score


class AbsenceTests(unittest.TestCase):
    def test_deletion_and_rewrite(self):
        x = np.array([[0, -1], [1, 1], [1, 0], [2, 0], [2, 1]])[:, None]
        labels, roles = oracle(x)
        self.assertEqual(labels.tolist(), [[-1, 0, 1, 0]])
        self.assertEqual(roles.tolist(), [["live", "deleted", "restored", "never"]])
        _, presence = features(x)
        self.assertEqual(presence[:, 1, 0].tolist(), [1, 1, -1, -1, 1])
        self.assertFalse(presence[:, 3, 1].any())

    def test_balance(self):
        for length in (6, 9, 12, 16, 48):
            data = generate(np.random.default_rng(4), length, 64)
            for row in oracle(data)[1]:
                self.assertEqual(sorted(row), ["deleted", "live", "never", "restored"])
        with self.assertRaises(ValueError):
            score({})
