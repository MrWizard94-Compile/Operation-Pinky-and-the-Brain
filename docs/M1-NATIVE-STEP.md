# M1 native activation repair and shared-edge update probe

Project baseline: dc38efb060c462bda15a08daada74e380cf00a86. Aether pin: a8ce09e46d1bcfec0347fb5538ee69edb408bc80. This is an incremental experimental slice, not M1 completion.

## Observed remote evidence

[Run 48615554700](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48615554700) on the baseline completed with failure: pinned CLI build succeeded, reference job passed all 11 groups, whole_test.ae and storage_test.ae passed, sigmoid_test.ae failed during product compilation with AE-SEED-002, artifact byte 364, control-flow paths disagree about stack or move state. Negative controls were not reached. This is a real product verifier failure, not a numeric mismatch. The previous storage repair is now empirically verified. Checkout Node 20 deprecation warning was not present in the inspected second-run logs; Git initialization hints remain.

## Repair

The pinned MANIFEST.md describes fixed slots for root bindings and nested blocks that revise existing locals. The previous sigmoid declared multiple bindings inside conditional branches. That is a plausible cause of the observed join disagreement, not a verified compiler diagnosis. Split the bounded inner calculation into a weave with all local declarations at the root, retain the saturation guard and nine unchanged integer expectations. No bootstrap compiler, relaxed verifier, modified upstream, or changed acceptance threshold.

## Native update candidate

shared_edge_test.ae adds a reusable scalar step for y=sigmoid(2*x*w), with half-squared loss and a rate-2 single-example update. The repeated edge is accumulated before multiplying by x; the derivative is the same quantized surrogate used by the existing reference. The step computes prediction, gradient and updated parameter; the four cases compare all three against the integer graph reference. It is a specialized scalar probe, not a general Aether graph interpreter or full-batch XOR trainer.

The local reference files were checked against published blob IDs; python -B -W error -m unittest -v passed all 11 groups in 2.301 s on CPython 3.13.5. Using the existing reference_graph.Graph, fixed_experiment.evaluate and gradient, the following exact Whole values were directly obtained (scale 100000000):

| x | w | target | prediction | gradient | updated |
|---:|---:|---:|---:|---:|---:|
| 50000000 | 70000000 | 0 | 66818788 | 14814582 | 40370836 |
| -200000000 | 30000000 | 100000000 | 23147520 | 54686512 | -79373024 |
| 100000000 | 0 | 0 | 50000000 | 25000000 | -50000000 |
| 100000000 | -100000000 | 100000000 | 11920288 | -18495602 | -63008796 |

The same computation was checked independently with integer BigInt arithmetic. All nine original sigmoid expectations were recomputed from the local fixed-point reference and unchanged. The new source has not been compiled locally (no CLI/Rust); CI must establish whether the repair and native step actually pass. The duplicated scalar helpers in these standalone probes are intentional for isolating single-file product compilation; consolidate only after multi-module capability is established.

Next: observe fresh CI, diagnose any failures without weakening checks, then extend native parity to the 13-parameter XOR graph and full-batch updates. Full constitutional adoption, Section 0, workflow record, canonical evolution, native training, checkpoint, SEF, CGP and independent review remain open. No upstream mutation, purchases or deployment.
