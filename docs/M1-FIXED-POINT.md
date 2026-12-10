# M1 fixed-point feasibility and first real VM evidence

Baseline: 8dcc3c42ce542b607b06e2b9520f749637544f29. Aether pin unchanged: a8ce09e46d1bcfec0347fb5538ee69edb408bc80. Constitution main observed unchanged: 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (7.18.0).

## First remote run

[Run 48613880795](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48613880795): reference job PASS; Aether job FAIL. Pinned Aether CLI 0.37.0 built successfully; whole_test.ae passed on product VM. storage_test.ae rejected AE-SEED-013: truth-condition choose branch cannot yield. Subsequent negative controls did not execute. The checkout action emitted Node 20 deprecation warning. Corrected storage probe by moving comparison to a helper with root yield; unchanged expected result and resource failure paths. Pinned checkout v5.0.1 at its observed tag commit. The new probe and workflow require real rerun; no claim that the repaired checks passed yet.

## Exploratory fixed-point experiment

Local pre-run criteria in reference/fixed-preregister.txt; not externally timestamped. Checked signed 64-bit integer intermediates, division truncating toward zero, S=100,000,000. For |z|<16, approximate exp(-|z|) with eight Taylor terms after range reduction by 32, followed by five squarings. Saturate outside that interval. This is a bounded approximation, not a general-purpose exp. Use sigmoid derivative y(1-y) as a surrogate for the quantized function. Initialization comes from the existing seeded Python reference and is truncated at scale S; this does not establish native PRNG parity.

Observed maximum sigmoid error 1.3791934977414044e-7 on 3,201 sampled points (tolerance 1e-5). Monotone on sampled grid. All three seeds pass unchanged XOR thresholds; epochs 1917, 1709, 1435, exactly matching floating reference. These are not claims of exact gradient or bit-equivalent floating outputs. Raw integers in reference/fixed-result.json. No extrapolation to general networks or arbitrary magnitudes: multiplication checks the intermediate, not merely final output. Large products can overflow. Training and finite grid coverage are CPU Python evidence only.

Local command from reference: python -B -W error -m unittest -v. CPython 3.13.5, 11 groups passed in 2.387s; arithmetic sign/overflow/divide-by-zero controls, sigmoid grid and saturation, three training seeds, all original tests. Also ran python -B -W error fixed_experiment.py (exit 0). No new runtime dependencies. No process-memory or speed comparison.

## Next actual VM probe

sigmoid_test.ae is an Aether port of the candidate scalar activation, checked against nine exact integer outputs from the Python implementation, including both saturation boundaries. It is not a native graph runtime or trainer. Product compiler restrictions and exact output parity remain to be observed. Preserve failure evidence; do not retune acceptance criteria. If scalar parity passes, implement bounded Aether forward/backward and parameter updates, then compare the three seed trajectories. Continue to treat fixed point as a candidate rather than final product numerical contract.

## Open acceptance

Local source tests passed; new Aether source not locally executed (no CLI/toolchain). Remote run of candidate not yet observed at authoring. No full M1 acceptance, checkpoint, SEF, CGP, hardware or independent review evidence. Full constitutional adoption, byte-exact law verification, Section 0, machine-checkable SOP record and evolution remain open. No upstream mutation, purchases or deployment. Publication verified separately after commit.
