"""Controlled continuation of independent block training on CPU."""
import argparse
from dataclasses import replace
from hashlib import sha256
import math
from pathlib import Path
import random
import resource
import sys
import tempfile
import time

from train import Engine, WIDTH, initial
from neural_scaling_experiment import affine_baseline, dataset, mse, utilization
from scaled_neural import Q, canonical, load_checkpoint, save_checkpoint

ORIGINAL = "819fe6a9eb54169daa4eb0165a87438a20b19ba750462f7e05db0173a27dde15"


def initialize(seed, count, splits, radial):
    state = initial(seed, count, splits)
    if not radial:
        return state
    rng = random.Random(seed + 17001)
    keys = state.layout.compile().parameters
    banks = []
    for bank in state.banks:
        phase = rng.random()
        weights = dict(zip(keys, bank.weights, strict=True))
        for i in range(WIDTH):
            angle = math.tau * (phase + i / WIDTH)
            weights[f'x{i}'] = round(0.4 * Q * math.cos(angle))
            weights[f'y{i}'] = round(0.4 * Q * math.sin(angle))
        banks.append(replace(bank, weights=tuple(weights[k] for k in keys)))
    identity = sha256(b'radial-v1' + state.dataset.encode()).hexdigest()
    return replace(state, banks=tuple(banks), dataset=identity)


def trial(engine, directory, seed, count, radial):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start + (600 if count >= 1031 else 120)
    train, valid, hold = dataset(seed)
    train = train[:16]
    parent = state = initialize(seed, count, (train, valid, hold), radial)
    scores, targets = engine.infer(state, train, deadline)
    losses = [mse(scores, train)]
    observations = []
    mode = 'radial' if radial else 'default'
    for epoch in range(1, 13):
        inspect = epoch in (4, 12)
        rows = train + valid + hold if inspect else train
        state, (scores, targets) = engine.step(state, train, targets, rows, deadline)
        losses.append(mse(scores[:16], train))
        print(seed, count, mode, epoch, losses[-1], file=sys.stderr, flush=True)
        if not inspect:
            continue
        path = directory / f'{seed}-{count}-{mode}-{epoch}.bin'
        save_checkpoint(path, state)
        digest = sha256(path.read_bytes()).hexdigest()
        if (seed, count, radial, epoch) == (331, 1031, False, 4) and digest != ORIGINAL:
            raise AssertionError('historical S3 checkpoint mismatch')
        restored = load_checkpoint(path, parent)
        if restored != state:
            raise AssertionError('weight or optimizer restoration')
        state = restored
        if epoch == 4:
            replay, targets = engine.infer(state, train, deadline)
            if replay != scores[:16]:
                raise AssertionError('restored training predictions')
        changed = sum(a != b for x, y in zip(parent.banks, state.banks, strict=True)
                      for a, b in zip(x.weights, y.weights, strict=True))
        observations.append(dict(epoch=epoch, validation=mse(scores[16:32], valid),
                                 heldout=mse(scores[32:], hold), changed=changed,
                                 sha256=digest, bytes=path.stat().st_size))
    stats = utilization(usage, time.monotonic() - start)
    model = state.layout.compile()
    return dict(seed=seed, blocks=count, mode=mode, workers=engine.workers,
                neurons=count*len(state.layout.neurons), connections=count*model.connections,
                fixed_inputs=count, parameters=count*len(model.parameters), batch=len(train),
                training=losses, checkpoints=observations, affine=affine_baseline(train, hold),
                improvement=1-observations[1]['heldout']/observations[0]['heldout'],
                within_budget=time.monotonic() <= deadline and stats['peak_child_rss_kib'] <= 262144,
                **stats)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=8, choices=range(1, 9))
    parser.add_argument('--s3', action='store_true')
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    trials = ([(331, 1031, False), (331, 1, False)] if args.s3 else
              [(seed, n, mode) for seed in (347, 349, 353)
               for n in (1, 16) for mode in (False, True)])
    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(args.cli, Path(tmp), args.workers)
        for spec in trials:
            result = trial(engine, args.directory, *spec)
            print(canonical(result).decode(), flush=True)
            if not result['within_budget']:
                raise SystemExit('resource budget exceeded')


if __name__ == '__main__':
    main()
