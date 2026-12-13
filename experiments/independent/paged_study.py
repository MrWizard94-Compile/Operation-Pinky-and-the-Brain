"""Registered replay and static radial controls. Keep results and checkpoints outside the tree."""
import argparse
from hashlib import sha256
import json
import lzma
from pathlib import Path
import resource
import shutil
import tempfile
import time

from directions import ATTACH
from fine_experiment import DOCS, dataset, mse, promote, save_master, utilization
from million import affine_baseline, packed
from neural_plasticity import mutate
from paged import Checkpoint, Pager, digest_file, staged
from scaled_neural import canonical, pack
from standalone_s4 import CheckedS4


def start(folder, seed, count, splits):
    path = folder/'initial.bin'
    one = packed(seed, 1, splits)
    if seed == 331:
        if count != 10310:
            raise ValueError('ranked replay size')
        history = json.loads((DOCS/'AETHER-EXECUTION.json').read_text())['runs']
        expected = {x['epoch']: x for x in history}
        with staged(path) as stream:
            for i in (1, 2):
                with lzma.open(DOCS/f's4-master-6-part{i}.xz') as src:
                    shutil.copyfileobj(src, stream, length=262144)
            stream.flush()
            if digest_file(Path(stream.name)) != expected[6]['digest']:
                raise ValueError('published source digest')
        return promote(mutate(one, ATTACH)), Checkpoint(path, expected[6]['digest'], 6), expected
    save_master(path, promote(packed(seed, count, splits)))
    return promote(one), Checkpoint(path, digest_file(path), 0), {}


def run(engine, directory, seed, count, page):
    begin = time.monotonic()
    train, valid, held = dataset(seed)
    train = train[:16]
    rows = train+valid+held
    template, source, expected = start(directory, seed, count, (train, valid, held))
    runner = Pager(engine, template, count, page)
    init = time.monotonic()-begin
    steps = 4 if expected else 3
    paths = [directory/f'epoch-{source.epoch+i+1}.bin' for i in range(steps)]
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    for state, values, phases, elapsed in runner.train(source, rows, len(train), paths):
        stats = utilization(usage, elapsed)
        prediction = sha256(pack(values)).hexdigest()
        match = True
        if expected:
            previous = expected[state.epoch]
            match = (previous['digest']==state.digest and previous['prediction_digest']==prediction
                     and (state == source or previous['updated']==phases['updated']))
        passed = (match and elapsed <= 1200 and stats['peak_host_rss_kib'] <= 524288
                  and stats['peak_child_rss_kib'] <= 262144)
        record = dict(seed=seed, blocks=count, page=page, workers=engine.workers, tile=engine.tile,
                      neurons=count*len(template.layout.neurons), parameters=count*runner.width,
                      connections=count*template.layout.compile().connections, init_s=init,
                      epoch=state.epoch, digest=state.digest, prediction_digest=prediction,
                      train=mse(values[:16], train), validation=mse(values[16:32], valid),
                      heldout=mse(values[32:], held), affine=affine_baseline(train, held),
                      bytes=state.path.stat().st_size, passed=passed, **phases, **stats)
        print(canonical(record).decode(), flush=True)
        if not passed:
            raise RuntimeError('replay mismatch or resource budget exceeded')
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('vm','seed','directory'):
        parser.add_argument('--'+arg, type=Path, required=True)
    parser.add_argument('--trial', type=int, choices=(331,457,461,463), required=True)
    parser.add_argument('--blocks', type=int, default=10310, choices=(16,10310))
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as folder:
        engine = CheckedS4(args.vm, args.seed, Path(folder), 8, 24)
        run(engine, args.directory, args.trial, args.blocks, 768)
