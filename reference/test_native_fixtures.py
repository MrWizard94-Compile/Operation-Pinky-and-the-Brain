"""Independently check native test fixtures against the existing graph oracle."""
import json
from pathlib import Path
import unittest
from fixed_experiment import S, evaluate, gradient, checked, div
from xor_experiment import network, initialize, SAMPLES, SEEDS

ROOT = Path(__file__).resolve().parents[1]


class NativeFixtureTests(unittest.TestCase):
    def test_full_batch_fixtures(self):
        data = json.loads((ROOT / 'probes/aether/xor_batch_fixtures.json').read_text())
        graph = network()
        names = sorted(graph.parameters)
        self.assertEqual(data['parameter_order'], names)
        self.assertEqual(data['scale'], S)
        self.assertEqual([f['seed'] for f in data['fixtures']], list(SEEDS))
        source = (ROOT / 'probes/aether/xor_batch_test.ae').read_text()
        for f in data['fixtures']:
            p = {name: int(v*S) for name, v in initialize(graph, f['seed']).items()}
            self.assertEqual(f['initial'], [p[n] for n in names])
            self.assertIn('bind p <- make weights ' + ' '.join(map(str, f['initial'])), source)
            total = dict.fromkeys(names, 0)
            self.assertEqual(len(f['samples']), len(SAMPLES))
            for j, ((x, y, target), expected) in enumerate(zip(SAMPLES, f['samples'])):
                v = evaluate(graph, {'x0': x*S, 'x1': y*S}, p)
                g = gradient(graph, v, target*S)
                self.assertEqual(expected['prediction'], v[graph.output])
                self.assertEqual(expected['gradients'], [g[n] for n in names])
                self.assertIn(f'bind expected{j} <- make observation ' +
                              ' '.join(map(str, [expected['prediction'], *expected['gradients']])), source)
                for n in names:
                    total[n] = checked(total[n] + g[n])
            updated = [checked(p[n] - div(checked(2*total[n]), 4)) for n in names]
            self.assertEqual(f['updated'], updated)
            self.assertIn('bind expected_update <- make weights ' + ' '.join(map(str, updated)), source)
