"""Reference DAG comparator and differential checks for the native executive."""
import argparse
from collections import Counter
from graphlib import TopologicalSorter
import heapq
import json
from pathlib import Path
import random
import tempfile
import time

from ack_trial import SEEDS as ACK
from configure import GRAPHS, describe, execute, resume
from cost import check_limits
from disk import corpus
from persistent import Guest, compile_guest, read, write
from pilot import conventional, flip, refused, require

SEEDS = (971,977)
PRIOR = (967,983,991)


def workload(dev):
    tasks = list(corpus(dev,seeds=SEEDS))
    require([s for s, *_ in tasks],[103]*24 if dev else [971]*24+[977]*24,'split')
    if not dev:
        older = {g[25:57] for ss in (ACK, PRIOR, (911,919,929)) for _,g,_ in corpus(False,seeds=ss)}
        require(any(g[25:57] in older for _,g,_ in tasks),False,'cue overlap')
    for seed, goal, journal in tasks:
        rng = random.Random(seed*256+goal[1])
        formula = bytearray()
        for _ in range(8):
            variables = rng.sample(range(1,6),rng.randint(1,3))
            formula.extend(v+8*rng.randrange(2) for v in variables)
            formula.extend(bytes(3-len(variables)))
        yield seed,goal,bytes(formula),journal[-1][1]


def feasible(clauses, mask):
    return all(any(bool(mask & (1 << ((code-1)%8))) == (code<=8)
                   for code in clauses[i:i+3] if code) for i in range(0,24,3))


def reference(goal, rules, tasks, grant=True, stop=255, budget=12):
    graph = TopologicalSorter()
    for i, (_,x,y,_) in enumerate(tasks,1):
        graph.add(i,*filter(bool,(x,y)))
    graph.prepare()
    signals = {role:bit for role,_,bit in conventional(goal)}
    queue, values, log = [], {0:0}, bytearray()
    for tick in range(len(tasks)):
        if tick in (stop,budget):
            return bytes([71 if tick==budget else 70,32])+log
        for i in graph.get_ready():
            heapq.heappush(queue,(tasks[i-1][-1],i))
        _,i = heapq.heappop(queue)
        k,x,y,_ = tasks[i-1]
        a,b = values[x],values[y]
        status,value = 1,32
        if k in (1,2):
            value = signals[k]
        elif k==3:
            value = (goal[3]<<2) | (a<<1) | b
        elif k==4:
            if a<32:
                value = a^16
            else:
                status = 5
        elif k==5:
            if a==32:
                status = 5
            elif feasible(rules,a):
                value = a
            else:
                status = 2
        elif k in (6,8):
            if k==6 and a!=32:
                status = 3
            elif not grant:
                status = 4
            else:
                value = next((m for m in range(32) if feasible(rules,m)),32)
                if value==32:
                    status = 2
        elif k==7:
            value = b if a==32 else a
            if value==32:
                status = 2
        else:
            raise ValueError(k)
        values[i] = value
        log.extend([i,k,status,value])
        graph.done(i)
    if 4 in log[2::4]:
        return bytes([69,32])+log
    return bytes([0,values[len(tasks)]])+log


def controls(vm, work):
    _,g,c,_ = next(workload(True))
    tasks = GRAPHS['retry']
    d = describe(tasks)
    result = {}
    for name,idx,val,code in [('version',0,2,64),('unknown',1,9,65),('future',2,2,66),
                              ('self',2,1,66),('type',12,2,67),('priority',4,4,64)]:
        response = execute(vm,g,c,d[:idx]+bytes([val])+d[idx+1:])
        require(response,bytes([code,32]),name)
        result[name] = response.hex()
    for name,rules,desc,code in [('literal',bytes([6])+c[1:],d,63),
                                 ('output',c,d[:15],68)]:
        response = execute(vm,g,rules,desc)
        require(response,bytes([code,32]),name)
        result[name] = response.hex()
    refused(lambda:execute(vm,g,c,d*2),'descriptor length')
    # Require bit 4. The first proposal cannot satisfy it, so denial propagates.
    forced = bytes([5,0,0])*8
    for name,grant,stop,limit in [('denied',False,255,12),('cancel',True,2,12),
                                  ('budget',True,255,3)]:
        actual = execute(vm,g,forced,d,allow_search=grant,cancel=stop,budget=limit)
        require(actual,reference(g,forced,tasks,grant,stop,limit),name)
        result[name] = actual.hex()
    require(bytes([5,6,4,32,6,5,5,32]) in bytes.fromhex(result['denied']),True,'propagation')
    path = work/'check.db'
    execute(vm,g,c,d,allow_search=True,path=path)
    refused(lambda:execute(vm,g,c,d,replay=True,path=path),'scope changed')
    write(path,flip(read(path),-1+len(read(path))))
    refused(lambda:execute(vm,g,c,d,allow_search=True,replay=True,path=path),'replay mismatch')
    prefix = work/'pause.db'
    execute(vm,g,c,d,allow_search=True,budget=3,path=prefix)
    prior = read(prefix)
    refused(lambda:resume(vm,g,c,d,prefix,allow_search=False),'scope changed')
    write(prefix, flip(prior,len(prior)-1))
    require(resume(vm,g,c,d,prefix,allow_search=True),bytes([72]),'altered prefix')
    return result


def run(args, work, out):
    out['build'] = compile_guest(args.aether,work,'network')
    vm = Guest(work)
    out['calls'] = vm.calls
    out['controls'] = controls(vm,work)
    totals = Counter()
    for index,(s,g,c,fixed) in enumerate(workload(args.dev)):
        valid = [m for m in range(32) if feasible(c,m)]
        target = min(valid,default=32)
        row = dict(seed=s,goal=g.hex(),rules=c.hex(),valid=valid,start=len(vm.calls),graphs={})
        out['cases'].append(row)
        original = vm.execute(g,3)
        require(original,fixed,'fixed M8')
        m,n = [next(v for k,_,v in conventional(g) if k==kind) for kind in (1,2)]
        hint = 4*g[3]+2*m+n
        majority = 4*original[4]+2*m+n
        row.update(fixed=original.hex(),single=hint,majority=majority)
        totals['satisfiable'] += bool(valid)
        totals['single'] += hint in valid
        totals['fixed_hint'] += majority in valid
        packet = bytes([1,1,255,12,2])+g+c+describe(GRAPHS['solve'])
        direct = vm.native('enumerate_config',packet)
        require(direct,bytes([0,target]),'direct')
        row['direct'] = direct.hex()
        for name,tasks in GRAPHS.items():
            path = work/f'{index}-{name}.db'
            desc = describe(tasks)
            start = time.monotonic_ns()
            other = reference(g,c,tasks)
            ref_ns = time.monotonic_ns()-start
            start = time.monotonic_ns()
            answer = execute(vm,g,c,desc,allow_search=True,path=path)
            persist_ns = time.monotonic_ns()-start
            require(answer,other,name)
            require(answer[1] in valid if valid else answer[1]==32,True,'feasibility')
            start = time.monotonic_ns()
            replay = execute(vm,g,c,desc,allow_search=True,path=path,replay=True)
            replay_ns = time.monotonic_ns()-start
            require(replay,answer,'cold replay')
            row['graphs'][name] = dict(trace=answer.hex(),ref_ns=ref_ns,persist_ns=persist_ns,
                                       replay_ns=replay_ns,db_bytes=path.stat().st_size)
            totals[name+'_messages'] += 2*len(tasks)
            if name=='retry':
                pause = work/f'{index}-pause.db'
                prefix = execute(vm,g,c,desc,allow_search=True,budget=3,path=pause)
                require(prefix,reference(g,c,tasks,budget=3),'partial')
                continued = resume(vm,g,c,desc,pause,allow_search=True)
                require(continued,answer,'continuation')
                row['prefix'] = prefix.hex()
                totals['rescued'] += int(hint not in valid and bool(valid))
            if name=='branch':
                totals['second'] += int(hint not in valid and hint^16 in valid)
    if not args.dev:
        require(0<totals['single']<totals['satisfiable']<48,True,'coverage')
        require(totals['rescued']>0,True,'alternative')
    out['totals'] = totals
    out['rss'] = check_limits(vm)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dev',action='store_true')
    parser.add_argument('--aether',type=Path,required=True)
    args = parser.parse_args()
    out = dict(cases=[],dev=args.dev,graphs=GRAPHS)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            run(args,Path(tmp),out)
    except Exception as exc:
        out['failure'] = repr(exc)
        raise
    finally:
        out['seconds'] = time.monotonic()-start
        print(json.dumps(out,separators=(',',':')))
