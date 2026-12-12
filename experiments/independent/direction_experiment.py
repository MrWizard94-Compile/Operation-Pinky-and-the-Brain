"""Registered directional growth study. All model updates and probe scores run in Aether."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import resource
import sys
import tempfile
import time

import numpy as np

from directions import PRUNE, governor, proposals, propose
from million import Tiles, packed
from neural_scaling_experiment import dataset, mse, utilization
from plastic_s4 import SOURCE, decide, matrix, preserve, verify
from scaled_neural import canonical, load_checkpoint, save_checkpoint

SEEDS = (419, 421, 431, 433, 439, 443)
DOCS = Path(__file__).resolve().parents[2]/'docs'


def archive(folder, filename, digest, template):
    raw = lzma.decompress((DOCS/filename).read_bytes())
    if sha256(raw).hexdigest() != digest:
        raise ValueError('archive digest mismatch')
    path = folder/'input.bin'
    path.write_bytes(raw)
    del raw
    return load_checkpoint(path, template)


def advance(vm, model, train, residual, evaluation, deadline):
    after, predictions, errors = vm.execute(model, evaluation, deadline, train, residual)
    before = verify(model, train, after)
    if tuple(s-r.targets[0] for s,r in zip(before, train, strict=True)) != residual:
        raise AssertionError('unexpected training residual')
    if verify(after, evaluation) != predictions:
        raise AssertionError('evaluation mismatch')
    return after, predictions, errors[:len(train)]


def experiment(vm, seed, folder, large):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    budget = 1200 if large else 300
    deadline = start+budget
    train, valid, hold = dataset(seed)
    train = train[:16]
    fresh = () if large else dataset(449)[0]
    if {r.features for r in fresh} & {r.features for r in train+valid+hold}:
        raise ValueError('overlapping fresh samples')
    rows = train+valid+hold+fresh
    count = 10310 if large else 16
    parent = packed(seed, count, (train,valid,hold))
    if large:
        parent = archive(folder, 's4-10310-4.bin.xz', SOURCE, parent)
    _, pred, residual = vm.execute(parent, train, deadline)
    del _
    if not large:
        for _ in range(4):
            parent, pred, residual = advance(vm, parent, train, residual, train, deadline)
    if parent.epoch != 4 or pred != verify(parent, train):
        raise AssertionError('initialization')
    selection = time.monotonic()
    plans, gradients = proposals(vm, parent, train, residual, deadline)
    selection_s = time.monotonic()-selection
    print(seed, 'ranked', plans['ranked'], file=sys.stderr, flush=True)
    arms = {}
    decisions = []
    prior = json.loads((DOCS/'S4-PLASTICITY.json').read_text())['large'] if large else None
    if large:
        arms['static'] = dict(**prior['static'], archived=True)
        arms['uniform'] = dict(**prior['expanded'], archived=True)
    for name in (('ranked',) if large else ('static', *plans)):
        arm_start = time.monotonic()
        candidate = parent
        if name != 'static':
            candidate = decide(parent, name, propose(plans[name]), valid, hold, decisions, factory=governor)
            if candidate is None or preserve(parent, candidate) != count*parent.banks.width:
                raise AssertionError('growth failed')
            if decide(candidate, 'undo-'+name, PRUNE, valid, hold, decisions) != parent:
                raise AssertionError('rollback mismatch')
            if verify(candidate, train) != pred:
                raise AssertionError('changed training predictions at growth')
        current, errors = candidate, residual
        history = [mse(pred, train)]
        steps = 1 if large else 4
        print(seed, name, 'training', file=sys.stderr, flush=True)
        for step in range(steps):
            evaluation = rows if step == steps-1 else train
            current, scores, errors = advance(vm, current, train, errors, evaluation, deadline)
            history.append(mse(scores[:16], train))
        path = folder/f'{seed}-{name}.bin'
        save_checkpoint(path, current)
        if load_checkpoint(path, candidate) != current:
            raise AssertionError('recovery')
        report = dict(train=history[-1], history=history, validation=mse(scores[16:32], valid),
                      heldout=mse(scores[32:64], hold), digest=sha256(path.read_bytes()).hexdigest(),
                      bytes=path.stat().st_size, parameters=current.banks.width*count,
                      neurons=len(current.layout.neurons)*count, edges=current.layout.compile().connections*count)
        if fresh:
            report['fresh'] = mse(scores[64:], fresh)
        if name != 'static':
            keys = current.layout.compile().parameters
            cells = matrix(current)
            weights = cells[:,0,keys.index('extra.out')]
            report['outgoing_q12'] = dict(sorted(Counter(weights.tolist()).items()))
            report['directions'] = plans[name]
            report['nonzero_outgoing'] = int(np.count_nonzero(weights))
            report['feature_vectors'] = len(set(zip(*(cells[:,0,keys.index(k)].tolist()
                                                      for k in ('extra.x','extra.y','extra.bias')))))
            if name == 'ranked' and len(report['outgoing_q12']) < 2:
                raise AssertionError('ranked features remained identical')
            del cells, weights
        if large:
            reference = archive(folder, 's4-expanded-5.bin.xz', prior['checkpoint_sha256'], candidate)
            keep = [keys.index(k) for k in parent.layout.compile().parameters]
            for offset in range(0, count, 64):
                page = slice(offset,offset+64)
                if not np.array_equal(matrix(reference)[page][:,:,keep],matrix(current)[page][:,:,keep]):
                    raise AssertionError('retained state differs from uniform')
            report['matching_pairs'] = count*len(keep)
            del reference
        report['seconds'] = time.monotonic()-arm_start
        arms[name] = report
        del current, candidate
    stats = utilization(usage,time.monotonic()-start)
    passed = (stats['wall_s'] <= budget and stats['peak_host_rss_kib'] <= 524288
              and stats['peak_child_rss_kib'] <= 262144)
    return dict(seed=seed, blocks=count, arms=arms, probe_gradients=gradients, selection_s=selection_s,
                decisions=decisions, passed=passed, **stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--large', action='store_true')
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        vm = Tiles(args.cli, Path(tmp), 8, 8)
        for seed in ((331,) if args.large else SEEDS):
            result = experiment(vm, seed, args.directory, args.large)
            print(canonical(result).decode(), flush=True)
            if not result['passed']:
                raise SystemExit('budget exceeded')
