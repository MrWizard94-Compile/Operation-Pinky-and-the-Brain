"""Strict checkpoint boundaries and transport regressions; no simulated VM claim."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from native_checkpoint import (FIELDS, FOOTER, KERNEL, MARKER, MAX_BYTES,
                              MAX_EPOCHS, ORDER, SPLITS, WEIGHT_LIMIT, canonical,
                              decode, encode, guest_source, initial_state, oracle,
                              parse_guest, restore, save, state_from_guest, verify_row)
from xor_experiment import SEEDS


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.state = initial_state(11)

    def test_roundtrip_exclusive_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'checkpoint.json'
            save(path, self.state)
            self.assertEqual(restore(path), self.state)
            with self.assertRaises(FileExistsError):
                save(path, self.state)
            raw = path.read_bytes()
            body = json.loads(raw)
            body['payload']['parameters'][0] += 1
            path.write_bytes(canonical(body))
            with self.assertRaisesRegex(ValueError, 'checksum'):
                restore(path)
            for bad in (raw[:-12], b'x' * (MAX_BYTES+1), b'\xff',
                        raw.replace(b'"payload":', b'"payload":null,"payload":', 1)):
                path.write_bytes(bad)
                with self.subTest(bad=bad[:40]), self.assertRaises(ValueError):
                    restore(path)

    def test_schema_and_type_rejection_even_with_valid_digest(self):
        changes = {
            'version': [True, 2, 1.0], 'graph': ['wrong'],
            'numeric': ['wrong'], 'optimizer': ['momentum'],
            'parameter_order': [list(reversed(ORDER))],
            'epoch_ceiling': [MAX_EPOCHS+1], 'seed': [12, True, '11'],
            'epoch': [-1, MAX_EPOCHS+1, True, 0.0],
            'parameters': [[0]*12, [0]*14, [False]+[0]*12,
                           [WEIGHT_LIMIT+1]+[0]*12, ['0']+[0]*12],
        }
        for key, values in changes.items():
            for value in values:
                bad = copy.deepcopy(self.state)
                bad[key] = value
                raw = canonical({'payload': bad, 'sha256': hashlib.sha256(canonical(bad)).hexdigest()})
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    decode(raw)
        for bad in ({**self.state, 'unexpected': 0},
                    {k: v for k, v in self.state.items() if k != 'epoch'}):
            with self.assertRaises(ValueError):
                encode(bad)

    def test_guest_output_must_be_complete_and_guest_exit_zero(self):
        row = [0, 0, 0, 0, 0, 0, *self.state['parameters']]
        payload = '\n'.join([MARKER, *map(str, row), FOOTER]) + '\n'
        self.assertEqual(parse_guest(payload, 1), [row])
        self.assertEqual(state_from_guest(11, row), self.state)
        for bad in (payload.replace(FOOTER, 'Aether 0.37.0 exited with 1'),
                    payload.replace(MARKER, 'wrong'), payload.replace('\n0\n', '\n0.0\n', 1),
                    payload + 'extra\n', payload.replace('\n0\n', '\n', 1)):
            with self.assertRaises(ValueError):
                parse_guest(bad, 1)
        with self.assertRaises(ValueError):
            verify_row([1, *row[1:]], 11, 0, row)

    def test_source_uses_actual_restored_state_and_absolute_budget(self):
        relative_state = {**self.state, 'epoch': 100, 'parameters': [7]*len(ORDER)}
        source = guest_source([(relative_state, 101), (relative_state, 100)])
        self.assertIn(KERNEL.read_text().split('\nweave compare [', 1)[0], source)
        self.assertIn('make weights ' + ' '.join(['7']*len(ORDER)), source)
        self.assertIn('call train borrow p0 1', source)
        self.assertIn('call train borrow p1 0', source)
        self.assertIn('sum relative0 100', source)
        self.assertEqual(source.count('  speak "' + MARKER + r'\n' + '"'), 2)
        self.assertEqual(source.count('  speak "' + r'\n' + '"'), 2*len(FIELDS))
        for cap in (99, MAX_EPOCHS+1, True):
            with self.assertRaises(ValueError):
                guest_source([(relative_state, cap)])

    def test_oracle_reconciles_all_published_convergence_targets(self):
        data = json.loads((KERNEL.parent / 'xor_training_fixtures.json').read_text())
        targets = {c['seed']: c for c in data['cases'] if c['limit'] == MAX_EPOCHS}
        for seed, split in zip(SEEDS, SPLITS):
            expected = oracle(seed, {split, split+1, MAX_EPOCHS})
            final = targets[seed]
            self.assertEqual(expected[MAX_EPOCHS], [final['epoch'], final['passed'],
                                                     *final['outputs'], *final['parameters']])
            self.assertEqual(expected[split][:2], [split, 0])
            self.assertEqual(expected[split+1][:2], [split+1, 0])
            self.assertNotEqual(expected[split][6:], expected[split+1][6:])
            self.assertEqual(len(expected[split]), len(FIELDS))


if __name__ == '__main__':
    unittest.main()
