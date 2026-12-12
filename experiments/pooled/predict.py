"""Restore a tied-population checkpoint in a separate process and predict new Q12 points."""
import argparse
import base64
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import time

from shared import slot_layout, split
from train import GROUPS, SEEDS, WIDTHS, dataset, population, project, readout
from scaled_neural import Native, Q, Sample, Snapshot, State, canonical, child_env, load_checkpoint
from scaling_oracle import oracle_predictions


def restore(path, count, seed):
    train, valid, hold = dataset(seed)
    groups = population(count, seed)
    identity = sha256(canonical(["tied-midpoint-v1", groups, len(train), len(valid),
                                 [(r.features, r.targets) for r in train+valid+hold]])).hexdigest()
    empty = (0,)*(4*GROUPS+1)
    context = Snapshot(slot_layout(), identity, seed, 0, 0, Q//4, (State(empty, empty),))
    state = load_checkpoint(path, context)
    hidden, head = split(state.banks[0])
    return (tuple((*hidden.weights[i*3:i*3+3], g[3]) for i, g in enumerate(groups)),
            replace(state, layout=readout(), banks=(head,)))


def infer(cli, path, count, seed, points):
    if not 1 <= len(points) <= 80 or any(len(row) != 2 or any(
            type(v) is not int or abs(v) > Q for v in row) for row in points):
        raise ValueError("expected 1 to 80 Q12 pairs in [-4096,4096]")
    groups, state = restore(path, count, seed)
    with tempfile.TemporaryDirectory() as tmp:
        runner = Native(cli, Path(tmp))
        artifact = runner.root/"features.aeth"
        src = Path(__file__).resolve().with_name("features.ae")
        subprocess.run([str(runner.cli), "compile", str(src), "--output", str(artifact)],
                       check=True, stdout=subprocess.DEVNULL, timeout=60, env=child_env())
        rows = tuple(Sample(tuple(row), (0,)) for row in points)
        cache, active, _ = project(runner, artifact, groups, rows, 8, time.monotonic()+120)
        unchanged, outputs = runner.execute(state, cache[:1], cache, 0)
        if unchanged != state or outputs != oracle_predictions(state.layout, state.banks[0], cache):
            raise AssertionError("restored inference parity")
        return dict(neurons=count, seed=seed, epoch=state.epoch, inputs=points,
                    active=active, predictions_q12=outputs, predictions=[x/Q for x in outputs])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--checkpoint", type=Path)
    source.add_argument("--bundle", type=Path)
    parser.add_argument("--neurons", choices=WIDTHS, type=int, default=1000000)
    parser.add_argument("--seed", choices=SEEDS, type=int, default=101)
    parser.add_argument("--point", action="append", nargs=2, type=int, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = args.checkpoint
        if args.bundle:
            entry = json.loads(args.bundle.read_text())[f"{args.neurons}-{args.seed}"]
            data = base64.b64decode(entry["base64"], validate=True)
            if sha256(data).hexdigest() != entry["sha256"]:
                raise ValueError("bundle checksum")
            path = Path(tmp)/"model.bin"
            path.write_bytes(data)
        print(canonical(infer(args.cli, path, args.neurons, args.seed, args.point)).decode())


if __name__ == "__main__":
    main()
