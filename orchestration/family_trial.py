"""O1. Immutable base catalogs and matched bounded search."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import tempfile
import time

from graph_trial import feasible
from pilot import require
from runtime import ROOT, Runtime, build, digest
from seal_build import forge


def clauses(rng,n):
    data = bytearray()
    for _ in range(n):
        group = rng.sample(range(1,6),rng.randint(1,3))
        data.extend(x+8*rng.randrange(2) for x in group)
        data.extend(bytes(3-len(group)))
    return bytes(data)


def catalog(seed):
    rng = random.Random(seed)
    out = []
    for _ in range(16):
        base = clauses(rng,6)
        solutions = [x for x in range(32) if all(any(bool(x & (1 << ((c-1)%8))) == (c<=8)
                                          for c in base[i:i+3] if c) for i in range(0,18,3))]
        pair = bytes([solutions[0],solutions[-1]]) if solutions else bytes([32,32])
        key = bytes(v%2 for v in sha256(base).digest())
        out.append((base,key,pair))
    return tuple(out)


def oracle(arm,rules,pair,valid):
    def score(m):
        return sum(bool(m & 1<<((c-1)%8))==(c<8) for c in rules if c)
    order = list(range(32))
    if arm:
        order.sort(key=lambda m:-score(m))
    if arm>1:
        cue = [int(rules.count(i)>rules.count(i+8)) for i in range(1,6)]
        z = sum(w*x for w,x in zip((3,-3,3,-3),cue))-1
        first = pair[int(arm==3 and 1/(1+math.exp(-z))>=.9)]
        if first!=32:
            order.remove(first)
            order.insert(0,first)
    checked = []
    for m in order[:8]:
        checked.append(m)
        if m in valid:
            return bytes(checked+[m])
    return bytes(checked+[32])


class Study(Runtime):
    entries = ('family',)


def trial(args,out,work):
    build(args.aether,work)
    source = (work/'pilot.ae').read_bytes()+b'\n'+(ROOT/'family.ae').read_bytes()
    forge(work,'pilot',source)
    out['build'] = [digest(source),digest((work/'pilot.aeth').read_bytes())]
    start = time.monotonic_ns()
    banks = {s:catalog(s) for s in ([107] if args.dev else [1049,1051,1061])}
    out['catalog_ns'] = time.monotonic_ns()-start
    out['banks'] = {s:[[x.hex() for x in row] for row in bank] for s,bank in banks.items()}
    combined = banks if args.dev else {**banks,107:catalog(107)}
    require(len({k for bank in combined.values() for _,k,_ in bank}),16*len(combined),'overlap')
    previous = {k for s in [1021,1031,1033] for _,k,_ in catalog(s)}
    require(any(k in previous for bank in banks.values() for _,k,_ in bank),False,'prior overlap')
    for bank in banks.values():
        require(any(pair[0]!=32 for _,_,pair in bank),True,'empty memory')
        for base,_,pair in bank:
            allowed = [x for x in range(32) if feasible(base+base[:6],x)]
            require(list(pair),[allowed[0],allowed[-1]] if allowed else [32,32],'catalog')
    seen = set()
    for seed,bank in banks.items():
        vm = Study(work)
        rng = random.Random(seed+100000)
        for index,(base,key,pair) in enumerate(bank):
            shard = bank[index//4*4:index//4*4+4]
            memory = b''.join(r[1] for r in shard)+b''.join(r[2] for r in shard)
            for repeat in range(4):
                rules = base+clauses(rng,2)
                require(rules in seen,False,'duplicate request')
                seen.add(rules)
                valid = [m for m in range(32) if feasible(rules,m)]
                row = dict(seed=seed,index=index,rules=rules.hex(),valid=valid,arms={})
                out['cases'].append(row)
                for j in range(4):
                    arm = (j+repeat+index)%4
                    result = vm.call('family',bytes([arm])+rules+memory)
                    row['arms'][arm] = [result.hex(),*vm.calls[-1][1:]]
                    require(result,oracle(arm,rules,pair,valid),'order and answer')
                    if time.monotonic()-started>600:
                        raise TimeoutError('wall budget')
        require(len(vm.calls),256,'per-suite launches')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dev',action='store_true')
    parser.add_argument('--aether',type=Path,required=True)
    args = parser.parse_args()
    out = dict(dev=args.dev,cases=[])
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            trial(args,out,Path(tmp))
    except Exception as exc:
        out['failure'] = repr(exc)
        raise
    finally:
        out['seconds'] = time.monotonic()-started
        print(json.dumps(out,separators=(',',':')))
