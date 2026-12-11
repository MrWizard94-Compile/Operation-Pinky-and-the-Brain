"""Check committed training expectations against the independent graph oracle."""
import json
from pathlib import Path
import unittest
from fixed_experiment import S, evaluate, gradient, checked, div
from xor_experiment import network, initialize, SAMPLES

ROOT = Path(__file__).resolve().parents[1]


class NativeTrainingFixtures(unittest.TestCase):
    def test_training_trajectories_and_shared_kernel(self):
        data = json.loads((ROOT / 'probes/aether/xor_training_fixtures.json').read_text())
        source = (ROOT / 'probes/aether/xor_training_test.ae').read_text()
        batch_source = (ROOT / 'probes/aether/xor_batch_test.ae').read_text()
        kernel = batch_source[batch_source.index('weave scaled_mul'):batch_source.index('weave compare_observation')]
        self.assertIn(kernel.strip(), source)
        graph = network()
        names = sorted(graph.parameters)
        self.assertEqual(data['parameter_order'], names)
        self.assertEqual(data['scale'], S)
        self.assertEqual([(c['seed'], c['limit']) for c in data['cases']],
                         [(11, 0), (11, 1), (11, 100), (11, 20000),
                          (23, 20000), (47, 20000)])
        for case in data['cases']:
            with self.subTest(seed=case['seed'], limit=case['limit']):
                p = {n: int(v*S) for n, v in initialize(graph, case['seed']).items()}
                self.assertEqual(case['initial'], [p[n] for n in names])
                for epoch in range(case['limit']+1):
                    rows = [evaluate(graph, {'x0': x*S, 'x1': y*S}, p) for x,y,_ in SAMPLES]
                    outputs = [v[graph.output] for v in rows]
                    passed = all(o <= S//10 if row[2] == 0 else o >= 9*S//10
                                 for o, row in zip(outputs, SAMPLES))
                    if passed or epoch == case['limit']:
                        break
                    totals = dict.fromkeys(names, 0)
                    for v, (_, _, target) in zip(rows, SAMPLES):
                        for n, d in gradient(graph, v, target*S).items():
                            totals[n] = checked(totals[n] + d)
                    p = {n: checked(p[n]-div(checked(2*totals[n]),4)) for n in names}
                self.assertEqual(case['epoch'], epoch)
                self.assertEqual(case['passed'], int(passed))
                self.assertEqual(case['outputs'], outputs)
                self.assertEqual(case['parameters'], [p[n] for n in names])
                self.assertIn('bind expected <- make training ' +
                              ' '.join(map(str, [epoch, int(passed), *outputs, *[p[n] for n in names]])), source)
