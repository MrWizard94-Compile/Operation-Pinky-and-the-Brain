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

## Results on the frozen draw

**Both size tests failed.** The strongest positive finding was a repeatable
reduction in working memory. More blocks alone have yet to show a reliable
gain in accuracy. The routing experiment established a narrower result
about the need to combine information.

[Inspect each prediction offline](FRESH.html) · [Inputs, scores and resource measurements](FRESH-RESULTS.json) · [Reproduce](REPRODUCE.md)

The [registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/4eeb525adb1e4e5212aac4f099c75f203f1882b4)
preceded the [frozen implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/e9cf901bff8eea4d00c9f8c1352da3207f042ec4).
Its full Git hash fixed the draw before scoring. The generator excluded
80,022 distinct earlier coordinates from seeds 0–1000. All 960 new
coordinates were distinct. Each comparison used the same inputs for
every learner in that pair or group. No model was selected on this draw.
The published coordinates are now regression data. Do not use them as
unseen data again.

### Paged S4 and the memory target

[Original paged study and archives](PAGED-S4.md). Seed 331 replayed the
expanded 1,010,380-neuron model twice from update six through ten. Each
checkpoint and prediction digest matched. Peak RSS was 68.45 and
68.97 MiB against a target below 192 MiB for the host and each child
separately. The earlier child peak of 262.60 MiB exceeded its 256 MiB
limit. These figures cannot establish total simultaneous memory across
workers.

The three static S4 runs reduced both training and original held-out
mean squared error (MSE) by update three. Their median advantage over
16 blocks was 1.009%, with two wins. The next table compares **those
same checkpoints** on a single new draw of 96 points. No updates were
made. A negative change favors S4.

| Seed | Original change | New 1,552-neuron MSE | New 1,000,070-neuron MSE | New change | New affine MSE | S4 score time, s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 457 | +5.105% | 0.02666670 | 0.02811201 | +5.420% | 0.05384345 | 36.33 |
| 461 | −4.263% | 0.14329514 | 0.13865829 | −3.236% | 0.08475751 | 30.07 |
| 463 | −1.009% | 0.16482384 | 0.16394655 | −0.532% | 0.03576072 | 29.01 |

The median reduction fell to **0.532%**, with the same two wins. An affine
fit using only the original training points beat both sizes on those
two seeds. The S4 models each used 10,310 blocks, 989,760 hidden ReLUs,
10,310 linear outputs, 2,969,280 trainable connections and 3,969,350
parameter slots including biases. Each S4 score exercised every block
over 430 tile calls. The 16-block controls had 4,608 trainable connections
and 6,160 slots. All six models passed the independent integer checks. A second
[calculation directly from the files](REPRODUCE.md#optional-independent-s4-arithmetic-audit)
matched all 576 predictions and the six MSE values exactly.

### Does width help on other tasks?

Rotated parity asks whether the product (3x + 4y)(3y − 4x) is positive.
The ring task asks whether 1/4 ≤ x² + y² < 3/4. A constant output cannot
distinguish the two balanced classes. The ring also requires separating
the middle band from both the center and the exterior. Both tasks start
with zero predictions. Targets are ±0.375. The zero predictor has MSE
0.140625.

Each trial used the same 48 examples for 12 full-batch updates, then
96 separate tests. The task draws vary along with the initialization
seed. Each learner received 576 training presentations, a quarter step
and half momentum. All nonlinear arms shared the same initial feature
directions and biases up to their respective widths. The one-block model
used the first 96 hidden units. The wide model used 16 independently
trainable blocks with one global error. Their output average is linear,
so its function can also be written as one dense hidden layer with
rescaled output weights and a shared output bias.

| Learner | Hidden ReLUs | Trainable scalars | What varies |
| --- | ---: | ---: | --- |
| One Aether block | 96 | 385 | Narrow Q20 control |
| 16 Aether blocks | 1,536 | 6,160 | Q20 masters, Q12 projection, 16 outputs averaged |
| Affine | 0 | 3 | Float64 plane learned by gradient updates |
| Pooled | 1,536 | 97 | Fixed features averaged by slot, one trainable linear readout |
| Conventional | 1,536 | 6,145 | Dense float64 network, compensated update for the mean readout |

The wide, pooled and conventional learners have the same hidden width.
The conventional arm uses the block mean's normalization and compensates
for its factor of 16 during training. This makes the comparison sensitive
to arithmetic differences. The conventional model has essentially the
same function class as the block model. These trials cannot establish
a general advantage over other dense architectures. The affine and small
controls deliberately use less capacity. Data, update count and resource
ceilings were matched. Actual FLOPs and elapsed time differed.

**Paired test MSE** (lower is better)

| Task and seed | One block | 16 blocks | Affine | Pooled | Conventional |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parity 1901 | 0.090082 | 0.091078 | 0.144663 | 0.131346 | 0.090987 |
| Parity 1902 | 0.085600 | 0.084600 | 0.143561 | 0.137960 | 0.084518 |
| Parity 1903 | 0.086916 | 0.087704 | 0.143526 | 0.140379 | 0.087612 |
| Ring 1901 | 0.140359 | 0.140248 | 0.139604 | 0.137231 | 0.140325 |
| Ring 1902 | 0.145530 | 0.145015 | 0.142343 | 0.137443 | 0.145066 |
| Ring 1903 | 0.143353 | 0.143633 | 0.146906 | 0.135077 | 0.143629 |

**Medians across three trials per task**

| Task | Learner | Training MSE | Test MSE | Test accuracy | Wall time, s |
| --- | --- | ---: | ---: | ---: | ---: |
| Parity | One block | 0.072881 | 0.086916 | 84.38% | 0.2888 |
| Parity | 16 blocks | 0.072913 | 0.087704 | 84.38% | 3.3737 |
| Parity | Affine | 0.137237 | 0.143561 | 48.96% | 0.0003 |
| Parity | Pooled | 0.133391 | 0.137960 | 57.29% | 0.0071 |
| Parity | Conventional | 0.072814 | 0.087612 | 84.38% | 0.0150 |
| Ring | One block | 0.125119 | 0.143353 | 50.00% | 0.3017 |
| Ring | 16 blocks | 0.125024 | 0.143633 | 50.00% | 3.3344 |
| Ring | Affine | 0.137401 | 0.142343 | 48.96% | 0.0003 |
| Ring | Pooled | 0.133272 | 0.137231 | 53.12% | 0.0095 |
| Ring | Conventional | 0.125095 | 0.143629 | 50.00% | 0.0131 |

On parity the wide model cut median paired error by 38.89% versus
affine and 37.52% versus pooled. It lost by 0.91% to one block and
0.10% to conventional. On the ring it lost by 5.51% to pooled and
0.46% to affine. Gains over one block and conventional were below 0.1%.
The ring training loss improved while median test error exceeded the zero
control. The registered 5% reduction against every control on both tasks
failed. These are short, small-sample comparisons. They cannot establish
that a longer run or another architecture would also fail.

### Which kind of composition is necessary?

Suppose a lookup table assigns each key to one of four ports. A second
table routes each port to a destination. A query asks whether a given
key reaches a given destination. The [executable test](../experiments/independent/routing_trial.py)
covers **every** pair of permutations, key and destination. This removes
the need to choose favorable examples.

| Method | Correct out of 9,216 | Accuracy |
| --- | ---: | ---: |
| Best ledger-only or route-only rule | 6,912 | 75% |
| Best single AND of separate Boolean decisions | 7,488 | 81.25% |
| Best additive threshold on separate scores | 7,488 | 81.25% |
| M2 lookup followed by M3 Horn closure | 9,216 | 100% |
| Homogeneous Horn solver given both relations | 9,216 | 100% |

For a fixed query, let i be the bound port and j the port leading to
the destination. The correct answer is i = j. Each of the 16 cells
appears 36 times per fixed query. Knowing only one table leaves the
other port uniform, so always answering no is optimal for a single view.

* An AND of separate decisions accepts a rectangle with a rows, b
  columns and t true diagonal cells. It scores 12 + 2t − ab out of
  16. Since a and b are at least t, the maximum is 13.
* A threshold on the sum of two independently computed scores accepts
  nested column sets after sorting by the second score. Accepting t
  diagonal cells forces at least t(t − 1)/2 false positives. Its score
  is at most 12 + t − t(t − 1)/2, also at most 13.

These bounds even allow the two encoders to inspect their entire local
permutations. Choose one representative permutation per port on each
side, apply the bound to that 4×4 table, then average over all such
choices. The code also enumerates all rectangles and nested sets.

Exact answers require a cross-table operation in this interface. A
single AND of separate predicates cannot do it. A homogeneous rule engine
can encode both relations and compose them internally. The result rules
out a claim that different engine types are necessary here. It also
leaves the earlier [24/24 direct conjunction result](M5-HETEROGENEOUS-COMPOSITION.md)
intact.

### Repeatability and limitations

Two clean numerical passes produced identical input and checkpoint hashes,
predictions, loss histories, counts and decisions. The second run checks
replay only. Summed arm wall times were 118.01 and 116.83 seconds,
excluding VM build and setup. The largest host and individual child
high-water marks were 96,220 KiB on the first pass and 95,892 KiB on
the repeat. They accumulate across arms. Native timings include process
launch, transfer and independent checks. NumPy comparison arms execute
in the host. Their child CPU counters do not measure host work.

The first development smoke test supplied an empty dataset split and
was refused before scoring. The frozen runner constructs new models
from training data alone. An intermediate CI dependency command was
flagged by the governance screen. The explicit install pin was restored
and checked against the declared requirements before evaluation.
The offline viewer passed numerical and table checks for all 36 selections.
The plots were rendered separately. Full browser layout remains unverified.
The quick check and the full run cover different parts of the study. See
[reproduction and integration boundaries](REPRODUCE.md).

## Publication and governance

The [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/e9cf901bff8eea4d00c9f8c1352da3207f042ec4)
descends from the M7 sensing revision and the paged study. All seven jobs
passed on that implementation on main in
[capability probes](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49075428592)
and [block training](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49075428615).
The full fresh numerical runs were local. The subsequent evidence commit
adds the report, data, offline viewer, project introduction, reuse status
and workflow record. Those paths do not trigger the two workflows.

The [workflow record](NEURAL-SCALING-WORKFLOW-RECORD.json) validates as
**partial**. [Constitution v7.18.0](https://github.com/MrWizard94-Compile/Agents-Constitution/commit/0b9c52ee9026bee33aa4a01c5e61c6c2723455d6)
matched accepted main at recheck. All 26 files in the isolated mirror matched.
Verification across installed clients and acceptance of the
[Keeper proposal](NEURAL-SCALING-Keeper.patch) remain open.
[Issue 2](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/issues/2)
requests independent review.

GitHub showed seven successful checks and zero commits ahead or behind
before staging retirement. Remote Git then listed main alone and the
pull request search returned zero open PRs. Both automated branch audits
exited through an unauthenticated GitHub CLI call (exit 4). A separate
inspection of the repository settings found automatic head deletion off
and no branch rulesets. The branch count is correct at this observation.
GitHub does not enforce the two-name policy through a creation ruleset.
