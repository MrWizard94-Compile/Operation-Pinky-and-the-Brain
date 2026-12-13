"""Full Q20 graph arithmetic against equal Q12 graphs. No Q12 projection inside the VM."""
from collections import defaultdict
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import random
import resource
import time

from exchange import DOCS, describe, initial, resources
from graph_vm import GraphVM, frame
from neural_scaling_experiment import dataset
from scaled_neural import (Q, Snapshot, State, Sample, canonical, pack, unpack,
                           encode_states, optimizer_states)
from scaling_oracle import graph_forward, trunc


@dataclass(frozen=True)
class Fine:
    """Only this carrier can enter the Q20 VM. Its template stays in Q12."""
    template: Snapshot
    bank: State
    epoch: int

    @classmethod
    def start(cls, template):
        if len(template.banks) != 1:
            raise ValueError('single graph required')
        original = template.banks[0]
        return cls(template, State(*(tuple(v*256 for v in seq)
                                    for seq in (original.weights, original.momentum))), template.epoch)


class FineVM(GraphVM):
    bits = 20

    def execute(self, state, train, rows, epochs, deadline):
        if type(state) is not Fine:
            raise ValueError('expected a Q20 graph')
        packet, width, expected = frame(state.template, train, rows, epochs)
        start, _, stop = unpack(packet[36:48])
        # Re-encode only the Q12 learning rate and examples. Offsets are byte addresses.
        data = b''.join((packet[:32], pack((state.template.rate*256,)), packet[36:start],
                         pack(v*256 for v in unpack(packet[start:stop])),
                         encode_states((state.bank,),width)))
        banks, scores = self._call(data,width,expected,deadline)
        return replace(state, bank=banks[0], epoch=state.epoch+epochs), scores


def reference(model, bank, train, rows, bits):
    """Named-edge integer oracle. The guest uses packed offsets and flat arrays."""
    graph = model.layout
    names = graph.compile().parameters
    unit = 1 << bits
    factor = unit//Q
    weights = dict(zip(names,bank.weights,strict=True))

    def mul(a,b):
        return trunc(a*b,unit)

    def forward(row):
        return graph_forward(graph, tuple(v*factor for v in row.features), weights, mul)

    if train:
        gradients = defaultdict(int)
        for row in train:
            values = forward(row)
            back = defaultdict(int)
            for key,target in zip(graph.outputs,row.targets,strict=True):
                error = values[key] - target*factor
                back[key] = min(unit,max(-unit,error)) if model.loss else error
            for neuron in reversed(graph.neurons):
                if neuron.operation == 'relu' and values[neuron.id] == 0:
                    continue
                delta = back[neuron.id]
                gradients[neuron.bias] += delta
                for edge in neuron.edges:
                    gradients[edge.parameter] += mul(delta,values[edge.source])
                    back[edge.source] += mul(delta,weights[edge.parameter])
        velocity = tuple(trunc(old,2)+trunc(gradients[k],len(train))
                         for k,old in zip(names,bank.momentum,strict=True))
        bank = State(tuple(w-mul(model.rate*factor,v)
                           for w,v in zip(bank.weights,velocity,strict=True)),velocity)
        weights = dict(zip(names,bank.weights,strict=True))
    return bank, tuple(values[k] for values in map(forward,rows) for k in graph.outputs)


def identity(model, bits, epoch):
    return canonical(dict(format='pinky-link/v1', bits=bits, epoch=epoch,
                            dataset=model.dataset, layout=model.layout.digest(),
                            rate_q12=model.rate, loss=model.loss, seed=model.seed))


def reload(path, model, bits, epoch, expected):
    width = len(model.layout.compile().parameters)
    header = identity(model,bits,epoch)
    size = len(header)+8*width
    with path.open('rb') as stream:
        data = stream.read(size+1)
    if len(data)!=size or not data.startswith(header) or sha256(data).hexdigest()!=expected:
        raise ValueError('link checkpoint identity')
    return optimizer_states(data[len(header):],width,1)[0]


def checkpoint(path, model, bits, epoch, bank):
    from paged import staged
    width = len(model.layout.compile().parameters)
    header = identity(model,bits,epoch)
    data = header+encode_states((bank,),width)
    with staged(path) as stream:
        stream.write(data)
    digest = sha256(data).hexdigest()
    return reload(path, model, bits, epoch, digest), digest


def examples(salt):
    if len(salt)!=40 or any(c not in '0123456789abcdef' for c in salt):
        raise ValueError('scoring revision')
    train = tuple(Sample((x,y),(round(5*x*y/(8*Q)),))
                  for x,y in ((2048,3072),(-2048,3072),(2048,-3072),(-2048,-3072)))
    excluded = {row.features for n in range(1001) for split in dataset(n) for row in split}
    excluded.update(r.features for r in train)
    fresh = json.loads((DOCS/'FRESH-RESULTS.json').read_text())
    exchange = json.loads((DOCS/'EXCHANGE-RESULTS.json').read_text())
    excluded.update((x,y) for batch in fresh['examples'].values() for x,y,_ in batch)
    excluded.update((x,y) for run in exchange['runs'] for x,y,_ in run.get('examples',[]))
    rng = random.Random('links-v1/'+salt)
    test = []
    for _ in range(10000):
        a,b = (rng.randint((Q+4)//5,Q) for _ in range(2))
        group = [(x,y) for x in (a,-a) for y in (b,-b)]
        if excluded.intersection(group):
            continue
        excluded.update(group)
        test.extend(Sample((x,y),(round(5*x*y/(8*Q)),)) for x,y in group)
        if len(test)==16:
            return train, tuple(test)
    raise RuntimeError('test draw')


def metrics(bank, base, names):
    categories = defaultdict(list)
    for i,name in enumerate(names):
        group = name.split('.')[0][0]
        key = ('encoder' if group=='e' else 'readout' if group=='o' else
               'cross' if name.endswith(('.2','.3')) else 'local_mix')
        categories[key].append(i)
    return {k:dict(slots=len(ids), changed=sum(bank.weights[i]!=base.weights[i] for i in ids),
                   velocity=sum(bank.momentum[i]!=0 for i in ids))
            for k,ids in categories.items()}


def loss(predictions, rows, bits):
    return sum((p/(1<<bits)-r.targets[0]/Q)**2
               for p,r in zip(predictions,rows,strict=True))/len(rows)


def run(engine, folder, width, train, test, *, rate=Q//8, updates=3):
    if type(updates) is not int or not 1 <= updates <= 48 or type(rate) is not int or not 1 <= rate <= Q:
        raise ValueError('update budget or step')
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    model = replace(initial('linked',2027,train,width),rate=rate)
    bits = engine.bits
    fine = bits == 20
    state = Fine.start(model) if fine else model
    base = bank = state.bank if fine else state.banks[0]
    keys = model.layout.compile().parameters
    history = []
    for step in range(1,updates+1):
        t = time.monotonic()
        state, pred = engine.execute(state,train,train,1,start+600)
        elapsed = time.monotonic()-t
        expected, ref = reference(model,bank,train,train,bits)
        bank = state.bank if fine else state.banks[0]
        if state.epoch != step or bank != expected or pred != ref:
            raise AssertionError(('training parity',bits,width,step))
        bank, digest = checkpoint(folder/'link.bin',model,bits,step,bank)
        state = replace(state,bank=bank) if fine else replace(state,banks=(bank,))
        history.append(dict(epoch=step, checkpoint=digest, train_mse=loss(pred,train,bits),
                            predictions=pred, guest_s=elapsed, groups=metrics(bank,base,keys)))
    _, scores = engine.execute(state,train,test,0,start+600)
    if reference(model,bank,(),test,bits)[1] != scores:
        raise AssertionError('test parity')
    return dict(bits=bits, **describe(model), steps=history, scores=scores,
                mse=loss(scores,test,bits), **resources(start,usage))


def evaluate(vm, seed, salt, folder, emit):
    train, test = examples(salt)
    engines = GraphVM(vm,seed,folder), FineVM(vm,seed,folder)
    emit(dict(revision=salt, examples=[[*r.features,*r.targets] for r in train+test],
              zero_mse=loss((0,)*16,test,12)))
    for width in (256,2500):
        for engine in engines:
            emit(run(engine,folder,width,train,test))


def recovered(result, initial_train, zero_test):
    if len(result['steps']) != 12:
        raise ValueError('incomplete stability window')
    return (all(s['train_mse'] < initial_train for s in result['steps'])
            and result['mse'] < zero_test)


def recovery(vm, seed, salt, folder, emit):
    train, test = examples(salt)
    last = json.loads((DOCS/'LINK-RESULTS.json').read_text())
    excluded = {(x,y) for x,y,_ in last['examples']}
    if any(row.features in excluded for row in test):
        raise ValueError('previous precision draw reused')
    initial_train = loss((0,)*len(train),train,12)
    zero_test = loss((0,)*len(test),test,12)
    emit(dict(revision=salt, examples=[[*r.features,*r.targets] for r in train+test],
              zero_mse=zero_test, initial_train=initial_train, rate_q12=Q//128))
    for engine in (GraphVM(vm,seed,folder), FineVM(vm,seed,folder)):
        result = run(engine,folder,2500,train,test,rate=Q//128,updates=12)
        emit(dict(**result, passed=recovered(result,initial_train,zero_test)))
