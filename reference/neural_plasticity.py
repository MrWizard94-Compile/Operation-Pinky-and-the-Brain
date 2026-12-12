"""Bounded, manually proposed sparse-layout changes through the M6 governor."""

from __future__ import annotations

from dataclasses import replace

from governed_mutation import Edit, MAX_EDITS, MutationGovernor, ValidationResult
from scaled_neural import Edge, Neuron, PackedBanks, Q, State


def mutation_result(candidate, parent, _interface):
    try:
        graph = mutate(parent, candidate.edits)
    except ValueError as error:
        return ValidationResult(False, str(error), None, None, None)
    return ValidationResult(True, "ok", graph, parent.layout.outputs, graph)


def neural_governor(parent, select, held_out):
    return MutationGovernor(select, held_out, parent, parent.layout.outputs,
                            validate=mutation_result, restore=restore_snapshot)


def restore_snapshot(snapshot, interface):
    if snapshot.layout.outputs != interface:
        raise ValueError("neural mutation interface mismatch")
    return snapshot


def mutate(parent, edits):
    if type(edits) is not tuple or len(edits) > MAX_EDITS:
        raise ValueError("neural edit budget")
    old_parameters = parent.layout.compile().parameters
    nodes = {node.id: node for node in parent.layout.neurons}
    weight_edits = {}
    for edit in edits:
        if type(edit) is not Edit or type(edit.target) is not str or type(edit.payload) is not tuple:
            raise ValueError("invalid neural edit")
        node = nodes.get(edit.target)
        if edit.op == "add_neuron" and len(edit.payload) == 1 and type(edit.payload[0]) is Neuron:
            added, = edit.payload
            if node is not None or added.id != edit.target:
                raise ValueError("existing or inconsistent neuron identity")
            # Insert after its last dependency; recipients can be wired by a later edit.
            sources = {edge.source for edge in added.edges}
            ordered = list(nodes.items())
            after = max((i for i, (key, _) in enumerate(ordered) if key in sources), default=-1)
            ordered.insert(after + 1, (added.id, added))
            nodes = dict(ordered)
        elif edit.op == "remove_neuron" and node is not None and not edit.payload:
            if edit.target in parent.layout.outputs or any(
                    e.source == edit.target for n in nodes.values() for e in n.edges):
                raise ValueError("neuron is still in use")
            del nodes[edit.target]
        elif edit.op == "add_edge" and node is not None and len(edit.payload) == 1 and type(edit.payload[0]) is Edge:
            nodes[edit.target] = replace(node, edges=node.edges + edit.payload)
        elif edit.op == "remove_edge" and node is not None and len(edit.payload) == 1:
            remaining = tuple(edge for edge in node.edges if edge.id != edit.payload[0])
            if len(remaining) == len(node.edges):
                raise ValueError("connection does not exist")
            nodes[edit.target] = replace(node, edges=remaining)
        elif edit.op == "set_weight" and len(edit.payload) == 1:
            value, = edit.payload
            if type(value) is not int or abs(value) > Q * 2 or edit.target in weight_edits:
                raise ValueError("invalid adjustment")
            weight_edits[edit.target] = value
        else:
            raise ValueError("unknown or malformed neural edit")
    layout = replace(parent.layout, neurons=tuple(nodes.values()))
    new_parameters = layout.compile().parameters
    if not weight_edits.keys() <= set(new_parameters):
        raise ValueError("adjustment references missing parameter")

    def migrate(state):
        existing = dict(zip(old_parameters, zip(state.weights, state.momentum)))
        weights, momentum = [], []
        for name in new_parameters:
            old_weight, old_momentum = existing.get(name, (0, 0))
            weights.append(weight_edits.get(name, old_weight))
            momentum.append(0 if name in weight_edits else old_momentum)
        return State(tuple(weights), tuple(momentum))

    migrated = (migrate(state) for state in parent.banks)
    banks = (PackedBanks.build(migrated, len(new_parameters))
             if isinstance(parent.banks, PackedBanks) else tuple(migrated))
    return replace(parent, layout=layout, banks=banks)
