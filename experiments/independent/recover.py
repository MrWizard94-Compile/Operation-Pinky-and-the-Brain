"""Cold restart a convergence trial with checked identity and training cursor."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time

from convergence import initialize
from neural_scaling_experiment import affine_baseline, dataset, mse
from scaled_neural import canonical, load_checkpoint, save_checkpoint
from train import Engine


def recover(engine, directory, record, replay):
    seed, count, mode = record['seed'], record['blocks'], record['mode']
    if mode not in ('default', 'radial') or count not in (1, 16, 1031):
        raise ValueError('unsupported trial')
    train, valid, hold = dataset(seed)
    train = train[:16]
    parent = initialize(seed, count, (train, valid, hold), mode == 'radial')
    deadline = time.monotonic() + (600 if count == 1031 else 120)
    first, last = record['checkpoints']
    epoch, obs = (4, first) if replay else (12, last)
    path = directory / f'{seed}-{count}-{mode}-{epoch}.bin'
    state = load_checkpoint(path, parent)
    if state.epoch != epoch or obs['epoch'] != epoch or sha256(path.read_bytes()).hexdigest() != obs['sha256']:
        raise ValueError('unexpected checkpoint or training cursor')
    if replay:
        predictions, targets = engine.infer(state, train, deadline)
        if mse(predictions, train) != record['training'][epoch]:
            raise AssertionError('restored training loss')
        for step in range(epoch + 1, 13):
            state, (predictions, targets) = engine.step(state, train, targets, train, deadline)
            if mse(predictions, train) != record['training'][step]:
                raise AssertionError('resumed trajectory diverged')
        path = engine.vm.root / 'replayed.bin'
        save_checkpoint(path, state)
    digest = sha256(path.read_bytes()).hexdigest()
    if last['epoch'] != 12 or state.epoch != 12 or digest != last['sha256']:
        raise AssertionError('resumed state diverged')
    fresh = dataset(359)[0]
    if {r.features for r in fresh} & {r.features for r in train + valid + hold}:
        raise AssertionError('overlap')
    scores, _ = engine.infer(state, hold + fresh, deadline)
    if mse(scores[:len(hold)], hold) != last['heldout']:
        raise AssertionError('restored held-out error')
    return dict(seed=seed, blocks=count, mode=mode, from_epoch=epoch, sha256=digest,
                fresh_mse=mse(scores[len(hold):], fresh), affine=affine_baseline(train, fresh))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--records', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=4, choices=range(1, 9))
    parser.add_argument('--replay', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(args.cli, Path(tmp), args.workers)
        records = args.records.read_text().splitlines()
        if not records:
            raise ValueError('empty trial list')
        for line in records:
            result = recover(engine, args.directory, json.loads(line), args.replay)
            print(canonical(result).decode(), flush=True)
