"""Fixed-seed, CPU-only M3 differential experiment. Not a speed superiority claim."""
from collections import Counter
import json
import random
import time

from symbolic_reasoning import CNF,Horn,closure_oracle,cnf_oracle,infer,replay,solve

SEEDS=(11,23,47)
CASES=24


def horn_cases(seed):
    rng=random.Random(seed)
    for i in range(CASES):
        n=rng.randint(4,24)
        facts=tuple(sorted(rng.sample(range(n),rng.randrange(n+1))))
        rules=tuple((tuple(sorted(rng.sample(range(n),rng.randint(1,2)))),rng.randrange(n))
                    for _ in range(rng.randrange(65)))
        yield Horn(n,facts,rules)


def cnf_cases(seed):
    rng=random.Random(seed)
    for i in range(CASES):
        n=rng.randint(4,8)
        target=rng.randrange(1<<n)
        clauses=[]
        for _ in range(rng.randint(1,30)):
            width=rng.randint(1,3)
            literals=tuple(rng.choice((-1,1))*rng.randint(1,n) for _ in range(width))
            if i%4 in (0,3):
                first=abs(literals[0])
                lit=first if target & (1<<(first-1)) else -first
                literals=(lit,*literals[1:])
            clauses.append(literals)
        if i%4==1: # a genuinely contradictory pair
            clauses.extend(((1,),(-1,)))
        budget=(1<<n) if i%4!=3 else rng.randint(1,max(1,(1<<n)//2))
        yield CNF(n,tuple(clauses),budget)


def experiment():
    rows=[]
    for seed in SEEDS:
        start=time.perf_counter()
        derived=evaluations=passes=0
        for p in horn_cases(seed):
            result=infer(p)
            if replay(p,result)!=closure_oracle(p):
                raise ValueError("Horn differential mismatch")
            derived+=len(result.steps)
            evaluations+=result.evaluations
            passes+=result.passes
        statuses=Counter()
        assignments=0
        for p in cnf_cases(seed):
            got=solve(p)
            if got!=cnf_oracle(p):
                raise ValueError("CNF differential mismatch")
            statuses[got.status]+=1
            assignments+=got.tested
        row=dict(seed=seed,horn_cases=CASES,cnf_cases=CASES,exact_parity=2*CASES,
                 derived_atoms=derived,rule_evaluations=evaluations,passes=passes,
                 assignments_tested=assignments,verdicts={k:statuses[k] for k in ("SAT","UNSAT","UNKNOWN")},
                 wall_seconds=round(time.perf_counter()-start,6))
        rows.append(row)
        print(json.dumps(row,sort_keys=True),flush=True)
    if sum(r["exact_parity"] for r in rows)!=144:
        raise AssertionError("missing experiment cases")
    print("PASS M3 empirical: 72 Horn fixed points and 72 CNF decisions, all exact",flush=True)
    return rows


if __name__=="__main__":
    experiment()
