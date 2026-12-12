"""Cross-check the packed specialization with the generic Aether graph."""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import time

from convergence import initialize
from million import Tiles, packed, trial
from neural_scaling_experiment import dataset
from scaled_neural import load_checkpoint
from train import Engine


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
    print('PASS initialization, unsupported requests, checkpoint parity and inference')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', required=True, type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        check(parser.parse_args().cli, Path(tmp))
