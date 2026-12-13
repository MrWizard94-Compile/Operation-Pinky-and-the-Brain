# Unseen evaluation and composition

## Frozen design

Start at b189ba570affcafc1f33818a1f5aa7084323b8f9. Freeze the scoring
implementation on staging before drawing test inputs. Use its Git commit
as the SHA-256 domain separator. No interim results for selection, tuning
or replacement. After disclosure these examples are regression cases.
Keep continuous experiential learning paused.

1. Score all six published update-three checkpoints (457, 461, 463) on
   one common 96-point draw from the same teacher. Sample distinct Q12
   coordinates, excluding every point in the previous dataset generator
   for seeds 0 through 1000. Verify every block with the integer oracle.
   Record MSE, affine controls fitted on the original training data,
   paired changes and input digests. Repeat the original decision rule
   of three wins and at least 5% median relative MSE reduction.
2. Use a rotated quadrant parity task and an annulus task with balanced
   signs and targets ±0.375. Rotate with the fixed 3-4-5 transform.
   For three disjoint draws per task give each learner the same 48
   training examples in the same order and 96 fresh test points. Use
   12 full-batch updates, quarter step and half momentum, no selection.
   Compare one and 16 independent 96-unit Aether blocks to a conventional
   float64 1,536-unit ReLU network, a pooled 1,536-feature readout,
   and a full-batch affine model. The four wide or narrow nonlinear
   comparisons use the same radial initial features up to their widths.
   Normalize the wide readout by 16 and compensate its learning rate to
   match the block update. Cap hidden units at 1,536 and processes at
   eight workers. Report actual computation and timing. Equal data,
   updates and ceilings do not imply equal CPU consumption. Report
   training and test MSE, sign accuracy and every paired result. Require
   a median test MSE improvement of 5% over each alternative on both
   tasks to support a preliminary independent-block advantage.
3. Enumerate all 24 ledger permutations, 24 routing permutations, four
   keys and four destination queries. Compare M2 retrieval followed by
   M3 Horn closure with direct conjunction, single-view predictors,
   additive threshold classifiers and a full-information homogeneous
   solver. Require exact joined answers and a structural proof of the
   restricted bounds. Report homogeneous successes. Do not infer that
   any particular substrate is universally necessary.

Use 60 seconds per guest, 1,200 seconds per arm and 512 MiB host /
256 MiB individual child high-water budgets on Linux. Preserve negative
results and test mistakes. Do not modify upstream repositories.
