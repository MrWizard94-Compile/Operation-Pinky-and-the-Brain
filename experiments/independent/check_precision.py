"""Small Aether precision, checkpoint and rejection fixtures. No NumPy required."""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import time

from coupled import block_layout
from million import Tiles, packed
from neural_scaling_experiment import dataset
from precision import load_master, promote, save_master, visible
from scaled_neural import PackedBanks, Sample, State, load_checkpoint, save_checkpoint
from scaling_oracle import finite_difference


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f'{fn.__name__} accepted incompatible input')


def check(cli, root):
    vm = Tiles(cli, root, 2, 3)
    timeout = time.monotonic()+100
    splits = dataset(419)
    base = packed(419, 7, splits)
    for sign in (-1,1):
        # ReLU(x/2), head 16/4096 and signed residual 100/4096.
        bank = State((2048,0,0,16,0),(0,)*5)
        state = replace(base, layout=block_layout(1), banks=PackedBanks.build([bank],5))
        batch = (Sample((4096,0),(8-sign*100,)),)
        fine = promote(state)
        _,pred,errors = vm.execute(fine,batch,timeout)
        if pred != (8,) or errors != (sign*100,):
            raise AssertionError('projection')
        coarse = vm.execute(state,batch,timeout,batch,errors)[0].banks[0]
        updated = vm.execute(fine,batch,timeout,batch,errors)[0].masters[0]
        if (coarse.momentum[0] != 0 or updated.momentum[0] != sign*100
                or updated.weights[0] != 2048*256-sign*25 or visible(updated).weights[0] != 2048):
            raise AssertionError('fractional input update')
        for exact,observed in zip(finite_difference(state.layout,batch,bank),
                                  updated.momentum,strict=True):
            if abs(exact*(1<<20)-observed) > 1e-4:
                raise AssertionError('numerical gradient')
        reject(vm.execute,fine,batch,timeout,batch,(1<<30,))
        reject(vm.execute,fine,(Sample((1<<30,0),(0,)),),timeout)
        overflow = replace(bank,weights=(0,0,0,0,(1<<31)-1))
        unsafe = replace(fine,masters=PackedBanks.build([overflow],5))
        try:
            vm.execute(unsafe,batch,timeout,batch,(-1,))
        except RuntimeError as error:
            if 'poke32 requires a Whole between 0 and 4294967295' not in str(error):
                raise
        else:
            raise AssertionError('output bias overflow')
        bad = replace(bank,weights=(1<<23,0,0,0,0))
        reject(promote,replace(state,banks=PackedBanks.build([bad],5)))
        # Exact signed ties in the readout bias must round away from zero.
        tie = replace(bank,weights=(0,0,0,0,sign*128))
        ties = replace(fine,masters=PackedBanks.build([tie],5))
        if vm.execute(ties,batch,timeout)[1] != (sign,):
            raise AssertionError('rounding')
    model = promote(base)
    reject(promote,model)
    train = splits[0]
    _,p,e = vm.execute(model,train,timeout)
    if p != vm.execute(base,train,timeout)[1]:
        raise AssertionError('promotion changed predictions')
    for _ in range(3):
        model,p,e = vm.execute(model,train,timeout,train,e)
    path = root/'fine.bin'
    save_master(path,model)
    restored = load_master(path,promote(base))
    if model != restored or restored.epoch != 3:
        raise AssertionError('restore')
    alt = Tiles(cli,root,1,2)
    residual = alt.execute(restored,train,timeout)[2]
    if (alt.execute(restored,splits[2],timeout,train,residual)
            != vm.execute(model,splits[2],timeout,train,e)):
        raise AssertionError('cold continuation')
    reject(load_master,path,replace(model,seed=123))
    reject(load_master,path,replace(model,dataset='other'))
    reject(load_checkpoint,path,base)
    payload = path.read_bytes()
    for damaged in (payload+b'!', payload[:-1], payload[:-1]+bytes([payload[-1]^1])):
        path.write_bytes(damaged)
        reject(load_master,path,model)
    save_checkpoint(path,base)
    reject(load_master,path,model)
    reject(save_master,path,base)
    print('PASS signed fractional updates, finite differences, replay, overflow and checkpoint controls')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', required=True, type=Path)
    with tempfile.TemporaryDirectory() as folder:
        check(parser.parse_args().cli,Path(folder))
