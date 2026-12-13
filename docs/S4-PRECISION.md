# Preserving sub-Q12 updates

## Registration

Continue from a6090e4c0cbbb67aaa41362befc186ca686b327b. Keep continuous
experiential learning suspended. Use the published ranked checkpoints,
the pinned Aether release and the unchanged regression splits. Keep Q12
as the control. Store signed Q20 weights and half-momentum velocities in
the same 32-bit slots. Project to nearest Q12 for forward evaluation and
the backward pass, ties away from zero. Accumulate unrounded products
before truncating the batch mean to Q20. Use the same quarter step and
shared training residual. Reject overflow and mismatched checkpoint types.

On the S4 seed 331 ranked epoch-five checkpoint, repeat the update that
previously lost all new input and bias gradients. Require exact prediction
preservation on migration, independent integer agreement for every new
weight and velocity, nonzero velocity in at least 20 of the 24 added
direction-group coordinates (x, y, bias), at least one actual input
weight change and exact checkpoint recovery. Compare against the existing
epoch-six run. Distinguish retained fractions from changes visible to the
forward pass. Do not infer a learning advantage from the large trial.

On the six small ranked epoch-eight checkpoints from seeds 419, 421, 431,
433, 439 and 443, run eight further updates in each mode using the first
16 training examples. Record all training losses, validation, held-out
and seed 449 extra-set errors. Resume at the midpoint. Require final
checkpoint identity with uninterrupted execution under a different worker
and tile configuration for the new path. Count a preliminary quality
benefit only if the median paired final held-out MSE difference is negative
and Q20 wins at least five of six. The primary objective is numerical
retention. No selection or retuning on evaluation examples.

Use at most eight workers, 60 seconds per guest, 600 seconds per small
seed and 1,200 seconds for the large trial. Use 512 MiB host and 256 MiB
individual guest RSS as peak budgets. Preserve negative results and
separate exploratory follow-ups from the registered comparison.
