"""Crash matrix for the G1 graph attachment. Python scores and mediates local I/O."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

from binding import initialize, dispatch, observed, step
from configure import GRAPHS, describe
from cost import check_limits
from disk import corpus
from graph_trial import ACK, PRIOR, SEEDS, feasible, reference, workload
from persistent import Guest, read, write
from pilot import flip, refused, require
from restart import Observed, request
from runtime import ENV, ROOT, build, connect, digest
from seal_build import forge


def child(stop):
    root = Path.cwd()
    vm = Observed(root.parent)
    scope = read(root/'authority')
    if stop==6:
        result = step(vm,root,scope,2)
        if result[1]==2:
            result = step(vm,root,scope,3)
        print(result.hex())
        return
    initialize(root,scope)
    if stop==0:
        os._exit(80)
    require(step(vm,root,scope,1),bytes([0,1,0,1]),'intent')
    if stop==1:
        os._exit(81)
    dispatch(vm,root,scope,interrupt=stop==2)
    if stop==3:
        os._exit(83)
    step(vm,root,scope,2)
    if stop==4:
        os._exit(84)
    step(vm,root,scope,3)
    os._exit(85)


def launch(root,stop):
    p = subprocess.run([sys.executable,'-B','-W','error',str(Path(__file__).resolve()),
                        '--child',str(stop)],cwd=root,env=ENV,capture_output=True,timeout=30)
    if p.stderr:
        raise RuntimeError(p.stderr.decode()[:1600])
    require(p.returncode,[80,81,73,83,84,85,0][stop],'termination')
    return p.stdout.strip().decode()


def envelope(goal,rules,tasks):
    return request(goal)+bytes([1,1,255,12,len(tasks)])+rules+describe(tasks)


def negatives(vm,root):
    root.mkdir()
    _,g,c,_ = next(workload(True))
    scope = envelope(g,c,GRAPHS['retry'])
    initialize(root,scope)
    w,s = root/'worker',root/'supervisor'
    empty = w.read_bytes()
    outcomes = {}

    def reject(label,fn,reason):
        before = (w.read_bytes(),s.read_bytes())
        refused(fn,reason)
        require((w.read_bytes(),s.read_bytes()),before,label)
        outcomes[label] = reason

    step(vm,root,scope,1)
    other = envelope(g,c,GRAPHS['branch'])
    reject('dispatch swap',lambda:dispatch(vm,root,other),'dispatch')
    good = dispatch(vm,root,scope)
    reject('duplicate',lambda:dispatch(vm,root,scope),'stale generation')
    reject('graph',lambda:step(vm,root,other,2),'native 80')
    reject('execution',lambda:step(vm,root,flip(scope,2),2),'native 80')
    reject('policy',lambda:step(vm,root,flip(scope,141),2),'authority')
    db = connect(w)
    try:
        fake = flip(good,35)[:-32]
        for name,data in [('altered seal',flip(good,len(good)-1)),
                          ('resealed trace',fake+sha256(fake).digest())]:
            db.execute('UPDATE graph_result SET receipt=?',(data,))
            reject(name,lambda:step(vm,root,scope,2),'native 82')
        db.execute('UPDATE graph_result SET receipt=?',(good,))
    finally:
        db.close()
    step(vm,root,scope,2)
    step(vm,root,scope,3)
    saved = read(s)
    write(s,flip(saved,len(saved)-1))
    reject('ack proof',lambda:step(vm,root,scope,2),'native 83')
    write(s,saved)
    w.write_bytes(empty)
    reject('rollback',lambda:step(vm,root,scope,2),'native 81')
    return outcomes


def trial(args,work,out):
    stock = build(args.aether,work)
    source = b'\n'.join(p.read_bytes() for p in
                        (work/'pilot.ae',ROOT/'network.ae',ROOT/'supervisor.ae',ROOT/'binding.ae'))
    forge(work,'extended',source)
    out['build'] = [stock['pilot.aeth'],digest(source),digest((work/'extended.aeth').read_bytes())]
    vm = Guest(work)
    out['controls'] = negatives(vm,work/'controls')
    out['control_calls'] = vm.calls
    pool = list(corpus(args.dev,seeds=(1009,1013)))
    if not args.dev:
        prior = {g[25:57] for ss in (ACK,PRIOR,SEEDS,(911,919,929))
                 for _,g,_ in corpus(False,seeds=ss)}
        require(any(g[25:57] in prior for _,g,_ in pool),False,'overlap')
    calls = len(vm.calls)
    for i,(seed,g,journal) in enumerate(pool):
        check_limits(vm)
        name = list(GRAPHS)[i//6%3]
        tasks = GRAPHS[name]
        stop = i%6
        rng = random.Random(seed*256+g[1])
        rules = bytearray()
        for _ in range(8):
            group = rng.sample(range(1,6),rng.randint(1,3))
            rules.extend(v+8*rng.randrange(2) for v in group)
            rules.extend(bytes(3-len(group)))
        rules = bytes(rules)
        scope = envelope(g,rules,tasks)
        key = sha256(b'G1'+scope).digest()
        trace = reference(g,rules,tasks)
        valid = [v for v in range(32) if feasible(rules,v)]
        require(trace[1] in (valid or [32]),True,'mask')
        proof = key+trace+sha256(key+trace).digest()
        root = work/str(i)
        root.mkdir()
        write(root/'authority',scope)
        row = dict(seed=seed,name=name,stop=stop,scope=scope.hex(),valid=valid)
        out['cases'].append(row)
        start = time.monotonic_ns()
        launch(root,stop)
        row['exit_ns'] = time.monotonic_ns()-start
        worker = root/'worker'
        actual = observed(worker)
        pair = (journal[0][1],proof) if stop>=3 else (b'',b'')
        require(actual,pair,'atomic effect')
        attachment = b''.join(actual)
        phase = [0,1,1,1,2,0][stop]
        prefix = request(g)+key
        before = read(root/'supervisor')
        require(before,prefix+bytes([phase,int(stop>=4),int(phase!=0)])+
                (attachment if stop>=4 else b''),'durable boundary')
        row.update(before=before.hex(),worker=attachment.hex())
        pending = int(stop in (1,2))
        result = bytes([pending,pending,int(stop>=3),pending])+attachment
        image = worker.read_bytes()
        row['cold_ns'] = []
        for repeat in range(2):
            start = time.monotonic_ns()
            got = launch(root,6)
            row['cold_ns'].append(time.monotonic_ns()-start)
            require(got,result.hex(),'recovery')
            require(read(root/'supervisor'),prefix+result[1:],'saved')
            require(worker.read_bytes(),image,'no rewrite')
            row['result'] = got
        row['metrics'] = [json.loads(line) for line in (root/'metrics').read_text().splitlines()]
        require(len(row['metrics']),[2,3,5,6,7,7][stop],'launch count')
        calls += len(row['metrics'])
        require(calls<=700,True,'budget')
    out['calls'] = calls
    out['rss'] = check_limits(vm)
    require(len(pool),24 if args.dev else 48,'size')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--aether',type=Path)
    parser.add_argument('--child',type=int)
    parser.add_argument('--dev',action='store_true')
    args = parser.parse_args()
    if args.child is not None:
        child(args.child)
    else:
        start = time.monotonic()
        out = dict(dev=args.dev,cases=[])
        try:
            with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
                trial(args,Path(temp),out)
        except Exception as exc:
            out['failure'] = repr(exc)
            raise
        finally:
            out['seconds'] = time.monotonic()-start
            print(json.dumps(out,separators=(',',':')))
