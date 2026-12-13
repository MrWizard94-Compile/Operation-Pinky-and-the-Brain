"""Registered parameter-matched sparse Aether experiment. No updates on test examples."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import random
import resource
import statistics
import time

from graph_vm import GraphVM, frame
from neural_scaling_experiment import dataset, mse, utilization
from scaled_neural import (Q, Layout, Neuron, Edge, Snapshot, State, Sample, encode_samples,
                           save_checkpoint, load_checkpoint)
from scaling_oracle import oracle_predictions, oracle_update

DOCS = Path(__file__).resolve().parents[2]/'docs'
ARMS = ('isolated', 'linked', 'shallow')
SEEDS = (2027, 2039, 2053)


def layout(kind, width=8):
    """Two channels. Each encoder fans out to four distinct nonlinear recipients."""
    if kind not in ARMS or type(width) is not int or width < 4:
        raise ValueError('topology')
    nodes = []

    def add(name, module, sources, op='relu'):
        edges = tuple(Edge(f'{src}>{name}', src, f'{name}.{j}') for j, src in enumerate(sources))
        nodes.append(Neuron(name, module, op, name+'.bias', edges))

    if kind == 'shallow':
        for j in range(4*width):
            add(f'h{j}', 'joint', ('x','y'))
        outputs = tuple(n.id for n in nodes)
    else:
        for channel, key in enumerate(('x','y')):
            for j in range(width):
                add(f'e{channel}:{j}', 'encode.'+key, (key,))
        for channel, key in enumerate(('x','y')):
            for j in range(width):
                sources = []
                for slot in range(4):
                    other = kind == 'linked' and slot >= 2
                    sources.append(f'e{channel ^ int(other)}:{(j+slot)%width}')
                add(f'm{channel}:{j}', 'mix.'+key, sources)
        outputs = tuple(n.id for n in nodes[2*width:])
    add('out','readout',outputs,'linear')
    return Layout(('x','y'),tuple(nodes),('out',))


def initial(kind, seed, train, width=8):
    graph = layout(kind, width)
    keys = graph.compile().parameters
    rng = random.Random(seed)
    weights = []
    for name in keys:
        if name.startswith('out.'):
            value = 0
        elif name.endswith('.bias'):
            value = rng.randint(-700,700)
        elif name.startswith('e'):
            value = rng.choice((-1,1))*rng.randint(1800,4096)
        else:
            value = rng.randint(-3072,3072)
        weights.append(value)
    identity = sha256(encode_samples(graph, train)).hexdigest()
    return Snapshot(graph, identity, seed, 0, 0, Q//8,
                    (State(tuple(weights), (0,)*len(keys)),))


def cases(salt):
    if len(salt) != 40 or any(c not in '0123456789abcdef' for c in salt):
        raise ValueError('scoring revision')
    used = {r.features for seed in range(1001) for split in dataset(seed) for r in split}
    prior = json.loads((DOCS/'FRESH-RESULTS.json').read_text())
    used.update((x,y) for batch in prior['examples'].values() for x,y,_ in batch)
    for task in ('product','sum'):
        for seed in SEEDS:
            rng = random.Random(f'exchange-v1/{salt}/{task}/{seed}')
            rows = []
            for _ in range(10000):
                a,b = (rng.randint((Q+4)//5, Q) for _ in range(2))
                group = [(x,y) for x in (a,-a) for y in (b,-b)]
                if used.intersection(group):
                    continue
                used.update(group)
                for x,y in group:
                    target = round(5*x*y/(8*Q) if task=='product' else 5*(x+y)/16)
                    rows.append(Sample((x,y),(target,)))
                if len(rows) == 176:
                    break
            if len(rows) != 176:
                raise RuntimeError('draw exhausted')
            yield task, seed, tuple(rows[:48]), tuple(rows[48:])


def checked(vm, state, train, rows, steps, deadline):
    start = time.monotonic()
    after, scores = vm.execute(state, train, rows, steps, deadline)
    guest = time.monotonic()-start
    expected = state.banks[0]
    for _ in range(steps):
        expected = oracle_update(state.layout, expected, train, state.rate, state.loss)
    if after.banks != (expected,) or scores != oracle_predictions(state.layout, expected, rows):
        raise AssertionError(('native disagreement',state.seed,state.epoch,steps))
    return after, scores, guest


def restore(folder, state):
    path = folder/'resume.bin'
    save_checkpoint(path,state)
    recovered = load_checkpoint(path,state)
    if recovered != state:
        raise AssertionError('checkpoint state or epoch')
    return recovered, sha256(path.read_bytes()).hexdigest()


def score(pred, rows):
    hits = sum((v>0)==(r.targets[0]>0) for v,r in zip(pred,rows,strict=True))
    return dict(mse=mse(pred,rows), accuracy=hits/len(rows), predictions=pred)


def resources(start, usage):
    stats = utilization(usage,time.monotonic()-start)
    if max(stats['peak_host_rss_kib'],stats['peak_child_rss_kib'])>524288 or stats['wall_s']>600:
        raise RuntimeError(('resource limit',stats))
    return stats


def describe(model):
    graph = model.layout
    net = graph.compile()
    return dict(neurons=len(graph.neurons), connections=net.connections,
                parameters=len(net.parameters), modules=sorted({n.module for n in graph.neurons}),
                layout=graph.digest(), optimizer_bytes=4*len(net.parameters))


def train_arm(vm, folder, kind, seed, train, test):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start+600
    state = before = initial(kind,seed,train)
    history = []
    guest = 0.
    # Check every optimizer transition, restore halfway, and withhold all tests until step 48.
    for step in range(1,49):
        state, pred, dt = checked(vm,state,train,train,1,deadline)
        guest += dt
        history.append(mse(pred,train))
        if step == 24:
            state, mid = restore(folder,state)
    final, digest = restore(folder,state)
    _, pred, inference = checked(vm,final,train,test,0,deadline)
    original = before.banks[0].weights
    learned = final.banks[0].weights
    moved = [i for i,(a,b) in enumerate(zip(original,learned,strict=True)) if a!=b]
    result = dict(**describe(final), history=history, initial_mse=mse((0,)*len(train),train),
                  **score(pred,test), changed=len(moved), mid=mid, checkpoint=digest,
                  training_guest_s=guest, inference_guest_s=inference,
                  weights=learned, momentum=final.banks[0].momentum)
    if kind == 'linked':
        keys = final.layout.compile().parameters
        cross = {i for i,k in enumerate(keys) if k.startswith('m') and k.endswith(('.2','.3'))}
        reset = tuple(original[i] if i in cross else val for i,val in enumerate(learned))
        copy = replace(final,banks=(replace(final.banks[0],weights=reset),))
        _, probe, _ = checked(vm,copy,train,test,0,deadline)
        result.update(reset=score(probe,test), cross=len(cross), cross_changed=len(cross.intersection(moved)))
    return dict(**result,**resources(start,usage))


def capacity(vm, folder, width):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    train = tuple(Sample((x,y),(round(5*x*y/(8*Q)),))
                  for x,y in ((2048,3072),(-2048,3072),(2048,-3072),(-2048,-3072)))
    model = initial('linked',2027,train,width)
    after, pred, dt = checked(vm,model,train,train,1,start+600)
    recovered,digest = restore(folder,after)
    _, replay, _ = checked(vm,recovered,train,train,0,start+600)
    if pred != replay or after.banks[0].weights == model.banks[0].weights:
        raise AssertionError('no movement or bad replay')
    return dict(**describe(model), predictions=pred, guest_s=dt, checkpoint=digest,
                frame_bytes=len(frame(model,train,train,1)[0]),
                changed=sum(a!=b for a,b in zip(model.banks[0].weights,after.banks[0].weights,strict=True)),
                **resources(start,usage))


def decisions(trials):
    rows = [r for r in trials if r['task']=='product']
    if tuple(r['seed'] for r in rows) != SEEDS:
        raise ValueError('missing or reordered product trials')
    result = {}
    for kind, threshold in [('isolated',.25),('shallow',.05)]:
        gains = [1-r['linked']['mse']/r[kind]['mse'] for r in rows]
        result[kind] = dict(gains=gains, median=statistics.median(gains),
                            passed=min(gains)>0 and statistics.median(gains)>=threshold)
    reset = [r['linked']['reset']['mse']/r['linked']['mse']-1 for r in rows]
    result['reset'] = dict(increases=reset, median=statistics.median(reset),
                           passed=statistics.median(reset)>=.05)
    return result


def evaluate(vm, seed_path, salt, folder, emit):
    engine = GraphVM(vm,seed_path,folder)
    trials = []
    for task, seed, train, test in cases(salt):
        row = dict(task=task, seed=seed, revision=salt,
                   examples=[[*r.features,*r.targets] for r in train+test])
        for kind in ARMS:
            row[kind] = train_arm(engine,folder,kind,seed,train,test)
        trials.append(row)
        emit(row)
    for width in (256,2500):
        emit(dict(task='capacity',**capacity(engine,folder,width)))
    emit(dict(task='decision',**decisions(trials)))
