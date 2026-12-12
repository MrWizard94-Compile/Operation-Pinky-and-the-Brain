# Pooled training at large widths

## Results on December 12, 2026

**The shared model learned at every width, with no consistent advantage from
adding more neurons.** The 96 groups have 288 shared hidden parameters and
97 readout parameters. Increasing the number of offsets per group improves
sampling density without adding independent directions. The 1,000-neuron
control slightly outperformed the million-neuron model on the fresh points
for all three seeds. Use it for further work on this specific task until a
larger configuration earns the extra computation.

[Raw measurements](POOLED-RESULTS.json) · [Nine restorable models](POOLED-CHECKPOINTS.json)

All scores are mean squared errors. Frozen 48 trains the readout alone for
48 epochs. Compare frozen 8 and shared 8 to isolate the effect of hidden
updates at equal epoch counts. The affine fit uses the same training data.
The last column is a separate post-registration check of the shared model.

| Neurons | Seed | Initial | Frozen 48 | Frozen 8 | Shared 8 | Affine | Fresh 48 points |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 101 | 0.3196347 | 0.0070117 | 0.0270849 | 0.0247314 | 0.0366444 | 0.0292658 |
| 1,000 | 103 | 0.4216399 | 0.0077138 | 0.0155682 | 0.0159570 | 0.0437576 | 0.0174794 |
| 1,000 | 107 | 0.5847318 | 0.0087781 | 0.0683020 | 0.0489495 | 0.0527930 | 0.0348554 |
| 100,000 | 101 | 0.3196347 | 0.0070016 | 0.0271082 | 0.0247574 | 0.0366444 | 0.0292869 |
| 100,000 | 103 | 0.4216399 | 0.0077075 | 0.0155763 | 0.0159638 | 0.0437576 | 0.0174922 |
| 100,000 | 107 | 0.5847318 | 0.0087482 | 0.0683598 | 0.0489346 | 0.0527930 | 0.0348662 |
| 1,000,000 | 101 | 0.3196347 | 0.0070016 | 0.0271082 | 0.0247574 | 0.0366444 | 0.0292869 |
| 1,000,000 | 103 | 0.4216399 | 0.0077075 | 0.0155763 | 0.0159701 | 0.0437576 | 0.0174937 |
| 1,000,000 | 107 | 0.5847318 | 0.0087482 | 0.0683598 | 0.0489345 | 0.0527930 | 0.0348610 |

At one million neurons, shared training reduced held-out MSE by 91.6–96.2%.
It beat the eight-epoch frozen control for seeds 101 and 107. It lost narrowly
for seed 103. The 48-epoch frozen head achieved the lowest errors with a
larger optimization budget. That comparison cannot isolate the effect of
freezing. The original independently parameterized S4 model remains unqualified
for sustained training.

| Million-neuron seed | Hidden slots changed / 288 | Output slots changed / 97 | Shared seconds | Frozen seconds | Shared peak child KiB |
|---:|---:|---:|---:|---:|---:|
| 101 | 195 | 93 | 44.44 | 12.47 | 18,336 |
| 103 | 219 | 96 | 44.17 | 10.56 | 18,336 |
| 107 | 197 | 94 | 62.84 | 9.00 | 18,460 |

Each elapsed time includes independent checks. Shared timing includes the
matched frozen control. The third shared trial overlapped the clean replay.
Linux RSS values are process lifetime high-water marks, not total concurrent
RAM. The full-width measurements were local with eight workers. The narrower
CI rerun uses four workers through 100,000 neurons.

Every shared model restored in its own new process and reproduced held-out
MSE exactly. For a second test, each process received the original 32 held-out
points followed by the first 48 points from dataset(211) in split order.
These 48 inputs are disjoint from every original split. The corresponding
fresh affine errors were 0.0403363, 0.0274690 and 0.0325499 for training seeds
101, 103 and 107. Seed 107 lost to the affine fit on this new sample.
The test uses the same target function, so transfer to other tasks is open.
The raw log stores all 80 predictions and positive counts in that order.

A clean archive reproduced all nine frozen midpoint and final checkpoint
hashes. All three seed-101 frozen widths matched the uninterrupted trajectory.
The shared path checked every epoch against a separate integer calculation,
including after restoration at epoch four. Four additional controls cover
literal versus closed-form pooling, slot identity, finite differences away
from activation kinks and checkpoint mismatch or corruption. All 98 inherited
host tests passed. The first backward compile rejected a reserved function
name. Renaming the helper resolved it without a compiler change.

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

## Reproduction and interpretation

[Implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/93c473ae4ccc6d240f3e3be1829cc4c7981c717e)
builds on the [first registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/f90788d7c9385ae812dd8ae1af2615cb40686569)
and [second registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/18bd7daaafad90d378df79285a724c0723cb6f41).
The original fully independent weight experiment and its overshoot observations remain
in the [scaling report](NEURAL-SCALING.md).

The logical model has two external inputs, N−1 rectifiers, 96 mean pooling
operators and one scalar linear neuron. At N = 1,000,000 this gives 1,999,998
input connections, 999,999 contributions to pooling and 96 readout edges.
Each group uses one pair of input weights and one center, with evenly spaced
fixed offsets between −1/16 and +1/16. Each neuron is addressed by its
group and ordinal. The coefficient at each ordinal depends on group size.
Changing width requires a new model identity. This topology cannot be
silently substituted for an independently weighted checkpoint.

The native forward kernel traverses every neuron and reports each group
mean and positive count. The Python verifier uses the closed-form sum of
an arithmetic sequence. Q12 values accumulate in wider integer intermediates
before division. At a zero preactivation the derivative is zero. For each
training point, the native backward kernel multiplies the prediction error
by the previous output weight and by the fraction of positive neurons in
the group. It applies the resulting shared gradient to the two input weights
and center. Output weights and bias update through the existing Aether
readout kernel from the same pre-update activations. Python validates the
state and transports records. No host-computed predictions or gradients
supply the next model state.

The frozen model evaluates the population once for 80 points and reuses
30,720 bytes of Q12 features for 48 updates. The shared model recomputes
activations after every hidden update, including 32 training points per
epoch and full evaluation at both ends. At S4 this executes 383,999,616
rectifiers across eight updates and the final evaluation. An exercised
rectifier may have zero activation. Activation totals are in the raw log.
Both runs train on the training split only. Evaluation outputs at intermediate
checkpoints never determine the update budget.

### Run locally

Use the pinned Aether checkout at a8ce09e46d1bcfec0347fb5538ee69edb408bc80
and Rust 1.88.0. Commands run from this repository's root.

```bash
(cd ../aether-m7-upstream && cargo +1.88.0 build --release --locked -p aether-cli)
export PYTHONPATH=reference
cli=../aether-m7-upstream/target/release/aether
python3 -B -W error experiments/pooled/test_pool.py
python3 -B -W error experiments/pooled/train.py --cli "$cli" --max-neurons 1000000 --checkpoint-dir ../pool-state
python3 -B -W error experiments/pooled/shared.py --cli "$cli" --max-neurons 1000000 --checkpoint-dir ../pool-state
python3 -B -W error experiments/pooled/predict.py --cli "$cli" --bundle docs/POOLED-CHECKPOINTS.json --seed 101 --neurons 1000000 --point 0 0 --point -2048 1024
```

The [shared models](POOLED-CHECKPOINTS.json) are Base64-encoded epoch-eight
checkpoints for all three widths and seeds. The last command performs inference
without retraining. Each coordinate must be an integer in [−4096,4096] and
represents a real input in [−1,1]. Predictions include both integer and real
values. Each 3,398-byte checkpoint stores 385 weights and their momentum,
plus the identity header and checksum. Reconstruction uses the bound group
rule, width and seed. The checksum detects accidental changes, without
authenticating third-party model files. Use trusted bundles only.

## Publication

The coupled workflow passed on [staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48986855246)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48986999086)
at the same implementation revision. The existing M1–M7 code is unchanged.
The full milestone remains open, including independent-weight stability,
larger structural edits, broader tasks, CGP and SEF integration. The isolated
Constitution mirror matched the frozen source. The default client audit
stopped on the missing Grok mirror. The existing Keeper proposal remains pending.
