"""Local fixtures only. Do not draw the registered scoring cases in CI."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import time

from exchange import ARMS, Q, Sample, State, initial, checked, restore, load_checkpoint, frame, GraphVM
from scaling_oracle import finite_difference, oracle_update


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('invalid input admitted')


def check(engine, folder):
    train = tuple(Sample((x,y),(x*y//Q,)) for x,y in
                  [(2048,1024),(1024,-3072),(-2048,2048),(-3072,-1024)])
    isolated, linked, shallow = models = [initial(k,13,train) for k in ARMS]
    assert linked.banks == isolated.banks
    assert len({m.layout.digest() for m in models}) == 3
    for model in models:
        net = model.layout.compile()
        assert (len(model.layout.neurons),net.connections,len(net.parameters)) == (33,96,129)
        assert len({e.id for n in model.layout.neurons for e in n.edges}) == 96
    for model, sources in [(isolated,1),(linked,2)]:
        fan = Counter()
        for node in model.layout.neurons[16:32]:
            fan.update(e.source for e in node.edges)
            assert len({e.source.split(':')[0] for e in node.edges}) == sources
        assert len(fan) == 16 and set(fan.values()) == {4}

    # Dyadic values and strictly positive preactivations avoid both rounding and ReLU kinks.
    state = State((Q//2,)*129, (0,)*129)
    rows = (Sample((Q//2,Q//2),(0,)),)
    numerical = finite_difference(linked.layout,rows,state)
    update = oracle_update(linked.layout,state,rows,linked.rate,0)
    error = max(abs(x-y/Q) for x,y in zip(numerical,update.momentum,strict=True))
    assert error < 1e-6 and all(update.momentum)
    deadline = time.monotonic()+60
    checked(engine,replace(linked,banks=(state,)),rows,rows,1,deadline)
    for model in models:
        full, expected, _ = checked(engine,model,train,train,5,deadline)
        half, _, _ = checked(engine,model,train,train,2,deadline)
        saved, _ = restore(folder,half)
        after, pred, _ = checked(engine,saved,train,train,3,deadline)
        assert after == full and pred == expected and any(after.banks[0].momentum)
        path = folder/'resume.bin'
        other = isolated if model == linked else linked
        reject(lambda: load_checkpoint(path,other))
        bad = bytearray(path.read_bytes())
        bad[-1] ^= 1
        path.write_bytes(bad)
        reject(lambda: load_checkpoint(path,model))
    reject(lambda: frame(linked,train,train*22000,1))
    reject(lambda: frame(linked,(),train,1))
    reject(lambda: frame(linked,train,train,-1))
    reject(lambda: initial('unknown',13,train))
    reject(lambda: initial('linked',13,train,3))
    print('PASS matched wiring, native steps, resume, refusals and 129 finite differences',error)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        check(GraphVM(Path(sys.argv[1]),Path(sys.argv[2]),folder),folder)
