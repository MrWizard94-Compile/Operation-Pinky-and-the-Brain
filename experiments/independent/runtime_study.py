"""Compare Aether execution paths, retaining the same graph-level verification."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import statistics
import tempfile
import time

from million import Tiles, packed, dataset, pack
from neural_scaling_experiment import utilization
from precision import load_master, promote, save_master
from scaled_neural import canonical
from standalone import Standalone


def trial(engine, model, train, rows, residuals, dest):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    result, predictions, errors = engine.execute(model,rows,start+300,train,residuals)
    checkpoint = time.monotonic()
    save_master(dest,result)
    if load_master(dest,model) != result:
        raise AssertionError('checkpoint restore')
    stopped = time.monotonic()
    stats = utilization(usage,stopped-start)
    if stats['wall_s'] > 300 or stats['peak_child_rss_kib'] > 262144 or stats['peak_host_rss_kib'] > 524288:
        raise RuntimeError(('fixture budget',stats))
    return dict(workers=engine.workers,tile=engine.tile,checkpoint_s=stopped-checkpoint,
                digest=sha256(dest.read_bytes()).hexdigest(),
                prediction_digest=sha256(pack(predictions+errors)).hexdigest(),
                **engine.phases,**stats)


def compare(cli, vm, seed, folder):
    train,valid,hold = dataset(331)
    train = train[:16]
    model = promote(packed(331,96,(train,valid,hold)))
    engines = {}
    setup = {}
    for name,cls,args in [('cli',Tiles,(cli,)),('standalone',Standalone,(vm,seed))]:
        t = time.monotonic()
        engines[name] = cls(*args,folder,4,6)
        setup[name] = time.monotonic()-t
    inputs = [e.execute(model,train,time.monotonic()+300)[2] for e in engines.values()]
    if inputs[0]!=inputs[1]:
        raise AssertionError('initial residual')
    records = []
    for workers,tile in [(4,6),(1,6),(4,12)]:
        for repetition in range(3):
            for name in (list(engines) if repetition%2==0 else list(reversed(engines))):
                engine = engines[name]
                engine.workers, engine.tile = workers,tile
                row = trial(engine,model,train,train+valid+hold,inputs[0],folder/'state')
                records.append(dict(backend=name,repeat=repetition,**row))
    if len({(r['digest'],r['prediction_digest']) for r in records})!=1:
        raise AssertionError('runtime disagreement')
    medians = {name:statistics.median(r['wall_s'] for r in records
               if r['backend']==name and r['workers']==4 and r['tile']==6) for name in engines}
    return dict(results=records,setup_s=setup,median_s=medians,
                faster=medians['standalone']<=.9*medians['cli'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('cli','vm','seed'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(canonical(compare(a.cli,a.vm,a.seed,Path(tmp))).decode())
