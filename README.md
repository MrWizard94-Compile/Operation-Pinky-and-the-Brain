# Operation Pinky and the Brain

**Wizard Productions AI Studio (WPAI) — Computational Intelligence Research Laboratory**

Can a system learn better when it can look things up, apply rules and test
changes to its own structure? This CPU laboratory lets you inspect those
steps separately and run them together in small, controlled tasks.

[Current development plan](DEVELOPMENT.md) · [Ordered recall](docs/ORDERED-RECALL.md) · [Deletion and recall](docs/ABSENCE-TRIAL.md) · [Selective recall](docs/SELECTIVE-TRIAL.md) · [Mixed-delay results](docs/MIXED-TRIAL.md) · [Retention study](docs/RETENTION-TRIAL.md) · [Revised goals](docs/REVISION-TRIAL.md) · [Delayed instructions](docs/TEMPORAL-TRIAL.md) · [Boundary sampling results](docs/BOUNDARY-TRIAL.md) · [Training diversity results](docs/DIVERSITY-TRIAL.md) · [Regression audit](audits/2026-12-18/README.md)

**Current status · Neural scaling remains open.** Aether trained a network
with 1,000,070 neurons and 3,969,350 independent parameter slots. Paging
brought two expanded-model replays below 69 MiB per process. The wider
model won two of three pairs on new inputs, with a median error reduction
of 0.53%. That falls short of the 5% target. Continuous experiential
learning is paused. Autonomous structural improvement remains unproven.

**[Learned links between modules](docs/EXCHANGE.md)** · [Offline inspector](docs/EXCHANGE.html).
At equal size the shallow network won all three product trials. A linked
10,001-neuron graph became unstable at the original step. With a smaller
step and Q20 arithmetic it reduced error on 16 new test points by 65.13%
against zero. Only five of 10,000 cross weights changed. This single-seed
probe leaves the value of learned communication open.

[Earlier results and counterexamples](docs/FRESH-EVALUATION.md) ·
[Memory and training results](docs/PAGED-S4.md) ·
[Reproduce the experiments](docs/REPRODUCE.md) ·
[Independent review request](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/issues/2)

**[M8 · Replay a three-agent decision](docs/M8-PILOT.md)** — An Aether executive
delegates recall and neural inference, then asks a constraint solver to combine
the replies with context. All 72 held-out decisions matched direct dispatch.
The original direct path returned only four bytes and ran 5.3× faster.
[With identical 55-byte receipts](docs/M8-COST.md), the executive took about
1.3% longer locally. Only the CI runner detected a clear timing difference.
Sealing accounted for 99.28% of the extra VM instructions in a 24-goal sample.
The executive supports restart from either intermediate step. Governance remains open.
[Original handoff](docs/AETHER-COGNITIVE-ORCHESTRATION.md) · [Raw evidence](docs/M8-results.json)

**[Faster M8 receipt generation](docs/M8-SEAL.md)** · An opt-in Aether
build reduced median paired decision time by 23.6% locally and 28.3% on
GitHub. All 72 new goals produced identical receipts. The compiled guest
grew by 5,535 bytes. The standard build remains the default.

[SQLite recovery study](docs/M8-DISK.md) · On 72 fresh goals, the optimized
build saved 22.4% with three commits and 21.4% with a forced interruption
locally. All 288 interrupted runs recovered the expected rows.

[Lost acknowledgement recovery](docs/M8-ACK.md) · A surviving supervisor
recovered 144/144 results after writers exited just after commit. Repeated
readback left every journal unchanged.

[Supervisor restart and task graphs](docs/M8-EXEC.md) · Across 72 exits,
24 pending cases stayed unresolved and none repeated a committed effect.
Three Aether graphs matched independent checks on 48 configuration requests.
Enumeration alone also solved every feasible request.

[Platform ownership and graph recovery](docs/CONVERGENCE.md) · The supervisor
now checks a graph and its terminal trace across a restart. In 48 exits,
24 results survived, 16 intents remained unresolved and eight runs stayed
empty. No restart changed a worker journal.

[Inspect G1 in CMSP and reproduce the platform trials](docs/platform/README.md) ·
Browse 48 recorded executions without rerunning workers. On 114 feasible
search requests, the hybrid solved 110 and the conventional heuristic
solved 108. The hybrid missed the five-point target and ran slower.

## Try it locally

From this checkout on Linux with Python 3.11 or newer, run

```sh
python3 -B -W error -m experiments
```

This verifies three small checkpoints, recomputes their predictions, prints
the published million-neuron comparisons and runs 9,216 routing queries.
It uses the standard library and needs no GPU, accounts or sibling checkouts.

Open [docs/FRESH.html](docs/FRESH.html) from disk in a browser. Select **Ring**,
then switch between **16 Aether blocks** and **Pooled readout** to see how their errors differ on
the same points. The file contains its own data. GitHub's file view displays
the source. [Raw inputs, predictions and repeat measurements](docs/FRESH-RESULTS.json)
are available separately.

## How the pieces fit together

| Component | What it contributes | Where to look |
| --- | --- | --- |
| M1 and neural scaling | Learn numerical predictions and resume from saved weights and momentum | [Aether execution](docs/AETHER-EXECUTION.md) |
| M2 | Find a stored value from a partial cue | [Memory ledger](reference/memory_ledger.py) |
| M3 | Follow rules and check constraints | [Symbolic reasoning](reference/symbolic_reasoning.py) |
| M4 | Measure patterns in fields and test them against conventional algorithms | [Field comparisons](docs/M4-THCE-FALSIFICATION.md) |
| M5 | Connect operators so one result becomes another's input | [Composition](docs/M5-HETEROGENEOUS-COMPOSITION.md) |
| M6 | Test a proposed change against the parent and refuse harmful changes | [Growth and rollback](docs/S4-PLASTICITY.md) |
| M7 | Turn simulated sensor readings into actions | [Native sensing](docs/M7-NATIVE-SENSING.md) |

Aether runs neural kernels. The host schedules work and checks results.
[Composable Modularized Software Platform (CMSP)](integrations/cmsp/README.md) displays a local interactive graph. SEF runs bounded jobs and inspects
outputs. The [routing test](docs/FRESH-EVALUATION.md#which-kind-of-composition-is-necessary)
shows why exact routing requires information from both tables.
The million-neuron experiment runs separately from the simulated corridor.

**Governance is partial.** See the [workflow record](docs/NEURAL-SCALING-WORKFLOW-RECORD.json)
and [reuse status](LICENSE.md).

## Research history

<details>
<summary>Training studies, accepted M1–M7 revisions and negative results</summary>

**[Paged S4 training](docs/PAGED-S4.md)** · [Compare all three pairs](docs/PAGED-S4.html) · [Six trained checkpoints](docs/PAGED-S4.md#download-trained-models). Two replays of 1,010,380 neurons reproduced every checkpoint at under 70 MiB per process. With 1,000,070 neurons trained from scratch, held-out error fell on three seeds. Two beat the 1,552-neuron control. The median 1.01% reduction missed the registered size threshold.

**[Standalone Aether execution](docs/AETHER-EXECUTION.md)** · [Training inspector](docs/AETHER-EXECUTION.html) · [Measurements](docs/AETHER-EXECUTION.json). A verified 96-block training step took 0.978 s versus 2.107 s on the release CLI. At 1,010,380 neurons, held-out MSE fell from 0.01720 at update six to 0.00841 at update ten on one seed. SEF and CMSP inspected the added groups. One extended run exceeded its memory budget at update nine.

**[Aether mixed precision](docs/S4-PRECISION.md)** · [Offline inspector](docs/S4-PRECISION.html) · [36 small checkpoints](docs/precision-small.tar.xz). Q20 retained all 24 previously lost gradient signals on the million-neuron model. The added input changes remained below the Q12 projection threshold after one update. Across six small trials, median held-out MSE fell 6.16% relative to Q12.

**[Directional growth under M6](docs/S4-DIRECTIONS.md)** · [Offline inspector](docs/S4-DIRECTIONS.html) · [Resumed checkpoint](docs/s4-ranked-6.bin.xz). Training-guided growth beat uniform growth on six small trials and shuffled ranking on three. At 1,010,380 neurons, all 10,310 new readout weights learned. Fixed-point truncation erased the new input gradients on the next update.

**[Governed S4 growth](docs/S4-PLASTICITY.md)** · [Decision inspector](docs/S4-PLASTICITY.html) · [Expanded checkpoint](docs/s4-expanded-5.bin.xz). Manual growth reached 1,010,380 neurons and preserved all original parameter and optimizer pairs. The static and expanded models traded small advantages across evaluation sets.

**[Independent million-neuron training](docs/S4-INDEPENDENT.md)** · [Offline inspector](docs/S4-INSPECTOR.html) · [Trained checkpoint](docs/s4-10310-4.bin.xz). Four updates changed 3,017,908 of 3,969,350 parameters. A cold restart reproduced the final checkpoint. This single-seed capacity result leaves broader learning and structural adaptation open.

[Twelve-update convergence study](docs/BLOCK-CONVERGENCE.md) · [Offline inspector](docs/BLOCK-CONVERGENCE.html) · [16 final checkpoints](docs/convergence-final.zip). Better initialization decreased error across six paired trials. In a one-seed follow-up, 100,007 neurons reached 0.007594 held-out MSE while 97 reached 0.006687.

**Neural scaling in progress.** [Independent block training](docs/INDEPENDENT-BLOCKS.md) reached 49,280 trainable slots over eight epochs on three seeds. A separate 100,007-neuron trial updated 276,133 of 396,935 slots over four epochs and scored worse than its small control. [Download nine verified checkpoints](docs/independent-checkpoints.zip).

[Pooled training and restorable models](docs/POOLED-TRAINING.md) demonstrate eight epochs at one million neurons with 385 shared trainable parameters. The 1,000-neuron control performed similarly. Experiential learning remains paused. [Native measurements and limits](docs/NEURAL-SCALING.md) cover three-seed learning and a verified single update on one million connected neurons. The original independent-weight graph overshot on a two-point probe. A separate experiment exercised one million neurons across independent models. [Raw results](docs/NEURAL-SCALING-RESULTS.json) retain the memory failure and unsuccessful comparisons.

Status: CPU research prototype. **All six bounded M1 technical gates passed** at [accepted implementation `3646900a5659`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/3646900a56596e38d5f9143ecf5004668632fde7), [run 48695549119](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695549119): native scalar graph, generalized training and checkpoint restoration, local CMSP browser lab, and private Windows SEF execution pilot. Full constitutional adoption and independent steward review remain open; no general production runtime, unrestricted graph editor or desktop installation claimed.

**M2 bounded technical gates passed** at [accepted implementation `3ee5dd1b3127`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/3ee5dd1b3127ddb2664f922533c9d9cc8f124739), [run 48804685661](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48804685661). Durable SQLite associative ledger, incomplete/corrupted cue exact ranking, native Aether restoration and all M1 regressions verified; see the M2 closeout.

**M3 bounded technical gates passed** at [accepted implementation `15b7ad0beeea`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/15b7ad0beeeaebba9966720aebe4bc6196cc736b), [run 48808197000](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48808197000). Native Horn inference and finite Boolean decisions, actual pinned TSAM and EP-GRM adapters, persisted memory admission and all M1/M2 regressions verified.

**All five bounded M4 technical gates passed** at [implementation `05e7ab7cb274`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/05e7ab7cb2748cbbe5eb43596c10789051555a8c), [run 48812601233](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48812601233). 90 independently matched numerical cases and seven refusal controls; same-field orientation flip exposes a false positive for history dependence. Conventional discrete/shared-cell algorithms outperform the upstream matrix workloads; tested field winding does not reliably decode chirality. M4 is a falsification study, not evidence of generalized topological or quantum computational superiority.

**All six bounded M5 technical gates passed** at [accepted tip `f494f334728a`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/f494f334728a1a13d351b7167ac6dc43c8ce54a0), [run 48821630134](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48821630134). Typed composition of admitted neural, memory, Horn/CNF and conventional field operators matches the 24-case eligibility table; each homogeneous baseline errs at least once on that table; native Aether covers memory ranking plus Horn/CNF; THCE kinds remain refused with no privileged status. The information-matched direct conjunction also scored 24/24. The table demonstrates composition and leaves the need for Horn/CNF orchestration unproven. See [M5 closeout](docs/M5-HETEROGENEOUS-COMPOSITION.md).

**All six bounded M6 technical gates passed** at [`8e963ce03207`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/8e963ce03207dc0e9b1414e1b1c563587ba64931), [main run 48951565285](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48951565285). The host governor evaluated the exact validated graph. The parent passed 16/16 selection and 11/11 held-out cases. The select-only rule preferred the raised neural threshold, which missed three held-out cases and was refused publication. See [M6 closeout](docs/M6-GOVERNED-MUTATION.md).

**All five bounded M7 technical gates passed** at [`ee46e86c4c77`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/ee46e86c4c778f56c8b662898feb2124ea1cf387), [main run 48956463564](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48956463564). The M6-published graph and matched conjunction each followed the oracle in 27/27 simulated corridor episodes. Six episodes reached the goal and all 21 sustained refusals stopped at the barrier. See [M7 closeout](docs/M7-SIMULATED-EMBODIMENT.md).

**M7 native Aether follow-up passed** at [`74c726aedc4d`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/74c726aedc4dcef432daaa81df84e9ca8699cf60), [main run 48961231485](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48961231485). Aether ran and independently matched all 54 corridor traces over host-produced sensor observations. See the [native closeout](docs/M7-NATIVE-EMBODIMENT.md).

**M7 native sensing passed** at [`c0721b8df21e`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/c0721b8df21e32b9e11e87de9ce9a4f68379bbee), [main run 48965119497](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48965119497). Aether computed memory and neural admission from raw fixture inputs and matched 432 sensor frames and 396 corridor ticks. See [native sensing results](docs/M7-NATIVE-SENSING.md).

</details>

## Mission

Build an executable, observable and composable laboratory for investigating computational intelligence. A graph may contain neural operators, persistent memory, symbolic reasoning, constraint solvers, field-based computation or composite subsystems. Compare homogeneous and heterogeneous architectures under matched tasks, resource budgets and correctness criteria. Preserve negative results and distinguish simulation, source execution, deployment and measured hardware evidence.

## Start here

- [Charter and finite first milestone](docs/CHARTER.md)
- [Project governance pointer](AGENTS.md)
- [Initial evidence and limitations](docs/STARTUP-EVIDENCE.md)
- [Native convergence evidence and checkpoint restoration acceptance](docs/M1-NATIVE-CHECKPOINT.md)
- [Data-driven native scalar graph experiment](docs/M1-NATIVE-SCALAR-GRAPH.md)
- [General graph training and checkpoint acceptance](docs/M1-NATIVE-GRAPH-TRAINING.md)
- [CMSP and SEF integration acceptance and M1 technical closeout](docs/M1-INTEGRATION.md)
- [M2 persistent associative memory contract and implementation](docs/M2-ASSOCIATIVE-MEMORY.md)
- [M3 symbolic reasoning and constraint adapters](docs/M3-SYMBOLIC-CONSTRAINTS.md)
- [M4 isolated THCE falsification and matched baselines](docs/M4-THCE-FALSIFICATION.md)
- [M5 heterogeneous composition contract](docs/M5-HETEROGENEOUS-COMPOSITION.md)
- [M6 governed mutation with held-out evaluation](docs/M6-GOVERNED-MUTATION.md)
- [M7 bounded simulated embodiment](docs/M7-SIMULATED-EMBODIMENT.md)
- [M7 native Aether embodiment follow-up](docs/M7-NATIVE-EMBODIMENT.md)
- [M7 native memory and neural sensing](docs/M7-NATIVE-SENSING.md)
- Existing [Grok MCP tool definitions](mcps/grok_com_github/tools/) are retained, not connected or executed by the reference graph.

## Sibling versions in use

CI workflows check out sibling repositories at fixed commits, so results stay
reproducible. These are the pins in `.github/workflows/` as of 2026-12-29:

| Sibling | Pinned commits |
|---|---|
| Aether | `a8d9ec54` (also required by `orchestration/runtime.py`), `a8ce09e4` |
| Shared Execution Framework | `024745cd`, `586f3e06` |
| CMSP | `91a4c261` |

These are not the current `main` heads, and no run has tested the three at
their current heads together. A passing run here says nothing about newer
sibling versions until a pin is moved and the checks are run again.

## Run the first executable reference

Python 3.10+ language target; tested locally with Python 3.13.5. Standard library only.

```sh
cd reference
python -B -W error -m unittest -v
```

The reference evaluates ordered scalar DAGs and computes reverse-mode derivatives. It is an independent behavioral oracle for the proposed Aether path, not the production language decision or proof of integration. See the charter for the next finite slice.
