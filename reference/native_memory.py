"""Seed-compiled Aether associative retrieval over verified persisted rows."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from memory_ledger import DIMENSION, Hit, Ledger, Record, bits, validate_query
from memory_experiment import corpus, oracle
from native_scalar_graph import FOOTER

KERNEL = Path(__file__).resolve().parents[1] / "probes/aether/associative_memory.ae"
BATCH = 64


def child_env():
    # Aether and Python are invoked with absolute paths; no inherited credentials.
    env = {k: os.environ[k] for k in ("SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR")
           if k in os.environ}
    env.update(LANG="C", LC_ALL="C", PYTHONUTF8="1")
    return env


def source(keys,cue,k,limit):
    if type(keys) is not bytes or len(keys)>DIMENSION*(BATCH+1) or type(cue) is not bytes or len(cue)>DIMENSION+1:
        raise ValueError("guest fixture envelope")
    if any(type(v) is not int or not -64<=v<=64 for v in (k,limit)):
        raise ValueError("guest literal envelope")
    return KERNEL.read_text(encoding="utf-8")+(
        f'\nweave main [] -> Whole:\n  bind keys <- bytes "{keys.hex()}"\n'
        f'  bind cue <- bytes "{cue.hex()}"\n'
        f'  yield call rank_memory borrow keys borrow cue {k} {limit}\n')


def run_guest(cli,directory,label,keys,cue,k,limit):
    src=directory/f"{label}.ae"
    artifact=directory/f"{label}.aeth"
    src.write_text(source(keys,cue,k,limit),encoding="utf-8")
    compiled=subprocess.run([str(cli),"compile",str(src),"--output",str(artifact)],
                            capture_output=True,text=True,timeout=60,env=child_env())
    if compiled.returncode or compiled.stderr:
        raise RuntimeError(f"{label}: seed compile failed {compiled.stderr!r} {compiled.stdout!r}")
    return subprocess.run([str(cli),"run",str(artifact)],capture_output=True,text=True,
                          timeout=60,env=child_env())


def parse(result,records,k,limit):
    rows=result.stdout.splitlines()
    if result.returncode or result.stderr or len(rows)<3 or rows[:2]!=["memory-v1",str(len(records))] or rows[-1]!=FOOTER+"0":
        raise ValueError(f"native retrieval failed: {result.stdout!r} {result.stderr!r}")
    cells=rows[2:-1]
    if len(cells)%2 or len(cells)>2*k or any(not re.fullmatch(r"0|[1-9][0-9]?",c) for c in cells):
        raise ValueError("malformed native rank report")
    hits=[]
    seen=set()
    for index,dist in zip(map(int,cells[::2]),map(int,cells[1::2])):
        if not 0<=index<len(records) or not 0<=dist<=limit or index in seen:
            raise ValueError("native result outside admitted rows")
        seen.add(index)
        record=records[index]
        hits.append(Hit(dist,record.id,record.value))
    if hits != sorted(hits):
        raise ValueError("native results out of stable order")
    return hits


def retrieve(cli,directory,label,records,cue,k,limit,*,observe=None):
    validate_query(cue,k,limit)
    # At most four ranked candidates retained across batches. No host scoring.
    best=[]
    batches=0
    for offset in range(0,max(len(records),1),BATCH):
        batch=records[offset:offset+BATCH]
        result=run_guest(cli,directory,f"{label}-{offset}",b"".join(r.key for r in batch),cue,k,limit)
        hits=parse(result,batch,k,limit)
        if observe is not None:
            observe(batch,hits)
        best=sorted(best+hits)[:k]
        batches+=1
    return best,batches


def persist_child(db, records):
    payload=json.dumps([(r.key.hex(),r.value) for r in records])
    code=("import json,sys; from memory_ledger import Ledger; "
          "ledger=Ledger(sys.argv[1]); ledger.create(); "
          "ledger.remember_many((bytes.fromhex(k),v) for k,v in json.load(sys.stdin))")
    result=subprocess.run([sys.executable,"-B","-W","error","-c",code,str(db)],input=payload,
                          capture_output=True,text=True,timeout=15,env=child_env(),
                          cwd=KERNEL.parents[2]/"reference")
    if result.returncode or result.stderr:
        raise RuntimeError(f"separate durable writer failed: {result.stderr!r}")


def experiment(cli,directory):
    zero=bytes(DIMENSION)
    ones=bytes([1])*DIMENSION
    tie=(Record(1,zero,-7),Record(2,zero,9),Record(3,ones,3))
    records,cues=corpus(47,130)
    cases=[("empty",(),zero,4,0),("ties",tie,zero,4,0),
           ("threshold",tie,bytes([1,0])*16,4,0),
           ("boundary",records[:64],cues[63],4,6),
           ("multi-a",records,cues[0],4,6),
           ("multi-b",records,cues[64],4,6),
           ("multi-c",records,cues[129],4,6)]
    queries=batches=fields=0
    for label,original,cue,k,limit in cases:
        db=directory/f"{label}.db"
        if original:
            persist_child(db,original)
        else:
            Ledger(db).create()
        restored,head=Ledger(db).snapshot()
        if restored!=original:
            raise ValueError("cross-process restoration mismatch")
        def verify_batch(batch,hits):
            if hits!=oracle(batch,cue,k,limit):
                raise ValueError(f'{label}: per-batch native parity failed')
        actual,n=retrieve(cli,directory,label,restored,cue,k,limit,observe=verify_batch)
        want=oracle(original,cue,k,limit)
        # Full top-k global parity includes actual restored payloads.
        if actual!=want:
            raise ValueError(f"{label}: native rank mismatch {actual!r} != {want!r}")
        queries+=1
        batches+=n
        fields+=3*len(actual)
        print(f"PASS native {label}: rows={len(restored)} batches={n} hits={actual} head={head}",flush=True)
    bad=[
        ("shape",zero[:-1],zero,1,0,30),
        ("row-over-cap",zero*65,zero,1,0,30),
        ("short-cue",zero,zero[:-1],1,0,31),
        ("long-cue",zero,zero+b"\0",1,0,31),
        ("cue-symbol",zero,bytes([3])+zero[1:],1,0,31),
        ("all-erased",zero,bytes([2])*32,1,0,31),
        ("k-zero",zero,zero,0,0,32),
        ("k-high",zero,zero,5,0,32),
        ("limit-negative",zero,zero,1,-1,32),
        ("limit-high",zero,zero,1,33,32),
        ("key-symbol",bytes([2])+zero[1:],zero,1,0,33),
    ]
    for label,keys,cue,k,limit,status in bad:
        r=run_guest(cli,directory,label,keys,cue,k,limit)
        if r.returncode or r.stderr or r.stdout.splitlines()!=[FOOTER+str(status)]:
            raise ValueError(f"{label}: native negative failed: {r.stdout!r} {r.stderr!r}")
        print(f"PASS native reject {label}: status={status}",flush=True)
    print(f"PASS M2 native: {queries} persisted query fixtures, {batches} real batches, {fields} exact result fields, {len(bad)} negative cases",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli",type=Path,required=True)
    parser.add_argument("--database",type=Path)
    parser.add_argument("--cue")
    parser.add_argument("--k",type=int,default=1)
    parser.add_argument("--max-errors",type=int,default=0)
    args=parser.parse_args()
    if (args.database is None)!=(args.cue is None):
        parser.error("--database and --cue must be supplied together")
    cli=args.cli.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="pinky-native-memory-") as directory:
        if args.database is None:
            experiment(cli,Path(directory))
        else:
            cue=bits(args.cue,erased=True)
            known=validate_query(cue,args.k,args.max_errors)
            records,head=Ledger(args.database).snapshot()
            hits,batches=retrieve(cli,Path(directory),"recall",records,cue,args.k,args.max_errors)
            print(json.dumps(dict(hits=[vars(h) for h in hits],batches=batches,
                           compared=len(records),audited=len(records),known=known,
                           head=head),sort_keys=True))


if __name__=="__main__":
    main()
