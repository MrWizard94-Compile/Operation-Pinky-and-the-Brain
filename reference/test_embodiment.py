"""Intended-behavior tests through the embodied simulation entry points."""

import unittest

from composition_experiment import case_bindings, direct_conjunction_graph, fixtures
from embodiment import Corridor, TICK_LIMIT, run_episode, run_published_episode
from embodiment_experiment import corridor_fixtures, experiment, measured_trace, publish_controller, verify
from mutation_experiment import catalog, fixture_governor, held_out_cases, selection_cases


class EmbodimentTests(unittest.TestCase):
    def test_governed_entry_rejects_validated_unpublished_graph(self):
        governor = fixture_governor(selection_cases(), held_out_cases())
        parent = catalog()[0]
        governor.propose(parent)
        result, _ = governor.validate(parent.name)
        self.assertTrue(result.ok)
        fixture = next(corridor_fixtures())
        with self.assertRaisesRegex(ValueError, "expected stage publish"):
            run_published_episode(fixture.corridor, governor, parent.name)

    def test_governed_entry_rejects_candidate_after_failed_held_out(self):
        governor, _, evidence = publish_controller()
        self.assertEqual(evidence["refused_held_out"], [8, 11])
        fixture = next(corridor_fixtures())
        with self.assertRaisesRegex(ValueError, "expected stage publish"):
            run_published_episode(fixture.corridor, governor, "raise_threshold")

    def test_fresh_sensor_readings_drive_the_same_tick(self):
        fixture = next(case for case in corridor_fixtures() if case.name == "recovering-field")
        governor, name, _ = publish_controller()
        result = run_published_episode(fixture.corridor, governor, name)
        self.assertTrue(result.reached_goal)
        self.assertEqual(measured_trace(result), [
            (0, 0, "advance", None, 1, "advanced"),
            (1, 1, "wait", False, 1, "waited"),
            (2, 1, "wait", False, 1, "waited"),
            (3, 1, "advance", True, 2, "advanced"),
            (4, 2, "advance", None, 3, "advanced"),
        ])
        self.assertIn("fld", result.transitions[1].observation.refused)
        self.assertIn("fld", result.transitions[2].observation.refused)

    def test_invalid_action_refused_at_actuator(self):
        corridor = next(corridor_fixtures()).corridor
        with self.assertRaisesRegex(ValueError, "unsupported motion request"):
            run_episode(corridor, direct_conjunction_graph(), lambda _: "advance")

    def test_invalid_world_bounds_refused(self):
        frames = (case_bindings(fixtures(11)[0]),) * TICK_LIMIT
        for gate, goal, sensor_frames in (
            (False, 3, frames), (0, 3, frames), (2, 2, frames),
            (2, 9, frames), (2, 4, frames[:-1]),
        ):
            with self.subTest(gate=gate, goal=goal, budget=len(sensor_frames)):
                with self.assertRaises(ValueError):
                    Corridor(gate, goal, sensor_frames)

    def test_full_experiment_and_controls(self):
        rows, summary = experiment()
        verify(summary)
        self.assertEqual(len(rows), 27)
        self.assertEqual(summary["matched_controller_agreement"], 27)
        self.assertEqual(summary["controllers"]["published"]["reached_goal"], 6)
        self.assertEqual(summary["controllers"]["repeated_advance"]["blocked"], 132)
        denied = next(row for row in rows if row["case"] == "ambiguous-memory")
        result = denied["controllers"]["published"]
        self.assertFalse(result["reached_goal"])
        self.assertEqual(len(result["ticks"]), 8)
        self.assertEqual(result["ticks"][-1], (7, denied["gate"], "wait", False, denied["gate"], "waited"))


if __name__ == "__main__":
    unittest.main()
