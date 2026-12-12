# M7 native Aether embodiment follow-up

## Preregistered contract

Project baseline `b2a070de3030987267b42a6bb58ac7ea0189d73a`, Python M7
implementation `ee46e86c4c778f56c8b662898feb2124ea1cf387`, Aether source
`a8ce09e46d1bcfec0347fb5538ee69edb408bc80` (0.37.0), Constitution v7.18.0
`0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`.

Can the same bounded corridor run its complete tick loop in Aether over
time-indexed observations? The host publishes the M6 parent and projects
its three admission operators. The guest receives three individual bits
per tick. From those bits it computes current eligibility, the action
request, the barrier decision, motion and stopping. The input contains
no oracle positions, combined verdicts, release times or expected output.

- **N1. Live native path.** Compile actual Aether seed source to AETH and
  run the pinned VM. Use no grants. Supply 1–9 episodes per call, eight
  tick frames per episode, one byte each for gate, goal and mode and three
  binary bytes per tick. The guest owns the tick counter and position.
- **N2. Exact parity.** Replay all 27 original M7 fixtures in both
  feedback and repeated-advance modes, in six batches (one per seed and
  mode). Compare every native tick field and terminal outcome with
  both the shipped Python path and the independent closed-form oracle.
  Feedback must match the published graph and the direct conjunction.
  The reference tally remains six goal reaches per mode, zero unauthorized
  crossings, zero feedback blocks and 132 repeated-advance blocks.
- **N3. Independent controls.** Exercise the eight possible flag triples
  in one nine-row batch, using the ninth row to repeat the positive
  control. Only the all-true rows may cross. Guest negatives cover empty
  input, misalignment, above-capacity input, invalid gate/goal/mode and
  invalid flag symbols. Include a valid row before a malformed row and
  require a refusal with no partial result. Host tests reject malformed
  result frames without generating substitute results.
- **N4. Replay and resources.** Run each positive compiled artifact twice.
  Require exact repeated native stdout and retain per-episode trace hashes,
  batch hashes and all guest refusal statuses. Each compile and VM call
  has a 60 s ceiling; the whole native step has a 120 s and 256 MiB peak
  RSS ceiling on Linux. Retain all five inherited workflow jobs.

The host owns admission signal production and M6 publication. The native guest
is scoped to finite simulated control over fixture bytes.
Stop after N1–N4. Rollback is a Git revert in this repository.

## Reproduction and local observations

Build `aether-cli` with Rust 1.88.0 from the pinned Aether checkout using
`cargo +1.88.0 build --locked -p aether-cli`. From the Pinky repository root:

```sh
python -B -W error -m unittest discover -s reference -p test_native_embodiment.py -v
python -B -W error reference/native_embodiment.py --cli /path/to/aether > native-m7.jsonl
cmp docs/M7-NATIVE-RESULTS.jsonl native-m7.jsonl
```

Aether matched every tick and terminal result of **54/54 episodes**. Each
controller mode reached six goals. Feedback made zero blocked requests,
repeated advance made 132, and neither crossed without current authorization.
The nine-row truth table observed only the all-true rows crossing. All nine
invalid requests returned their expected refusal status with no partial trace.
The [result log](M7-NATIVE-RESULTS.jsonl) contains hashes of the requests, guest
stdout and individual trajectories. Real AETH artifacts were executed twice
for each positive batch. A second local experiment reproduced the log byte
for byte in 4.992 s with 17,860 KiB peak child RSS. The full Python suite passed
89 tests. The first compile identified the reserved identifier `field`;
the guest uses `field_admission` after that correction.

## Technical acceptance

[Preregistration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/e7faec9413c08dca1fedbc253dc5814d3e003ee5) preceded implementation. The exact
[native implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/74c726aedc4dcef432daaa81df84e9ca8699cf60) passed all five jobs in the
[staging run](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48960797730) and [main run](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48961231485). The Aether job reran both
controller modes, truth-table and malformed input controls, byte-compared the
result log, and checked the native experiment's time and RSS ceilings. The
verifier also rejected an exploratory scratch guest forced to admit every
reading, on the seed-11 partial-cue fixture. The
[workflow record](M7-NATIVE-WORKFLOW-RECORD.json) preserves the scope and open
project-wide governance items.
