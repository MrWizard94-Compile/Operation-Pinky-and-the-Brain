"""Replay verified terminal results in the pinned private SEF result journal."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
JOURNAL = Path(sys.argv[1]).resolve()/'work/wpai-exec-durable/journal.py'
if sha256(JOURNAL.read_bytes()).hexdigest()!='749c2f5aecfd12383955414340c2a0dd86d213827575d2a936fd7edde59192be':
    raise ValueError('SEF source mismatch')
sys.path.insert(0,str(JOURNAL.parent))
from journal import ExecutionIdentity, Journal, JournalRefusal, digest

archive = (ROOT/'docs/convergence/results.json').read_bytes()
if digest(archive)!='9ccf575e0ed438e7eb64a1472135785ac94d5b599f06d36622915e71211ffcd2':
    raise ValueError('untrusted archive')
data = json.loads(archive)
rows = [r for r in data['cases'] if r['worker']]


def child(folder,index,stop):
    row = rows[index]
    scope = bytes.fromhex(row['scope'])
    result = bytes.fromhex(row['worker'])
    key = ExecutionIdentity('OPB','g1-'+str(index),'graph.replay','1.0.0',data['build'][-1],
                            digest(scope[:5]),digest(scope[5:11]),digest(scope),1)
    j = Journal(folder,lambda identity,action: identity==key,create=stop!=6)
    if stop==6:
        rec = j.inspect(key)
        if rec.result is not None and (rec.result!=result or rec.result_sha256!=digest(result)):
            raise ValueError('corrupt result')
        print(json.dumps([rec.disposition,rec.state,rec.result_sha256]))
        return
    if stop==0:
        os._exit(73)
    j.admit(key,expected_generation=0)
    if stop==1:
        os._exit(74)
    j.start(key)
    if stop==2:
        # Interrupt the real result writer after SQL state change, before context exit.
        def interrupt(frame,event,arg):
            if event=='return' and frame.f_code is Journal._change.__code__:
                os._exit(75)
            return interrupt
        sys.settrace(interrupt)
    j.commit_result(key,result)
    if stop==3:
        os._exit(76)
    j.acknowledge(key,digest(result))
    if stop==4:
        os._exit(77)
    j.retire(key)
    for action,code in [(lambda:j.admit(key,expected_generation=0),'duplicate_delivery'),
                        (lambda:j.commit_result(key,result),'invalid_transition')]:
        try:
            action()
        except JournalRefusal as exc:
            if exc.code!=code:
                raise
        else:
            raise ValueError('duplicate accepted')
    os._exit(78)


if len(sys.argv)>2:
    child(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
else:
    sys.path.insert(0,str(ROOT/'orchestration'))
    from graph_trial import reference, GRAPHS
    from pilot import expected, oracle, require
    start = time.monotonic()
    require(len(rows),24,'coverage')
    for index,row in enumerate(rows):
        scope = bytes.fromhex(row['scope'])
        goal = scope[11:140]
        trace = reference(goal,scope[145:169],GRAPHS[row['name']])
        body = sha256(b'G1'+scope).digest()+trace
        result = expected(goal,oracle(goal)[2][:1])+body+sha256(body).digest()
        require(result.hex(),row['worker'],'independent G1 result')
        for stop,state in enumerate([None,'INTENT','RUNNING','COMMITTED','ACKNOWLEDGED','RETIRED']):
            with tempfile.TemporaryDirectory() as folder:
                for phase in (stop,6,6):
                    if time.monotonic()-start>600:
                        raise TimeoutError()
                    p = subprocess.run([sys.executable,'-I','-B','-W','error',__file__,sys.argv[1],
                                        folder,str(index),str(phase)],capture_output=True,timeout=30)
                    require(p.stderr,b'','diagnostics')
                    require(p.returncode,0 if phase==6 else 73+stop,'exit')
                    if phase==6:
                        disposition = 'VERIFIED_RESULT' if stop>=3 else 'UNRESOLVED' if stop else 'ABSENT'
                        require(json.loads(p.stdout),[disposition,state,digest(result) if stop>=3 else None],'read')
                print(index,stop,p.stdout.decode().strip(),flush=True)
