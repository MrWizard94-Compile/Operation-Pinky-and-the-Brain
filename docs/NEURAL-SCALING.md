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
