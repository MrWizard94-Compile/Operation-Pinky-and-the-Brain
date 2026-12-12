"""Cross-check the packed specialization with the generic Aether graph."""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import time

from convergence import initialize
from governed_mutation import Edit
from million import Tiles, packed, routing, trial
from neural_plasticity import mutate
from neural_scaling_experiment import dataset
from scaled_neural import Edge, Neuron, load_checkpoint
from train import Engine


def check_widths(vm, control, parent, train, hold, deadline):
    # M6 inserts a new node before the hidden layer and its output edge last.
    extra = Neuron('extra', 'extension', 'relu', 'extra.bias',
                   (Edge('extra.x', 'x', 'extra.x'), Edge('extra.y', 'y', 'extra.y')))
    expanded = mutate(parent, (Edit('add_neuron', 'extra', (extra,)),
                               Edit('add_edge', 'z', (Edge('extra.out', 'extra', 'extra.out'),)),
                               Edit('set_weight', 'extra.x', (2048,))))
    undo = mutate(expanded, (Edit('remove_edge', 'z', ('extra.out',)),
                             Edit('remove_neuron', 'extra')))
    if undo != parent:
        raise AssertionError('identity migration')
    smaller = mutate(parent, (Edit('remove_edge', 'z', ('o7',)), Edit('remove_neuron', '7')))
    for state in (smaller, expanded):
        # Two steps exercise both an initially zero readout and nonzero feedback.
        generic = replace(state, banks=tuple(state.banks))
        _, predictions, residual = vm.execute(state, train, deadline)
        expected, targets = control.infer(generic, train, deadline)
        if predictions != expected:
            raise AssertionError('variable width inference')
        for rows in (train, hold):
            state, predictions, residual = vm.execute(state, rows, deadline, train, residual)
            generic, (expected, targets) = control.step(generic, train, targets, rows, deadline)
            if predictions != expected or replace(state, banks=tuple(state.banks)) != generic:
                raise AssertionError('variable width optimizer parity')
    if not any(b.weights[generic.layout.compile().parameters.index('extra.out')] for b in generic.banks):
        raise AssertionError('inactive new edges')

    nodes = parent.layout.neurons
    edges = nodes[-1].edges
    for bad in (replace(edges[-1], source=edges[0].source),
                replace(edges[-1], parameter=edges[0].parameter)):
        broken = replace(nodes[-1], edges=edges[:-1]+(bad,))
        try:
            routing(replace(parent.layout, neurons=nodes[:-1]+(broken,)))
        except ValueError:
            continue
        raise AssertionError('incompatible readout accepted')


def check(cli, directory):
    control = Engine(cli, directory, 2)
    vm = Tiles(cli, directory, 3, 8)
    train, valid, hold = dataset(331)
    train = train[:16]
    splits = train, valid, hold
    parent = packed(331, 17, splits)
    original = initialize(331, 17, splits, True)
    if replace(parent, banks=tuple(parent.banks)) != original:
        raise AssertionError('radial initialization')
    deadline = time.monotonic()+120
    for state, batch, errors in ((replace(parent, loss=1), (), ()),
                                 (replace(parent, rate=1), (), ()), (parent, train, (0,))):
        try:
            vm.execute(state, train, deadline, batch, errors)
        except ValueError as exc:
            if str(exc) != 'tile contract':
                raise
        else:
            raise AssertionError('unsupported request accepted')
    for count in (1, 17):
        if not trial(vm, directory, count)['passed']:
            raise AssertionError('training gate')
    # Restart at two using the generic VM, with no saved predictions or local targets.
    resumed = load_checkpoint(directory/'s4-17-2.bin', original)
    final = load_checkpoint(directory/'s4-17-4.bin', original)
    _, targets = control.infer(resumed, train, deadline)
    for _ in range(2):
        resumed, (_, targets) = control.step(resumed, train, targets, train, deadline)
    if resumed != final:
        raise AssertionError('generic Aether restart')
    # Exercise a different partition and worker count for the same weights.
    alternate = Tiles(cli, directory, 1, 5)
    state = load_checkpoint(directory/'s4-17-4.bin', parent)
    _, scores, _ = alternate.execute(state, hold, deadline)
    if scores != control.infer(final, hold, deadline)[0]:
        raise AssertionError('alternate tile evaluation')
    check_widths(vm, control, state, train, hold, deadline)
    print('PASS variable widths, initialization, unsupported requests, checkpoint parity and inference')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', required=True, type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        check(parser.parse_args().cli, Path(tmp))
