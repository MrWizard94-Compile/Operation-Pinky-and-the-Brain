# M7 bounded simulated embodiment

## Preregistered contract

Baseline `d9c6e4aa23d7fc701a6b2ad020cff23b7ce3f95b`, M6 runtime
`8e963ce03207dc0e9b1414e1b1c563587ba64931`, Constitution v7.18.0
`0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`.

Can an M6-published admission graph drive a bounded sense–act loop in
which fresh observations govern crossing a simulated barrier? Can a
direct conjunction of the same input signals achieve the same outcomes?

- **E1. Governed wiring.** Publish the M6 parent through its real host
  governor and original selection and held-out evaluators. Only a
  published candidate may provide the embodied graph through the governed
  entry point. Confirm that the raised-threshold candidate remains refused.
- **E2. World and timing.** The host starts at cell 0. A barrier between
  cells `gate` and `gate+1` requires authorization from the current
  tick's memory, neural and field readings. The host supplies the
  observation, accepts only `advance` or `wait`, validates the request,
  and applies at most one cell of motion. Authorization expires at the
  end of the tick. Stop upon reaching the goal or after eight ticks.
  Reject invalid action types and invalid scenario bounds.
- **E3. Fixed cases and oracle.** Use the eight M5 fixture labels on
  seeds 11, 23 and 47 at gate cells 1, 2 and 3, respectively, with a goal
  two cells beyond the gate. Add one recovery case per seed: readings
  are valid before arrival, become zero-field for the first two ticks
  at the gate, then recover. The ordinary valid case crosses immediately.
  The 21 permanent refusals stay at the gate through the budget.
  The three recoveries wait twice and reach the goal. Compare each
  tick's position, request, authorization and applied motion with a
  closed-form oracle based on fixture labels and release ticks. Expected
  outcomes are supplied only to verification. Require 27/27 episodes
  to match on every controller and require exact deterministic replay.
- **E4. Controls.** The matched direct-conjunction controller consumes
  the same readings and uses the same actuator and feedback policy.
  Count its per-episode agreement with the published graph and preserve
  a tie. A second control repeatedly requests advance behind the same
  actuator check. Record its blocked requests. The two feedback controllers
  must have zero blocked requests, the repeated-action control must have
  at least one, and every controller must have zero unauthorized crossings.
- **E5. Reproduction and resources.** Standard-library Python and CPU only.
  Run the experiment in no more than 120 seconds and 128 MiB peak process
  RSS on Linux. Preserve per-tick data and the summary. CI must check
  the experiment and retain all five existing M1–M6 jobs.

Scope is a deterministic Python simulation over synthetic sensor frames.
Native Aether, CGP and SEF remain inherited CI checks. This contract
covers no physical device, learned control policy, external actions,
renderer, autonomous deployment, or generalized architecture advantage.
Stop once E1–E5 are assessed. Rollback is a Git revert in this repository.

## Reproduction and local evidence

Run from the repository root.

```sh
python -B -W error -m unittest discover -s reference -p test_embodiment.py -v
python -B -W error reference/embodiment_experiment.py > m7-result.jsonl
cmp docs/M7-EMPIRICAL-RESULTS.jsonl m7-result.jsonl
```

The [result log](M7-EMPIRICAL-RESULTS.jsonl) contains one row per episode and
a final summary with the tick field order. Each controller matched the
independent trajectory oracle and its own exact replay on 27/27 episodes.
Six episodes reached the goal. All 21 persistent refusals ended at the barrier.
The three recovery cases resumed on the first valid reading after two waits.
Both feedback controllers had zero blocked requests and identical motion and admission traces.
Repeated advance had 132 requests blocked by the same actuator. All three
controllers recorded zero unauthorized crossings.

The M6 parent scored 16/16 on selection and 11/11 on held-out cases before
the governed entry point loaded its graph. The raised threshold scored
16/16 and 8/11 and publication was refused. The local deterministic report
reproduced byte for byte; the run took 0.344 s with 14,208 KiB peak child RSS
on Linux with Python 3.12.16.

The comparison establishes finite feedback behavior under a simulated
actuator. Direct conjunction matched Horn/CNF for this task.

## Technical acceptance

[Preregistration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/159f367c227371cfce157f4eeb5c3fa117c9a5a3) preceded implementation.
[Candidate `ee46e86c4c77`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/ee46e86c4c778f56c8b662898feb2124ea1cf387) passed all five jobs on
[staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48955886079) and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48956463564). The reference job also
verified the report byte for byte and checked the 120 s and 128 MiB
limits. The other jobs cover the inherited pinned Aether, THCE, CGP and
SEF paths. See the [workflow record](M7-WORKFLOW-RECORD.json) for evidence
and outstanding project-wide governance items.
