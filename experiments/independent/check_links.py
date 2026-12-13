"""Small scale, Huber saturation and precision-bound checkpoint controls."""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import time

from check_exchange import reject
from link_precision import (Fine, FineVM, GraphVM, Q, Sample, checkpoint, initial,
                            reference, reload, run, recovered)


def check(vm, seed, folder):
    normal = GraphVM(vm,seed,folder)
    fine = FineVM(vm,seed,folder)
    train = tuple(Sample((x,y),(t,)) for x,y,t in
                  [(Q,1024,2*Q),(-Q,768,-3*Q),(800,512,512)])
    model = replace(initial('linked',47,train),loss=1)
    start = Fine.start(model)
    deadline = time.monotonic()+60
    reject(lambda: normal.execute(start,train,train,1,deadline))
    reject(lambda: fine.execute(model,train,train,1,deadline))
    for engine, state, bank in ((normal,model,model.banks[0]),(fine,start,start.bank)):
        after, scores = engine.execute(state,train,train,1,deadline)
        target, predictions = reference(model,bank,train,train,engine.bits)
        learned = after.bank if engine.bits==20 else after.banks[0]
        if target!=learned or scores!=predictions or not any(learned.momentum):
            raise AssertionError('Huber or precision disagreement')
        path = folder/'probe'
        restored,digest = checkpoint(path,model,engine.bits,1,learned)
        if restored!=learned:
            raise AssertionError('restore')
        reject(lambda: reload(path,model,32-engine.bits,1,digest))
        reject(lambda: reload(path,model,engine.bits,2,digest))
        path.write_bytes(path.read_bytes()[:-1])
        reject(lambda: reload(path,model,engine.bits,1,digest))
    # Constructing both VMs in the same directory must leave the first usable.
    for engine in (fine,normal):
        result = run(engine,folder,8,train,train)
        if not result['steps'][-1]['groups']['cross']['changed']:
            raise AssertionError('cross weights did not learn on fixture')
    reject(lambda: run(fine,folder,8,train,train,rate=0))
    reject(lambda: run(fine,folder,8,train,train,updates=49))
    result = run(fine,folder,8,train,train,rate=Q//128,updates=12)
    reject(lambda: recovered(dict(result,steps=result['steps'][:-1]),10,10))
    if not recovered(result,10,10) or recovered(result,10,result['mse']):
        raise AssertionError('stability test threshold')
    result['steps'][5]['train_mse'] = 10
    if recovered(result,10,10):
        raise AssertionError('missed transient instability')
    print('PASS Q12 and Q20 training, Huber, cross weights, wrong precision, epoch and truncation')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        check(Path(sys.argv[1]),Path(sys.argv[2]),Path(temp))
