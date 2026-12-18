import itertools
import unittest
import numpy as np
from .delivery import decode, packet, restore, latest, summarize


class DeliveryTests(unittest.TestCase):
    def test_permutations(self):
        events = np.array([[2,1],[0,-1],[2,0],[0,1]])
        for order in itertools.permutations(range(4)):
            recovered = decode(restore(packet(events, order)), 4)
            np.testing.assert_array_equal(recovered, events)
            np.testing.assert_array_equal(latest(recovered, 4), [1,0,0,0])

    def test_refusals(self):
        for raw in (b"", bytes([2])+bytes(8), bytes([1,1,0,0,0]), bytes([1]), bytes([129])+bytes(516)):
            with self.assertRaises(ValueError):
                restore(raw)
        for raw in (bytes([4,0,0]), bytes([0,2,0]), bytes(2)):
            with self.assertRaises(ValueError):
                decode(raw, 4)
        with self.assertRaises(ValueError):
            summarize({})
