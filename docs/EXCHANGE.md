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
