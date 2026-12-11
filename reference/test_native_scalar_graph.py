"""Independent fixture and transport checks; actual VM execution is separate."""
import unittest

from fixed_experiment import S
from native_scalar_graph import (FOOTER, KERNEL, descriptor, expected, guest_source,
                                 negative_cases, parse_success, positive_cases)


class NativeScalarGraphTests(unittest.TestCase):
    def test_positive_corpus_and_binary_contract(self):
        cases = list(positive_cases())
        self.assertEqual(len(cases), 24)
        self.assertEqual(sum(2*len(c.graph.nodes) for c in cases), 1216)
        names = set()
        for c in cases:
            with self.subTest(name=c.name):
                self.assertNotIn(c.name, names)
                names.add(c.name)
                raw, index, target = descriptor(c)
                self.assertEqual(len(raw), 8*len(c.graph.nodes))
                self.assertEqual(c.graph.nodes[index].name, c.graph.output)
                self.assertEqual(target, c.target)
                self.assertEqual(len(expected(c)), len(c.graph.nodes))
                source = guest_source(raw, index, target)
                self.assertTrue(source.startswith(KERNEL.read_text()))
                self.assertIn(f'bytes "{raw.hex()}"', source)
                self.assertEqual(source.count('weave main'), 1)

    def test_closed_form_shared_edges_and_nonlast_output(self):
        cases = {c.name: c for c in positive_cases()}
        self.assertEqual(expected(cases['single-leaf']), [(-S, -2*S)])
        # y=2*x*p^2, x=.5, p=-.5: y=.25; dL/dp=-.25, dL/dx=.125.
        rows = expected(cases['shared-multiply'])
        self.assertEqual(rows[0], (S//2, S//8))
        self.assertEqual(rows[1], (-S//2, -S//4))
        self.assertEqual(rows[-1], (S//4, S//4))
        self.assertEqual(expected(cases['nonlast-disconnected']),
                         [(S//2, 5*S//4), (-S//4, 5*S//4), (S//4, 5*S//4),
                          (3*S, 0), (3*S//4, 0)])
        wide = expected(cases['wide-whole'])
        self.assertEqual(wide[2][0], -100*S)
        self.assertEqual(wide[3][0], 100*S)
        self.assertEqual(wide[-1][0], S//2)
        for sign in (-1, 1):
            result = expected(cases[f'saturation-{sign}'])
            self.assertEqual(result[-1][0], S if sign > 0 else 0)
            self.assertEqual(result[-2][1], 0)

    def test_negative_corpus_is_disjoint_and_bounded(self):
        bad = list(negative_cases())
        self.assertEqual(len(bad), 18)
        self.assertEqual(len({c[0] for c in bad}), len(bad))
        self.assertEqual({c[-1] for c in bad}, {10, 11, 12, 13, 14, 15, 'overflow'})
        for label, data, out, target, status in bad:
            with self.subTest(label=label):
                self.assertTrue(guest_source(data, out, target).startswith(KERNEL.read_text()))

    def test_product_control_flow_and_signed_whole_storage(self):
        source = KERNEL.read_text()
        self.assertTrue(all(line.startswith("  yield ") for line in source.splitlines()
                            if line.strip().startswith("yield ")))
        self.assertTrue(all(line.startswith("  bind ") for line in source.splitlines()
                            if line.strip().startswith("bind ")))
        self.assertIn("pack64 value", source)
        self.assertIn("fuse borrow values borrow encoded", source)
        self.assertIn("fuse borrow adjoints borrow encoded", source)
        self.assertIn("unpack32 borrow cells offset", source)
        self.assertIn("difference high 4294967296", source)

    def test_report_requires_complete_integer_payload_and_footer(self):
        output = 'graph-v1\n2\n1\n-3\n4\n5\n-6\n'+FOOTER+'0\n'
        self.assertEqual(parse_success(output, 2, 1), [(-3, 4), (5, -6)])
        for bad in (output.replace('graph-v1', 'graph-v2'),
                    output.replace(FOOTER+'0', FOOTER+'1'),
                    output.replace('\n1\n', '\n0\n'),
                    output.replace('-3', '3.1'), output+'extra\n',
                    output.replace('5\n', '')):
            with self.assertRaises(ValueError):
                parse_success(bad, 2, 1)


if __name__ == '__main__':
    unittest.main()
