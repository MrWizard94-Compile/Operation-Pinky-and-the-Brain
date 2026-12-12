"""Intended-behavior tests for M6 governed mutation."""
from __future__ import annotations

import math
import unittest
from functools import partial
from unittest.mock import patch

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
    score_on,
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

    def test_validation_rejects_bad_ports_and_configuration(self):
        edits = (
            Edit("set_output", "cue"),
            Edit("replace_kind", "fld", ("neural_score",)),
            Edit("set_config", "fld", ("n_points", 10_000)),
            Edit("set_config", "neu", ("threshold", float("nan"))),
            Edit("set_config", "neu", ("unknown", 0)),
            Edit("replace_kind", "fld", ([],)),
        )
        for edit in edits:
            with self.subTest(edit=edit):
                result = validate_candidate(MutationCandidate("bad", (edit,)))
                self.assertFalse(result.ok)
                self.assertIsNone(result.graph)

    def test_authority_uses_validated_graph_and_host_scores(self):
        governor = MutationGovernor(
            partial(score_on, tagged_cases=selection_cases()),
            partial(score_on, tagged_cases=held_out_cases()),
        )
        candidate = catalog()[1]
        name = candidate.name
        governor.propose(candidate)
        with self.assertRaisesRegex(ValueError, "expected stage validate"):
            governor.score_select(name)
        result, state = governor.validate(name)
        self.assertTrue(result.ok)
        self.assertEqual(state.stage, "validate")
        parent = validate_candidate(catalog()[0]).graph
        result.graph.nodes = parent.nodes
        with self.assertRaises(TypeError):
            governor.score_select(name, ScoreCard(1, 1, ()))
        self.assertTrue(governor.score_select(name).select.exact)
        with self.assertRaisesRegex(ValueError, "expected stage score_held_out"):
            governor.publish(name)
        with self.assertRaises(TypeError):
            governor.score_held_out(name, ScoreCard(1, 1, ()))
        held_out = governor.score_held_out(name).held_out
        self.assertEqual(held_out.correct, 8)
        self.assertEqual(held_out.total, 11)
        with self.assertRaisesRegex(ValueError, "requires exact held-out"):
            governor.publish(name)
        with self.assertRaisesRegex(ValueError, "already proposed"):
            governor.propose(candidate)

    def test_selection_precedes_held_out_scoring(self):
        from mutation_experiment import ungoverned_select_only

        events = []

        def record_scores(graph, tagged_cases):
            events.append(tagged_cases[0][0])
            return score_on(graph, tagged_cases)

        def record_choice(candidates):
            events.append("choice")
            return ungoverned_select_only(candidates)

        with patch("mutation_experiment.score_on", record_scores), patch(
                "mutation_experiment.ungoverned_select_only", record_choice):
            experiment()
        self.assertEqual(events, ["select"] * 3 + ["choice"] + ["held_out"] * 3)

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
        self.assertFalse({c[1:3] for c in selection_cases()} & {c[1:3] for c in held_out_cases()})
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
