"""Real M2 → TSAM facts → native Horn/CNF → EP-GRM versioned proof projection."""
from __future__ import annotations

import argparse
import ast
from dataclasses import asdict,replace
import json
from pathlib import Path
import tempfile

from sibling_adapters import Spec,FIXED,admit_specs,check_source,load_epgrm,load_tsam,materialize
from memory_ledger import Ledger,Record
from native_memory import persist_child,retrieve
from native_symbolic import native_cnf,native_horn
from symbolic_reasoning import CNF,Horn,closure_oracle,cnf_oracle,infer,replay,solve

PATTERN=bytes([0,1])*16
RULES=(((0,1),5),((2,3),6),((5,6),7),((4,7),8))
GOOD="import math\nclass Candidate:\n    def accept(self):\n        return True\n"


def ast_fixture_oracle(source):
    """Independent direct AST oracle for the narrowly admitted synthetic family."""
    try:
        tree=ast.parse(source)
    except SyntaxError:
        return dict(parse=False,no_forbidden=True,required_api=False,required_method=False)
    imports=[x.name for node in tree.body if isinstance(node,ast.Import) for x in node.names]
    classes=[x for x in tree.body if isinstance(x,ast.ClassDef)]
    return dict(parse=bool(classes),no_forbidden=not any("subprocess" in x for x in imports),
                required_api=any("math" in x for x in imports),
                required_method=bool(classes) and all(
                    any(isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef)) and stmt.name=="accept"
                        for stmt in node.body) for node in classes))


def admission(hits,cue):
    # Memory is a scoped admission token, not a source of arbitrary logical facts.
    # A partially observed exact match is not an exact full-key association.
    return cue.count(2)==0 and len(hits)==1 and hits[0].distance==0 and hits[0].value==0


def cases():
    base=(Record(1,PATTERN,0),)
    yield "valid",GOOD,base,PATTERN,True
    yield "missing-method",GOOD.replace("def accept","def reject"),base,PATTERN,False
    yield "forbidden-import","import subprocess\n"+GOOD,base,PATTERN,False
    yield "missing-api",GOOD.replace("import math","import json"),base,PATTERN,False
    yield "ambiguous",GOOD,base+(Record(2,PATTERN,0),),PATTERN,False
    yield "partial",GOOD,base,bytes([2])*8+PATTERN[8:],False
    yield "corrupt-cue",GOOD,base,bytes([1])+PATTERN[1:],False
    yield "wrong-scope-value",GOOD,(Record(1,PATTERN,8),),PATTERN,False
    yield "syntax-error","class Candidate\n",base,PATTERN,False
    yield "multi-class-missing-method",GOOD+"class Other:\n    def reject(self):\n        return False\n",base,PATTERN,False


def run_pipeline(epgrm,tsam,directory,cli=None):
    mode="native" if cli is not None else "local-reference"
    rows=[]
    for label,source,initial,cue,expected in cases():
        db=directory/f"{label}.db"
        persist_child(db,initial)
        ledger=Ledger(db)
        restored,head=ledger.snapshot()
        if restored!=initial:
            raise ValueError("separate process persisted memory mismatch")
        if cli is None:
            hits=ledger.recall(cue,2,0)["hits"]
            batches=0
        else:
            hits,batches=retrieve(cli,directory,label+"-memory",restored,cue,2,0)
            if hits!=ledger.recall(cue,2,0)["hits"]:
                raise ValueError("native memory admission parity")
        memory_ok=admission(hits,cue)
        verdicts=check_source(tsam,source)
        if verdicts!=ast_fixture_oracle(source):
            raise ValueError(f"{label}: TSAM independent fixture mismatch {verdicts}")
        # An invalid parse has no meaningful structural inventory. Preserve raw
        # TSAM verdicts but suppress every structural admission in that case.
        admitted={name:verdicts["parse"] and value for name,value in verdicts.items()}
        flags=(memory_ok,*admitted.values())
        if any(type(v) is not bool for v in flags):
            raise ValueError("nonboolean admission")
        p=Horn(9,tuple(i for i,v in enumerate(flags) if v),RULES)
        # Explicit Boolean admission flags (not logical negation of unknown Horn atoms).
        constraints=CNF(5,tuple((i if value else -i,) for i,value in enumerate(flags,1))
                        +tuple((i,) for i in range(1,6)),32)
        h=infer(p) if cli is None else native_horn(cli,directory,label+"-horn",p)
        c=solve(constraints) if cli is None else native_cnf(cli,directory,label+"-cnf",constraints)
        if replay(p,h)!=closure_oracle(p) or h!=infer(p) or c!=cnf_oracle(constraints):
            raise ValueError("independent reasoning mismatch")
        eligible=8 in h.known
        graph=materialize(epgrm,p,h)
        if eligible!=expected or (c.status=="SAT")!=expected or graph["known"]!=list(h.known) or (
                c.status not in ("SAT","UNSAT")):
            raise ValueError(f"pipeline decision mismatch {label}")
        row=dict(case=label,mode=mode,head=head,memory_admitted=memory_ok,
                 memory_hits=[asdict(hit) for hit in hits],memory_batches=batches,
                 tsam=verdicts,tsam_admitted=admitted,horn=asdict(h),cnf=asdict(c),graph=graph,eligible=eligible)
        rows.append(row)
        print(json.dumps(row,sort_keys=True),flush=True)
    # Fail closed before invoking sibling semantics for unknown checks, malformed specs,
    # or forged/incomplete derivations. Actual unsupported upstream default is observed.
    for specs in [(Spec("bad","unknown_kind",""),),(FIXED[0],FIXED[0]),
                  (Spec("bad","required_method","getCapability"),),
                  (Spec("bad","required_api_any",()),)]:
        try:
            check_source(tsam,GOOD,specs)
        except ValueError:
            pass
        else:
            raise ValueError("unsupported constraint was admitted")
    p=Horn(3,(0,),(((0,),1),((1,),2)))
    good=infer(p)
    for fake in [replace(good,steps=((2,1),(1,0))),
                 replace(good,steps=((1,0),),known=(0,1)),
                 replace(good,steps=((1,0),(2,0)))]:
        try:
            materialize(epgrm,p,fake)
        except ValueError:
            pass
        else:
            raise ValueError("forged graph proof was admitted")
    print(f"PASS M3 adapters ({mode}): {len(rows)} persisted-memory decisions, "
          "actual TSAM verdicts and EP-GRM proof versions, 7 adapter negatives",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epgrm",required=True,type=Path)
    parser.add_argument("--tsam",required=True,type=Path)
    parser.add_argument("--cli",type=Path)
    args=parser.parse_args()
    e=load_epgrm(args.epgrm)
    t=load_tsam(args.tsam)
    with tempfile.TemporaryDirectory(prefix="pinky-m3-adapters-") as d:
        run_pipeline(e,t,Path(d),args.cli.resolve(strict=True) if args.cli else None)


if __name__=="__main__":
    main()
