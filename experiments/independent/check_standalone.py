"""Exercise the pure AETH path against the release CLI. No NumPy dependency."""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import time

from million import Tiles, dataset, packed
from neural_plasticity import mutate
from directions import ATTACH
from precision import load_master, promote, save_master
from scaled_neural import PackedBanks, State
from standalone import Standalone, pure_source


def reject(callback, *args):
    try:
        callback(*args)
    except ValueError:
        return
    raise AssertionError('invalid standalone request accepted')


def check(cli, vm, seed, root):
    primary = Tiles(cli,root,2,3)
    other = Standalone(vm,seed,root,3,4)
    deadline = time.monotonic()+120
    split = dataset(331)
    train,valid,hold = split
    base = packed(331,7,split)
    grown = mutate(base,ATTACH)
    for model in (base,promote(base),promote(grown)):
        _,pred,residual = primary.execute(model,train,deadline)
        if other.execute(model,train,deadline)!=(model,pred,residual):
            raise AssertionError('standalone inference')
        for rows in (train,valid+hold):
            args = model,rows,deadline,train,residual
            expected = primary.execute(*args)
            actual = other.execute(*args)
            if expected != actual:
                raise AssertionError('standalone update')
            model,_,residual = actual
    save_master(root/'trained',model)
    restored = load_master(root/'trained',promote(grown))
    if primary.execute(restored,hold,deadline)!=other.execute(model,hold,deadline):
        raise AssertionError('cross-runtime restoration')
    reject(pure_source,'weave main [] -> Whole:\n  yield 0\n')
    reject(Standalone,vm,root/'trained',root,1,1)
    reject(other.guest,'tile',bytes(1000001),0,deadline)
    for name in ('tile','residual'):
        try:
            other.guest(name,b'',0,deadline)
        except RuntimeError as exc:
            if 'byte index outside permitted range' not in str(exc):
                raise
        else:
            raise AssertionError('truncated frame')
    w = model.masters.width
    overflowing = State((0,)*(w-1)+((1<<31)-1,), (0,)*w)
    unsafe = replace(model,masters=PackedBanks.build([overflowing],w))
    try:
        other.execute(unsafe,valid,deadline,train[:1],(-1,))
    except RuntimeError as exc:
        if 'poke index or value out of range' not in str(exc):
            raise
    else:
        raise AssertionError('overflow')
    print('PASS standalone Aether Q12/Q20, M6 routing, restart, malformed input and overflow')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for option in ('cli','vm','seed'):
        parser.add_argument('--'+option,type=Path,required=True)
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(a.cli,a.vm,a.seed,Path(tmp))
