"""M4 preregistered, isolated reproduction and conventional baselines."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time
import types

# Set before importing NumPy in this fresh experiment process.
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[k]="1"
import numpy as np
from baselines import (discrete_q8,coaxial_vectorized,complex_euler,analytic_field,
                       guarded_conventional,field_chirality)

PIN="b96b03358873ed711ebdc4a6c90cd7abecc77f66"
FILES={
    "discrete_cellular_matrix.py":"3f7b9e97a1c72162f30a8e6aa01ceec2590c015e",
    "coaxial_matrix_latch.py":"e90a0a15b9f8d82abb54505d0f6983c34ce3e28a",
    "field_evolution_test.py":"861a09cf7b86bde4ea6bb9e84fd395416541da30",
    "winding_classifier.py":"50256521941d9912935074acb94b7c78baf9adb1",
}
REPEATS=3
TOL=1e-10


def load_pinned(root):
    root=Path(root).resolve(strict=True)
    modules={}
    for name,digest in FILES.items():
        path=root/name
        if path.resolve().parent!=root:
            raise ValueError("unexpected module destination")
        with path.open("rb") as f:
            raw=f.read(100001)
        if len(raw)>100000 or hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=digest:
            raise ValueError(f"pinned source mismatch: {name}")
        module=types.ModuleType("pinky_thce_"+path.stem)
        module.__file__=str(path)
        sys.modules[module.__name__]=module
        # Execute exact inspected source, not main entrypoint or candidate data.
        exec(compile(raw,str(path),"exec"),module.__dict__)
        modules[path.stem]=module
    return modules


def timed(fn,*args):
    t=time.perf_counter_ns()
    value=fn(*args)
    return value,(time.perf_counter_ns()-t)/1e6


def finite_array(x,shape):
    if not isinstance(x,np.ndarray) or x.shape!=shape or x.dtype!=np.complex128 or not np.all(np.isfinite(x)):
        raise ValueError("upstream returned invalid shape/dtype/nonfinite array")
    return x


def diff(a,b):
    return float(np.max(np.abs(a-b)))


def fingerprint(a):
    return hashlib.sha256(a.astype("<c16",copy=False).tobytes(order="C")).hexdigest()


def matrix_stats(a):
    eye=np.eye(2,dtype=np.complex128)
    return dict(unitarity_residual=float(np.max(np.abs(a@a.conj().transpose(0,2,1)-eye))),
                determinant_residual=float(np.max(np.abs(np.linalg.det(a)-1))),
                state_bytes=a.nbytes,sha256=fingerprint(a))


def emit(row):
    print(json.dumps(row,sort_keys=True,allow_nan=False),flush=True)


def matrix_experiment(modules,kind):
    discrete=kind=="discrete"
    upstream=(modules["discrete_cellular_matrix"].run_discrete_cellular_automaton if discrete
              else modules["coaxial_matrix_latch"].run_coaxial_matrix_latch)
    baseline=discrete_q8 if discrete else coaxial_vectorized
    rows=[]
    anchors={}
    for sequence in (0,1):
        for repeat in range(REPEATS):
            got,t=timed(upstream,sequence)
            expected,b=timed(baseline,sequence)
            compact=None
            if discrete:
                expected,compact=expected
            finite_array(got,(1024,2,2));finite_array(expected,(1024,2,2))
            error=diff(got,expected)
            parity=bool(np.array_equal(got,expected) if discrete else np.allclose(got,expected,rtol=TOL,atol=TOL))
            if repeat==0:
                anchors[sequence]=got.copy()
            repeat_error=diff(got,anchors[sequence])
            row=dict(kind=kind,sequence=sequence,repeat=repeat,upstream_ms=t,baseline_ms=b,
                     parity=parity,max_abs_error=error,repeat_error=repeat_error,
                     matrix_output_bytes=expected.nbytes,compact_state_bytes=compact,**matrix_stats(got))
            if not discrete:
                row["direct_input_prediction"]=sequence
            emit(row);rows.append(row)
    divergence=float(np.sum(np.abs(anchors[0]-anchors[1])))
    summary=dict(kind=kind+"-summary",cases=len(rows),parity=sum(r["parity"] for r in rows),
                 worst_error=max(r["max_abs_error"] for r in rows),
                 worst_repeat_error=max(r["repeat_error"] for r in rows),
                 order_divergence_l1=divergence,order_separation=divergence>1,
                 median_upstream_ms=statistics.median(r["upstream_ms"] for r in rows),
                 median_baseline_ms=statistics.median(r["baseline_ms"] for r in rows),
                 max_unitarity_residual=max(r["unitarity_residual"] for r in rows),
                 max_determinant_residual=max(r["determinant_residual"] for r in rows))
    if not discrete:
        # Input-label baseline: this observes the supplied sequence, not the field.
        summary["direct_input_correct"]=sum(r["direct_input_prediction"]==r["sequence"] for r in rows)
    if discrete:
        summary["same_cell_injections"]=sum((step*8)%1024==(1023-step*8)%1024 for step in range(50))
    emit(summary)
    if summary["parity"]!=len(rows) or summary["worst_repeat_error"]>TOL:
        raise ValueError(f"{kind}: matched parity or repeatability failed; scientific observation emitted")
    return rows,summary


def admitted_winding(clf,psi,center,radius,direction,n_points):
    conventional,b=timed(guarded_conventional,psi,center,radius,direction,n_points)
    def read():
        return clf.classify_field(psi,center,radius,direction,n_points=n_points)
    got,t=timed(read)
    if not math.isfinite(float(got.raw_winding)):
        raise ValueError("nonfinite upstream winding")
    return got,conventional,t,b


def comparable_history_measurement(first_digest,second_digest,first_direction,second_direction):
    """Necessary, not sufficient conditions for evidence of different histories."""
    return first_digest!=second_digest and first_direction==second_direction


def winding_experiment(modules):
    m=modules["winding_classifier"]
    clf=m.WindingClassifier()
    classes={-2:"DOUBLE_NEG",-1:"UNIT_NEG",0:"VACUUM",1:"UNIT_POS",2:"DOUBLE_POS"}
    rows=[]
    for width in (64,128):
        for seed in (11,23,47):
            for charge in (-2,-1,0,1,2):
                psi,center,radius=analytic_field(width,charge,seed)
                for direction in ("CW","CCW"):
                    got,conventional,t,b=admitted_winding(clf,psi,center,radius,direction,64)
                    expected=charge if direction=="CCW" else -charge
                    error=abs(float(got.raw_winding)-conventional["winding"])
                    parity=error<=1e-9 and abs(float(got.raw_winding)-expected)<=1e-9 and got.logic_state.name==classes[expected]
                    row=dict(kind="winding",width=width,seed=seed,charge=charge,direction=direction,
                             expected=expected,actual=float(got.raw_winding),logic_state=got.logic_state.name,
                             conventional=conventional,parity=bool(parity),max_abs_error=error,
                             upstream_ms=t,baseline_ms=b)
                    emit(row);rows.append(row)
    psi,center,radius=analytic_field(64,1,11,noise=False)
    cw=clf.classify_field(psi,center,radius,"CW",n_points=64)
    ccw=clf.classify_field(psi,center,radius,"CCW",n_points=64)
    again=clf.classify_field(psi,center,radius,"CCW",n_points=64)
    raw=m.WindingPairAnalyzer(clf).analyze(float(cw.raw_winding),float(ccw.raw_winding),0.000119,0.0,"control")
    orient=dict(kind="orientation-control",same_static_field=True,field_sha256=fingerprint(psi),
                cw=float(cw.raw_winding),ccw=float(ccw.raw_winding),
                same_orientation_delta=abs(float(ccw.raw_winding)-float(again.raw_winding)),
                raw_pair_path_dependent=bool(raw.is_path_dependent),raw_pair_ratio=float(raw.ratio),
                admitted_history_dependence=comparable_history_measurement(fingerprint(psi),fingerprint(psi),"CW","CCW"),
                raw_verdict=raw.verdict_text)
    emit(orient)
    zeros=np.zeros((64,64),dtype=np.complex128)
    raw_zero=clf.classify_field(zeros,center,radius,"CCW",n_points=64)
    high,c,r=analytic_field(64,16,11,noise=False)
    bad=psi.copy();bad[0,0]=np.nan
    negatives=[("zero-amplitude",zeros,center,radius,"CCW",64),
               ("nonfinite",bad,center,radius,"CCW",64),
               ("out-of-bounds",psi,center,40,"CCW",64),
               ("invalid-direction",psi,center,radius,"other",64),
               ("undersampled",psi,center,radius,"CCW",16),
               ("too-many-samples",psi,center,radius,"CCW",257),
               ("near-aliased-phase",high,c,r,"CCW",32)]
    refused=[]
    for name,a,p,q,d,n in negatives:
        try:
            admitted_winding(clf,a,p,q,d,n)
        except ValueError as exc:
            row=dict(kind="winding-negative",case=name,refused=True,reason=str(exc))
            if name=="zero-amplitude":
                row.update(raw_upstream_class=raw_zero.logic_state.name,raw_upstream_winding=float(raw_zero.raw_winding))
            emit(row);refused.append(row)
        else:
            raise ValueError(f"guard admitted {name}")
    summary=dict(kind="winding-summary",cases=len(rows),parity=sum(r["parity"] for r in rows),
                 max_abs_error=max(r["max_abs_error"] for r in rows),negatives=len(refused),
                 median_upstream_ms=statistics.median(r["upstream_ms"] for r in rows),
                 median_baseline_guarded_ms=statistics.median(r["baseline_ms"] for r in rows))
    emit(summary)
    if summary["cases"]!=60 or summary["parity"]!=60 or orient["same_orientation_delta"]>1e-9:
        raise ValueError("analytic winding parity/control failed")
    return rows,summary,orient,refused


def field_experiment(modules):
    upstream=modules["field_evolution_test"].simulate_vortex_trajectory
    rows=[]; pairs=[]
    for omega in (0.0,2.5,15.0):
        anchors={}
        for chirality in (-1,1):
            for repeat in range(REPEATS):
                got,t=timed(upstream,omega,chirality)
                expected,b=timed(complex_euler,omega,chirality)
                u,d=got; eu,ed=expected
                for a in (u,d,eu,ed):
                    finite_array(a,(2048,))
                parity=bool(np.allclose(u,eu,rtol=TOL,atol=TOL) and np.allclose(d,ed,rtol=TOL,atol=TOL))
                if repeat==0:
                    anchors[chirality]=(u.copy(),d.copy())
                au,ad=anchors[chirality]
                r=dict(kind="field",omega=omega,chirality=chirality,repeat=repeat,upstream_ms=t,baseline_ms=b,
                       max_abs_error=max(diff(u,eu),diff(d,ed)),parity=parity,
                       repeat_error=max(diff(u,au),diff(d,ad)),
                       mass=float(np.sum(np.abs(u)**2+np.abs(d)**2)),output_bytes=u.nbytes+d.nbytes,
                       u_sha256=fingerprint(u),d_sha256=fingerprint(d),**field_chirality(u,d))
                r.update(winding_correct=r["winding_prediction"]==chirality,
                         centroid_correct=r["centroid_prediction"]==chirality,
                         direct_input_prediction=chirality)
                emit(r);rows.append(r)
        a,b=anchors[-1];c,d=anchors[1]
        pair=dict(kind="field-pair",omega=omega,u_l2=float(np.linalg.norm(a-c)),d_l2=float(np.linalg.norm(b-d)))
        emit(pair);pairs.append(pair)
    summary=dict(kind="field-summary",cases=len(rows),parity=sum(r["parity"] for r in rows),
                 worst_error=max(r["max_abs_error"] for r in rows),worst_repeat_error=max(r["repeat_error"] for r in rows),
                 worst_mass_error=max(abs(r["mass"]-100) for r in rows),
                 winding_correct=sum(r["winding_correct"] for r in rows),
                 winding_abstained=sum(r["winding_prediction"]==0 for r in rows),
                 centroid_correct=sum(r["centroid_correct"] for r in rows),
                 centroid_abstained=sum(r["centroid_prediction"]==0 for r in rows),
                 direct_input_correct=sum(r["direct_input_prediction"]==r["chirality"] for r in rows),
                 median_upstream_ms=statistics.median(r["upstream_ms"] for r in rows),
                 median_baseline_ms=statistics.median(r["baseline_ms"] for r in rows))
    emit(summary)
    if summary["cases"]!=18 or summary["parity"]!=18 or summary["worst_repeat_error"]>TOL or summary["worst_mass_error"]>TOL:
        raise ValueError("continuous field parity/repeat/mass failed")
    return rows,summary,pairs


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thce",required=True,type=Path)
    args=parser.parse_args()
    if np.__version__!="2.3.5" or sys.version_info[:2]!=(3,12):
        raise ValueError("expected CPython 3.12 and NumPy 2.3.5")
    np.seterr(divide="raise",over="raise",invalid="raise",under="ignore")
    emit(dict(kind="environment",pin=PIN,python=sys.version.split()[0],numpy=np.__version__,
              thread_limits={k:os.environ[k] for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}))
    modules=load_pinned(args.thce)
    matrix_experiment(modules,"discrete")
    matrix_experiment(modules,"coaxial")
    winding_experiment(modules)
    field_experiment(modules)
    print("PASS M4 experiment: all actual upstream executions, matched baselines and controls; scientific verdicts separate",flush=True)


if __name__=="__main__":
    main()
