"""Frozen test draws, untouched S4 scoring and equal-example capability controls."""
from hashlib import sha256
import json
import resource
import statistics
import time

import numpy as np

from bounded import restore
from fine_experiment import DOCS, dataset, promote, cells
from million import packed, affine_baseline, mse
from neural_scaling_experiment import teaching, utilization
from paged import Pager, Checkpoint
from scaled_neural import Sample, Q, pack
from standalone_s4 import CheckedS4


def draw(salt, task, trial, used):
    rows = []
    balanced = task != 'teacher'
    remaining = [24, 24]
    for index in range(100000):
        h = sha256(f'{salt}/{task}/{trial}/{index}'.encode()).digest()
        x, y = (int.from_bytes(h[i:i+8], 'little') % (2*Q+1)-Q for i in (0, 8))
        if (x,y) in used:
            continue
        if balanced:
            positive = ((3*x+4*y)*(3*y-4*x) > 0 if task=='parity' else
                        Q**2 <= 4*(x*x+y*y) < 3*Q**2)
            if not remaining[positive]:
                continue
            remaining[positive] -= 1
            label = 1536 if positive else -1536
        else:
            label = round(Q*teaching(x/Q, y/Q))
        rows.append(Sample((x,y), (label,)))
        used.add((x,y))
        if balanced and len(rows) == 48:
            remaining = [48,48]
        if len(rows) == (144 if balanced else 96):
            return tuple(rows)
    raise RuntimeError('sample budget')


def digest(rows):
    return sha256(pack(v for row in rows for v in (*row.features,*row.targets))).hexdigest()


def measure(callback):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = callback(start+1200)
    stats = utilization(usage, time.monotonic()-start)
    if stats['wall_s']>1200 or stats['peak_host_rss_kib']>524288 or stats['peak_child_rss_kib']>262144:
        raise RuntimeError(('resources', stats, result))
    return dict(**stats, **result)


def score_file(engine, trial, size, rows, folder, deadline):
    seed = trial['seed']
    train, valid, held = dataset(seed)
    train = train[:16]
    template = promote(packed(seed, 1, (train,valid,held)))
    record = trial[size]['runs'][-1]
    path = folder/'restored'
    parts = 2 if size=='large' else 1
    with path.open('wb') as output:
        length = restore([DOCS/f"paged-{seed}-{record['blocks']}-{i}.xz"
                          for i in range(1,parts+1)], output, record['bytes'])
    if length != record['bytes']:
        raise ValueError('archive length')
    pager = Pager(engine, template, record['blocks'], 768)
    state = Checkpoint(path, record['digest'], 3)
    _, scores, phases, _ = next(pager.train(state, rows, 1, (), deadline-time.monotonic()))
    return dict(checkpoint=state.digest, mse=mse(scores, rows), affine=affine_baseline(train, rows),
                predictions=list(scores), **phases)


def metrics(train, test, rows, history):
    labels = np.array([r.targets[0]/Q for r in rows])
    values = np.array(test)
    if not np.isfinite(values).all():
        raise ValueError('nonfinite scores')
    return dict(history=history, train=float(np.mean((np.array(train)-labels[:48])**2)),
                mse=float(np.mean((values-labels[48:])**2)),
                accuracy=float(np.mean((values>0)==(labels[48:]>0))), predictions=values.tolist())


def native(engine, model, rows, deadline):
    train = rows[:48]
    _, scores, errors = engine.execute(model, train, deadline)
    history = [mse(scores, train)]
    for i in range(12):
        model, scores, errors = engine.execute(model, rows if i==11 else train,
                                              deadline, train, errors)
        history.append(mse(scores[:48], train))
    return metrics(np.array(scores[:48])/Q, np.array(scores[48:])/Q, rows, history)


def conventional(kind, model, rows):
    # Control only. The 16-fold rate compensation cancels the 1/16
    # derivative of the block mean, exactly as in the independent optimizer.
    xy = np.array([(*r.features,Q) for r in rows],dtype=np.float64)/Q
    labels = np.array([r.targets[0]/Q for r in rows[:48]])
    if kind=='affine':
        w = np.zeros(3)
        v = w.copy()
    else:
        hidden = cells(model)[:,0,:288].reshape(16,96,3).astype(float)/(256*Q)
        tied = kind=='pooled'
        head = np.zeros((96,) if tied else (16,96))
        bias = speed = 0.
        vh, vo = np.zeros_like(hidden), np.zeros_like(head)
    history = []
    for step in range(13):
        # Test rows are evaluated only once the optimizer has finished.
        x = xy if step==12 else xy[:48]
        if kind=='affine':
            pred = x@w
        else:
            h = np.maximum(0., np.einsum('ic,bjc->ibj', x, hidden))
            features = h.mean(axis=1) if tied else h
            pred = ((features*head).sum(axis=-1) if tied else
                    (features*head).sum(axis=-1).mean(axis=-1))+bias
        err = pred[:48]-labels
        history.append(float(np.mean(err**2)))
        if step==12:
            break
        if kind=='affine':
            v = .5*v + x.T@err/48
            w -= .25*v
        else:
            if not tied:
                delta = (h>0)*head*err[:,None,None]
                vh = .5*vh + np.einsum('ibj,ic->bjc', delta, x)/48
                hidden -= .25*vh
            vo = .5*vo + np.einsum('i,i...->...', err, features)/48
            head -= .25*vo
            speed = .5*speed+err.mean()
            bias -= .25*speed
    return metrics(pred[:48], pred[48:], rows, history)


def evaluate(vm, seed_path, salt, folder, emit):
    if len(salt)!=40 or any(c not in '0123456789abcdef' for c in salt):
        raise ValueError('expected a commit SHA')
    engine = CheckedS4(vm, seed_path, folder, 8, 24)
    used = {row.features for seed in range(1001) for split in dataset(seed) for row in split}
    test = draw(salt,'teacher',0,used)
    pairs = []
    for trial in json.loads((DOCS/'PAGED-S4.json').read_text())['trials']:
        result = dict(task='teacher', seed=trial['seed'], test=digest(test))
        for name in ('small','large'):
            result[name] = measure(lambda end: score_file(engine,trial,name,test,folder,end))
        result['relative'] = result['large']['mse']/result['small']['mse']-1
        pairs.append(result['relative'])
        emit(result)
    decisions = {}
    for task in ('parity','annulus'):
        controls = {k:[] for k in ('small','affine','pooled','conventional')}
        for trial in range(3):
            rows = draw(salt,task,trial,used)
            seed = 1901+trial
            result = dict(task=task,seed=seed,train_digest=digest(rows[:48]),test=digest(rows[48:]))
            for name,count in [('small',1),('wide',16)]:
                state = promote(packed(seed, count, (rows[:48],)))
                result[name] = measure(lambda end: native(engine,state,rows,end))
            for name in ('affine','pooled','conventional'):
                result[name] = measure(lambda end: conventional(name,state,rows))
            for name in controls:
                controls[name].append(result['wide']['mse']/result[name]['mse']-1)
            emit(result)
        decisions[task] = {k:statistics.median(v) for k,v in controls.items()}
    emit(dict(task='decision', salt=salt, teacher_median=statistics.median(pairs),
              teacher_pass=max(pairs)<0 and statistics.median(pairs)<=-.05,
              relative_medians=decisions,
              capability_pass=all(max(x.values())<=-.05 for x in decisions.values())))
