"""Intended-behavior tests for M5 heterogeneous composition."""
from __future__ import annotations

import math
import unittest

from composition_experiment import (
    BASELINES,
    PATTERN,
    experiment,
    fixtures,
    reject_thce_kind,
    run_hetero,
)
from conventional_field import (
    admit_ring,
    analytic_phase_field,
    contour_samples,
    field_feature,
    ring_observations,
    zero_amplitude_field,
)
from heterogeneous_graph import (
    HeterogeneousGraph,
    HeteroNode,
    default_neural_graph,
    high_score_parameters,
)
from memory_ledger import Record


class ConventionalFieldTests(unittest.TestCase):
    def test_analytic_winding_matches_charge_sign(self):
        field, center, radius = analytic_phase_field(16, 1, 11, noise=False)
        feature = field_feature(field, center, radius, expected_sign=1)
        self.assertTrue(feature.admitted)
        self.assertEqual(feature.prediction, 1)
        self.assertGreater(feature.winding, 0.5)

    def test_negative_charge_refused_when_expecting_positive(self):
        field, center, radius = analytic_phase_field(16, -1, 23, noise=False)
        feature = field_feature(field, center, radius, expected_sign=1)
        self.assertFalse(feature.admitted)
        self.assertEqual(feature.prediction, -1)

    def test_zero_amplitude_refused(self):
        field = zero_amplitude_field(16)
        feature = field_feature(field, (7.5, 7.5), 4.0)
        self.assertFalse(feature.admitted)
        self.assertIn("magnitude", feature.reason)

    def test_contour_guards(self):
        field, center, radius = analytic_phase_field(16, 1, 47, noise=False)
        with self.assertRaises(ValueError):
            contour_samples(field, center, radius, "UP", 64)
        with self.assertRaises(ValueError):
            contour_samples(field, center, 100.0, "CCW", 64)
        samples = contour_samples(field, center, radius, "CCW", 64)
        observed = admit_ring(samples)
        self.assertGreater(observed["min_amplitude"], 0)


class HeterogeneousGraphTests(unittest.TestCase):
    def test_rejects_unknown_and_thce_kinds(self):
        with self.assertRaises(ValueError):
            HeterogeneousGraph((HeteroNode("x", "unknown_op"),), "x")
        self.assertTrue(reject_thce_kind())

    def test_dependency_order_and_output(self):
        with self.assertRaises(ValueError):
            HeterogeneousGraph((
                HeteroNode("b", "and", ("a",)),
                HeteroNode("a", "input_bool"),
            ), "b")
        with self.assertRaises(ValueError):
            HeterogeneousGraph((HeteroNode("a", "input_bool"),), "missing")

    def test_template_valid_and_negative_seed11(self):
        for case in fixtures(11):
            with self.subTest(case=case[0]):
                result = run_hetero(case)
                self.assertEqual(result.eligible, case[5])
                self.assertIsInstance(result.trace, tuple)

    def test_neural_score_separation(self):
        graph = default_neural_graph()
        params = high_score_parameters()
        high = graph.evaluate(
            {"x0": 1.0, "x1": 0.0, "x2": 1.0, "x3": 0.0}, params)[graph.output]
        low = graph.evaluate(
            {"x0": 0.0, "x1": 1.0, "x2": 0.0, "x3": 1.0}, params)[graph.output]
        self.assertGreaterEqual(high, 0.9)
        self.assertLess(low, 0.9)
        self.assertTrue(math.isfinite(high) and math.isfinite(low))

    def test_memory_partial_never_admits(self):
        graph = HeterogeneousGraph((
            HeteroNode("cue", "input_bytes"),
            HeteroNode("mem", "memory_admit", ("cue",),
                      (("k", 2), ("max_errors", 0), ("require_value", 0))),
        ), "mem")
        cue = bytes([2] * 8 + list(PATTERN[8:]))
        result = graph.evaluate({
            "cue": cue,
            "_records": (Record(1, PATTERN, 0),),
        })
        self.assertFalse(result.eligible)

    def test_memory_admission_checks_uniqueness_beyond_reported_hits(self):
        graph = HeterogeneousGraph((
            HeteroNode("cue", "input_bytes"),
            HeteroNode("mem", "memory_admit", ("cue",), (("k", 1), ("max_errors", 1))),
        ), "mem")
        close_key = bytes([0]) + PATTERN[1:]
        first = Record(1, PATTERN, 0)
        for second, expected in ((Record(2, PATTERN, 0), False),
                                 (Record(2, close_key, 0), True)):
            with self.subTest(expected=expected):
                result = graph.evaluate({"cue": PATTERN, "_records": (first, second)})
                self.assertEqual(result.eligible, expected)
                self.assertEqual(len(result.ports["mem.hits"].value), 1)

    def test_malformed_key_cannot_admit(self):
        graph = HeterogeneousGraph((
            HeteroNode("cue", "input_bytes"),
            HeteroNode("mem", "memory_admit", ("cue",)),
        ), "mem")
        with self.assertRaisesRegex(ValueError, "32 binary coordinates"):
            graph.evaluate({"cue": PATTERN, "_records": (Record(1, b"", 0),)})

    def test_homogeneous_baselines_err_on_table(self):
        rows, summary = experiment()
        self.assertEqual(summary["hetero_correct"], summary["cases"])
        self.assertEqual(summary["direct_conjunction_correct"], summary["cases"])
        self.assertTrue(all(row["direct_conjunction"] == row["hetero"] for row in rows))
        self.assertFalse(summary["thce_in_composition"])
        for name in BASELINES:
            self.assertGreaterEqual(summary["baseline_mistakes"][name], 1)
        self.assertEqual(len(rows), 8 * 3)


if __name__ == "__main__":
    unittest.main()
