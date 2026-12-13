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
