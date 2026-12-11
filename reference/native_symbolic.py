"""Real Aether seed compile/run: closed symbolic and Boolean result frames."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import re
import subprocess
import tempfile

from native_memory import child_env
from native_scalar_graph import FOOTER
from reasoning_experiment import horn_cases,cnf_cases,SEEDS
from symbolic_reasoning import (CNF,CNFResult,Horn,HornResult,MAX_REQUEST_BYTES,
                                closure_oracle,cnf_oracle,decode_request,infer,replay,solve,satisfies)

KERNEL=Path(__file__).resolve().parents[1]/"probes/aether/symbolic_constraints.ae"


def encode_horn(p):
    flags=bytes(int(i in p.facts) for i in range(p.n))
    rules=bytes(x for premises,head in p.rules
                for x in (premises[0],premises[1] if len(premises)==2 else 255,head))
    return flags,rules


def encode_cnf(p):
    return bytes(x for clause in p.clauses for x in (
        *[lit if lit>0 else 8-lit for lit in clause], *([0]*(3-len(clause)))))


def source(kind,data,other,n=0,budget=0):
    if type(data) is not bytes or len(data)>195 or type(other) is not bytes or len(other)>195:
        raise ValueError("guest byte envelope")
    if kind=="horn":
        return KERNEL.read_text(encoding="utf-8")+(
            f'\nweave main [] -> Whole:\n  bind flags <- bytes "{data.hex()}"\n'
            f'  bind rules <- bytes "{other.hex()}"\n  yield call horn_run borrow flags borrow rules\n')
    if kind=="cnf" and type(n) is int and type(budget) is int and -1<=n<=9 and -1<=budget<=257:
        return KERNEL.read_text(encoding="utf-8")+(
            f'\nweave main [] -> Whole:\n  bind data <- bytes "{data.hex()}"\n'
            f'  yield call cnf_run borrow data {n} {budget}\n')
    raise ValueError("guest mode/literal envelope")


def execute(cli,directory,label,kind,data,other=b"",n=0,budget=0):
    src=directory/f"{label}.ae"
    artifact=directory/f"{label}.aeth"
    src.write_text(source(kind,data,other,n,budget),encoding="utf-8")
    compiled=subprocess.run([str(cli),"compile",str(src),"--output",str(artifact)],
                            capture_output=True,text=True,timeout=60,env=child_env())
    if compiled.returncode or compiled.stderr:
        raise RuntimeError(f"{label} seed compile failed: {compiled.stdout!r} {compiled.stderr!r}")
    return subprocess.run([str(cli),"run",str(artifact)],capture_output=True,text=True,
                          timeout=60,env=child_env())


def numbers(cells):
    if any(not re.fullmatch(r"-?(0|[1-9][0-9]{0,4})",c) for c in cells):
        raise ValueError("malformed numeric report")
    return list(map(int,cells))


def success_lines(result):
    lines=result.stdout.splitlines()
    if result.returncode or result.stderr or not lines or lines[-1]!=FOOTER+"0" or len(lines)>128:
        raise ValueError(f"native result unavailable: {result.stdout!r} {result.stderr!r}")
    return lines[:-1]


def parse_horn(result,p):
    lines=success_lines(result)
    if lines[:2]!=["horn-v1",str(p.n)] or lines.count("end")!=1:
        raise ValueError("native Horn frame header")
    end=lines.index("end")
    if end<2 or (end-2)%2 or len(lines)!=end+3+p.n:
        raise ValueError("native Horn frame width")
    cells=numbers(lines[2:end])
    evals,passes,*flags=numbers(lines[end+1:])
    if any(f not in (0,1) for f in flags) or not 1<=passes<=p.n+1 or evals!=passes*len(p.rules):
        raise ValueError("native Horn frame counters")
    got=HornResult(tuple(i for i,f in enumerate(flags) if f),
                   tuple(zip(cells[::2],cells[1::2])),evals,passes)
    replay(p,got)
    return got


def parse_cnf(result,p):
    lines=success_lines(result)
    if len(lines)!=4 or lines[0]!="cnf-v1":
        raise ValueError("native CNF frame width")
    status,mask,tested=numbers(lines[1:])
    if status not in (1,2,3) or not 1<=tested<=min(p.budget,1<<p.n):
        raise ValueError("native verdict/tested domain")
    if status==1:
        if not 0<=mask<(1<<p.n) or tested!=mask+1 or not satisfies(p,mask):
            raise ValueError("native witness domain")
    elif mask!=-1 or tested!=min(p.budget,1<<p.n) or (status==2)!=(tested==(1<<p.n)):
        raise ValueError("native exhaustion claim")
    return CNFResult({1:"SAT",2:"UNSAT",3:"UNKNOWN"}[status],mask,tested)


def native_horn(cli,directory,label,p):
    a,b=encode_horn(p)
    return parse_horn(execute(cli,directory,label,"horn",a,b),p)


def native_cnf(cli,directory,label,p):
    return parse_cnf(execute(cli,directory,label,"cnf",encode_cnf(p),n=p.n,budget=p.budget),p)


def horn_fixtures():
    yield "no-facts",Horn(3,(),(((0,),1),((1,),0),((1,2),2)))
    yield "empty-rules",Horn(1,(0,),())
    yield "backwards",Horn(5,(0,),tuple(((i,),i+1) for i in reversed(range(4))))
    yield "conjunction",Horn(4,(0,1),(((0,1),2),((0,2),3)))
    yield "missing-premise",Horn(4,(0,),(((0,1),2),((2,),3)))
    yield "cycle",Horn(4,(0,),(((0,),1),((1,),2),((2,),0),((2,),3),((2,),3),((3,),3)))
    yield "capacity",Horn(32,(0,),tuple(((i,),i+1) for i in reversed(range(31)))+(((0,),0),)*33)
    for seed in SEEDS:
        yield f"generated-{seed}",next(horn_cases(seed))


def cnf_fixtures():
    yield "empty",CNF(1,(),1)
    yield "empty-clause",CNF(2,((),),4)
    yield "contradiction",CNF(2,((1,),(-1,)),4)
    yield "tautology-duplicate",CNF(2,((1,-1,1),),4)
    yield "last-mask",CNF(8,tuple((i,) for i in range(1,9)),256)
    yield "budget",CNF(8,tuple((i,) for i in range(1,9)),32)
    yield "three-literal",CNF(3,((-1,2,3),(-2,),(1,)),8)
    for seed in SEEDS:
        yield f"generated-{seed}",next(cnf_cases(seed))


def experiment(cli,directory):
    hcount=ccount=steps=fields=0
    for label,p in horn_fixtures():
        got=native_horn(cli,directory,f"h-{label}",p)
        if got!=infer(p) or replay(p,got)!=closure_oracle(p):
            raise ValueError(f"Horn differential mismatch {label}: {got!r}")
        hcount+=1
        steps+=len(got.steps)
        fields+=p.n+2*len(got.steps)+2
        print(f"PASS native Horn {label}: {json.dumps(asdict(got),sort_keys=True)}",flush=True)
    for label,p in cnf_fixtures():
        got=native_cnf(cli,directory,f"c-{label}",p)
        if got!=solve(p) or got!=cnf_oracle(p):
            raise ValueError(f"CNF differential mismatch {label}: {got!r}")
        ccount+=1
        fields+=3
        print(f"PASS native CNF {label}: {json.dumps(asdict(got),sort_keys=True)}",flush=True)
    hbad=[
        ("empty",b"",b"",40),("atom-cap",bytes(33),b"",40),
        ("rule-shape",bytes(2),b"\x00\x01",40),("rule-cap",bytes(2),bytes([0,255,1])*65,40),
        ("flag-domain",bytes([0,2]),b"",41),("head",bytes(2),bytes([0,255,2]),42),
        ("premise",bytes(2),bytes([2,255,1]),42),("duplicate",bytes(2),bytes([0,0,1]),42),
        ("reversed",bytes(3),bytes([1,0,2]),42)]
    cbad=[
        ("shape",b"\x01",2,4,50),("cap",bytes([1,0,0])*33,2,4,50),
        ("n-zero",b"",0,1,51),("n-high",b"",9,1,51),
        ("budget-zero",b"",2,0,51),("budget-high",b"",2,257,51),
        ("domain",bytes([3,0,0]),2,4,52),("negative-domain",bytes([11,0,0]),2,4,52),
        ("padding",bytes([0,1,0]),2,4,52),("encoding",bytes([17,0,0]),2,4,52)]
    for label,a,b,status in hbad:
        r=execute(cli,directory,"bad-h-"+label,"horn",a,b)
        if r.returncode or r.stderr or r.stdout.splitlines()!=[FOOTER+str(status)]:
            raise ValueError(f"native Horn rejection {label}: {r.stdout!r} {r.stderr!r}")
        print(f"PASS native Horn reject {label}: {status}",flush=True)
    for label,data,n,budget,status in cbad:
        r=execute(cli,directory,"bad-c-"+label,"cnf",data,n=n,budget=budget)
        if r.returncode or r.stderr or r.stdout.splitlines()!=[FOOTER+str(status)]:
            raise ValueError(f"native CNF rejection {label}: {r.stdout!r} {r.stderr!r}")
        print(f"PASS native CNF reject {label}: {status}",flush=True)
    print(f"PASS M3 native: {hcount} Horn, {ccount} CNF, {steps} proof steps, {fields} exact report fields, {len(hbad)} Horn and {len(cbad)} CNF negatives",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli",required=True,type=Path)
    parser.add_argument("--request",type=Path)
    args=parser.parse_args()
    cli=args.cli.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="pinky-symbolic-") as folder:
        directory=Path(folder)
        if not args.request:
            experiment(cli,directory)
        else:
            with args.request.open("rb") as f:
                p=decode_request(f.read(MAX_REQUEST_BYTES+1))
            result=native_horn(cli,directory,"request",p) if isinstance(p,Horn) else native_cnf(cli,directory,"request",p)
            if isinstance(p,CNF) and result!=cnf_oracle(p):
                raise ValueError("native constraint decision failed independent verification")
            print(json.dumps(asdict(result),sort_keys=True))


if __name__=="__main__":
    main()
