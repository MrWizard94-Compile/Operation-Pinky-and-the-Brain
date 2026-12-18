import unittest
import numpy as np

from .revision import latest_register, revised, summarize


class RevisionTests(unittest.TestCase):
    def test_replace(self):
        for d in (2, 4, 8, 12, 16):
            x, y = revised(np.random.default_rng(5), d, 8, "zigzag")
            self.assertEqual([latest_register(s) for s in x.transpose(1, 0, 2)], y.tolist())
            np.testing.assert_array_equal(x[0, :, 0], np.tile([-1, -1, 1, 1], 8))
            np.testing.assert_array_equal(y, np.tile([0., 1., 0., 1.], 8))
            self.assertTrue((np.count_nonzero(x[:, :, 0], axis=0) == 2).all())
            for group in np.split(x, 8, axis=1):
                self.assertEqual(group[:, 0, 1:].tobytes(), group[:, 3, 1:].tobytes())
                self.assertEqual(group[1:, 0].tobytes(), group[1:, 2].tobytes())
                self.assertEqual(group[1:, 1].tobytes(), group[1:, 3].tobytes())

    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            latest_register([(0, 0, 1)])
        with self.assertRaises(ValueError):
            summarize({})
