# M1 reference XOR and pinned Aether capability probes

Baseline project: 0e87cc2b8fbd195658816996b5007f657b794d89. Aether source selected: [a8ce09e46d1bcfec0347fb5538ee69edb408bc80](https://github.com/MrWizard94-Compile/Aether/tree/a8ce09e46d1bcfec0347fb5538ee69edb408bc80). Constitution accepted main observed: 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (v7.18.0).

## Verified local reference experiment

The local reference source and its existing tests matched the published Git blob IDs. Before running the new experiment the criteria were written to xor-preregister.txt; this is a local pre-run record, not an externally timestamped preregistration. Run from reference: `python -B -W error -m unittest -v` and `python -B -W error xor_experiment.py`. CPython 3.13.5. All eight test groups passed, including one complete update checked against central differences for every trainable parameter, and all three seeds met the four prediction thresholds. The loss is mean half-squared error, full-batch rate 2, not cross-entropy. The committed result JSON is the observed local run; traced Python allocation peak 20,278 bytes is not process RSS or target hardware memory. Timing includes tracemalloc. No comparison to another architecture, generalization claim, hardware claim or Aether-native training claim.

## Aether feasibility

The pinned MANIFEST documents Whole, Truth, Text and Bytes, checked signed 64-bit Whole arithmetic, bounded buffers, primitive records and resource ownership. It does not establish floating-point, exp or a tensor/autodiff runtime. The proposed test inputs follow the pinned examples/control-flow.ae, arena-buffer.ae, records.ae, comptime.ae, stdlib/whole.ae and CLI test contract. Fixed point is an exploratory candidate, not an approved production numeric contract. The positive probes test signed multiplication, scale-1000 integer division, quotient semantics, bounded loops, record fields and arena buffer round-trip. Negative controls exercise guest nonzero test rejection, runtime overflow and decimal source rejection. Negative exit alone does not establish the diagnostic cause; inspect actual logs. A decimal rejection tests that literal form only, not all possible future numeric extensions.

Local environment: no Aether CLI, cargo or rustc found; direct Git clone fails due DNS. GitHub source connector provides source access but not executable tooling. The workflow builds the pinned source, runs the default product compiler/VM without grants and performs bounded checks. It has not been executed locally. Remote job results must be observed before claiming these probes pass; a queued or absent run is OPEN. Do not use a bootstrap or Python VM result as proof of the product path. A failed positive probe may be a source-form or compiler problem; diagnose against the exact pin before deciding language capability.

## Next bounded slice

Obtain actual product VM evidence. Compare fixed-point sigmoid/gradient approximation against the floating reference, including quantization error, checked overflow and convergence under the existing XOR thresholds. If insufficient, report the needed Aether numeric capability and obtain a production approach decision. Do not change acceptance thresholds to accommodate the candidate. Checkpoint restoration, SEF, CGP, independent acceptance and full M1 remain open.

## Governance / evidence limits

The canonical source and project baseline were inspected via connector; byte-exact full Constitution load, complete adoption, full Section 0, machine-checkable workflow record and canonical evolution were not completed. No claim of complete constitutional workflow. No upstream project was modified. No releases, deployment or purchases. Scope: additive reference experiment and executable probe candidate. Source verification: eight local tests; VM verification pending; publication requires observing remote ref and blob equality. No production representation selected. Independent reviewer and intended hardware evidence remain open.
