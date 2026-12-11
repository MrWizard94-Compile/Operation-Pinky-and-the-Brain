# M5 — heterogeneous composition

## Preregistered contract (before implementation/observations)

M4 closeout `be15bd42338b3998724d72a9d6beb9e89221603a`, tested M4 implementation `05e7ab7cb2748cbbe5eb43596c10789051555a8c`, run 48812601233. Constitution v7.18.0 `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`. Retain Aether 0.37.0 `a8ce09e46d1bcfec0347fb5538ee69edb408bc80` for native tests. All existing M1–M4 pins and workflow steps retained. No purchases, paid inference, GPU, or upstream sister-repo mutation. THCE remains experimental with **no privileged status**; composition admits only conventional phase-ring operators (stdlib) that share the M4 measurement semantics, never the upstream THCE modules.

Research question: can admitted specialized mechanisms — neural scalar scoring (M1), durable associative memory admission (M2), Horn/CNF symbolic gates (M3), and conventional guarded winding features (M4 disposition) — cooperate inside one typed heterogeneous execution graph, and does that composition match a finite ground-truth eligibility table while each matched homogeneous baseline errs at least once?

M5 is a **technical composition and necessity** milestone on a finite fixture table. It is **not** a claim of general intelligence, production orchestration, architectural superiority, energy advantage, or that heterogeneous systems always beat homogeneous ones.

- **C1 typed composition runtime:** ordered unique node names; admitted kinds only (`input_*`, `memory_admit`, `neural_score`, `field_admit`, `horn`, `cnf`, `and`); reject unknown kinds and any `thce_*` kind before execution; dependencies must precede consumers; output must be a bool port. Memory admission requires exact unique full-key hit with designated value 0; partial/ambiguous/corrupt cues never become truth. Neural score uses the fixed 4-input sigmoid DAG and threshold 0.9. Field admission uses stdlib analytic phase fields with guarded conventional winding and expected sign +1. Horn derives eligibility atom 4 only from the three admission facts via rules `((0,1),3)`, `((2,3),4)`. CNF confirms with explicit unit clauses over the four flags (three admissions + gate).
- **C2 finite fixture table:** seeds 11/23/47; eight cases each (24 total): `valid`, `partial-cue`, `corrupt-cue`, `ambiguous-memory`, `wrong-memory-value`, `low-neural`, `zero-field`, `wrong-charge`. Heterogeneous graph must match the labeled expected eligibility exactly (only `valid` is true). Preserve every refusal reason in the per-case trace.
- **C3 homogeneous baselines:** on the same bindings, evaluate `neural_only`, `memory_only`, `field_only`, and `symbolic_only` (symbolic always feeds true facts without consulting sources). Each baseline must disagree with ground truth on at least one case (composition necessity for **this** table). Record per-case votes and mistake counts. No claim that baselines are weak or that the hetero graph is universally better.
- **C4 conventional field, not THCE:** `reference/conventional_field.py` implements analytic phase fields and guarded winding with the Python standard library only. Composition and native paths must not import `integrations.thce` or upstream THCE modules. Zero-amplitude and sign-mismatch refusals are required negative controls.
- **C5 native Aether composition:** real seed→AETH→VM path performs memory ranking plus Horn and CNF for all eight seed-11 fixtures; host retains neural Graph evaluation and conventional field feature; durable writes use the separate-process ledger writer. Exact parity with reference Horn/CNF oracles and ledger recall. Reject if any THCE module is loaded. Host compile/run budgets ≤60s per guest; total native composition step ≤600s.
- **C6 regression and budgets:** all M1–M4 workflow jobs retained and must pass on the candidate. Reference composition experiment + unit tests CPU-only, wall ≤120s. No silent skip of inherited gates. Stop after these finite gates; M6 governed mutation and M7 embodiment remain later work.

Rollback: additive scoped code/tests/docs/workflow lines in Pinky only; no upstream edits. Keep raw negative traces. Do not weaken thresholds after observing outcomes.

## Reproducibility

```sh
cd reference
python -B -W error -m unittest test_heterogeneous_graph -v
python -B -W error composition_experiment.py
# with pinned Aether CLI:
python -B -W error native_composition.py --cli /absolute/path/to/aether
```

## Honesty boundaries

| Claim class | Status under this contract |
|---|---|
| Typed hetero graph executes admitted kinds and refuses THCE kinds | Technical acceptance target |
| Exact eligibility on the 24-case table | Technical acceptance target |
| Each homogeneous baseline errs ≥1 time on that table | Technical necessity on **this** table only |
| Native memory+Horn+CNF parity for seed-11 | Technical acceptance target when CLI pin present |
| Heterogeneous architectures are generally superior | **Not claimed** |
| THCE belongs in the default composition path | **Rejected** by M4 disposition and this contract |
| Production runtime / unrestricted editor / AGI | **Not claimed** |

## Implementation notes (filled during delivery)

Source layout:

| Path | Role |
|---|---|
| `reference/heterogeneous_graph.py` | Typed composition runtime |
| `reference/conventional_field.py` | Stdlib conventional winding feature |
| `reference/composition_experiment.py` | Fixture table + baselines |
| `reference/native_composition.py` | Native memory/Horn/CNF composition |
| `reference/test_heterogeneous_graph.py` | Unit and table tests |

Evidence artifacts (after clean runs): `docs/M5-EMPIRICAL-RESULTS.json`, `docs/M5-NATIVE-RESULTS.json`, `docs/M5-WORKFLOW-RECORD.json` when recorded.

## Local observation (before clean CI)

Reference suite: 69/69 unittest cases including new M5 tests. Composition experiment: **24/24** hetero exact on seeds 11/23/47; baseline mistake counts neural_only 12, memory_only 9, field_only 15, symbolic_only 21; wall ~0.01 s; `thce_in_composition=false`. Native composition against pinned Aether `a8ce09e46d1bcfec0347fb5538ee69edb408bc80`: **8/8** seed-11 cases, wall ~7.7 s, no THCE modules loaded. Criteria unchanged after observation.

## Delivery process correction

An initial feature-branch PR (`cursor/opb-m5-heterogeneous-composition-a208`, PR #1) was opened against Project cloud defaults and was rejected by the Human Director as a Constitution/`VCS-CLEAN-001` violation (only `main` and optional `staging`; never leave a PR open). PR #1 was closed without merge. M5 substance is relanded on the serial `staging` slot from accepted `main` `be15bd42338b3998724d72a9d6beb9e89221603a`. Promote to `main` only after required gates; retire `staging` at successful closeout; leave zero open PRs. Clean GitHub Actions evidence on the staging (then main) candidate remains required before technical acceptance closeout.
