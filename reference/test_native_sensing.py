"""Host-side contract tests for the native sensor batch boundary."""

from subprocess import CompletedProcess
import unittest

from composition_experiment import PATTERN
from embodiment_experiment import corridor_fixtures
from heterogeneous_graph import HeterogeneousGraph, composition_template
from memory_ledger import Record
from native_scalar_graph import FOOTER
from native_sensing import (
    FRAME_BYTES, FRAME_START, KEY_START, ROW_BYTES, VALUE_START,
    encode_row, encode_sensor_corridor, parse_sensed_batch,
)


class NativeSensingTests(unittest.TestCase):
    def test_raw_record_encoding_preserves_key_and_signed_value(self):
        row = encode_row(1, 2, 0, (Record(17, PATTERN, -7),), [(PATTERN, True)] * 8)
        self.assertEqual(len(row), ROW_BYTES)
        self.assertEqual(row[:KEY_START], bytes((1, 2, 0, 1)))
        self.assertEqual(row[KEY_START:VALUE_START], PATTERN + bytes(32))
        self.assertEqual(row[VALUE_START:FRAME_START], b"\xf9\xff\xff\xff" + bytes(4))
        self.assertEqual(row[FRAME_START:], (PATTERN + b"\x01") * 8)

    def test_recovering_fixture_transports_only_current_field_bits_and_raw_cues(self):
        fixture = next(f for f in corridor_fixtures() if f.name == "recovering-field")
        nodes = {node.name: node for node in composition_template().nodes}
        field_graph = HeterogeneousGraph((nodes["field_bundle"], nodes["fld"]), "fld")
        row = encode_sensor_corridor(fixture.corridor, field_graph, unguided=False)
        self.assertEqual(row[FRAME_START + 32::FRAME_BYTES], bytes((1, 0, 0, 1, 1, 1, 1, 1)))
        self.assertEqual(row[FRAME_START:FRAME_START + 32], PATTERN)

    def test_sensor_parser_checks_framing_and_binary_domain(self):
        trace = ["corridor-v1", "episode", "0 0 1 -1 1 1", "1 1 1 1 2 1", "done 1"]
        for bits in ("101" * 8, "101" * 7, "102" * 8, "101" * 9):
            with self.subTest(bits=bits):
                stdout = "\n".join(["sensor-v1", bits, *trace, FOOTER + "0"]) + "\n"
                result = CompletedProcess([], 0, stdout, "")
                if bits == "101" * 8:
                    flags, episodes = parse_sensed_batch(result, 1)
                    self.assertEqual(flags, [bytes((1, 0, 1)) * 8])
                    self.assertTrue(episodes[0][1])
                else:
                    with self.assertRaises(ValueError):
                        parse_sensed_batch(result, 1)


if __name__ == "__main__":
    unittest.main()
