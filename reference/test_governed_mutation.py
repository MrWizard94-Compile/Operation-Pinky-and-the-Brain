"""Intended-behavior tests for M6 governed mutation."""
from __future__ import annotations

import math
import unittest

from governed_mutation import (
    Edit,
    MutationCandidate,
    MutationGovernor,
    ScoreCard,
    validate_candidate,
)
from mutation_experiment import (
    catalog,
    experiment,
    held_out_cases,
    marginal_parameters,
    selection_cases,
)
from heterogeneous_graph import default_neural_graph


class GovernedMutationTests(unittest.TestCase):
    def test_parent_validates(self):
        result = validate_candidate(MutationCandidate("parent", ()))
        self.assertTrue(result.ok)
        self.assertIsNotNone(result.graph)

    def test_thce_and_unknown_refused(self):
        thce = validate_candidate(MutationCandidate(
            "t", (Edit("replace_kind", "fld", ("thce_winding",)),)))
        self.assertFalse(thce.ok)
        self.assertTrue(
            "forbidden" in thce.reason or "not admitted" in thce.reason,
            thce.reason,
        )
        unknown = validate_candidate(MutationCandidate(
            "u", (Edit("replace_kind", "fld", ("quantum_oracle",)),)))
        self.assertFalse(unknown.ok)
        self.assertIn("not admitted", unknown.reason)

    def test_edit_budget(self):
        edits = tuple(
            Edit("set_config", "neu", ("threshold", 0.9 + i * 0.01))
            for i in range(4)
        )
        result = validate_candidate(MutationCandidate("over", edits))
        self.assertFalse(result.ok)
        self.assertIn("budget", result.reason)

    def test_authority_stage_order(self):
        gov = MutationGovernor()
        gov.propose(MutationCandidate("parent", ()))
        with self.assertRaises(ValueError):
            gov.publish("parent")
        ok, state = gov.validate("parent")
        self.assertTrue(ok.ok)
        self.assertEqual(state.stage, "validate")
        with self.assertRaises(ValueError):
            gov.publish("parent")
        gov.score_select("parent", ScoreCard(2, 2, ()))
        with self.assertRaises(ValueError):
            gov.publish("parent")
        gov.score_held_out("parent", ScoreCard(2, 1, ("x",)))
        with self.assertRaises(ValueError):
            gov.publish("parent")

    def test_marginal_band(self):
        score = default_neural_graph().evaluate(
            {"x0": 1.0, "x1": 0.0, "x2": 1.0, "x3": 0.0},
            marginal_parameters(),
        )["y"]
        self.assertGreaterEqual(score, 0.9)
        self.assertLess(score, 0.99)
        self.assertTrue(math.isfinite(score))

    def test_select_held_out_disjoint_labels(self):
        select_labels = {c[2] for c in selection_cases()}
        self.assertNotIn("marginal-neural", select_labels)
        held_labels = {c[2] for c in held_out_cases()}
        self.assertIn("marginal-neural", held_labels)
        self.assertEqual(len(selection_cases()), 16)
        self.assertEqual(len(held_out_cases()), 8 + 3)

    def test_catalog_and_experiment(self):
        self.assertEqual(
            [c.name for c in catalog()],
            ["parent", "raise_threshold", "omit_field", "thce_replace", "over_budget"],
        )
        rows, summary = experiment()
        self.assertEqual(summary["published"], ["parent"])
        self.assertEqual(summary["ungoverned_choice"], "raise_threshold")
        self.assertIn("thce_replace", summary["refused_validate"])
        self.assertIn("over_budget", summary["refused_validate"])
        by_name = {row["candidate"]: row for row in rows}
        self.assertTrue(by_name["raise_threshold"]["select_exact"])
        self.assertFalse(by_name["raise_threshold"]["held_out_exact"])
        self.assertFalse(by_name["omit_field"]["select_exact"])


if __name__ == "__main__":
    unittest.main()
