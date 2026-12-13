"""Phase A. Separate executable supervisor processes, no inherited Python state."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sqlite3
import sys
import tempfile
import time
from ack_trial import SEEDS as OLD
from cost import check_limits
from disk import corpus
from persistent import Guest, compile_guest, read, write, transition
from pilot import flip, refused, require, rows
from runtime import ENV, READ_ONLY, commit, connect


def request(goal):
    return bytes([1, 17, goal[1], 1, 1])+READ_ONLY+goal


class Observed(Guest):
    def log(self, value):
        with (Path.cwd()/'metrics').open('a') as stream:
            print(json.dumps(self.calls[-1]), file=stream)
        return value

    def native(self, *args):
        return self.log(super().native(*args))

    def call(self, *args):
        return self.log(super().call(*args))


def child(stop):
    root = Path.cwd()
    vm = Observed(root.parent)
    identity = read(root/'authority')
    path = root/'worker'
    if stop == 6:
        result = transition(vm, root, identity, 2)
        if result[1] == 2:
            result = transition(vm, root, identity, 3)
        print(json.dumps([result.hex(),vm.calls]))
        return
    write(root/'supervisor', identity+bytes(3))
    connect(path).close()
    for tick in (1,2):
        if tick == 2 and stop == 0:
            os._exit(80)
        ready = transition(vm, root, identity, 1)
        require(ready[1:4], bytes([1,tick-1,tick]), 'intent')
        if tick == 2 and stop == 1:
            os._exit(81)
        receipt = commit(vm,path,identity[11:],tick-1,tick,interrupt=tick==2 and stop==2)
        require(receipt[0], 0, 'worker')
        if tick == 2 and stop == 3:
            os._exit(83)
        transition(vm, root, identity, 2)
        if tick == 2 and stop == 4:
            os._exit(84)
        transition(vm, root, identity, 3)
    os._exit(85)


def launch(root, stop):
    proc = subprocess.run([sys.executable,'-B','-W','error',str(Path(__file__).resolve()),
                           '--child',str(stop)],cwd=root,env=ENV,capture_output=True,timeout=30)
    if proc.stderr:
        raise RuntimeError(proc.stderr.decode()[:1500])
    require(proc.returncode, [80,81,73,83,84,85,0][stop], 'exit')
    if stop==6:
        return json.loads(proc.stdout)


def controls(vm, root, goal, journal):
    root.mkdir()
    identity = request(goal)
    path = root/'supervisor'
    worker = root/'worker'
    prefix = journal[0][1]
    saved = identity+bytes([1,1,2])+prefix
    db = connect(worker)
    outcomes = {}
    try:
        for name, req, state, count, reason in [
            ('owner',flip(identity,1),saved,1,'native 41'),
            ('goal',flip(identity,14),saved,1,'native 41'),
            ('policy',flip(identity,4),saved,1,'native 41'),
            ('grant',flip(identity,5),saved,1,'authority'),
            ('phase',identity,saved[:140]+bytes([7])+saved[141:],1,'native 42'),
            ('intent',identity,flip(saved,142),1,'native 42'),
            ('stale',identity,saved,0,'native 43'),
            ('ahead',identity,saved,3,'native 43'),
            ('prefix',identity,flip(saved,150),1,'native 44'),
            ('corrupt',identity,saved,1,'damage'),
            ('badWorker',identity,saved,2,'native 44'),
            ('retire',identity,saved,1,'native 45')]:
            db.execute('DELETE FROM commits')
            db.executemany('INSERT INTO commits VALUES (?,?)',journal[:count])
            if name=='badWorker':
                db.execute('UPDATE commits SET payload=? WHERE generation=2',(flip(journal[1][1],10),))
            write(path,state)
            if name=='corrupt':
                damaged = sqlite3.connect(path,isolation_level=None)
                try:
                    damaged.execute('UPDATE snapshot SET data=zeroblob(188)')
                finally:
                    damaged.close()
            before = (path.read_bytes(),worker.read_bytes())
            refused(lambda:transition(vm,root,req,3 if name=='retire' else 2),reason)
            require(before==(path.read_bytes(),worker.read_bytes()),True,name)
            outcomes[name] = reason
    finally:
        db.close()
    return outcomes


def run(args,work,out):
    out['build'] = compile_guest(args.aether,work,'supervisor')
    vm = Guest(work)
    pool = list(corpus(args.dev,seeds=(967,983,991)))
    require(len(pool),24 if args.dev else 72,'size')
    if not args.dev:
        old = {g[25:57] for seeds in (OLD,(911,919,929)) for _,g,_ in corpus(False,seeds=seeds)}
        require(any(g[25:57] in old for _,g,_ in pool),False,'overlap')
    out['controls'] = controls(vm,work/'negative',*pool[0][1:])
    for i,(seed,goal,journal) in enumerate(pool):
        stop = i%6
        root = work/str(i)
        root.mkdir()
        write(root/'authority',request(goal))
        launch(root,stop)
        worker = root/'worker'
        count = 1+int(stop>=3)
        require(rows(worker),journal[:count],'interruption')
        before = read(root/'supervisor')
        require(before[140:143],bytes([(0,1,1,1,2,0)[stop],1+int(stop>=4),
                                      0 if stop in (0,5) else 2]),'durable boundary')
        if stop==3:
            refused(lambda:commit(vm,worker,goal,1,2),'stale generation')
        pending = int(stop in (1,2))
        final = bytes([pending,pending,count,2*pending])+b''.join(r for _,r in journal[:count])
        image = worker.read_bytes()
        reads = []
        for repeat in range(2):
            result,calls = launch(root,6)
            require(result,final.hex(),'result')
            require(read(root/'supervisor'),request(goal)+final[1:],'supervisor')
            require(image==worker.read_bytes(),True,'worker effect')
            reads.extend(calls)
        metrics = [json.loads(line) for line in (root/'metrics').read_text().splitlines()]
        require(len(metrics),[4,5,6,6,7,8][stop]+len(reads),'launch count')
        out['cases'].append(dict(seed=seed,stop=stop,goal=goal.hex(),before=before.hex(),
                                 result=result,metrics=metrics))
        check_limits(vm)
    out['control_calls'] = vm.calls
    out['calls'] = len(vm.calls)+sum(len(c['metrics']) for c in out['cases'])
    require(out['calls']<=700,True,'budget')
    out['rss'] = check_limits(vm)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--child',type=int,choices=range(7))
    parser.add_argument('--aether',type=Path)
    parser.add_argument('--dev',action='store_true')
    args = parser.parse_args()
    if args.child is not None:
        child(args.child)
    else:
        start = time.monotonic()
        data = dict(cases=[],dev=args.dev)
        try:
            with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
                run(args,Path(tmp),data)
        except Exception as error:
            data['failure'] = repr(error)
            raise
        finally:
            data['seconds'] = time.monotonic()-start
            print(json.dumps(data,separators=(',',':')))
