"""Closed adapters for exact-pinned EP-GRM Tier2 and TSAM source primitives."""
from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import dataclass
import hashlib
import importlib
import io
import json
from pathlib import Path
import re
import sys
import types

# Raw Git SHA-1 blob identities from the exact commits in the M3 contract.
EPGRM_FILES={"impl/tier2_reference_skeleton.py":"5de575b5583e1b1fc9dbe7046f86722fd952a267"}
TSAM_FILES={
    "src/tsam/__init__.py":"575cd992572dc45d07a55e2ce67e92702ab6a96e",
    "src/tsam/constraint_graph.py":"483fd54e4ab695cdac74de62ffd2dc1793602610",
    "src/tsam/cognitive_state.py":"1fe94d5f1088c8064b4f2884a5ad39fcdf3df7bd",
    "src/tsam/report_types.py":"562e9472e200b56fb821e8b6a3ecfadb519b3250",
}

# This module is invoked from the trusted repository integration harness.
REF=Path(__file__).resolve().parents[2]/"reference"
sys.path.insert(0,str(REF))
from symbolic_reasoning import Horn,HornResult,replay


def read_pinned(root,name,want):
    """Return the bytes of one pinned file, or raise if it is missing, redirected or changed."""
    path=root/name
    if not path.is_file() or path.resolve().parent!=path.parent.resolve():
        raise ValueError(f"missing or redirected pinned file: {name}")
    with path.open("rb") as f:
        raw=f.read(100001)
    if len(raw)>100000 or hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:
        raise ValueError(f"pinned source integrity mismatch: {name}")
    return raw


def verify_files(root,files):
    root=Path(root).resolve(strict=True)
    for name,want in files.items():
        read_pinned(root,name,want)
    return root


def load_epgrm(root):
    root=Path(root).resolve(strict=True)
    (name,want),=EPGRM_FILES.items()
    path=root/name
    # Execute the same bytes that passed the integrity check; a second read could differ.
    raw=read_pinned(root,name,want)
    module=types.ModuleType("pinky_verified_epgrm_tier2")
    # Avoid ambient import paths and stale bytecode. Execute only this pinned source,
    # never an input program supplied to a constraint.
    with redirect_stdout(io.StringIO()) as output:
        exec(compile(raw,str(path),"exec"),module.__dict__)
    if output.getvalue().strip()!="Tier 2 skeleton expanded with simulator. Ready for validation runs.":
        raise ValueError("unexpected pinned EP-GRM initialization")
    return module


def load_tsam(root):
    root=verify_files(root,TSAM_FILES)
    if any(name=="tsam" or name.startswith("tsam.") for name in sys.modules):
        raise ValueError("TSAM must be loaded once from a fresh process")
    sys.path.insert(0,str(root/"src"))
    try:
        cg=importlib.import_module("tsam.constraint_graph")
        cs=importlib.import_module("tsam.cognitive_state")
        for name in TSAM_FILES:
            module_name=name[4:-3].replace("/",".").replace(".__init__","")
            module=sys.modules.get(module_name)
            if module is None or Path(module.__file__).resolve()!=(root/name).resolve():
                raise ValueError(f"unexpected TSAM import provenance: {module_name}")
        return cg,cs
    finally:
        sys.path.pop(0)


@dataclass(frozen=True)
class Spec:
    ident: str
    kind: str
    param: str|tuple[str,...]


FIXED=(
    Spec("parse","must_parse",""),
    Spec("no_forbidden","forbidden_api_set",("subprocess",)),
    Spec("required_api","required_api_any",("math",)),
    Spec("required_method","required_method","accept"),
)


def admit_specs(specs):
    if type(specs) is not tuple or not 1<=len(specs)<=8:
        raise ValueError("constraint inventory")
    ids=set()
    for s in specs:
        if type(s) is not Spec or type(s.ident) is not str or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}",s.ident) or s.ident in ids:
            raise ValueError("constraint identity")
        ids.add(s.ident)
        if s.kind=="must_parse":
            if s.param!="":
                raise ValueError("must_parse parameter")
        elif s.kind in ("forbidden_api_set","required_api_any"):
            if type(s.param) is not tuple or not 1<=len(s.param)<=8 or any(
                    type(v) is not str or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{0,63}",v) for v in s.param):
                raise ValueError("API constraint parameter")
        elif s.kind=="required_method":
            if s.param!="accept":
                raise ValueError("method constraint outside admitted family")
        else:
            # Upstream defaults unknown check kinds to a passing result.
            raise ValueError("unsupported constraint kind")
    return specs


def check_source(tsam,source,specs=FIXED):
    specs=admit_specs(specs)
    if type(source) is not str or len(source.encode("utf-8"))>4096:
        raise ValueError("source byte envelope")
    cg,cs=tsam
    graph=cg.ProgramGraph.from_python_source(source)
    constraints=cg.ConstraintGraph()
    for s in specs:
        param=json.dumps(s.param) if type(s.param) is tuple else s.param
        constraints.add(cg.Constraint(constraint_id=s.ident,description=s.kind,
                                       priority=cs.ConstraintPriority.HARD,
                                       check_kind=s.kind,check_param=param))
    results=cg.check_all_constraints(graph,constraints)
    if [r.constraint_id for r in results]!=[s.ident for s in specs] or any(
            r.priority!=cs.ConstraintPriority.HARD or type(r.satisfied) is not bool for r in results):
        raise ValueError("unexpected TSAM report")
    return {r.constraint_id:r.satisfied for r in results}


def materialize(epgrm,problem: Horn,result: HornResult):
    # Fail before materializing any graph if proof is forged or incomplete.
    replay(problem,result)
    graph=epgrm.Tier2VersionedGraph()
    for i in range(problem.n):
        graph.create_node("atom",{"known":i in problem.facts,
                              "origin":"seed" if i in problem.facts else "unproven"},
                              node_id=f"a{i}")
    expected_edges={}
    peak=0
    for head,ordinal in result.steps:
        premises,expected=problem.rules[ordinal]
        target=f"a{head}"
        if head!=expected or graph.heads[target]!=0 or graph.get_current_attrs(target)["known"]:
            raise ValueError("graph rewrite target mismatch")
        before=graph.get_current_attrs(target)
        focus=epgrm.Tier2FocusSet(max_size=3)
        for atom in (*premises,head):
            if not focus.add(f"a{atom}"):
                raise ValueError("focus capacity")
        peak=max(peak,len(focus))
        if not all(graph.get_current_attrs(f"a{a}")["known"] for a in premises):
            raise ValueError("graph premise not established")
        attrs={"known":True,"origin":"rule","ordinal":ordinal,"premises":list(premises)}
        def apply(g,match):
            if g is not graph or match!=target:
                raise ValueError("rewrite target mismatch")
            return {target},{target:attrs}
        changed,updates=epgrm.tier2_apply_rewrite(graph,target,apply)
        if changed!={target} or updates!={target:attrs} or graph.heads[target]!=1 or (
                graph.versions[target][0]["attrs"]!=before or
                graph.versions[target][1]["attrs"]!=attrs or graph.get_current_attrs(target)!=attrs):
            raise ValueError("EP-GRM version/history mismatch")
        for a in premises:
            label=f"rule:{ordinal}"
            graph.add_edge(f"a{a}",target,label)
            expected_edges[(f"a{a}",target)]=label
    known=tuple(i for i in range(problem.n) if graph.get_current_attrs(f"a{i}")["known"])
    if known!=result.known or graph.edges!=expected_edges or peak>3:
        raise ValueError("EP-GRM proof projection mismatch")
    return dict(known=list(known),versions=[graph.heads[f"a{i}"] for i in range(problem.n)],
                proof_edges=len(graph.edges),focus_peak=peak,rewrites=len(result.steps))
