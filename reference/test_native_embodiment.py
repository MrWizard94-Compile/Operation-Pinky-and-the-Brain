"""Host transport and projection tests for the native corridor."""

from subprocess import CompletedProcess
import unittest

from embodiment_experiment import corridor_fixtures
from heterogeneous_graph import HeterogeneousGraph, composition_template
from native_embodiment import FLAGS, encode_corridor, parse_batch, source
from native_scalar_graph import FOOTER


PASSED = ["corridor-v1", "episode", "0 0 1 -1 1 1", "1 1 1 1 2 1", "done 1"]


def output(lines, *, footer="0", returncode=0, stderr=""):
    return CompletedProcess([], returncode, "\n".join([*lines, FOOTER + footer]) + "\n", stderr)


class NativeEmbodimentTransportTests(unittest.TestCase):
    def test_parser_decodes_guest_fields(self):
        self.assertEqual(parse_batch(output(PASSED), 1), [
            ([(0, 0, "advance", None, 1, "advanced"),
              (1, 1, "advance", True, 2, "advanced")], True),
        ])

    def test_parser_refuses_malformed_frames(self):
        for changed in (
            PASSED[:-1],
            PASSED[:-1] + ["done 0"],
            PASSED + ["unframed"],
            PASSED[:2] + ["0 0 2 -1 1 1"] + PASSED[3:],
            PASSED[:2] + ["0 0 1 2 1 1"] + PASSED[3:],
            PASSED[:2] + ["0 0 1 -1 2 1"] + PASSED[3:],
            PASSED[:2] + ["0 0 1 -1 1"] + PASSED[3:],
            PASSED[:3] + ["0 1 1 1 2 1", "done 1"],
        ):
            with self.subTest(report=changed):
                with self.assertRaises(ValueError):
                    parse_batch(output(changed), 1)
        for result in (output(PASSED, footer="60"), output(PASSED, returncode=1),
                       output(PASSED, stderr="unexpected")):
            with self.assertRaises(ValueError):
                parse_batch(result, 1)
        with self.assertRaises(ValueError):
            parse_batch(output(PASSED), 2)

    def test_recovery_payload_has_only_dimensions_mode_and_individual_signals(self):
        fixture = next(case for case in corridor_fixtures() if case.name == "recovering-field")
        parent = composition_template()
        projection = HeterogeneousGraph(parent.nodes[:-2], FLAGS[-1])
        actual = encode_corridor(fixture.corridor, projection, unguided=False)
        valid = bytes((1, 1, 1))
        zero_field = bytes((1, 1, 0))
        self.assertEqual(actual, bytes((1, 3, 0)) + valid + zero_field * 2 + valid * 5)
        self.assertIn(f'  bind data <- bytes "{actual.hex()}"', source(actual))


if __name__ == "__main__":
    unittest.main()
