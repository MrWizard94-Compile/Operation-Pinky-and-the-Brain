"""Registered mixed-precision trials. NumPy checks Aether results independently."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
import lzma
from pathlib import Path
import resource
import sys
import tarfile
import tempfile
import time

import numpy as np

from audit_million import div, pages
from direction_experiment import DOCS, SEEDS
from directions import propose, validate
from governed_mutation import MutationCandidate
from million import Tiles, packed
from neural_scaling_experiment import dataset, mse, utilization
from plastic_s4 import indices, matrix, verify
from precision import Master, load_master, promote, save_master
from scaled_neural import PackedBanks, canonical, load_checkpoint, save_checkpoint


def parent(seed, folder):
    records = json.loads((DOCS/'S4-DIRECTIONS.json').read_text())
    r = records['large'] if seed == 331 else next(t for t in records['small'] if t['seed'] == seed)
    arm = r['arms']['ranked']
    train, valid, hold = dataset(seed)
    base = packed(seed, r['blocks'], (train[:16], valid, hold))
    change = MutationCandidate('recover', propose(tuple(arm['directions'])))
    template = validate(change, base, base.layout.outputs).graph
    del base
    if seed == 331:
        raw = lzma.decompress((DOCS/'s4-ranked-5.bin.xz').read_bytes())
    else:
        with tarfile.open(DOCS/'direction-small.tar.xz') as archive:
            raw = archive.extractfile(f'{seed}-ranked.bin').read()
    if sha256(raw).hexdigest() != arm['digest']:
        raise ValueError('source identity')
    path = folder/'source.bin'
    path.write_bytes(raw)
    del raw
    return load_checkpoint(path, template)


def cells(model):
    return np.frombuffer(model.masters.data, dtype='<i4').reshape(len(model.masters), 2, -1)


def project(values):
    values = values.astype(np.int64)
    return np.sign(values)*((np.abs(values)+128)//256)


def reference(template, model, rows):
    # Build an inference-only Q12 view. Never feed this projection into training.
    view = np.zeros_like(cells(model))
    for page in pages(len(view)):
        view[page,0] = project(cells(model)[page,0])
    snapshot = replace(template, banks=PackedBanks(view.tobytes(), view.shape[2]))
    return verify(snapshot, rows)


def audit(before, after, train, errors):
    ix, iy, ib, io, bias = indices(before.layout)
    x,y = np.array([r.features for r in train], dtype=np.int64).T
    err = np.array(errors, dtype=np.int64)[None,:,None]
    for page in pages(len(before.masters)):
        w,v = cells(before)[page].astype(np.int64).transpose(1,0,2)
        effective = project(w)
        h = (div(effective[:,None,ix]*x[None,:,None])
             + div(effective[:,None,iy]*y[None,:,None]) + effective[:,None,ib])
        delta = err*effective[:,None,io]*(h>0)
        g = np.empty_like(w)
        g[:,ix] = div((delta*x[None,:,None]).sum(axis=1), len(train)*65536)
        g[:,iy] = div((delta*y[None,:,None]).sum(axis=1), len(train)*65536)
        g[:,ib] = div(delta.sum(axis=1), len(train)*16)
        g[:,io] = div((np.maximum(h,0)*err).sum(axis=1), len(train)*16)
        g[:,bias] = div(err.sum()*256, len(train))
        velocity = div(v,2)+g
        actual = cells(after)[page]
        if not (np.array_equal(velocity,actual[:,1]) and np.array_equal(w-div(velocity,4),actual[:,0])):
            raise AssertionError('master update mismatch')


def changes(start, end):
    keys = start.layout.compile().parameters
    extra = [keys.index('extra.'+k) for k in ('x','y','bias','out')]
    fine = isinstance(end, Master)
    source = matrix(start)
    dst = cells(end) if fine else matrix(end)
    moved = exposed = 0
    for p in pages(len(dst)):
        original = source[p,0].astype(np.int64)
        moved += int(np.count_nonzero(dst[p,0] != original*(256 if fine else 1)))
        exposed += int(np.count_nonzero((project(dst[p,0]) if fine else dst[p,0]) != original))
    groups = []
    for i in range(8):
        final = dst[i][:,extra]
        if not (dst[i::8][:,:,extra] == final).all():
            raise AssertionError('direction group split')
        delta = final[0] - source[i,0,extra].astype(np.int64)*(256 if fine else 1)
        visible = (project(final[0]) if fine else final[0])-source[i,0,extra]
        groups.append(dict(delta=delta.tolist(), visible=visible.tolist(), velocity=final[1].tolist()))
    return dict(groups=groups, moved=moved, visible=exposed,
                nonzero=sum(v!=0 for g in groups for v in g['velocity'][:3]),
                inputs=sum(v!=0 for g in groups for v in g['delta'][:2]))


def run(vm, initial, fine, folder, deadline, steps, replay=False):
    train, valid, hold = dataset(initial.seed)
    train = train[:16]
    extra = () if initial.seed == 331 else dataset(449)[0]
    rows = train+valid+hold+extra
    model = promote(initial) if fine else initial
    save, load = (save_master,load_master) if fine else (save_checkpoint,load_checkpoint)
    path = folder/f"{initial.seed}-{'q20' if fine else 'q12'}.bin"
    started = time.monotonic()
    _,pred,errors = vm.execute(model, rows, deadline)
    del _
    if pred != verify(initial, rows):
        raise AssertionError('migration changed predictions')
    errors = errors[:16]
    history = [mse(pred[:16], train)]
    timings = []
    middle = None
    for i in range(steps):
        if steps > 1 and i == steps//2 and not replay:
            mid = path.with_suffix('.mid')
            save(mid, model)
            middle = sha256(mid.read_bytes()).hexdigest()
            restored = load(mid, model)
            if restored != model:
                raise AssertionError('midpoint recovery')
            model = restored
            del restored
            _,_,errors = vm.execute(model, train, deadline)
            del _
        evaluation = rows if i+1 == steps else train
        t = time.monotonic()
        after,scores,new_errors = vm.execute(model,evaluation,deadline,train,errors)
        timings.append(time.monotonic()-t)
        if fine:
            audit(model,after,train,errors)
            expected = reference(initial,after,evaluation)
        else:
            verify(model,train,after)
            expected = verify(after,evaluation)
        if scores != expected or after.epoch != model.epoch+1:
            raise AssertionError('update prediction or epoch')
        history.append(mse(scores[:16],train))
        model, errors = after, new_errors[:16]
    if replay:
        if load(path,model) != model:
            raise AssertionError('uninterrupted state mismatch')
        path = path.with_suffix('.replay')
    save(path,model)
    if load(path,model) != model:
        raise AssertionError('final recovery')
    return dict(epoch=model.epoch, history=history, validation=mse(scores[16:32],valid),
                heldout=mse(scores[32:64],hold), extra=mse(scores[64:],extra) if extra else None,
                midpoint=middle, digest=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                seconds=time.monotonic()-started, update_s=timings, **changes(initial,model))


def trial(vm, alternate, seed, folder):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    large = seed == 331
    budget = 1200 if large else 600
    deadline = start+budget
    with tempfile.TemporaryDirectory() as tmp:
        initial = parent(seed,Path(tmp))
    print(seed, 'Q20', flush=True, file=sys.stderr)
    fine = run(vm,initial,True,folder,deadline,1 if large else 8)
    if large:
        records = json.loads((DOCS/'S4-DIRECTIONS.json').read_text())
        control = records['large_continuation']
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'old.bin'
            path.write_bytes(lzma.decompress((DOCS/'s4-ranked-6.bin.xz').read_bytes()))
            if sha256(path.read_bytes()).hexdigest() != control['sha256']:
                raise ValueError('control identity')
            old = load_checkpoint(path, initial)
            verify(initial,dataset(seed)[0][:16],old)
            coarse = dict(archived=True, **control, **changes(initial,old))
        passed = fine['nonzero'] >= 20 and fine['inputs'] > 0
        replay = None
    else:
        print(seed, 'Q12 and uninterrupted Q20', flush=True, file=sys.stderr)
        coarse = run(vm,initial,False,folder,deadline,8)
        replay = run(alternate,initial,True,folder,deadline,8,True)
        passed = replay['digest']==fine['digest'] and replay['history']==fine['history']
    stats = utilization(usage,time.monotonic()-start)
    passed &= (stats['wall_s'] <= budget and stats['peak_host_rss_kib'] <= 524288
               and stats['peak_child_rss_kib'] <= 262144)
    counts = dict(neurons=len(initial.banks)*len(initial.layout.neurons),
                  parameters=len(initial.banks)*initial.banks.width,
                  connections=len(initial.banks)*initial.layout.compile().connections)
    return dict(seed=seed, passed=passed, q12=coarse, q20=fine, replay=replay, **counts, **stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--large', action='store_true')
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        vm = Tiles(args.cli, Path(tmp), 8, 6)
        alt = Tiles(args.cli, Path(tmp), 2, 4)
        for seed in ((331,) if args.large else SEEDS):
            record = trial(vm,alt,seed,args.directory)
            print(canonical(record).decode(),flush=True)
            if not record['passed']:
                raise SystemExit('precision gate failed')
