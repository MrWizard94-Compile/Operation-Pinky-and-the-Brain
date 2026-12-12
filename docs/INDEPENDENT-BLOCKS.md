# Scaling independently trained blocks

## Registration

Continue from fc4174b85c78b55e6315312190c64c0585eeaa86. Keep experiential
learning paused. Test a mean of 1, 16 and 128 independently parameterized
96-ReLU blocks with one linear output each. All blocks train on one common
squared residual. Multiply the learning rate on the mean gradient by block
count to compensate for the mean derivative. Implement the reduction,
residual transport, gradients, momentum and updates in pinned Aether.

Use the established nonlinear regression fixture with fresh seeds 307, 311
and 313. Each width starts with the same prefix of random directions and
zero readout. Use batches of 32, eight updates with half momentum and local
step 1/4, validation 16, held-out 32, no tuning. Compare the single block and
affine fit. Require 20% improvement from initialization per seed, changes
in hidden and output slots, exact checkpoint restoration halfway and at the
end, and exact independent checks of predictions and updates. Report
activation and parameter counts separately. Use up to eight workers, 60 s
per process, 240 s per training trial and 256 MiB peak child RSS. Retain
misses. Treat a width benefit as exploratory.

Test one manual M6 expansion across 128 blocks on seed 307. Verify exact
validation and held-out predictions, preservation of compatible optimizer
state, reversal by pruning before further training, rejection of a damaged
readout and a matched continuation against the static parent. Use a separate
240 s budget. Keep automatic mutation and autonomous improvement unclaimed.
