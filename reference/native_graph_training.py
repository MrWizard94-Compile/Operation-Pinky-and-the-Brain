"""Bounded native graph training and persistent, generic checkpoint experiment."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from fixed_experiment import S, checked, div, evaluate, gradient
from native_checkpoint import canonical, unique_object
from native_scalar_graph import (Case, FOOTER, KERNEL, MAX_BINDING, OPS, descriptor,
                                 row)
from reference_graph import Graph, Node
from xor_experiment import MAX_EPOCHS, SEEDS, SAMPLES, initialize, network

TRAINER = KERNEL.parent / 'graph_trainer.ae'
MAX_BYTES = 16384
OPTIMIZER = 'whole-1e8-full-batch-half-squared-rate-2-surrogate-v1'


@dataclass(frozen=True)
class TrainCase:
    name: str
    graph: Graph
    samples: tuple
    initial: dict
    mode: int
    seed: int
    cap: int
    split: int


def xor_case(seed):
    g = network()
    parameters = {k: int(v*S) for k, v in initialize(g, seed).items()}
    samples = tuple(({'x0': x*S, 'x1': y*S}, target*S) for x,y,target in SAMPLES)
    return TrainCase(f'xor-{seed}', g, samples, parameters, 1, seed, MAX_EPOCHS,
                     dict(zip(SEEDS, (100, 200, 300)))[seed])


def other_cases():
    g = Graph([Node('x','input'), Node('y','input'), Node('p','parameter'),
               Node('q','parameter'), Node('bias','parameter'), Node('a','mul',('x','p')),
               Node('b','mul',('y','q')), Node('a_b','add',('a','b')),
               Node('z','add',('a_b','bias')), Node('out','sigmoid',('z',)),
               Node('unused','parameter')], 'out')
    samples = tuple(({'x': x*S, 'y':y*S}, int(bool(x or y))*S)
                    for x,y,_ in SAMPLES)
    yield TrainCase('or',g,samples,{'p':0,'q':0,'bias':0,'unused':S//3},1,0,2000,23)
    g = Graph([Node('x','input'), Node('p','parameter'), Node('a','mul',('x','p')),
               Node('out','add',('a','a')), Node('unused','parameter')], 'out')
    yield TrainCase('signed-regression',g,(({'x':S//4},S//5),
                 ({'x':-S//4},-S//5)),{'p':0,'unused':-S//3},0,0,7,3)


def graph_data(case, weights=None):
    g=case.graph
    if weights is None:
        params=case.initial
    else:
        if len(weights)!=len(g.nodes):
            raise ValueError('weight vector size')
        params={}
        for n,v in zip(g.nodes,weights):
            if type(v) is not int or not -MAX_BINDING <= v <= MAX_BINDING:
                raise ValueError('weight outside admitted bounds')
            if n.op=='parameter':
                params[n.name]=v
            elif v!=0:
                raise ValueError('nonparameter weight must be zero')
    return descriptor(Case(case.name,g,dict.fromkeys(g.inputs,0),params,0))[:2]


def sample_data(case):
    result=bytearray()
    for inputs,target in case.samples:
        if set(inputs)!=case.graph.inputs:
            raise ValueError('sample bindings')
        for n in case.graph.nodes:
            result.extend(struct.pack('<q',inputs.get(n.name,0)))
        result.extend(struct.pack('<q',target))
    return bytes(result)


def topology(case):
    return graph_data(case,[0]*len(case.graph.nodes))[0].hex()


def identity(case):
    return {'schema':'pinky.graph-checkpoint/v1','graph':topology(case),
            'samples':sample_data(case).hex(),'output':graph_data(case)[1],
            'mode':case.mode,'seed':case.seed,'optimizer':OPTIMIZER,'ceiling':case.cap}


def checkpoint(case, frame):
    validate_frame(case,frame)
    return {**identity(case),'epoch':frame[0],'weights':frame[3+len(case.samples):]}


def validate_checkpoint(case, state):
    expected=identity(case)
    if type(state) is not dict or set(state)!=set(expected)|{'epoch','weights'}:
        raise ValueError('checkpoint fields')
    if any(canonical(state[k])!=canonical(v) for k,v in expected.items()):
        raise ValueError('checkpoint graph, data or optimizer mismatch')
    if type(state['epoch']) is not int or not 0<=state['epoch']<=case.cap:
        raise ValueError('checkpoint epoch')
    if type(state['weights']) is not list:
        raise ValueError('checkpoint weights')
    graph_data(case,state['weights'])
    return state


def encode_checkpoint(case,state):
    validate_checkpoint(case,state)
    return canonical({'payload':state,'sha256':hashlib.sha256(canonical(state)).hexdigest()})+b'\n'


def decode_checkpoint(case,raw):
    if len(raw)>MAX_BYTES:
        raise ValueError('checkpoint too large')
    try:
        envelope=json.loads(raw.decode('ascii'),object_pairs_hook=unique_object)
    except RecursionError as e:
        raise ValueError('checkpoint nesting') from e
    if type(envelope) is not dict or set(envelope)!={'payload','sha256'}:
        raise ValueError('checkpoint envelope')
    state=validate_checkpoint(case,envelope['payload'])
    if envelope['sha256']!=hashlib.sha256(canonical(state)).hexdigest():
        raise ValueError('checkpoint checksum')
    return state


def save_restore(case,path,frame):
    data=encode_checkpoint(case,checkpoint(case,frame))
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    with path.open('rb') as f:
        raw=f.read(MAX_BYTES+1)
    restored=decode_checkpoint(case,raw)
    print(f'DISK {path.name} sha256={hashlib.sha256(raw).hexdigest()} epoch={restored["epoch"]}',flush=True)
    return restored


def oracle(case,caps):
    """Independent dictionary DAG and gradient oracle; never supplies resumed weights."""
    g=case.graph
    p=dict(case.initial)
    wanted={}
    for epoch in range(max(caps)+1):
        vals=[evaluate(g,inputs,p) for inputs,_ in case.samples]
        ys=[v[g.output] for v in vals]
        loss=0
        for y,(_,target) in zip(ys,case.samples):
            loss=checked(loss+checked(checked(y-target)**2))
        passed=int(case.mode==1 and all(y<=S//10 if target==0 else y>=9*S//10
                                       for y,(_,target) in zip(ys,case.samples)))
        frame=[epoch,passed,loss,*ys,*[p.get(n.name,0) for n in g.nodes]]
        if epoch in caps:
            wanted[epoch]=frame
        if passed or epoch==max(caps):
            for cap in caps:
                if cap>=epoch:
                    wanted[cap]=frame
            break
        totals=dict.fromkeys(g.parameters,0)
        for v,(_,target) in zip(vals,case.samples):
            for key,d in gradient(g,v,target).items():
                totals[key]=checked(totals[key]+d)
        p={k:checked(v-div(checked(2*totals[k]),len(vals))) for k,v in p.items()}
        if any(not -MAX_BINDING<=v<=MAX_BINDING for v in p.values()):
            raise ValueError('oracle leaves admitted parameter range')
    return wanted


def guest_source(data,samples,output,mode,start,cap):
    if type(data) is not bytes or len(data)>520 or type(samples) is not bytes or len(samples)>5200:
        raise ValueError('bounded fixture data')
    for value in (output,mode,start,cap):
        checked(value)
    return KERNEL.read_text()+ '\n'+TRAINER.read_text()+(
        '\nweave main [] -> Whole:\n'
        f'  bind data <- bytes "{data.hex()}"\n'
        f'  bind samples <- bytes "{samples.hex()}"\n'
        f'  yield call train_graph borrow data borrow samples {output} {mode} {start} {cap}\n')


def run_native(cli,directory,label,data,samples,output,mode,start,cap,*,
               compile_timeout=60,run_timeout=480):
    src=directory/f'{label}.ae'
    artifact=directory/f'{label}.aeth'
    src.write_text(guest_source(data,samples,output,mode,start,cap))
    compiled=subprocess.run([str(cli),'compile',str(src),'--output',str(artifact)],
                            timeout=compile_timeout,capture_output=True,text=True)
    if compiled.returncode or compiled.stderr:
        raise RuntimeError(f'{label}: seed compile: {compiled.stderr!r} {compiled.stdout!r}')
    return subprocess.run([str(cli),'run',str(artifact)],timeout=run_timeout,
                          capture_output=True,text=True)


def validate_frame(case,frame):
    count=len(case.samples)
    n=len(case.graph.nodes)
    if len(frame)!=3+count+n or any(type(v) is not int for v in frame):
        raise ValueError('frame width or type')
    if not 0<=frame[0]<=case.cap or frame[1] not in (0,1) or frame[2]<0:
        raise ValueError('frame epoch, passed or loss')
    graph_data(case,frame[3+count:])
    return frame


def parse_frame(case,stdout):
    lines=stdout.splitlines()
    n=len(case.graph.nodes)
    count=len(case.samples)
    if len(lines)!=7+count+n or lines[:3]!=['train-v1',str(n),str(count)] or lines[-1]!=FOOTER+'0':
        raise ValueError(f'bad training frame: lines={len(lines)}, footer={lines[-1:]!r}')
    if not all(re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})',v) for v in lines[3:-1]):
        raise ValueError('noninteger training output')
    return validate_frame(case,[checked(int(v)) for v in lines[3:-1]])


def exercise(cli,directory,case,cap,label,expected,state=None):
    start=0 if state is None else state['epoch']
    data,index=graph_data(case,None if state is None else state['weights'])
    result=run_native(cli,directory,label,data,sample_data(case),index,case.mode,start,cap)
    if result.returncode or result.stderr:
        raise RuntimeError(f'{label}: native execution {result.stderr!r}')
    result=parse_frame(case,result.stdout)
    if result!=expected:
        differences=[(i,a,b) for i,(a,b) in enumerate(zip(result,expected)) if a!=b]
        raise ValueError(f'{label} exact mismatch: {differences}')
    print(f'PASS {label} epoch={result[0]} converged={result[1]} '
          f'loss_numerator={result[2]} predictions={result[3:3+len(case.samples)]} '
          f'fields={len(result)}',flush=True)
    return result


def checkpoint_run(cli,directory,case,final_cap,direct=False):
    caps={0,1,case.split,case.split+1,final_cap}
    expected=oracle(case,caps)
    rows=[]
    # Observe the actual initial state and one native update before longer training.
    for cap in (0,1):
        rows.append(exercise(cli,directory,case,cap,f'{case.name}-{cap}',expected[cap]))
    partial=exercise(cli,directory,case,case.split,f'{case.name}-prefix',expected[case.split])
    rows.append(partial)
    saved=save_restore(case,directory/f'{case.name}-partial.json',partial)
    # Fresh process, exact zero and one-step restoration boundaries.
    for cap in (case.split,case.split+1):
        rows.append(exercise(cli,directory,case,cap,f'{case.name}-resume-{cap}',expected[cap],saved))
    final=exercise(cli,directory,case,final_cap,f'{case.name}-resume-final',expected[final_cap],saved)
    rows.append(final)
    if case.mode==1 and final_cap==case.cap and final[1]!=1:
        raise ValueError('classifier failed convergence')
    terminal=save_restore(case,directory/f'{case.name}-final.json',final)
    rows.append(exercise(cli,directory,case,final_cap,f'{case.name}-terminal',expected[final_cap],terminal))
    if direct:
        uninterrupted=exercise(cli,directory,case,final_cap,f'{case.name}-uninterrupted',expected[final_cap])
        if uninterrupted!=final:
            raise ValueError('native interrupted/uninterrupted mismatch')
        rows.append(uninterrupted)
    return len(rows),sum(map(len,rows))


def negative_cases():
    case=xor_case(11)
    data,output=graph_data(case)
    samples=sample_data(case)
    width=8*(len(case.graph.nodes)+1)
    # Native validator must detect incompatible descriptors and training data.
    yield ('bad-graph',b'',samples,0,1,0,1,10)
    yield ('negative-start',data,samples,output,1,-1,1,20)
    yield ('backwards-cap',data,samples,output,1,2,1,20)
    yield ('excess-cap',data,samples,output,1,0,20001,20)
    yield ('bad-mode',data,samples,output,2,0,1,20)
    yield ('empty-batch',data,b'',output,1,0,1,21)
    yield ('truncated-batch',data,samples[:-1],output,1,0,1,21)
    yield ('oversize-batch',data,samples[:width]*9,output,1,0,1,21)
    yield ('non-sigmoid-output',data,samples,0,1,0,1,22)
    yield ('initial-input-binding',row(0,value=1)+data[8:],samples,output,1,0,1,23)
    yield ('no-parameters',row(0),struct.pack('<qq',0,0),0,0,0,1,23)
    wrong=bytearray(samples)
    param_index=next(i for i,n in enumerate(case.graph.nodes) if n.op=='parameter')
    struct.pack_into('<q',wrong,8*param_index,1)
    yield ('noninput-sample-cell',data,bytes(wrong),output,1,0,1,24)
    wrong=bytearray(samples)
    struct.pack_into('<q',wrong,0,MAX_BINDING+1)
    yield ('sample-out-of-range',data,bytes(wrong),output,1,0,1,24)
    wrong=bytearray(samples)
    struct.pack_into('<q',wrong,width-8,1)
    yield ('nonbinary-target',data,bytes(wrong),output,1,0,1,24)
    wrong=bytearray(samples)
    struct.pack_into('<q',wrong,width-8,MAX_BINDING+1)
    yield ('target-out-of-range',data,bytes(wrong),output,0,0,1,24)
    yield ('update-out-of-range',row(1,value=MAX_BINDING),struct.pack('<qq',0,-MAX_BINDING),0,0,0,1,25)


def experiment(cli,directory,group):
    if group=='smoke':
        total=fields=0
        for c in other_cases():
            n,k=checkpoint_run(cli,directory,c,c.cap,direct=True)
            total+=n
            fields+=k
        for label,data,samples,output,mode,start,cap,status in negative_cases():
            r=run_native(cli,directory,label,data,samples,output,mode,start,cap)
            if r.returncode or r.stderr or r.stdout.splitlines()!=[FOOTER+str(status)]:
                raise ValueError(f'{label}: expected status {status}, got {r.stdout!r} {r.stderr!r}')
            print(f'PASS reject {label}: {status}',flush=True)
        print(f'PASS smoke: {total} states, {fields} exact fields, 16 negative cases',flush=True)
    else:
        case=xor_case(int(group))
        states,fields=checkpoint_run(cli,directory,case,case.cap,direct=(case.seed==11))
        print(f'PASS XOR {case.seed}: {states} states, {fields} exact fields',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli',required=True,type=Path)
    parser.add_argument('--group',choices=['smoke','11','23','47'],required=True)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='pinky-training-') as d:
        experiment(args.cli.resolve(strict=True),Path(d),args.group)


if __name__=='__main__':
    main()
