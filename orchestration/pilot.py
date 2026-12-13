"""Executable M8 protocol tests and held-out evaluation. Linux, Python 3.11+."""
import argparse
from graphlib import TopologicalSorter
from hashlib import sha256
import heapq
from itertools import product
import json
import math
import os
from pathlib import Path
import random
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time

from runtime import ENV, PIN, READ_ONLY, ROOT, Runtime, build, commit


def require(actual, expected, label):
    if actual != expected:
        raise AssertionError((label, actual, expected))


def flip(data, i):
    return data[:i]+bytes([data[i]^1])+data[i+1:]


def cases(dev):
    used = set()
    for suite, seed in enumerate([101] if dev else [101,811,821,823]):
        rng = random.Random(seed)
        for i, (mem, net, context, order) in enumerate(product(range(2),range(2),range(2),range(3))):
            while True:
                cue = bytes([1,0,net,0]+[rng.randrange(2) for _ in range(28)])
                if cue not in used:
                    used.add(cue)
                    break
            j,k = rng.sample(range(4,32),2)
            pairs = [(cue,0) if mem else ((cue,1) if order else (flip(cue,k),0)),
                     (flip(cue,j),1)]
            rng.shuffle(pairs)
            a,b,c = rng.sample([1,2,3],3)
            p,q = [(0,1),(1,0),(1,1)][order]
            rows = [bytes([a,1,11,21,p,0,0]),bytes([b,2,12,22,q,0,0]),
                    bytes([c,3,13,23,0,a,b])]
            rng.shuffle(rows)
            goal = (bytes([1,24*suite+i+1,3,context])+b''.join(rows)+cue
                    +b''.join(key for key,_ in pairs)+b''.join(val.to_bytes(4,'little') for _,val in pairs))
            if dev or suite:
                yield seed, goal, (mem,net,context)


def oracle(goal):
    # Closed form on binary cues. Only logit 5 exceeds log(9), next is 2.
    cue = goal[25:57]
    matches = [int.from_bytes(goal[121+4*i:125+4*i],'little') for i in range(2)
               if goal[57+32*i:89+32*i] == cue]
    m,n,c = int(matches == [0]), int(cue[:4] == bytes([1,0,1,0])), goal[3]
    decision = int(m+n+c >= 2)
    rows = [goal[i:i+7] for i in (4,11,18)]
    steps = [(role,task,(m,n,decision)[role-1])
             for task,role,*_ in sorted(rows,key=lambda r:(r[1]==3,r[4],r[0]))]
    return (m,n,c), decision, steps


def conventional(goal):
    # Independent generic DAG executor. No receipt or VM cost in this comparator.
    graph = TopologicalSorter()
    rows = {}
    for i in range(4,25,7):
        task,role,_,_,priority,x,y = goal[i:i+7]
        graph.add(task, *filter(bool,(x,y)))
        rows[task] = role,priority,x,y
    graph.prepare()
    answers, queue, steps = {}, [], []
    while graph.is_active():
        for task in graph.get_ready():
            heapq.heappush(queue,(rows[task][1],task))
        _,task = heapq.heappop(queue)
        role,_,x,y = rows[task]
        if role == 1:
            distances = sorted((sum(u != v for u,v in zip(goal[25:57],goal[j:j+32])),goal[v])
                               for j,v in ((57,121),(89,125)))
            bit = distances[0]==(0,0) and distances[1][0]>0
        elif role == 2:
            logit = sum(w*v for w,v in zip([3,-3,3,-3],goal[25:29]))-1
            bit = 1/(1+math.exp(-logit)) >= .9
        else:
            a,b = answers[x], answers[y]
            bit = (a and b) or (goal[3] and (a or b))
        answers[task] = int(bit)
        steps.append((role,task,int(bit)))
        graph.done(task)
    return steps


def signed(goal, body):
    return body+sha256(goal+body).digest()


def expected(goal, steps):
    events = b''.join(bytes([10+r,t,20+r,30+r,t,v]) for r,t,v in steps)
    return signed(goal,bytes([0,1,goal[1],len(steps),steps[-1][2] if len(steps)==3 else 2])+events)


def check_case(vm, seed, goal, factors):
    bits, decision, steps = oracle(goal)
    require(bits,factors,'generator')
    start = time.perf_counter_ns()
    other = conventional(goal)
    ns = time.perf_counter_ns()-start
    require(other,steps,'conventional')
    start = len(vm.calls)
    # Alternate first cold invocation to avoid a fixed first-mover effect.
    def direct():
        return vm.call('direct',READ_ONLY+bytes([3,0])+goal)

    if goal[1]%2:
        raw, full = direct(), vm.execute(goal,3)
    else:
        full, raw = vm.execute(goal,3), direct()
    require(raw,bytes([0,*bits[:2],decision]),'direct')
    require(full,expected(goal,steps),'executive')
    receipts = []
    for tick in (1,2):
        prefix = vm.execute(goal,tick)
        require(prefix,expected(goal,steps[:tick]),'prefix')
        require(vm.execute(goal,3,tick,prefix),full,'cold recovery')
        receipts.append(prefix.hex())
    require(vm.execute(goal,3,3,full),full,'terminal')
    return dict(seed=seed,goal=goal.hex(),bits=bits,decision=decision,trace=steps,
                direct=raw.hex(),prefixes=receipts,receipt=full.hex(),conventional_ns=ns,call=start)


def rows(path):
    db = sqlite3.connect(path)
    try:
        return db.execute('SELECT generation,payload FROM commits ORDER BY generation').fetchall()
    finally:
        db.close()


def refused(fn, message):
    try:
        fn()
    except ValueError as exc:
        require(str(exc),message,'refusal')
    else:
        raise AssertionError('unexpected acceptance '+message)


def controls(vm, goal):
    path = vm.work/'controls.db'
    results = {}
    # Put rows into role order so field corruptions are independent of permutation.
    goal = goal[:4]+b''.join(sorted((goal[i:i+7] for i in (4,11,18)),key=lambda r:r[1]))+goal[25:]
    for name,index,value,code in [
            ('version',0,2,10),('run',1,0,11),('count',2,4,11),('duplicate',4,goal[11],12),
            ('agent',5,9,13),('capability',6,99,14),('type',7,22,15),('priority',8,3,15),
            ('missing',23,0,16),('cycle',9,goal[18],16),('swapped',24,goal[4],16),
            ('context',3,2,17),('cue',25,2,17),('key',57,2,17),('value',128,1,17)]:
        bad = goal[:index]+bytes([value])+goal[index+1:]
        results[name] = commit(vm,path,bad,0,3).hex()
        require(results[name],bytes([code]).hex(),name)
    for name,index,value,code in [('work',2,2,20),('queue',3,1,21),('depth',4,1,22),
                                  ('mail',5,5,23),('cancel',1,1,26),('denied',0,6,27),
                                  ('extra',0,15,27),('none',0,0,27)]:
        policy = READ_ONLY[:index]+bytes([value])+READ_ONLY[index+1:]
        results[name] = commit(vm,path,goal,0,3,policy).hex()
        require(results[name],bytes([code]).hex(),name)
        require(vm.call('direct',policy+bytes([3,0])+goal),bytes([code]),'direct '+name)
    require(rows(path),[],'refused commits')
    prefix = vm.execute(goal,1)
    packet = READ_ONLY+bytes([3,1])+goal
    for name,data,code in [
            ('short',packet[:-1],9),('oversize',packet+bytes(56),9),
            ('no tick',READ_ONLY+bytes(2)+goal,24),('missing receipt',packet,25),
            ('stale',READ_ONLY+bytes([1,2])+goal,25),('corrupt',packet+flip(prefix,0),28),
            ('digest',packet+flip(prefix,42),28),('other goal',flip(packet,11)+prefix,28),
            ('rehashed lie',packet+signed(goal,flip(prefix[:-32],10)),28)]:
        answer = vm.call('executive',data)
        require(answer,bytes([code]),name)
        results[name] = answer.hex()
    refused(lambda:vm.call('executive',bytes(257)),'transport denied')
    refused(lambda:vm.call('main',b''),'transport denied')
    require(rows(path),[],'uncommitted packets')
    return results


def recovery(vm, goal):
    path = vm.work/'recovery.db'
    _,_,steps = oracle(goal)
    first = commit(vm,path,goal,0,1)
    require(first,expected(goal,steps[:1]),'first commit')
    # The child dies after INSERT, before COMMIT. Preserve launch metrics out of band.
    read_fd,write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_fd)
        original = vm.call

        def measured(*args):
            response = original(*args)
            os.write(write_fd,json.dumps(vm.calls[-1]).encode())
            return response

        vm.call = measured
        commit(vm,path,goal,1,2,interrupt=True)
        os._exit(74)
    os.close(write_fd)
    _,status = os.waitpid(pid,0)
    require(os.waitstatus_to_exitcode(status),73,'injected interruption')
    vm.calls.append(tuple(json.loads(os.read(read_fd,1024))))
    os.close(read_fd)
    require(rows(path),[(1,first)],'lost atomicity')
    cold = Runtime(vm.work)
    cold.calls, cold.deadline = vm.calls, vm.deadline
    second = commit(cold,path,goal,1,2)
    require(second,expected(goal,steps[:2]),'reopened')
    refused(lambda:commit(cold,path,goal,1,3),'stale generation')
    require(commit(cold,path,goal,2,3,bytes([7,1,3,2,2,6])),bytes([26]),'cancel restart')
    require(commit(cold,path,flip(goal,3),2,3),bytes([28]),'changed input')
    final = commit(cold,path,goal,2,3)
    require(final,vm.execute(goal,3),'uninterrupted')
    require(commit(cold,path,goal,3,3),final,'duplicate commit')
    require(rows(path),[(1,first),(2,second),(3,final)],'committed effects')
    db = sqlite3.connect(path)
    try:
        db.execute('UPDATE commits SET payload=? WHERE generation=3',(flip(final,54),))
        db.commit()
    finally:
        db.close()
    before = rows(path)
    require(commit(cold,path,goal,3,3),bytes([28]),'damaged storage')
    require(rows(path),before,'corrupt state advanced')
    return dict(goal=goal.hex(),exit_code=73,after_crash=first.hex(),after_restart=second.hex(),
                terminal=final.hex(),rows_after_duplicate=len(before),corruption=28,stale='refused')


def boundary(work):
    (work/'denied.ae').write_bytes((ROOT/'denied.ae').read_bytes())
    canary = work/'sandbox-only.bin'
    canary.write_bytes(b'fixture')
    denied = subprocess.run(['./vm','forge','seed.aeth','denied.ae','denied.aeth'],env=ENV,
                            cwd=work,capture_output=True,timeout=30)
    require(denied.returncode,1,'host weave')
    require(b'only total guest weaves are supported' in denied.stderr,True,'denial reason')
    require(canary.read_bytes(),b'fixture','canary')
    return denied.stderr.decode().strip()


def summarize(report):
    calls = report['calls']
    cases_run = report['cases']
    direct,full = [],[]
    for case in cases_run:
        i = case['call']
        for name,_,_,secs,*_ in calls[i:i+2]:
            (direct if name=='direct' else full).append(secs)
    peak = max(c[4] for c in calls),max(c[5] for c in calls)
    if max(peak)>524288 or sum(peak)>786432:
        raise MemoryError('total peak')
    return dict(exact=len(cases_run),single_correct=[sum(c['bits'][k]==c['decision'] for c in cases_run)
                for k in range(3)],executive_median_s=statistics.median(full),
                direct_median_s=statistics.median(direct),
                conventional_median_ns=statistics.median(c['conventional_ns'] for c in cases_run),
                host_kib=peak[0],max_child_kib=peak[1],sum_peak_kib=sum(peak),
                vm_calls=len(calls),bytes_in=sum(c[1] for c in calls),bytes_out=sum(c[2] for c in calls),
                messages_full=6*len(cases_run),typed_refusals=len(report['controls']))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--aether',type=Path,required=True)
    parser.add_argument('--dev',action='store_true')
    args = parser.parse_args()
    report = dict(version=1,aether=PIN,dev=args.dev,cases=[],python=sys.version.split()[0],
                  sqlite=sqlite3.sqlite_version,machine=os.uname().machine)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            report['build'] = build(args.aether, work)
            report['build_s'] = time.monotonic()-start
            vm = Runtime(work)
            report['calls'] = vm.calls
            report['host_denial'] = boundary(work)
            fixture = next(cases(True))[1]
            report['controls'] = controls(vm,fixture)
            report['recovery'] = recovery(vm,fixture)
            for seed,goal,factors in cases(args.dev):
                report['cases'].append(check_case(vm,seed,goal,factors))
            require(len(report['cases']),24 if args.dev else 72,'coverage')
            report['summary'] = summarize(report)
            if time.monotonic()>=vm.deadline or len(vm.calls)+3>700:
                raise TimeoutError('evaluation limit')
        report['total_s'] = time.monotonic()-start
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        print(json.dumps(report,separators=(',',':')))


if __name__ == '__main__':
    main()
