# M6 — governed mutation with held-out evaluation

## Preregistered contract (before implementation/observations)

M5 accepted tip `f494f334728a1a13d351b7167ac6dc43c8ce54a0`, docs tip `c800c3b3c42f82d71f26c0430590eba1fd82075b`, run 48821630134. Constitution v7.18.0 `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`. Retain Aether 0.37.0 `a8ce09e46d1bcfec0347fb5538ee69edb408bc80`. All existing M1–M5 pins and workflow steps retained. No purchases, paid inference, GPU, or upstream sister-repo mutation. THCE remains experimental with **no privileged status**.

Charter names M6 as **governed mutation with held-out evaluation**. Target architecture: architectural edits are **candidate data**, validated before execution; training, evaluation, mutation and publication are **separate authority domains**; no unrestricted self-modifying code, credential access or autonomous deployment.

Research question: can declarative edits to the admitted M5 heterogeneous composition be admitted only through a governor (admitted kinds, edit budget, authority stages), ranked on a preregistered selection fixture set, and published only after exact held-out evaluation — while an ungoverned select-only policy would promote a mutation that fails held-out?

M6 is a **technical governance and evaluation** milestone on finite fixture tables. It is **not** a claim of self-improving AGI, open-ended architecture search, production publication automation, or scientific superiority of any mutated graph.

- **C1 candidate mutations + governor:** edits are declarative (`set_config`, `replace_kind`, `set_output`) applied to a frozen parent graph; governor validates before any evaluation; refuse unknown ops, `thce_*` / non-admitted kinds, dependency breaks, non-bool output, and edit counts above the preregistered budget (≤3). Validation never executes guest I/O, shell or network.
- **C2 authority stages:** `propose → validate → score_select → score_held_out → publish` are distinct; skipping a stage is refused. Publish requires prior validate + exact select score + exact held-out score. A validated candidate is still not live until publish.
- **C3 disjoint fixtures:** selection uses seeds 11/23 and the eight M5 case labels (16 cases). Held-out uses seed 47 (eight M5 labels) plus preregistered held-out-only `marginal-neural` cases (seeds 11/23/47) whose neural score lies in `[0.9, 0.99)` under fixed marginal parameters — never present in the selection set. Ranking must not read held-out labels.
- **C4 catalog outcomes:** parent (zero edits) exact on select and held-out; `raise_threshold` (neu threshold 0.99) exact on select but fails held-out marginal cases; `omit_field` (replace field admit with constant-true bool input) fails select; `thce_replace` and `over_budget` refused at validate. Preserve every refusal and every select-pass/held-out-fail as a negative.
- **C5 ungoverned contrast:** a select-only promoter that ignores held-out must select `raise_threshold` over parent when both are exact on select and the raised threshold is preferred by a declared tie-break (fewer false-admit margins / higher threshold). Governed publish must refuse `raise_threshold` and may publish only `parent` from this catalog.
- **C6 regression and budgets:** all M1–M5 workflow jobs retained and must pass. Reference mutation experiment + unit tests CPU-only, wall ≤120s. Native Aether remains the inherited M5 composition guest for the published parent; mutation governance is an explicit host authority layer (no new ambient capability). Stop after these finite gates; M7 embodiment remains later work.

Rollback: additive scoped code/tests/docs/workflow lines in Pinky only; no upstream edits. Keep raw negative traces. Do not weaken thresholds after observing outcomes.

## Reproducibility

```sh
cd reference
python -B -W error -m unittest test_governed_mutation -v
python -B -W error mutation_experiment.py
```

## Honesty boundaries

| Claim class | Status under this contract |
|---|---|
| Governor validates candidates before evaluation and enforces authority stages | **Technical pass** |
| Held-out exact required before publish; select-only promotion blocked | **Technical pass** |
| Catalog negatives (THCE, over-budget, omit-field, raise_threshold held-out fail) preserved | **Technical pass** |
| Open-ended self-modifying search / AGI | **Not claimed** |
| THCE privileged or admitted by mutation | **Rejected** |
| Production auto-deploy of mutated graphs | **Not claimed** |

## Implementation notes (filled during delivery)

| Path | Role |
|---|---|
| `reference/governed_mutation.py` | Edit application, governor, authority stages |
| `reference/mutation_experiment.py` | Select / held-out catalog + ungoverned contrast |
| `reference/test_governed_mutation.py` | Unit and table tests |

Evidence artifacts (after clean runs): `docs/M6-EMPIRICAL-RESULTS.json`, `docs/M6-WORKFLOW-RECORD.json` when recorded.

## Local observation (before clean CI)

Reference suite: 76/76 unittest cases including new M6 tests. Mutation experiment: **parent** published (16/16 select, 11/11 held-out); **raise_threshold** exact on select but fails three held-out `marginal-neural` cases; **omit_field** fails select (4 mismatches); **thce_replace** and **over_budget** refused at validate; ungoverned select-only prefers `raise_threshold`. Wall ~0.01 s. Criteria unchanged after observation. Native Aether path remains the inherited M5 published-parent guest; mutation governance is host authority.

## Technical acceptance and research disposition

The original candidate `1c3ac0dadadb` passed staging CI before the review below. The corrected [`8e963ce03207`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/8e963ce03207dc0e9b1414e1b1c563587ba64931) passed all five jobs on [staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48951152745) and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48951565285) at the same SHA. The five jobs cover the Python reference, native Aether, isolated THCE falsification, CGP and SEF. The scope of that acceptance is C1–C6 and the two project follow-up controls. No AGI, open-ended self-modification, THCE privilege, or scientific superiority claimed.

## Independent candidate review

A green reference run on the initial staging tip preceded this review. The
review reproduced two acceptance failures. A caller could advance the governor
with fabricated perfect scorecards, and a byte-valued output passed validation.
Keep C1–C6 and the original fixtures, budgets and tie-break. Verify separately
that the governor evaluates the validated graph with evaluators fixed by the
trusted host, that callers cannot supply scorecards or swap the graph after
validation, and that the selection decision precedes held-out scoring. Require
static rejection of incompatible ports and malformed or out-of-budget edits.
The Python host is trusted and controls these evaluators and in-memory state.

The candidate review retained the original fixture outcomes. The parent
earned **16/16** on selection and **11/11** on held-out cases. The select-only
rule still preferred `raise_threshold`, which earned **16/16** on selection
and **8/11** on held-out cases. The governor refused publication. The
`omit_field` candidate missed four selection cases. The two validation
refusals remained in the [per-candidate results](M6-EMPIRICAL-RESULTS.json).
New regressions exercise typed validation, the scorecard injection refusal,
snapshot isolation and scoring order.

The [workflow record](M6-WORKFLOW-RECORD.json) identifies the tested candidate
and separates its technical acceptance from broader project adoption,
installed mirror verification and independent steward review. The next charter milestone is tracked in the [M7 closeout](M7-SIMULATED-EMBODIMENT.md).
