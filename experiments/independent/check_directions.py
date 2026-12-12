"""Exercise training-only proposals and M6 rejection without the optional array oracle."""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import time

from directions import POOL, PRUNE, governor, proposals, propose, rank, validate
from governed_mutation import Edit, MutationCandidate, ScoreCard
from million import Tiles, packed
from neural_plasticity import mutate
from neural_scaling_experiment import dataset
from scaled_neural import load_checkpoint, save_checkpoint
from scaling_oracle import quantized, trunc


def check(cli, folder):
    deadline = time.monotonic()+120
    vm = Tiles(cli, folder, 2, 3)
    train, valid, hold = dataset(419)
    train = train[:16]
    parent = packed(419, 16, (train, valid, hold))
    for bad in ((), (True,), (16,), (-1,), (0,)*8, tuple(range(9)), [1]):
        if validate(MutationCandidate('bad', propose(bad)), parent, ('z',)).ok:
            raise AssertionError('invalid index list')
    edits = propose((0,))
    for bad in (edits+(edits[-1],), edits[:2]+(replace(edits[-1], target='bias'),),
                (Edit('set_weight', 'bias', (2,)),)+edits[1:]):
        if validate(MutationCandidate('bad', bad), parent, ('z',)).ok:
            raise AssertionError('invalid edit')
    if rank((0,)*16) != tuple(range(8)):
        raise AssertionError('tie ordering')
    _, _, errors = vm.execute(parent, train, deadline)
    for _ in range(4):
        parent, _, errors = vm.execute(parent, train, deadline, train, errors)
    choices, gradients = proposals(vm, parent, train, errors, deadline)
    for i, (a,b) in enumerate(POOL):
        total = 0
        for row, err in zip(train, errors, strict=True):
            x, y = row.features
            total += quantized(err, max(0, quantized(x,a)+quantized(y,b)))
        if trunc(total, len(train)) != gradients['actual'][i]:
            raise AssertionError('signed gradient')
    if choices['ranked'] == choices['shuffled']:
        raise AssertionError('control ignored residual order')

    def measure(rows):
        expected = vm.execute(parent, rows, deadline)[1]

        def compare(state):
            actual = vm.execute(state, rows, deadline)[1]
            misses = tuple(str(i) for i,pair in enumerate(zip(actual,expected,strict=True))
                           if pair[0] != pair[1])
            return ScoreCard(len(rows), len(rows)-len(misses), misses)
        return compare

    for name, schedule in choices.items():
        controller = governor(parent, measure(valid), measure(hold))
        controller.propose(MutationCandidate(name, propose(schedule)))
        controller.validate(name)
        controller.score_select(name)
        controller.score_held_out(name)
        controller.publish(name)
        graph = controller.published_graph(name)
        if mutate(graph, PRUNE) != parent:
            raise AssertionError('rollback')
        keys = graph.layout.compile().parameters
        for j,bank in enumerate(graph.banks):
            pair = tuple(bank.weights[keys.index(k)] for k in ('extra.x','extra.y'))
            if pair != POOL[schedule[j % len(schedule)]] or bank.weights[keys.index('extra.out')]:
                raise AssertionError('initialization')
        after = vm.execute(graph, hold, deadline, train, errors)[0]
        path = folder/'test.bin'
        save_checkpoint(path, after)
        if load_checkpoint(path, graph) != after:
            raise AssertionError('checkpoint parity')
        if validate(MutationCandidate('again', propose(schedule)), after, ('z',)).ok:
            raise AssertionError('reinitialization of learned slots')
    print('PASS signed probes, deterministic selection, M6, rollback and recovery')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    with tempfile.TemporaryDirectory() as tmp:
        check(parser.parse_args().cli, Path(tmp))
