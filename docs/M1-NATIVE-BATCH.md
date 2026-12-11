# M1 native full-network batch parity candidate

Baseline: d262e4a67a4e3a8741c653a448f442565f67c9a1; Aether pin: a8ce09e46d1bcfec0347fb5538ee69edb408bc80; Constitution accepted main observed: 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (v7.18.0).

## Accepted predecessor

[Run 48616576940](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48616576940) succeeded on the baseline. Four product VM positive probes passed, including nine sigmoid expectations and the shared-edge prediction/gradient/update cases. All three negative controls executed: nonzero guest result rejected, runtime Whole sum overflow rejected, decimal source form rejected. Reference suite: 11 passed. This is native scalar learning evidence, not native full-network acceptance.

## New experimental slice

Aether source xor_batch_test.ae defines the fixed 2–3–1 architecture with 13 trainable parameters. It computes all four forward predictions and all thirteen per-example surrogate gradients for each of the existing three initialization seeds. It aggregates gradients and updates the complete parameter record using the unchanged half-squared loss and learning rate 2, divided by four examples. Exact comparisons: 3 × (4 × 14 + 13) = 207. No threshold relaxation, native host callback or bootstrap path. Seeded initial vectors were obtained locally from Python random.Random with the original sorted parameter order; fixture results were independently computed using BigInt arithmetic and explicit network equations. The new Python regression test checks fixture values and corresponding embedded expectations against the previously committed generic graph oracle on CI. This is fixed-topology Aether code, not a general graph interpreter. No sustained training loop, native PRNG, resource benchmark or UI is claimed.

Before VM acceptance, require all five positive probes and all previous negative controls to pass in the pinned default product path, and all reference tests to pass. Local Aether/Rust absent; the new source and reference test are not locally run. A failed compiler or verifier gate is a finding, not license to lower the bar. Record actual CI results independently of this candidate document. Next: sustained bounded training across the same three seeds, exact trajectory checkpoints, then checkpoint restoration and integrations.

Full constitutional adoption, byte-exact source verification, Section 0, workflow record, canonical evolution and independent review remain open. No upstream mutation or purchases.
