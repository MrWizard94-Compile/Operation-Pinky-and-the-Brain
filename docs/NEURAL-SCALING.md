# Dedicated neural scaling and structural plasticity

Continuous experiential learning and later cognitive milestones are suspended
for this program. The accepted baseline is `c838be4c486837faf81b01bb0cd5121aee65a187`
with runtime checks on `c0721b8df21e32b9e11e87de9ce9a4f68379bbee` (run
48965119497). Frozen Constitution `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`.
Aether pin `a8ce09e46d1bcfec0347fb5538ee69edb408bc80`, Rust 1.88.0.

## First executable increment, preregistered

- Represent feed-forward computation as ordered sparse neuron rows,
  explicit inputs and outputs, reusable module layouts and separate
  parameter banks. Connections can reuse parameter slots. Keep stable
  semantic IDs in the host layout and use ordinal addresses only inside the
  native transport. Report input ports, neurons, structural connections,
  parameter slots and active modules separately. A dense layout is a full
  sparse row. Use bounded native shards for per-process memory and I/O.
- The pinned Aether VM must execute forward propagation, reverse
  accumulation and momentum updates. The host encodes descriptors,
  schedules native processes, transports atomic checkpoints, and runs
  independent verification. Isolate each process's file grants to its
  private input and output directories. Use signed Q12 initially, compare
  with a floating-point reference and finite differences away from ReLU
  kinks, and report precision limits. Exercise squared-error and Huber
  derivatives. Validate descriptor order, stable identity and parameter
  sharing. Use no paid inference, purchases or GPU.
- Run the fixed scale ladder at 1,000, 10,000, 100,000 and 1,000,000
  computational neurons, excluding input ports. Use repeated independent
  four-neuron modules so every counted neuron is exercised and each
  parameter slot is independently initialized. Modules share the same
  two-feature input interface. Distinguish this layout from a monolithic
  fully connected network. Each rung attempts forward, backward, nonzero
  updates, and a checkpoint validation. Per native subprocess budget
  60 s, per rung aggregate deadline 120 s, and peak child RSS ceiling
  256 MiB. Stop higher rungs after a measured resource failure unless a
  legitimate bounded optimization is practical. Resource-failed rungs
  remain open.
- Train on a seeded, two-dimensional nonlinear regression fixture
  with disjoint training, validation and held-out IDs. Training batch
  size 32. Use seeds 11, 23 and 47. Require a measured reduction in held-out
  loss of at least 20% at S1 within 12 epochs, compare a static network and
  a fitted affine model, and retain negative outcomes. Verify deterministic
  resume by comparing parameters and optimizer momentum with an
  uninterrupted execution. This is a controlled synthetic learning test.
- Exercise manually proposed zero-output growth and pruning, stable
  parameter and optimizer-state preservation, and held-out rejection of
  a harmful mutation through the existing governor's publication stages.
  Compare candidate behavior on declared probes. Record actual ability
  to further train an accepted expansion separately. Keep M1–M7 and
  inherited CI intact.

## Research boundary

This is the first executable scaling increment. Cross-module scheduling,
backend parity, large-network observability, broader training tasks,
adaptive mutation generation and CPU efficiency are separately evidenced
as they become available. A passed regression suite alone cannot qualify
any scale rung. Preregistration does not assert results.

## First increment results, December 12, 2026

**Partial.** Experiential learning stays suspended. The [preregistration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/3255d5fdc33d086acb3c9b804063f9a2b739bb3d)
precedes the [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/aad34371f30af45bad5f0c944e6cfde26082a694).
See the [raw measurements](NEURAL-SCALING-RESULTS.json) and [additional controls](NEURAL-SCALING-CONTROLS.md).
The first temporary logs became inaccessible during an environment transition. Available observations
are preserved separately. All reported gates below use complete reruns.

### Capacity and resource limits

Each independent bank implements three ReLU rows and one linear readout on the
same two external features. The host schedules up to eight processes with 32
banks per tile. All rows and all nine edges per bank participate in the
forward and reverse loops. A zero activation or derivative can leave a
parameter unchanged. Counts exclude ports. Each edge and bias here has
its own trainable slot, although the kernel also supports tied parameters.
Each bank produces one scalar per example. The shared layout is stored once
per tile. No learning signal crosses banks.

| Neurons | Banks | Edges | Parameters | Changed | Batch | Seconds | Host / child peak KiB | Checkpoint bytes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 250 | 2,250 | 3,250 | 3,150 | 4 | 0.0934 | 18,176 / 17,664 | 26,318 |
| 10,000 | 2,500 | 22,500 | 32,500 | 31,337 | 4 | 0.9271 | 20,044 / 19,276 | 260,319 |
| 100,000 | 25,000 | 225,000 | 325,000 | 318,944 | 2 | 4.4083 | 33,944 / 26,008 | 2,600,320 |
| 1,000,000 | 250,000 | 2,250,000 | 3,250,000 | 3,190,135 | 2 | 41.2473 | 172,512 / 92,384 | 26,000,321 |

Each row includes initialization, one training update, two post-update evaluations
per bank, checkpoint write and full restore, comparison and checks. The Q12 oracle
checked every bank at S1 and S2, then first, middle and last at S3 and S4.
The larger rungs demonstrate execution and updates. Convergence was tested at S1.
Changing batch and verification counts precludes a uniform throughput comparison.

The first complete S4 trial exceeded 262,144 KiB child RSS at 491,532 KiB,
with host peak 903,024 KiB. Packed weight and momentum storage decodes only
the current window. Updates remained identical in count. A clean archive of
the published candidate reproduced all four packed checkpoint SHA-256 values
and S4 finished in 38.2858 s. The packed trials sustained about 12,122 and
13,060 bank training examples/s at S4 including verification. RSS is the
Linux process lifetime high-water mark for the parent and largest child,
including launch overhead. It is neither an isolated VM allocation measure
nor simultaneous total machine RSS. The host reports a Xeon Platinum 8573C.
Consumer PC performance remains unverified.

### How large a single graph ran

Additional trials used one output receiving every hidden activation.
A **1,000-neuron** graph trained for 12 epochs on batches of 32 with 2,997
edges, 3,997 parameters, one full first-update oracle check per seed, a
checkpoint after epoch one and final held-out prediction parity.
A **10,000-neuron** graph with 29,997 edges and 39,997 parameters
completed one batch of two in 16.385 s including verification. All 14,273
changed parameters, unchanged slots, optimizer values and two predictions
matched the independent computation. Its 320,294-byte checkpoint restored exactly.

The **100,000-neuron** version was refused before VM execution. Its
3,999,980-byte graph and 3,199,976-byte state each exceed the pinned
1,000,000-byte file service limit. The bank optimization works only for
independent graphs. A coupled partition must propagate activations forward
and adjoints backward across cuts before committing a shared update. The partitioned
experiment below implements this for a single hidden layer and a scalar
linear readout. Arbitrary cross-partition graphs remain open.

### Learning and controls

Each seed draws 32 training, 16 validation and 32 held-out points without
replacement. The nonlinear target combines three rectified projections.
The epoch budget was fixed. No validation or held-out gradients were used.
The independent-bank score averages individual squared errors across
250 models and 32 points. It does not average predictions first.

| Seed | Initial banks | Trained banks | Permuted initialization after training | Affine fit | Connected initial | Connected trained |
|---:|---:|---:|---:|---:|---:|---:|
| 11 | 0.43483 | 0.03484 | 0.14053 | 0.04359 | 0.51737 | 0.32555 |
| 23 | 0.44743 | 0.07181 | 0.22136 | 0.03471 | 0.55311 | 0.48495 |
| 47 | 0.30262 | 0.02614 | 0.10329 | 0.03299 | 0.36206 | 0.24231 |

All bank trials exceeded 20% improvement. Seed 23 lost to the affine
baseline and had a sizable validation to held-out gap (0.02083 to 0.07181).
The connected graph lost to the affine fit on every seed. Seed 23 improved
only 12.3% there. The bank initialization supplies directions aligned with the
teacher. Permuting those same weights with the same training budget degraded
every result. This is a strong prior. The affine fit has the same training
examples but less prior information. These tests do not establish a general
advantage from increased size or a fully matched comparison across topologies.

The clean replay matched the training, validation and held-out results.
All bank runs resumed at epoch six. Seed 11 additionally matched uninterrupted
predictions, weights and momentum exactly. In the earlier learning log
`resume_match=false` means the extra comparison was omitted for seeds 23
and 47. The candidate reports null for those cases.

### Correctness and plasticity

- Signed Q12 uses a 1/4096 step and truncation toward zero. The native
  squared and Huber gradient witness matched centered floating-point
  differences within 3/4096 (both rounded to zero error at nine decimals).
  This witness includes a shared weight and an interior output. Sparse and
  dense rows with an added zero weight matched on 32 predictions.
- Against a floating-point forward reference over 8,000 initial predictions
  per seed, Q12 mean absolute errors ranged from 0.000142 to 0.000154.
  Simulated binary16 operands and products with wide accumulation gave
  0.000024 to 0.000028. The simulation gives no native speed or training
  guarantee. Q12 remains the measured integer VM path. Large unscaled
  accumulations can overflow and out-of-range signed slots trap.
- One versus eight workers reproduced the same 8,000 inference outputs.
  Rates were 26,421 versus 38,841 outputs/s and 25,761 versus 92,428 on
  replay. Launch costs and contention vary. CPU time increased with parallelism.
  Isolated backward throughput, sparse speedup and whole-system peak memory
  remain unmeasured.
- The M6 governor accepted a manual 32 to 40 neuron expansion that preserved
  all 104 weight and momentum pairs and validation and held-out behavior.
  Pruning the untrained addition restored the exact parent. A damaged output
  disagreed on 256 held-out predictions and was denied publication. In a
  separate continuation all eight new output edges learned. Expanded held-out
  MSE was 0.137425 versus 0.137229 for the unchanged architecture. Neither
  beneficial autonomous adaptation nor safe pruning after retraining follows.

### Runtime contract and reproduction

The Python host compiles topologically ordered descriptors, schedules tiles,
and checks incoming examples and outgoing frames. The pinned Aether VM runs
the forward pass, reverse accumulation, loss derivative and momentum update.
Stable identities are bank index plus semantic slot ID. Row storage grows
linearly with neurons and edges. The public host interface accepts trusted
layouts, feature and target tuples, loss 0 or 1, rate, batch and epoch budgets.
The current optimizer is half-decay momentum. Checkpoints require the original
layout and dataset identity, include optimizer state and SHA-256, and replace
the previous file atomically on the measured Linux path. The digest detects
corruption but does not authenticate authors. The packet ABI is private.

Aether rejected moving a reserved assignment target into its own replacement.
A loop moving the adjoint buffer passed bootstrap validation and failed product
compilation during development. The working source uses borrowed buffers,
bounded slices and ordinary seed compilation. The exact failing drafts were
not retained, so these observations are not independently reproduced compiler
defects. No upstream changes were made. Longer connected runs need a bounded
transport and efficient in-place updates. Existing CGP, SEF and M1–M7 paths
remain separate. Scale-specific visualization, heterogeneous consumers,
additional optimizers and broader held-out tasks remain open.

From a clean checkout with the pinned Aether source in the sibling directory,
run the following commands. The optional checkpoint directory retains files
after the run. CI exercises S1, S2 and the learning and mutation controls.

```bash
(cd ../aether-m7-upstream && cargo +1.88.0 build --locked --release -p aether-cli)
cli=../aether-m7-upstream/target/release/aether
python3 -B -W error -m unittest discover -s reference
python3 -B -W error reference/neural_scaling_experiment.py --cli "$cli" --workers 8 --max-neurons 1000000 --checkpoint-dir ../scale-state
python3 -B -W error reference/neural_scaling_experiment.py --cli "$cli" --connected-only
```

## Follow-up experiment with one shared loss

The [partitioned executor](../experiments/coupled.py) at
[1d7313cf3667](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/1d7313cf366779745ac6e94db5f8bba60ac9b09b)
uses the same Aether guest and pinned dependencies. This exploratory extension
followed the single-file refusal. It is separate from the original ladder.

The graph has two input ports, N−1 ReLU neurons and one linear output.
Each hidden neuron uses two input weights, one bias and one output weight.
Block zero stores the single output bias. Other block bias lanes are frozen
padding and excluded from logical parameter counts. Intermediate sums, fixed
reduction operators and target routing are execution overhead. Each neuron
has a stable (block, local ID) address within this layout. The width table
defines fixtures for the experiment.

For each example Aether computes block contributions pᵢ, their sum S and
local targets tᵢ = pᵢ + y − S. Every block then computes the same signed
residual pᵢ − tᵢ = S − y. This identity gives the gradient of one shared
squared loss, including feedback from all other blocks. Targets are held
constant during that update. The host schedules processes, supplies the
fixed reductions, masks padding and serializes state. Python independently
checks all partial sums and every updated parameter and momentum lane.
At 1,000 and 10,000 neurons it additionally flattens the state into a
single unpartitioned reference graph and checks the entire update directly.

| Neurons | Blocks × hidden | Edges | Trainable | Changed | Seconds | Host / child peak KiB | Checkpoint bytes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 27 × 37 | 2,997 | 3,997 | 1,409 | 0.233* | 17,024 / 17,024* | 32,501 |
| 10,000 | 99 × 101 | 29,997 | 39,997 | 14,048 | 0.874* | 20,340 / 20,340* | 321,077 |
| 100,000 | 369 × 271 | 299,997 | 399,997 | 141,411 | 7.010* | 43,512 / 43,512* | 3,203,239 |
| 1,000,000 | 3,003 × 333 | 2,999,997 | 3,999,997 | 1,423,946 | 85.497* | 242,864 / 242,864* | 32,024,312 |

Asterisks mark the original exploratory run before adding the extra
unpartitioned control. The second run matched every checkpoint hash and
all predictions. The million-neuron run took 77.577 s including verification,
with 213,044 KiB peak host and 213,044 KiB peak child RSS. The two runs
partially overlapped, so elapsed time differences cannot establish speedups.

**Negative result.** This trial used two training examples, one update and
two held-out examples at seed 11. At fixed step 1/8, post-update two-point
MSE rose from 0.11516 to 0.14816, 0.53225 and 19.73904 as width increased.
The widest graph predicted 24138/4096 for a target of −1596/4096.
The large update is numerically reproducible and poorly scaled.
A single update cannot qualify sustained learning or generalization at S4.

```bash
PYTHONPATH=reference python3 -B -W error experiments/coupled.py --cli ../aether-m7-upstream/target/release/aether --workers 8 --max-neurons 1000000
```

### Sustained training on 10,000 connected neurons

[Open the offline measurements viewer](NEURAL-SCALING.html) by downloading
the HTML and opening it locally. It embeds the recorded data and uses no
external services. Choose a width and topology for update statistics,
then a seed to compare the two training curves.

The [training control](NEURAL-SCALING-CONTROLS.md) ran on a clean archive
of the partitioned revision. Each seed used fresh examples, identical
starting weights for both step sizes, 32 training points, 16 validation
points and 32 held-out points. Each run restored optimizer state after
epoch six and ended at epoch twelve. The table shows held-out MSE.

| Seed | Initial | Step 1/8 | Step 1/32 | Affine fit |
|---:|---:|---:|---:|---:|
| 71 | 0.45372 | 0.15369 | 0.39373 | 0.03514 |
| 83 | 0.55788 | 0.23655 | 0.45336 | 0.06142 |
| 97 | 0.49954 | 0.07790 | 0.31745 | 0.04025 |

At step 1/8 the held-out reduction was 58–84%. All six runs lost to
the fitted affine baseline. At step 1/32 far fewer weights moved and
all three final errors were larger than at step 1/8. These are controlled
synthetic runs. The duration, seed count and test distributions cannot
establish long-term retention or transfer. The raw log includes every
training epoch and the final validation result for both settings.

On the separate two-point width probe, reducing the rate to 1/32 lowered
the million-neuron post-update MSE from 19.73904 to 0.96857, with 313,643
parameters changed. Even the smaller step overshot the negative target.
This post-hoc sensitivity check reused the original points. It cannot
establish an optimal rate or a new generalization claim.

### Governance boundary

Verified the frozen v7.18.0 source and an isolated mirror. The default
Grok mirror was absent. Cross-client mirror certification, independent
steward acceptance and enforcement of repository branch limits remain open.
The [Keeper proposal](NEURAL-SCALING-Keeper.patch) would require scale
reports to identify coupled units and sampled verification denominators.
Its source validation and evolution guard passed. It applies against the
frozen source with `git apply --unidiff-zero` and awaits reconciliation
with pending proposals. Canonical law has not changed.

### Publication and checks

All seven jobs passed on each branch across three consecutive commits.
The final evidence record is [here](NEURAL-SCALING-WORKFLOW-RECORD.json).

| Commit | Coverage | Staging | Main |
|---|---|---|---|
| aad34371f30a | Five inherited jobs including the new training and M6 step | [48983931509](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48983931509) | [48984723589](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48984723589) |
| 1d7313cf3667 | Partitioned shared loss and independent unsplit comparison | [48984711249](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48984711249) | [48984903040](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48984903040) |
| 71ece640d1c3 | Embedded measurements and Chrome filter checks | [48985318063](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48985318063) | [48985361140](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48985361140) |

The full million-neuron runs were local. The partition CI checks the two
smaller sizes. The final documentation commit leaves all tested code unchanged.
