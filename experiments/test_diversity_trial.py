"""Controls for the N2 sample diversity comparison."""
import unittest
import numpy as np

from .diversity_trial import Q, batches, contrast, draw, train
from .optimizer_trial import run
from .channel_trial import examples


class Diversity(unittest.TestCase):
    def test_disjoint_and_oracle(self):
        seen = set()
        for task, start in (("product", 7101), ("signed_min", 7201)):
            for seed in range(start, start+10):
                x, y = draw(seed, task)
                self.assertEqual(x.shape, (896, 2))
                for i, (a, b) in enumerate(x.tolist()):
                    self.assertEqual(min(abs(a), abs(b)) > 4*Q/5, i >= 640)
                    target = (5*a*b/(8*Q) if task == "product" else
                              5*(abs(a+b)-abs(a-b))/16)
                    self.assertEqual(y[i], int(target))
                for quartet in x.reshape(-1, 4, 2):
                    a, b = quartet[0]
                    self.assertEqual(set(map(tuple, quartet)),
                                     {(a,b), (a,-b), (-a,b), (-a,-b)})
                    self.assertNotIn((a, b), seen)
                    seen.add((a, b))
        self.assertEqual(len(seen), 4480)

    def test_equal_budget(self):
        for count in (12, 96):
            indices = np.array(list(batches(7101, count)))
            self.assertEqual(indices.shape, (192, 48))
            self.assertGreaterEqual(indices.min(), 0)
            np.testing.assert_array_equal(np.bincount(indices.ravel()),
                                          np.full(count*4, 2304//count))
            self.assertTrue(all(len(set(batch)) == 48 for batch in indices))

    def test_prior_model_and_label_isolation(self):
        x, y = examples(6101, "product")
        for kind in ("linked", "fixed", "shallow"):
            reference = run("product", 6101, kind, "adam010")
            # Embed historical training rows in the larger split layout.
            xx, yy = draw(7101, "product")
            xx[:48], yy[:48] = x[:48], y[:48]
            yy[48:] = 0
            self.assertEqual(train(xx, yy, 6101, 12, kind)["weights"], reference["weights"])
            before = train(xx, yy, 6101, 96, kind)
            yy[384:] = Q
            after = train(xx, yy, 6101, 96, kind)
            self.assertEqual(before["weights"], after["weights"])
            self.assertNotEqual(before["corner"], after["corner"])

    def test_incomplete_draws_refuse(self):
        row = dict(linked96=dict(fresh=1), linked12=dict(fresh=2))
        self.assertFalse(contrast([row]*9, "fresh", "linked12")["passed"])
        self.assertTrue(contrast([row]*10, "fresh", "linked12")["passed"])
