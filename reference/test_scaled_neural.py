"""Behavioral coverage for scalable layout compilation and transport."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from governed_mutation import Edit, MutationCandidate, ScoreCard
from neural_plasticity import mutate, neural_governor
from neural_scaling_experiment import dataset, initialize, topology
from scaled_neural import Edge, Neuron, Q, load_checkpoint, save_checkpoint


class ScaledNeuralTests(unittest.TestCase):
    def test_packed_storage_survives_edits_and_checkpoint(self):
        state = initialize(11, dataset(11), 10000)
        self.assertEqual(len(state.banks), 2500)
        self.assertEqual(state.banks[-1], state.banks[2499])
        self.assertEqual(state.banks[-2:], (state.banks[2498], state.banks[2499]))
        self.assertEqual(state, mutate(state, ()))
        with TemporaryDirectory() as root:
            target = Path(root) / "packed.bin"
            save_checkpoint(target, state)
            self.assertEqual(state, load_checkpoint(target, state))

    def test_rejects_forward_edge_and_duplicate_connections(self):
        model = topology()
        source = model.neurons[0]
        broken = replace(source, edges=(Edge("future", "z", "unknown"),))
        with self.assertRaisesRegex(ValueError, "nonpreceding"):
            replace(model, neurons=(broken, *model.neurons[1:])).compile()
        duplicate = replace(source, edges=(source.edges[0],) * 2)
        with self.assertRaisesRegex(ValueError, "duplicate connection"):
            replace(model, neurons=(duplicate, *model.neurons[1:])).compile()

    def test_checkpoint_matches_optimizer_and_rejects_corruption_and_wrong_contract(self):
        original = initialize(11, dataset(11), 8)
        updated = replace(original, epoch=7, banks=tuple(
            replace(bank, momentum=(1,) * len(bank.weights)) for bank in original.banks
        ))
        with TemporaryDirectory() as root:
            target = Path(root) / "snapshot.bin"
            save_checkpoint(target, updated)
            self.assertEqual(load_checkpoint(target, original), updated)
            with self.assertRaisesRegex(ValueError, "checkpoint identity"):
                load_checkpoint(target, replace(original, dataset="wrong"))
            target.write_bytes(target.read_bytes() + b"x")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_checkpoint(target, original)

    def test_structure_change_requires_governed_publication(self):
        origin = initialize(11, dataset(11), 4)
        governor = neural_governor(origin, lambda _: ScoreCard(1, 1, ()),
                                   lambda _: ScoreCard(1, 0, ("held-out",)))
        added = Neuron("extra", "child", "linear", "extra.bias", ())
        candidate = MutationCandidate("new", (Edit("add_neuron", "extra", (added,)),))
        governor.propose(candidate)
        result, _ = governor.validate(candidate.name)
        self.assertTrue(result.ok)
        governor.score_select(candidate.name)
        with self.assertRaisesRegex(ValueError, "expected stage"):
            governor.publish(candidate.name)
        governor.score_held_out(candidate.name)
        with self.assertRaisesRegex(ValueError, "held-out"):
            governor.publish(candidate.name)
        with self.assertRaisesRegex(ValueError, "still in use"):
            mutate(origin, (Edit("remove_neuron", "h0"),))
        self.assertEqual(origin.layout, topology())

    def test_tied_parameter_has_one_native_slot(self):
        layout = topology()
        first = layout.neurons[0]
        tied = replace(first, edges=(first.edges[0], replace(
            first.edges[1], parameter=first.edges[0].parameter,
        )))
        compiled = replace(layout, neurons=(tied, *layout.neurons[1:])).compile()
        self.assertEqual((compiled.connections, len(compiled.parameters)), (9, 12))
        self.assertEqual(compiled.layout.outputs, ("z",))

    def test_weight_override_resets_only_its_own_momentum(self):
        origin = initialize(11, dataset(11), 4)
        state = origin.banks[0]
        origin = replace(origin, banks=(replace(state, momentum=(Q,) * len(state.weights)),))
        changed = mutate(origin, (Edit("set_weight", "z.bias", (Q,)),))
        index = origin.layout.compile().parameters.index("z.bias")
        self.assertEqual(changed.banks[0].weights[index], Q)
        self.assertEqual(changed.banks[0].momentum[index], 0)
        self.assertEqual(changed.banks[0].momentum[:index], origin.banks[0].momentum[:index])


if __name__ == "__main__":
    unittest.main()
