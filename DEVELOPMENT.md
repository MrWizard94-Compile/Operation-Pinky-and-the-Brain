# OPB capability development plan · 18 December 2026

**Decision proposed for the next research cycle.** Build a local system that learns from examples, remembers an instruction across a delay, predicts the consequences of actions and completes unfamiliar simulated tasks. Measure the network alone and the complete system separately. The first demonstration is a delayed instruction in a small simulated world.

This is the current work order for the [N0–N8 roadmap](docs/OPB-CAPABILITY-ROADMAP.md). It updates sequencing and starting evidence. Existing acceptance thresholds, historical studies, [platform responsibilities](docs/PLATFORM-ADVANCEMENT-PLAN.md) and [modularity requirements](docs/MODULAR-ARCHITECTURE.md) remain in force. All new thresholds below are proposals to register before scoring. This plan authorizes no deployment, paid inference, hardware purchase, live self-training or change to a sibling repository.

## Starting evidence

| Observation | Design consequence |
| --- | --- |
| [Million-neuron comparison](docs/FRESH-EVALUATION.md) won 2/3 pairs with 0.53% median error reduction. | Keep the archived model as a capacity control. Delay larger runs until a smaller architecture earns them. |
| [Optimizer study](docs/OPTIMIZER-TRIAL.md) found over 99% lower median paired error against the earlier linked training method. The tuned shallow network still won 17/20. | Tune each architecture equally. Keep the shallow learner available as a real candidate. |
| [Diversity study](docs/DIVERSITY-TRIAL.md) found 10/10 wins over frozen links on signed minimum in each region, with 0/10 against shallow in each. The product corner advantage over shallow was only 6/10 wins. | Preserve the failed N2 gate. Test capabilities where the agent must integrate information across time. |
| [Error replay](docs/DIVERSITY-AUDIT.json) found no incorrect corner signs. Seed 7203 still suffered a 5.41-fold error increase. | Check magnitude, worst regressions and calibration alongside accuracy. Keep the corner unseen during training. |
| [Platform evidence](docs/platform/README.md) covers 144 archived interruption cases. Search solved 110/114 versus 108/114 and missed its five-point target. | Test one live reviewed graph and compare with direct execution. Retain the conventional solver. |
| [Regression audit](audits/2026-12-18/README.md) verified 114 CPU tests and five exact replays on each of Linux and Windows. | Use both operating systems for regression. Treat managed execution as a separate qualification. |

Observed main revisions, in OPB, SEF, CMSP, Aether and Constitution order:

- OPB 11a51eb4a8268da5a5b6425554b994efab195a79
- SEF be573934826141b13ff1a85c4712f062f04e4425
- CMSP 5edbda411d13ec5489ce1b9e31c8210ab36b5813
- Aether 1f22bd7104e1c91f28333ebee6c2011d975db3a5
- Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6

These identify the review. Existing experiments retain their original pins. Recheck the relevant branch, package, grant and exact artifact before changing a consumer. **Aether, SEF and CMSP development resumed by Director instruction on 18 December 2026.** The [selective memory trial](docs/SELECTIVE-TRIAL.md) exercises all three in a local observer path. Earlier consumer pins remain in place.

## First demonstration

A simulated courier sees a delivery cue once. After a delay and irrelevant observations it reaches a fork. Two episodes have the same visible fork and opposite valid destinations. The agent must remember the cue, predict the next state and choose a legal route. A blocked route requires replanning. An impossible delivery requires a verified refusal. A new layout changes corridors, landmarks and delay without changing the task rules.

Measure success, prediction error, unnecessary steps, invalid proposals, interventions and justified refusals separately. Show one successful pair, one failure, one impossible case and one recovery in CMSP. The observer must reproduce the actual trace without launching a worker. The final evidence includes every episode, including failures and timeouts.

## Implementation order and stop conditions

### 1. Freeze the evaluation and finish the numerical diagnosis · N0–N2

**First commit.** Add a versioned experiment manifest and validation tests under experiments. Give every run a task generator version, family, independent seed, split, model and optimizer configuration, update and resource limits, expected comparison, metric direction and failure disposition. Reuse the [existing runner](experiments/regression.py). Reject overlapping groups, inconsistent budgets, missing controls, malformed traces and incomplete seed sets before calculating a pass. Commit the generator, scorer and manifest before generating primary observations. Keep all prior published draws for regression.

**Second commit.** Extend the [diversity trial](experiments/diversity_trial.py) with one final sampling comparison. For 10 fresh paired draws per function, compare uniform training with 72 ordinary and 24 boundary pairs. Draw boundary pairs where one absolute coordinate lies in (0.7, 0.8] and the other in (0.8, 1], balancing axes. Exclude the high-high corner from every training arm. Use 96 distinct pairs, all sign quartets, 192 updates of 48 rows, matched initialization and Adam 0.01 for linked, fixed and shallow. Use separate evaluation draws for interpolation and the withheld corner. Preserve the previous ten-win and 5% tests. Record joint amplitude errors, sign errors and worst-seed ratios. Cap each study at 120 seconds and 256 MiB per process with one worker. Stop on a breach and preserve the partial result.

**Exit.** Report all six model/sampling combinations per function, including failed comparisons. A sampling improvement cannot close the architecture gate. End this sampling series after one registered comparison. If the shallow network remains strongest, carry it into the next experiment. Keep larger coupled training and any N2 success claim blocked until the original conditions are met.

### 2. Introduce temporal learning · N1, N2 and N5 research

Start the courier task as a pure sequence generator and independent finite-state oracle. Use a small recurrent state with explicit reset, versioned snapshots and bounded backpropagation through time. Train offline from generated trajectories. At training delays 2, 4 and 8, include distractors and matched opposite-cue pairs. Reserve delays 12 and 16 and entire layout families for transfer. Remove identifiers, timestamps and target labels from observations. Verify identical visible fork observations byte for byte.

Compare a current-observation policy, shallow history-window network, deterministic cue register, recurrent network and recurrent network with learned exchange. Match observation histories for capability comparisons. Treat the memoryless model only as a diagnostic. Test shuffled cues, disabled state, state carried across unrelated episodes, reset cross weights and fixed cross weights. Check gradients against a scalar oracle and finite differences at short horizons. Require a cold restore to reproduce the next state and action.

**Proposed pilot gate.** At least 90% correct decisions on balanced feasible long-delay pairs, at least 10 percentage points over the equal-history shallow baseline and a measurable loss when the causal state is cleared. Report any deterministic register advantage. A perfect register remains a valid deployment choice. If the task is solved by the register, retain it as a sanity check and move to changed goals and multiple cues. Never count a privileged oracle as a fair competitor.

### 3. Establish the live execution path · N3, alongside steps 1–2

- **SEF and OPB.** Begin at [the archived adapter](integrations/sef/g1.py). Execute one reviewed G1 graph with an exact pinned artifact on the qualified private Linux route. Compare with direct dispatch. Verify actual cleanup, identity-bound receipt and two cold reads. Exercise six interruption windows, stale grants, duplicate requests, tampered results, timeout and cancellation. Hosts lacking delegation must refuse before launch. Preserve unresolved work without automatic retry. Retain the original G1 store and avoid the obsolete SEF patch.
- **Windows.** Use the verified Windows CPU runner immediately. Qualify an actual managed graph separately with a Windows Job Object, resource accounting and zero surviving workers. Keep the distinction between helper success and workload acceptance visible. Windows remains a required target.
- **CMSP.** Replay the same immutable trace with the renamed provider. Check the original 48 selections and refusal cases before moving any pin. Compare browser and desktop views to the independent receipt. The UI receives no authority to start jobs.
- **Next increment.** Run one training update through the qualified path. Bind graph, inputs, optimizer moments, step, random state and checkpoint digest to the operation. Interrupt before and after commit. Recover the correct generation or mark it unresolved. Compare against uninterrupted output. Extend SEF continuation only when this workload exposes a concrete gap.

**Exit.** Deliver a reproducible graph run and a separate update/restart proof for each claimed route. Retain explicit rollback to the old consumer outside a denied execution. Pause platform expansion when these workloads pass. A blocked runtime may leave the offline research track active.

### 4. Integrate memory, prediction and planning · N5–N6

Use [the ledger](reference/memory_ledger.py) for episode evidence, [the existing symbolic verifier](reference/symbolic_reasoning.py) for constraints, and [the simulation reference](reference/embodiment.py) for the first environment adapter. Add one capability at a time.

1. Retrieve a previous cue from noisy observations. Track recall accuracy, false matches, abstention and source identity. Split episodes before populating memory. Test stale, contradictory and absent records.
2. Learn next-observation and outcome prediction from logged state/action pairs. Hold out complete worlds. Compare against persistence and a conventional transition table. Measure one-step and multi-step error against simulator truth. Never expose hidden simulator state to the policy.
3. Use predictions to rank a bounded set of legal plans. Compare direct search, heuristic search, learned ranking, and the hybrid with memory removed. Match planning budget, information and verification. Count rejected actions separately from successful decisions.
4. Package the environment as a versioned OPB module in CMSP. Keep deterministic tick, persistence and rendering services generic. Verify replay from a clean seed, restart mid-episode, delayed cues, reroutes, impossible worlds and observer failure.

**Exit.** Apply the roadmap's five-point verified reasoning gain or 25% resource reduction at noninferior correctness, plus ten-point novel-world improvement over the frozen OPB policy and zero illegal committed actions in the suite. Report the best matched conventional result separately. An efficiency win supports an efficiency claim only.

### 5. Scale, retain knowledge and test structural changes · N4 and N7

Advance a useful topology through 1k, 10k, 100k and one million neurons only after learning and communication qualify. At each rung record trainable slots, largest coupled component, active pathways, total CPU time, peak job memory, checkpoint size and transfer cost. Require small-graph partition parity, optimizer recovery and a quality or cost advantage that warrants the next rung. Stop at the most useful size. A native bottleneck becomes an Aether handoff while the pause is active.

Keep N7 behind separate Director authorization. Begin with a frozen parent and disposable candidates on sequential cue, route and resource tasks. Compare replay, specialist modules and retraining. Require a ten-point new-task improvement or 10% lower loss, at most two points of mean old-task regression and no critical loss. Compare proposed growth, pruning or reconnection against static and random controls at matched budgets. Restore the full parent on failure. Keep evaluation, permissions and promotion outside the learner. Continuous learning remains paused.

## Final decision · N8

Freeze three primary neural families before the final trial: two-input functions, delayed sequence decisions and multi-step world prediction. Use MSE, Brier score and per-step categorical log loss respectively. Report scores independently. Compare against the strongest frozen OPB baseline capable of the task and the strongest matched conventional alternative. Where no OPB baseline exists, implement and freeze one before measuring progress. Never credit a missing baseline as a zero score.

- **Network claim.** Require at least 10% median paired loss reduction over baseline in two of three families, an advantage over the strongest matched conventional comparator on at least one, and no material regression elsewhere. Proposed noninferiority margin for the remaining family is 2% relative loss. Report zero denominators as absolute differences.
- **System claim.** Require at least ten points more successful unseen compositions, documented reasoning and memory contributions, safe action checks and reproducible recovery. Report network-only, assisted and conventional scores side by side. Preserve every earlier gate independently.
- **Evidence.** Use development variance to fix independent sample counts before scoring. Use at least ten paired training seeds for confirmation. Pair at the generator and training-seed level, preserve correlated episodes together, and report paired 95% intervals with a predeclared multiple-comparison rule. Require superiority intervals above zero. Do not tune on primary results. Uncertain results remain open. Independent review and a fresh replication precede adoption.

Each increment ships code, tests, registered criteria, raw outcomes, hardware and time limits, exact commits, reproduction instructions and rollback. Retain failures. Keep main and staging only, preserve other agents' work, inspect CI on each pushed revision and identify untriggered checks. No external model calls or new purchases. Resolve the historical M5 record, pending Constitution source and real-client mirror verification through their owners without altering prior evidence.

**End of cycle.** Deliver the courier demonstration, a capability scorecard and a decision to adopt, reject or request one targeted follow-up. A negative result closes the experiment. The roadmap remains open wherever capability evidence is insufficient.
