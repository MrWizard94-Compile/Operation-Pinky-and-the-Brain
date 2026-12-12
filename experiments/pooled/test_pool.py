"""Independent analytic and negative controls for the pooled experiments."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from shared import reference_hidden, slot_layout
from train import GROUPS, SPAN, expected, population, readout
from scaled_neural import Q, Sample, Snapshot, State, load_checkpoint, save_checkpoint


class PoolTests(unittest.TestCase):
    def test_formula_matches_literal_neurons(self):
        for n in [1, 2, 9, 10, 10417]:
            for center in [-640, -256, 0, 256, 640]:
                for x in (-Q, 0, Q):
                    group = (123, 321, center, n)
                    row = Sample((x, 0), (0,))
                    raw = [(123*x+center*Q)*n+(2*i+1-n)*SPAN for i in range(n)]
                    self.assertEqual(expected(group, row),
                                     (sum(max(0,v) for v in raw)//(n*n*Q), sum(v>0 for v in raw)))

    def test_partition_identity(self):
        for width in [1000, 100000, 1000000]:
            groups = population(width, 101)
            self.assertEqual(sum(g[3] for g in groups), width-1)
            self.assertEqual(len(set(g[:3] for g in groups)), GROUPS)
        self.assertEqual(slot_layout().compile().parameters[3*GROUPS:], readout().compile().parameters)

    def test_derivative_away_from_kinks(self):
        # Two of four ReLUs active, one tied input pair and a shared bias.
        row = Sample((Q//2, -Q//4), (0,))
        def loss(u, v, b):
            h = sum(max(0, u*0.5-v*0.25+b+(i-1.5)/32) for i in range(4))/4
            return 0.5*(0.5*h+0.2421875)**2
        hidden = State((0,0,0), (0,0,0))
        head = State((Q//2,992), (0,0))
        got = reference_hidden(hidden, head, [4], [row], [(2,)], [Q//4])
        for i in range(3):
            d = [0., 0., 0.]
            d[i] = 1e-6
            grad = (loss(*d)-loss(*[-v for v in d]))/2e-6
            self.assertAlmostEqual(grad, got.momentum[i]/Q, places=8)

    def test_refuse_wrong_identity_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state"
            zero = (0,)*(GROUPS+1)
            state = Snapshot(readout(), "features", 101, 0, 0, Q//4, (State(zero,zero),))
            save_checkpoint(path, state)
            with self.assertRaisesRegex(ValueError, "identity"):
                load_checkpoint(path, replace(state, dataset="other"))
            raw = bytearray(path.read_bytes())
            raw[-1] ^= 1
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_checkpoint(path, state)


if __name__ == "__main__":
    unittest.main()
