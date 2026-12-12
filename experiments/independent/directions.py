"""Bounded M6 initializer for new, disconnected-at-entry ReLU features."""
from dataclasses import replace
import random
import struct

from coupled import block_layout
from governed_mutation import Edit, MAX_EDITS, MutationGovernor, ValidationResult
from neural_plasticity import mutate, restore_snapshot
from scaled_neural import Edge, Neuron, PackedBanks, Q, State

# Round (cos, sin) to radius 2048, starting at +x. No runtime trigonometry.
POOL = ((2048, 0), (1892, 784), (1448, 1448), (784, 1892),
        (0, 2048), (-784, 1892), (-1448, 1448), (-1892, 784),
        (-2048, 0), (-1892, -784), (-1448, -1448), (-784, -1892),
        (0, -2048), (784, -1892), (1448, -1448), (1892, -784))
EXTRA = Neuron('extra', 'extension', 'relu', 'extra.bias',
               (Edge('extra.x', 'x', 'extra.x'), Edge('extra.y', 'y', 'extra.y')))
ATTACH = (Edit('add_neuron', 'extra', (EXTRA,)),
          Edit('add_edge', 'z', (Edge('extra.out', 'extra', 'extra.out'),)))
PRUNE = (Edit('remove_edge', 'z', ('extra.out',)), Edit('remove_neuron', 'extra'))


def propose(indices):
    return ATTACH + (Edit('initialize_directions', 'extra', indices),)


def validate(candidate, parent, interface):
    """Only permit seeding the new x,y weights once. Never overwrite a learned slot."""
    try:
        edits = candidate.edits
        if (type(edits) is not tuple or len(edits) != 3 or len(edits) > MAX_EDITS
                or any(type(e) is not Edit for e in edits) or edits[:2] != ATTACH
                or edits[2].op != 'initialize_directions' or edits[2].target != 'extra'
                or interface != parent.layout.outputs or not isinstance(parent.banks, PackedBanks)
                or not len(parent.banks)):
            raise ValueError('directional proposal shape')
        choices = edits[2].payload
        if (type(choices) is not tuple or len(choices) not in (1, 8)
                or any(type(i) is not int or not 0 <= i < len(POOL) for i in choices)
                or len(set(choices)) != len(choices)):
            raise ValueError('directional proposal indices')
        old = parent.layout.compile().parameters
        if set(old).intersection(('extra.x', 'extra.y', 'extra.bias', 'extra.out')):
            raise ValueError('parameter collision')
        graph = mutate(parent, ATTACH)
        keys = graph.layout.compile().parameters
        if len(keys) != len(old)+4:
            raise ValueError('unexpected parameter sharing')
        data = bytearray(graph.banks.data)
        x, y = keys.index('extra.x'), keys.index('extra.y')
        for bank in range(len(graph.banks)):
            start = 8*bank*len(keys)
            wx, wy = POOL[choices[bank % len(choices)]]
            struct.pack_into('<i', data, start+4*x, wx)
            struct.pack_into('<i', data, start+4*y, wy)
        graph = replace(graph, banks=PackedBanks(bytes(data), len(keys)))
    except ValueError as error:
        return ValidationResult(False, str(error), None, None, None)
    return ValidationResult(True, 'ok', graph, interface, graph)


def governor(parent, select, held):
    return MutationGovernor(select, held, parent, parent.layout.outputs,
                            validate=validate, restore=restore_snapshot)


def scores(vm, parent, train, errors, deadline):
    # Each probe has one hidden neuron and a zero readout. Its initial
    # readout velocity equals the signed mean Q12 gradient for that feature.
    if len(train) != len(errors) or not train or parent.rate != Q//4 or parent.loss:
        raise ValueError('probe contract')
    banks = PackedBanks.build((State((x, y, 0, 0, 0), (0,)*5) for x, y in POOL), 5)
    probe = replace(parent, layout=block_layout(1), banks=banks, epoch=0)
    after, _, _ = vm.execute(probe, train[:1], deadline, train, errors)
    return tuple(b.momentum[3] for b in after.banks)


def rank(values):
    return tuple(sorted(range(len(values)), key=lambda i: (-abs(values[i]), i))[:8])


def proposals(vm, parent, train, errors, deadline):
    shuffled = list(errors)
    random.Random(parent.seed).shuffle(shuffled)
    actual = scores(vm, parent, train, errors, deadline)
    control = scores(vm, parent, train, tuple(shuffled), deadline)
    return dict(uniform=(0,), diverse=tuple(range(0,16,2)), ranked=rank(actual),
                shuffled=rank(control)), dict(actual=actual, shuffled=control)
