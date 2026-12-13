# Learned links between Aether modules

## Registration

Start from 61ccaa6b05f197e34dc3bb2f6346b6a33d278602. The last experiment
found no reliable advantage to averaging more independent readouts. Test
whether exchanging information *before* a nonlinear layer helps. Freeze
the implementation in Git before drawing any primary test coordinates.
Keep the earlier trials intact and continuous experiential learning paused.

Use a pair of scalar inputs. Each of two encoders has eight ReLUs driven
by just one coordinate. Each of two further modules has eight ReLUs
with four inputs per unit. In the isolated control all four come from its
own encoder. In the linked model two come from each encoder. Keep each
source's fan-out constant. Both use a single linear readout from all
16 second-layer units. A shallow control connects both inputs to every
one of 32 ReLUs and uses a linear readout. All three have 33 neurons,
96 edges, 129 trainable slots and 32 nonlinearities. Count one bias per
neuron. Every arm has access to both coordinates. Match parameter visits,
sample counts, optimizer and graph operations, report actual costs.

Train separately on 0.625xy and 0.3125(x+y) rounded to Q12. Use seeds
2027, 2039 and 2053. For each task and seed draw 12 magnitude pairs
for training and 32 for testing, uniform on the Q12 lattice from 0.2
through 1. Include all four signs per pair. Reject repeated coordinates
within this study and previous public draws (prior generator seeds
0–1000 and FRESH-RESULTS.json). Use the scoring commit as the draw salt.
Share initial weights by slot across the two deep variants. Initialize
outputs to zero. Train for 48 full-batch updates, half momentum and
one-eighth step. No model selection. Report paired MSE, sign accuracy,
training histories, individual test predictions and checkpoint identities.

* NS-21 requires native runtime agreement with independent integer forward,
  backward and optimizer calculations, exact midpoint restoration, replay,
  corrupt checkpoint and wrong wiring refusal. Check numerical gradients
  independently on a smooth fixture.
* NS-22 requires lower product test MSE than isolation on all three seeds
  with at least 25% median paired reduction. Reset only the cross weights
  to initialization in a diagnostic copy after training. Require a median
  increase of at least 5% over the learned linked model to support a claim
  that learned cross weights help. Report both parts separately.
* NS-23 requires three product wins and at least 5% median paired reduction
  over the shallow model for a depth advantage. Report the additive task
  regardless of result. No inference of general superiority or autonomous
  structure learning.
* NS-24 tests the same linked layout at 1,025 and 10,001 neurons with
  one forward and backward update, measured state movement, restoration,
  timing and parity. These are capacity probes separate from learning.

Use the pinned CPU VM, 60 seconds per guest, 600 seconds per arm and
512 MiB per host or child. Keep failures. A host may generate graphs,
schedule runs and verify arithmetic. Only Aether performs model execution
for reported arms. Restore the prior checkout to roll back. No upstream
or remote settings changes.

## Follow-up registration after observing the small models

The linked model beat isolation on the three product draws but missed
the 25% effect threshold. Only 3, 3 and 0 of 32 cross weights moved.
The shallow comparison also failed. Both full passes agreed exactly on
all predictions, training histories, checkpoint hashes and decisions.
Keep those failures and the original scoring code at
92896202637500c1a8fe4df3522206ccf41c79d1. The archived trial is in
[EXCHANGE-RESULTS.json](EXCHANGE-RESULTS.json).

NS-25 tests a specific explanation for weak internal learning. Small
gradients may vanish in Q12. Compare the original fully Q12 graph with
fully Q20 arithmetic on the same 1,025 and 10,001 neuron linked graphs.
Reuse the four signed capacity training examples, zero output weights,
seed 2027, half momentum and one-eighth rate. Take three updates. Check
every step against an independent integer calculation, count changed
weights separately from nonzero velocities, and restore between steps.
Require more changed cross weights by step three at both widths for
a precision benefit on movement. Record errors even if training diverges.

Score the final state on four new magnitude pairs with all four signs
per pair, shared by both widths and precisions. Use the new code commit
as draw salt and reject any overlap with previous exclusions, the first
exchange trial and the capacity training points. Use the same sampling
range as before. Report lower test MSE at both widths separately from
movement. Compare with the zero predictor. No general learning claim
from one seed or from repeated training on four points. Same budgets.
This follow-up is conditional on the first result.

## Stability follow-up registration

[The precision results](LINK-RESULTS.json) exposed a failure at 10,001
neurons. The third update drove training MSE to 3.46 in Q12 and 35.47
in Q20. Preserve both runs. Higher precision alone cannot stabilize the
sum of 5,000 readout contributions.

NS-26 is a conditional recovery experiment at 10,001 neurons. Reduce the
learning rate from 1/8 to 1/128, the next smaller power of two below
1/8 scaled by the ratio 512/5,000 of readout fan-ins. Hold everything
else fixed through update three. Continue to 12 updates without selection
to check for delayed divergence. Require training MSE below its initial
value at each of the twelve steps and final test MSE below the zero
predictor. Score each precision separately. Record all failures.
Reuse only the four training examples. Use the recovery implementation
commit as the draw salt for 16 new test points under the prior exclusions
and reject overlap with the precision follow-up. Never select a rate on
these results. Check all updates, predictions and checkpoint round trips
as before. Compare training MSE at the original three-update budget.
Only the 12-step models see the new tests. This is a stability probe,
with no matched 12-step high-rate result or broad generalization claim.

## Results and interpretation

**The smaller step stabilized the 10,001-neuron Q20 model on this probe.**
It passed the recovery criterion. The equal-size comparison still favored
a single shallow layer, and resetting learned cross weights barely changed
the small models' product scores. The evidence supports a numerical
improvement under narrow conditions. It does not establish a general
advantage for depth or a learned structural change.

[Offline inspector](EXCHANGE.html) · [Matched trials](EXCHANGE-RESULTS.json) ·
[Precision study](LINK-RESULTS.json) · [Recovery](STABILITY-RESULTS.json)

### Matched networks

The native guest runs a sparse forward pass, reverses its order to
propagate errors through both modules, accumulates gradients and updates
weights and momentum. The paired deep networks use identical starting
arrays. Exactly 32 of 64 second-layer inputs change sources. Each encoder
unit still sends four signals. Each graph exercises 96 edges on every
forward pass. All have 129 distinct trainable scalars and 516 bytes of
momentum. There is one scalar output. The shallow arm has a different
initialization distribution and 32 readout edges instead of 16. It is
a conventional control. The comparison cannot isolate layer count.

For product targets, each isolated readout is a sum of a function of x
and a function of y. Over each sign quartet the inner product of any such
sum with the target is zero. Its squared error equals the zero predictor's
error plus the mean squared prediction. The zero-initialized readout
therefore stays still under this balanced batch. This limitation follows
from the split interface. Both the linked and shallow models can compute
interactions. The additive task checks that the isolated model can learn
when interactions are unnecessary.

| Task | Seed | Isolated MSE | Linked MSE | Shallow MSE | Linked cross weights changed | MSE with cross weights reset |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Product | 2027 | 0.045632 | 0.040531 | 0.002981 | 3 / 32 | 0.040539 |
| Product | 2039 | 0.056432 | 0.044045 | 0.001998 | 3 / 32 | 0.044215 |
| Product | 2053 | 0.069301 | 0.066025 | 0.011293 | 0 / 32 | 0.066025 |
| Sum | 2027 | 0.010916 | 0.013793 | 0.000610 | 8 / 32 | 0.014757 |
| Sum | 2039 | 0.005879 | 0.003659 | 0.000289 | 11 / 32 | 0.003963 |
| Sum | 2053 | 0.011731 | 0.003535 | 0.000069 | 9 / 32 | 0.004227 |

On product the three paired error reductions against isolation were 11.18%,
21.95% and 4.73%. Median test sign accuracy was 50%, 67.19% and 100%
respectively for isolated, linked and shallow. Median wall time per arm
including checks was 1.08, 1.11 and 1.07 seconds respectively. Restoring
initial cross weights in a diagnostic copy increased median paired error
by only 0.0203%. This intervention measures sensitivity at the final
state. It cannot isolate coadaptation during training. NS-22 failed both
thresholds. NS-23 failed all three pairs. On sum, median sign accuracy
was 82.81%, 90.63% and 96.88%. All three architectures reduced training
error on all three additive trials.

NS-21 passed. The independent integer graph traversal checked every
one of 864 optimizer transitions and all 2,304 final test predictions,
plus 384 reset predictions. Tests cover wrong wiring, damaged state and
midpoint restoration. A smooth positive fixture agreed on 129 numerical
derivatives with maximum absolute discrepancy below 2 × 10⁻⁹. This checks
the continuous loss away from ReLU kinks. It does not differentiate
through fixed-point rounding.

### Internal learning at larger sizes

Each row below describes one connected graph. The input coordinates,
edges, biases and optimizer slots remain separate. Empty readout weights
initially block gradients to earlier layers. The one-update Q12 capacity
test passed NS-24 for predictions, parameter movement and restoration.

| Neurons | Edges | Parameters | Changed after first update | Input frame bytes | Guest call, s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,025 | 3,072 | 4,097 | 252 | 73,900 | 0.060 |
| 10,001 | 30,000 | 40,001 | 2,442 | 720,172 | 1.677 |

The second study carried the experiment through three updates. It
uses the same quantized training coordinates and targets. Q20 here
means twenty fractional bits throughout the graph, including activations,
adjoints, gradient sums and optimizer state. The earlier million-neuron
model projects Q20 masters into a Q12 forward pass. The new specialization
uses the same signed 32-bit storage, so it has less integer headroom.
We checked the pinned source digest and specialized the multiply divisor
and Huber constants. No upstream compiler change was needed.

| Neurons | Precision | Changed cross weights | Training MSE at 3 | Test MSE | Wall time, s |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1,025 | Q12 | 0 / 1,024 | 0.034753 | 0.030452 | 0.53 |
| 1,025 | Q20 | 246 / 1,024 | 0.033164 | 0.029167 | 0.42 |
| 10,001 | Q12 | 0 / 10,000 | 3.461216 | 2.791989 | 8.48 |
| 10,001 | Q20 | 5,958 / 10,000 | 35.474317 | 28.985003 | 8.53 |

NS-25 passed for movement. The separate accuracy comparison failed at
10,001 neurons. Both larger runs were worse than zero (test MSE 0.046651).
The Q20 error already rose on update two. The largest movement coincided
with the worst error. Counting changed parameters alone is misleading.

### Recovery at 10,001 neurons

The initial training MSE was 0.05493164. These trials both used the same
16 new test inputs, whose zero-prediction MSE was 0.11034670. Do not
compare absolute test scores across the different draws.

| Precision | Train at 3 | Train at 12 | Test at 12 | Changed cross weights | Nonzero cross velocities | NS-26 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Q12 | 0.054078 | 0.038628 | 0.084869 | 0 | 0 | Fail |
| Q20 | 0.041502 | 0.011980 | 0.038482 | 5 | 2,627 | Pass |

Q12 tied its initial loss at update one. It then improved. Q20 beat
the initial loss at every step and reduced test MSE by 65.13% relative
to zero. Both got all 16 signs right. The Q20 model changed 45 encoder,
99 local mixing, 5 cross and 4,037 readout parameters. Most movement
remained in the readout. The observed difference between nonzero momentum
and a changed weight is consistent with the integer step truncating small
products. The test does not establish that any individual cross weight
caused the improvement.

The two primary recovery arms took 32.67 and 32.84 seconds including
verification, restoration and scoring. Their largest measured host and
individual child peaks were 66,856 and 65,960 KiB. An earlier study was
replaying concurrently. Times include scheduling costs and high-water
marks accumulate across arms. There is no controlled throughput comparison.

### Limits and reproduction

The sign quartets share magnitudes. The recovery study has one training
magnitude pair and only four test magnitude pairs. The first experiment
has 12 training pairs and 32 test pairs per seed. Data are synthetic.
Every published draw is now regression data. These are manually specified
graphs with learned parameters. No M6 mutation or autonomous architecture
selection occurred. The generic single-graph frame is bounded to one
million bytes. Scaling this exact path to S4 requires partitioned execution
with cross-partition activation and gradient transfer.

Use the Linux and pinned Aether setup from [reproduction](REPRODUCE.md).
The exchange trial needs only Python, Git and a C99 compiler. The precision
and recovery runs also use the declared NumPy environment for the existing
paged checkpoint helper. From the repository root run

```sh
python3 -B -W error -m experiments --exchange --aether ../Aether > exchange.jsonl
python3 -B -W error -m experiments --links --aether ../Aether > links.jsonl
python3 -B -W error -m experiments --stability --aether ../Aether > stability.jsonl
```

The arguments select the registered revision stored in each result.
For the original pre-publication runs we supplied each full implementation
SHA with `--revision`. The first command emits nine records, the second
five and the third three. The latter two begin with the draw and zero
baseline. All input triples are Q12 integers. Predictions use the reported
precision, defaulting to Q12 for exchange. Compare hashes, scores and
histories directly. Timing and RSS vary. Checkpoints in the temporary
directory are read back within each run. The small-model results retain
the final weight and momentum arrays. Larger trials retain digests and
reproduction inputs. Open [EXCHANGE.html](EXCHANGE.html) from disk to
compare the training curves.

## Verification and governance

| Study | Frozen scoring commit | GitHub Actions |
| --- | --- | --- |
| Matched networks | [9289620](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/92896202637500c1a8fe4df3522206ccf41c79d1) | [Passed](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49077194735) |
| Precision | [86eb24c](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/86eb24c86b27fdc5839437d0b8445f7e333f4aa1) | [Passed](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49077567105) |
| Recovery | [919b61c](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/919b61c1dd1a8ee804dee06c61903b261c927bed) | [Passed](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49077734322) |

The independent training workflow ran on each main revision. It covers
small native fixtures and refusals. The separate capability workflow did
not trigger on these paths. All 98 local reference tests passed. A clean
archive of the recovery revision reproduced the 27 numerical records
across exchange, precision, recovery and the previous full S4 evaluation.
Timing and RSS were excluded from equality. All 18 small final states
reconstructed from published arrays reproduced their checkpoint hashes.
The offline viewer passed 315 selection checks and a sample chart rendered
separately. Full browser layout remains unverified.

An initial direct module smoke check omitted the experiments import root.
The public module entry sets its own paths. A local test shadowed a
function name with a restored state. It was corrected before freezing
recovery. The numerical thresholds were unchanged.

The [workflow record](NEURAL-SCALING-WORKFLOW-RECORD.json) remains partial.
The [new Keeper proposal](EXCHANGE-Keeper.patch) addresses previous
evaluation exposure and the unit of independence. It applies to the
frozen Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 with
`git apply --unidiff-zero` in a clean review checkout. Source validation
and the evolution guard passed. Of 224 tests, 223 passed and one Windows
alias test skipped on Linux. The proposal is staged for review and has
not changed canonical law. The [independent review request](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/issues/2),
installed client verification and repository branch enforcement remain open.
