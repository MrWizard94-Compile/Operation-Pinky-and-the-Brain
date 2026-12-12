"""Restore each trained checkpoint and test disjoint examples in a fresh process."""
import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import tempfile
import time

from scaled_neural import Sample, canonical, load_checkpoint
from train import COUNTS, SEEDS, Engine, affine_baseline, dataset, initial, mse


def reject(path, expected, reason):
    try:
        load_checkpoint(path, expected)
    except ValueError as exc:
        if reason in str(exc):
            return
        raise
    raise AssertionError(f"missing rejection for {reason}")


def controls(engine):
    examples = (Sample((0,0), (0,)), Sample((1,1), (-1,)))
    means, targets = engine.reduce(((-7, 5), (2, 0), (1, 0)), examples, time.monotonic()+60)
    if means != (-1, 1) or targets != ((-6, 3, 2), (3, -2, -2)):
        raise AssertionError("signed nonintegral mean")
    try:
        engine.reduce(((1,),), examples, time.monotonic()+60)
    except ValueError as exc:
        if "shape" not in str(exc):
            raise
    else:
        raise AssertionError("truncated frame admitted")


def verify(engine, path, count, seed):
    splits = dataset(seed)
    parent = initial(seed, count, splits)
    state = load_checkpoint(path, parent)
    if state.epoch != 8:
        raise AssertionError("incomplete checkpoint")
    reject(path, replace(parent, dataset="mismatch"), "identity")
    damaged = engine.vm.root/"corrupt.bin"
    payload = bytearray(path.read_bytes())
    payload[-1] ^= 1
    damaged.write_bytes(payload)
    reject(damaged, parent, "checksum")
    train, valid, hold = splits
    fresh = sum(dataset(317), ())[:48]
    if set(r.features for r in fresh).intersection(r.features for r in train+valid+hold):
        raise AssertionError("overlap")
    scores, _ = engine.infer(state, hold+fresh, time.monotonic()+120)
    return dict(blocks=count, seed=seed, restored_mse=mse(scores[:len(hold)], hold),
                fresh_mse=mse(scores[len(hold):], fresh), fresh_affine=affine_baseline(train, fresh),
                checkpoint_sha256=sha256(path.read_bytes()).hexdigest(), predictions_q12=scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", required=True, type=Path)
    parser.add_argument("--checkpoint-dir", required=True, type=Path)
    parser.add_argument("--max-blocks", type=int, choices=COUNTS, default=16)
    parser.add_argument("--workers", type=int, choices=range(1,9), default=8)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(args.cli, Path(tmp), args.workers)
        controls(engine)
        for count in COUNTS:
            if count > args.max_blocks:
                break
            for seed in SEEDS:
                path = args.checkpoint_dir/f"mean-{count}-{seed}.bin"
                print(canonical(verify(engine, path, count, seed)).decode(), flush=True)
