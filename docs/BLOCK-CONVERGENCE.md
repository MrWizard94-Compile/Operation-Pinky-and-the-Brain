# Block convergence registration

Baseline 5efdf497ea6564bb8b2c134b7109d8a0c8dece11. Test whether the
four-update budget obscured learning. Reproduce seed 331 with 1,031
independent blocks and the original training prefix of 16, validation 16,
holdout 32. Require the original epoch-four checkpoint hash before
resuming to epoch twelve. Compare to one block and the affine fit.
Keep all losses, inspect at four and twelve without early selection.
Require at least 25% lower held-out MSE relative to four updates, exact
oracle agreement throughout and checkpoint recovery. Report control
wins separately. One S3 seed cannot establish generality.

For seeds 347, 349 and 353 run paired one and sixteen block models with
the same split sizes and budgets. Compare default initialization against
96 evenly spaced hidden directions with independent random rotation per
block, radius 0.4 in Q12, identical biases, zero readout. This jointly
changes scale and coverage. Require lower median paired held-out MSE
difference at epoch twelve for a preliminary initializer benefit.
Report every miss. Use the same rate, momentum and examples for all arms.
Limit trials to eight workers, 600 s per S3 trial and 120 s per smaller
trial, 256 MiB per child peak. Archive metrics and checkpoint digests.
