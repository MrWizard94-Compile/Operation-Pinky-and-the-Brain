import unittest
import numpy as np
from .selective import encode, evaluate, oracle, stream, summarize
from .retention import init, writes


class SelectiveTests(unittest.TestCase):
    def test_balanced(self):
        for n in (16, 48):
            events = stream(np.random.default_rng(4), 4, n, 1)
            y = oracle(events, 4)
            self.assertEqual(len(set(map(tuple, y))), 16)
            self.assertEqual(evaluate(init(1, "write"), events)["last"], [40, 24, 2])
            np.testing.assert_array_equal(encode(events, 4)[:6], encode(events[:6], 4))

    def test_permutation(self):
        events = stream(np.random.default_rng(6), 4, 16, 1)
        w = init(3, "write")
        def run():
            return writes(w, encode(events, 4), np.zeros(64))[-1].reshape(17, 16, 4)
        original = run()
        events[:, :, 0] = (events[:, :, 0]+1) % 4
        np.testing.assert_allclose(run(), np.roll(original, 1, axis=2), atol=1e-14)

    def test_missing(self):
        with self.assertRaises(ValueError):
            oracle(np.array([[[0, 1]]]), 2)
        with self.assertRaises(ValueError):
            summarize({})
