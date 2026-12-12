# Directional growth under M6

## Registration

Continue from 753135fa4669632f58a7d08d12dfedd839728d10. Keep experiential
learning suspended. The previous proposal duplicated one feature in every
block. Compare one added two-input rectifier per block, zero bias and output
weight, input radius 0.5, no change in old weights or velocities. Use the
same common residual, Q12 rate 1/4 and half momentum throughout.

* Uniform uses direction 0 (+x) throughout.
* Diverse cycles through eight equally spaced directions.
* Ranked cycles through the top eight of 16 equally spaced candidates
  by absolute initial output gradient using training residuals only.
  Break ties by lower index.
* Shuffled ranks with the same residuals randomly permuted using the
  trial seed. The actual training labels stay intact.
* Static continues the unchanged model.

Score the candidate pool once per parent for both ranked controls and
reuse it. Count selection separately. Growth hosts may order candidate
scores but Aether must calculate gradients and train the models. Require
M6 exact acceptance on validation and held-out predictions, exact
rollback, preservation of old parameter and optimizer identities and
numerical agreement with an independent oracle. Require more than one
learned outgoing value in the ranked arm and exact final checkpoint
recovery. Proposal selection is a bounded heuristic. No autonomous
improvement claim.

Use radial 16-block parents on seeds 419, 421, 431, 433, 439 and 443 with
the first 16 training examples, 16 validation and 32 held-out. Train four
updates before growth and four after, with identical data and update
budgets for all arms. Report every result. Primary comparison is ranked
minus uniform held-out MSE at eight updates. Call it a preliminary benefit
only if the median difference is negative and ranked wins at least five
of six. Report diverse, shuffled and static comparisons separately.
A shared additional 32 examples from seed 449 are exploratory only.

At 10,310 blocks use the archived seed 331 epoch-four parent. Run ranked
growth and one update against the published identical-budget uniform and
static controls. Require all retained pairs to match the archived uniform
continuation and report the new output distribution. This single case is
a scale check independent of the six-seed quality decision. Use eight or
fewer workers, 60 seconds per guest, 300 seconds per smaller seed, 1,200
seconds for S4, 512 MiB peak host and 256 MiB peak individual child.
Preserve failed trials and negative results. Do not tune on probe results.
