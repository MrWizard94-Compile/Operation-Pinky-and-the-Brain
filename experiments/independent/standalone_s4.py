"""Bounded standalone Aether S4 run with full independent verification."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import resource
import tempfile
import time

import numpy as np

from fine_experiment import (DOCS, audit, cells, changes, dataset, div, indices, load_master,
                             mse, pages, parent, project, promote, reference, save_master,
                             utilization)
from precision import Master
from scaled_neural import canonical, pack
from standalone import Standalone


class CheckedS4(Standalone):
    """Use paged verification on Q20 blocks, checking every update and every partial prediction."""
    def check_banks(self,state,rows,train,errors,banks,parts):
        if not isinstance(state,Master):
            raise ValueError('S4 verification requires Q20')
        after = replace(state,masters=banks,epoch=state.epoch+int(bool(train)))
        if train:
            audit(state,after,train,errors)
        ix,iy,ib,io,bias = indices(after.layout)
        x,y = np.array([r.features for r in rows],dtype=np.int64).T
        for page in pages(len(banks)):
            weights = project(cells(after)[page,0])
            h = div(weights[:,None,ix]*x[None,:,None])+div(weights[:,None,iy]*y[None,:,None])
            h = np.maximum(0,h+weights[:,None,ib])
            predictions = div(h*weights[:,None,io]).sum(axis=2)+weights[:,None,bias]
            if not np.array_equal(predictions,parts[page]):
                raise AssertionError(('block prediction disagreement',page.start))


def elapsed(t):
    return time.monotonic()-t


def checked_step(vm, folder, destination, resume, previous=None):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start+1200
    train,valid,hold = dataset(331)
    train = train[:16]
    rows = train+valid+hold
    template = parent(331,folder)
    model = promote(template)
    expected = json.loads((DOCS/'S4-PRECISION.json').read_text())['large']['q20']['digest']
    if resume:
        identity = expected if previous is None else previous['digest']
        if sha256(resume.read_bytes()).hexdigest()!=identity:
            raise ValueError('checkpoint identity')
        model = load_master(resume,model)
        if model.epoch != (6 if previous is None else previous['epoch']):
            raise ValueError('unexpected epoch')
    prepare = elapsed(start)
    _,before,errors = vm.execute(model,rows,deadline)
    del _
    initial = vm.phases
    if previous is not None and sha256(pack(before)).hexdigest()!=previous['prediction_digest']:
        raise AssertionError('prediction continuity')
    if reference(template,model,rows)!=before:
        raise AssertionError('restored predictions')
    after,predictions,_ = vm.execute(model,rows,deadline,train,errors[:16])
    step = vm.phases
    if reference(template,after,rows)!=predictions or after.epoch!=model.epoch+1:
        raise AssertionError('step parity')
    t = time.monotonic()
    path = destination/f'standalone-{after.epoch}.bin'
    save_master(path,after)
    if load_master(path,model)!=after:
        raise AssertionError('recovery')
    digest = sha256(path.read_bytes()).hexdigest()
    checkpoint_s = elapsed(t)
    movement = changes(template,after)
    updated = int(np.count_nonzero(cells(model)[:,0]!=cells(after)[:,0]))
    stats = utilization(usage,elapsed(start))
    passed = (stats['wall_s']<=1200 and stats['peak_host_rss_kib']<=524288
              and stats['peak_child_rss_kib']<=262144 and (resume is not None or digest==expected))
    return dict(passed=passed,seed=331,epoch=after.epoch,workers=vm.workers,tile=vm.tile,
                blocks=len(model.masters),neurons=len(model.masters)*len(model.layout.neurons),
                parameters=len(model.masters)*model.masters.width,updated=updated,
                train=mse(predictions[:16],train),validation=mse(predictions[16:32],valid),
                heldout=mse(predictions[32:],hold),relative_to_epoch5=movement,
                checkpoint_s=checkpoint_s,digest=digest,bytes=path.stat().st_size,
                prepare_s=prepare,inference=initial,step=step,
                prediction_digest=sha256(pack(predictions)).hexdigest(),
                previous_prediction_digest=sha256(pack(before)).hexdigest(),**stats)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('vm','seed','directory'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--resume',type=Path)
    p.add_argument('--additional',type=int,choices=range(4),default=0)
    args=p.parse_args()
    args.directory.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        engine=CheckedS4(args.vm,args.seed,root,8,24)
        previous = None
        path = args.resume
        for _ in range(1+args.additional):
            outcome=checked_step(engine,root,args.directory,path,previous)
            print(canonical(outcome).decode(),flush=True)
            if not outcome['passed']:
                raise SystemExit('S4 runtime criteria failed')
            previous = outcome
            path = args.directory/f"standalone-{outcome['epoch']}.bin"
