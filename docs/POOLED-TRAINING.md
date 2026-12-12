# Pooled training at large widths

## Registered before execution

Continue the scaling invocation from 6c5e01446895a4d01e5e226540f98f0ab8b97357.
Continuous experiential learning stays paused. Retain the previous end-to-end
gradient path and its overshoot evidence. Test a second topology separately.

- Use 96 fixed two-input ridge directions and uniformly spaced biases per
  group. Count hidden ReLUs plus one linear output at 1,000, 100,000 and
  1,000,000 neurons. Aether evaluates each ReLU and averages each group.
  Freeze this layer and cache its features. Aether trains 96 readout weights
  and one bias with squared error and half-decay momentum. This tests repeated
  readout training over a large population. Full hidden-layer backpropagation
  at these widths remains a distinct question.
- Use the existing nonlinear task, seeds 101, 103 and 107, independent 32/16/32
  train/validation/test splits. Keep the same projection distribution and
  optimizer budget across widths within each seed. Use 48 full-batch updates
  at 1/4, checkpoint and restore halfway. Require final held-out MSE at least
  20% below initialization on each seed, no nonfinite values, and exact state
  and prediction parity with uninterrupted training on seed 101. Report all
  seeds. Compare the fitted affine baseline and the 1,000-neuron control.
  No width advantage assumed. Never select a rate or checkpoint on test data.
- Independently verify every pooled output against an integer sum formula,
  verify the entire readout trajectory at its saved checkpoints and compare
  predictions. Reject altered feature identities and corrupted checkpoints.
  Record actual changed parameters, losses, CPU, elapsed time, process
  high-water marks, checkpoint size and hashes. Bound trials to 240 seconds
  each, 60 seconds per VM call, 256 MiB child RSS and eight workers. Record
  failures and distinguish exploratory reruns. No paid services or GPU.

## Second test registered after the frozen runs

The 100,000 and million-neuron frozen runs returned identical Q12 held-out
scores on all three seeds. Test whether training the shared directions and
centers is feasible and changes the result. Use the existing populations,
seeds and splits, eight epochs of full-batch 32 training at 1/4 with half
momentum, starting at zero readout. Compare a matched eight-epoch frozen
head on exactly the same data. Preserve the original 48-epoch comparison.
Check every group against independent forward and derivative calculations.
Require a nonzero hidden change, exact midway restore and at least 20%
held-out improvement from initialization per seed. Retain the same resource
ceilings. Do not assume shared updates improve on the frozen control.
