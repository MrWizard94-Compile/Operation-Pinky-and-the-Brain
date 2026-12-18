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

    def test_route_matches_individual_histories(self):
        from .retention import init, writes
        from .routed import routed
        data = np.array([[0,1],[0,-1],[2,1],[1,0],[2,0],[2,-1]])[:, None, :]
        w = init(5, "write")
        got = routed(w, data, np.array([[True,False,True,False]]))
        for key in (0,2):
            only = np.array([[s,1,0] for k,s in data[:,0] if k==key])[:,None,:]
            state = writes(w, only, np.zeros(1))[-1][-1,0]
            self.assertEqual(got[0,key], 1 if state >= 0 else -1)
        self.assertEqual(got[0,[1,3]].tolist(), [0,0])
