# Exploratory controls

Run each block from the repository root with the pinned release CLI at the sibling path used below. Save a block as a temporary Python script and run with `PYTHONPATH=reference python3 -B -W error script.py`. These are post-registration diagnostics. The experiment output lives in [results](NEURAL-SCALING-RESULTS.json).

## Weight permutation and precision

```python
"""Exploratory initialization control and numerical error at the same initial state."""
from pathlib import Path
import tempfile
import random
import struct
from neural_scaling_experiment import *
from scaling_oracle import graph_forward

def half(value):
    return struct.unpack('<e', struct.pack('<e', value))[0]

def precision_errors(snapshot, rows, native):
    keys = snapshot.layout.compile().parameters
    errors = [[], []]
    for j, bank in enumerate(snapshot.banks):
        weights = dict(zip(keys, (w/Q for w in bank.weights)))
        for i, row in enumerate(rows):
            x = tuple(v/Q for v in row.features)
            full = graph_forward(snapshot.layout, x, weights, lambda a,b: a*b)['z']
            # Emulate binary16 operands and products with wide accumulation.
            narrow = graph_forward(snapshot.layout, tuple(map(half, x)),
                         {k: half(w) for k,w in weights.items()}, lambda a,b: half(a*half(b)))['z']
            errors[0].append(abs(full - native[j*len(rows)+i]/Q))
            errors[1].append(abs(full - half(narrow)))
    return [dict(mean=sum(e)/len(e), maximum=max(e), count=len(e)) for e in errors]

with tempfile.TemporaryDirectory() as root:
    runner = Native(Path('../aether-m7-upstream/target/release/aether'), Path(root))
    for seed in SEEDS:
        train, validation, hold = splits = dataset(seed)
        initial = initialize(seed, splits, 1000)
        _, preds = runner.execute(initial, train, hold, 0, workers=8)
        rng = random.Random(seed + 912)
        def shuffle(bank):
            w = list(bank.weights)
            rng.shuffle(w)
            return State(tuple(w), bank.momentum)
        shuffled = replace(initial, banks=tuple(map(shuffle, initial.banks)))
        _, before = runner.execute(shuffled, train, hold, 0, workers=8)
        _, after = runner.execute(shuffled, train, hold, 12, workers=8)
        print(canonical(dict(seed=seed, precision=precision_errors(initial, hold, preds),
                             shuffled_initial=mse(before, hold), shuffled_final=mse(after, hold))).decode(),flush=True)
```

## Connected width of 10,000

```python
"""Single graph capacity trial. No convergence inference from one update."""
from neural_scaling_experiment import *
with tempfile.TemporaryDirectory() as root:
    runner = Native(Path('../aether-m7-upstream/target/release/aether'), Path(root))
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    splits = dataset(11)
    train, hold = splits[0][:2], splits[2][:2]
    rng = random.Random(11)
    hidden = tuple(Neuron(str(i), "features", "relu", f"b{i}", (
        Edge(f"x{i}", "x", f"x{i}"), Edge(f"y{i}", "y", f"y{i}"),
    )) for i in range(9999))
    output = Neuron("z", "readout", "linear", "bias",
                    tuple(Edge(f"o{n.id}", n.id, f"o{n.id}") for n in hidden))
    layout = Layout(("x", "y"), (*hidden, output), ("z",))
    keys = layout.compile().parameters
    weights = tuple(rng.randint(-160,160) if key[0] in "xy" else
                    rng.randint(-48,48) if key[0] == "o" else 0 for key in keys)
    state = State(weights, (0,) * len(keys))
    identity = sha256(b"".join(encode_samples(layout, split) for split in splits)).hexdigest()
    initial = Snapshot(layout, identity, 11, 0, 0, Q//8, (state,))
    facts = empirical_layout(initial)
    try:
        final, out = runner.execute(initial, train, hold, 1)
        assert final.banks[0] == oracle_update(layout, state, train, initial.rate, 0)
        assert out == oracle_predictions(layout, final.banks[0], hold)
        target = Path(root) / 'wide.bin'
        save_checkpoint(target, final)
        assert load_checkpoint(target, initial) == final
        facts.update(updated=sum(a!=b for a,b in zip(weights, final.banks[0].weights)),
                     checkpoint_bytes=target.stat().st_size, predictions=out)
    except subprocess.TimeoutExpired:
        facts.update(timeout_seconds=60)
    print(canonical(dict(**facts, **utilization(usage, time.monotonic()-start))).decode())
```

## Connected width of 100,000 and packet refusal

```python
"""Single graph capacity trial. No convergence inference from one update."""
from neural_scaling_experiment import *
with tempfile.TemporaryDirectory() as root:
    runner = Native(Path('../aether-m7-upstream/target/release/aether'), Path(root))
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    splits = dataset(11)
    train, hold = splits[0][:2], splits[2][:2]
    rng = random.Random(11)
    hidden = tuple(Neuron(str(i), "features", "relu", f"b{i}", (
        Edge(f"x{i}", "x", f"x{i}"), Edge(f"y{i}", "y", f"y{i}"),
    )) for i in range(99999))
    output = Neuron("z", "readout", "linear", "bias",
                    tuple(Edge(f"o{n.id}", n.id, f"o{n.id}") for n in hidden))
    layout = Layout(("x", "y"), (*hidden, output), ("z",))
    keys = layout.compile().parameters
    weights = tuple(rng.randint(-160,160) if key[0] in "xy" else
                    rng.randint(-48,48) if key[0] == "o" else 0 for key in keys)
    state = State(weights, (0,) * len(keys))
    identity = sha256(b"".join(encode_samples(layout, split) for split in splits)).hexdigest()
    initial = Snapshot(layout, identity, 11, 0, 0, Q//8, (state,))
    facts = empirical_layout(initial)
    try:
        final, out = runner.execute(initial, train, hold, 1)
        assert final.banks[0] == oracle_update(layout, state, train, initial.rate, 0)
        assert out == oracle_predictions(layout, final.banks[0], hold)
        target = Path(root) / 'wide.bin'
        save_checkpoint(target, final)
        assert load_checkpoint(target, initial) == final
        facts.update(updated=sum(a!=b for a,b in zip(weights, final.banks[0].weights)),
                     checkpoint_bytes=target.stat().st_size, predictions=out)
    except ValueError as error:
        facts.update(refusal=str(error), layout_bytes=len(layout.compile().packet), state_bytes=8*len(keys))
    except subprocess.TimeoutExpired:
        facts.update(timeout_seconds=60)
    print(canonical(dict(**facts, **utilization(usage, time.monotonic()-start))).decode())
```

## Coupled training and step size

Run the following additional exploratory control with
`PYTHONPATH=reference:experiments timeout 530 python3 -B -W error stability.py`.
It uses fresh seeds and no selection between the two step sizes. In the
separate one-step width ablation, copy experiments/coupled.py to a temporary
file and replace only the parent snapshot's Q//8 rate with Q//32.
Run that copy with the full width command from the report. The fixed reducer
runs at zero epochs, so its unused rate stays unchanged.

```python
"""Fixed 10k width. Compare steps on fresh seeds, with no model selection."""
from coupled import *
from neural_scaling_experiment import mse, affine_baseline
from concurrent.futures import ThreadPoolExecutor

def fit(runner, seed, rate, epochs):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    train, valid, hold = dataset(seed)
    blocks, width = SHAPES[10000]
    layout = block_layout(width)
    keys = layout.compile().parameters
    rng = random.Random(seed)
    def init():
        w = tuple(rng.randint(-160,160) if k[0] in 'xy' else
                  rng.randint(-48,48) if k[0]=='o' else 0 for k in keys)
        return State(w,(0,)*len(w))
    banks = tuple(init() for _ in range(blocks))
    identity = sha256(b"sum-v1:first-bias"+encode_samples(layout,train+valid+hold)).hexdigest()
    state = Snapshot(layout,identity,seed,0,0,rate,banks)
    def predict(s, rows):
        _, parts = runner.execute(s,train,rows,0,workers=8,tile=4)
        return parts,linear(runner,(parts[i::len(rows)] for i in range(len(rows))),(Q,)*blocks)
    losses = []
    _, baseline = predict(state,hold)
    for epoch in range(epochs):
        parts, sums = predict(state,train)
        losses.append(mse(sums,train))
        targets = linear(runner,((p,train[i%32].targets[0],sums[i%32])
                                 for i,p in enumerate(parts)),(Q,Q,-Q))
        if max(map(abs,targets))>8*Q:
            return dict(seed=seed,rate=rate/Q,training=losses,status="target envelope exceeded")
        def step(i):
            local = replace(state,banks=(state.banks[i],))
            batch = tuple(Sample(row.features,(targets[32*i+j],)) for j,row in enumerate(train))
            update,_ = runner.execute(local,batch,valid[:1],1)
            got = update.banks[0]
            if i:
                got = State((*got.weights[:-1],0),(*got.momentum[:-1],0))
            return got
        with ThreadPoolExecutor(max_workers=8) as pool:
            state = replace(state,banks=tuple(pool.map(step,range(blocks))),epoch=epoch+1)
        if epoch==epochs//2-1:
            dest=runner.root / 'stability.bin'
            save_checkpoint(dest,state)
            restored=load_checkpoint(dest,replace(state,banks=banks,epoch=0))
            if restored!=state:
                raise AssertionError("restoration failed")
            state=restored
    _, result=predict(state,train+valid+hold)
    losses.append(mse(result[:32],train))
    return dict(seed=seed,rate=rate/Q,epochs=epochs,training=losses,
                initial_hold=mse(baseline,hold),validation=mse(result[32:48],valid),
                final_hold=mse(result[48:],hold),affine=affine_baseline(train,hold),
                changed=sum(a!=b for x,y in zip(banks,state.banks) for a,b in zip(x.weights,y.weights)),
                **utilization(usage,time.monotonic()-start))

with tempfile.TemporaryDirectory() as tmp:
    runner = Native(Path('../aether-m7-upstream/target/release/aether'),Path(tmp))
    for seed in (71,83,97):
        for rate in (Q//8,Q//32):
            print(canonical(fit(runner,seed,rate,12)).decode(),flush=True)
```
