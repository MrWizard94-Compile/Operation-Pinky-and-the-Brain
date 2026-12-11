# M3 — symbolic reasoning and constraint adapters

## Preregistered contract (before implementation and observations)

M2 closeout `f36ee3bcded7e3db1ae1a068f9f14a121ee207f2`; tested implementation `3ee5dd1b3127ddb2664f922533c9d9cc8f124739`, run 48804685661. Constitution v7.18.0 `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`, verified 26/26 canonical manifest raw Git blobs. Retain Aether 0.37.0 `a8ce09e46d1bcfec0347fb5538ee69edb408bc80` for all native tests. Sibling read-only pins: EP-GRM Grok-Playground `ecaa9b709d1f6f2b1f2c659343b90e5cd2292324` (default branch master, no changes); TSAM `ea7c3fcd66accd17f1361e474966ee05b527b2c6` v0.9.0. EP-GRM's Tier2 skeleton provides actual versioned-graph, focus and rewrite primitives; its stub scheduling and movement logic are expressly not used. TSAM supplies real AST ProgramGraph/ConstraintGraph checking, not a general program verifier. The adapter must deny unknown check kinds because upstream currently defaults to pass.

Research question: can small finite symbolic and Boolean constraints yield verified, deterministic proof/decision results, and can actual persisted memory and specialized sibling components exchange the resulting evidence without treating uncertain recall or unknown constraints as truth?

- **R1 symbolic:** closed ground positive Horn rules, atoms 0..n-1, n=1..32, at most 64 rules, one or two sorted distinct antecedents, ordered rows, duplicates permitted, seed facts unique; monotone least closure by deterministic ordered scans to quiescence. Emit ordered (head, rule ordinal) justifications for each new atom, never relabel lack of derivation as falsity. Validate every proof step and terminal closure independently; set-based simultaneous-round fixed point serves as independent oracle. Cycles, self-dependency, duplicate conclusions, empty facts/rules, conjunction, reversed chains, invalid rule schema and cap must be tested.
- **R2 Boolean constraint adapter:** closed finite CNF n=1..8 Boolean variables, at most 32 clauses of length 0..3, signed literals 1..n, zero only wire padding; duplicates and tautologies permitted, empty conjunction SAT and empty clause UNSAT. Deterministic increasing assignment-mask search, explicit budget 1..256, return SAT + satisfying mask, UNSAT only after exhaustively searching all 2^n masks, or UNKNOWN on incomplete budget. Count tested assignments; independent itertools product oracle checks minimal mask, status, exhaustion, and witness. Distinguish timeout/compiler failure, invalid inputs and UNKNOWN from UNSAT. No claim of efficient large-scale SAT, learned clauses, general first-order reasoning or synthesis.
- **R3 native:** real seed→AETH→VM implementations perform Horn closure and CNF search, emit versioned results/trace, reject malformed sizes/domains/budgets without a success report. At least 8 positive Horn and 8 positive CNF fixtures (including boundary, cycling, threshold/budget); at least 6 negative native cases in each mode. Exact trace parity with reference and independent closure/witness verification; no host-generated answer used in native run. Host bounds compile/run <=60s each and total native step <=600s. Use checked integer arithmetic, no guest capabilities.
- **R4 sibling and memory adapters:** checkout exact pins; verify raw imported file digests before execution. Use actual EP-GRM Tier2VersionedGraph, Tier2FocusSet and tier2_apply_rewrite to materialize validated Horn proofs; v0 preserved, exactly one v1 per derived atom, actual focus cardinality <=3, premise edges/justifications match proof; reject forged proof before mutation. Not full EP-GRM simulator acceptance. Use real TSAM ProgramGraph.from_python_source, ConstraintGraph.add and check_all_constraints with a closed allowlist of four HARD checks: must_parse, forbidden_api_set, required_api_any, required_method (non-capability-specific 'accept'). Narrow synthetic source only, bounded 4096 bytes, at least one class or function for positive fixtures, parse not execute. Explicit deny unknown constraints and malformed specs. Independent AST fixture oracle checks parse, structural import/API presence, required direct method per class for admitted fixture family; no claim about runtime behavior or arbitrary AST semantics. End-to-end native pipeline: actual M2 SQLite rows written by separate process, reopened, native retrieval of full exact unique cue supplies an admitted atom; ties, missing, partial or corrupted cues are never promoted to truth. Constraint verdicts supply explicit pass facts; native Horn derives eligibility only when all inputs pass; native CNF confirms the conjunction from explicit Boolean admission flags; actual EP-GRM graph stores proof. At least 6 cases (valid, missing method, forbidden import, missing required API, ambiguous exact match, partial cue), plus malformed/unsupported constraints and forged trace negative controls. No execution of candidate source, no write to upstream, no claim of autonomous proposal generation.
- **R5 empirical and regression:** seeds 11/23/47, 24 generated Horn and 24 generated CNF problems per seed (144 total), n bounded 4..8 for CNF and 4..24 Horn; compare reference results to independent oracles, assert exact 100% parity and replay all proofs. Include complete/limited CNF budgets, SAT/UNSAT/UNKNOWN fixed controls; record per-seed verdict counts, rule evaluations and assignment counts, observed time and RSS; no claim of advantage over the equal-data oracle. CPU only, no paid inference, purchases, new external repository writes or large speculative infrastructure. All M1/M2 workflow steps retained and passed on candidate, plus pinned sibling execution on CI; no silently skipped parity. Local benchmark <=120s, sibling and native integration <=600s. Stop after these finite gates; M4 isolated THCE falsification, full heterogeneous graph orchestration, general software synthesis and GUI remain later work.

Rollback: additive code and workflow gates, revert M3 changes without changing M1/M2 or any owned data. No deployment, release, third-party model, or external mutations.

## Implementation and reproducibility

Public bounded JSON request examples (save to a new local file):

```json
{"schema":"pinky.horn/v1","n":4,"facts":[0,1],"rules":[[[0,1],2],[[2],3]]}
```

```json
{"schema":"pinky.cnf/v1","n":2,"clauses":[[1,-2],[2]],"budget":4}
```

```sh
python -B -W error reference/symbolic_reasoning.py problem.json
python -B -W error reference/native_symbolic.py --cli /absolute/path/to/aether --request problem.json
python -B -W error reference/reasoning_experiment.py
(cd reference && python -B -W error -m unittest -v)
python -B -W error reference/native_symbolic.py --cli /absolute/path/to/aether
python -B -W error integrations/reasoning/pipeline.py --cli /absolute/path/to/aether --epgrm /verified/epgrm --tsam /verified/tsam
```

Reference and native requests share closed validation, strict UTF-8 JSON, duplicate-field refusal and bounded input bytes. Atom numbers are zero-based; literal numbers are one-based signed integers. Output proof records identify the rule by its zero-based input ordinal. Search masks enumerate false/true variable assignments in increasing integer order, variable 1 the least significant bit. A returned SAT witness is checked against every clause and the CLI independently verifies the native decision; UNKNOWN is a budget outcome, not inconsistency.

The Aether kernel accepts only bounded byte arrays: Horn initial flags 0/1 and rule triples (first premise, second premise or 255, head); CNF clauses of 3 cells padded with trailing zeros, positives 1..8 and negatives 9..16. Horn reports actual proof pairs, rule evaluation count, passes and closure flags; CNF reports actual verdict, witness mask or -1, and tested assignments. No model or fixture answer is supplied. Native runtime failure is never a logic verdict.

The sibling integration verifies exact raw Git blobs (one EP-GRM file and four TSAM modules) and uses their actual implementations. Only read-only upstream checkouts are used. Local source-only integration is available by omitting --cli and is explicitly labeled local-reference, not native acceptance. TSAM parsing never executes the submitted source. Raw upstream verdicts are retained separately from admitted facts: when parse is false, all structural admissions are false even if a check vacuously passed the empty graph. The memory gate requires one full exact hit with the designated value 0; a partial cue, even at distance zero on known bits, is not a fact, and a match outside the designated scope is not admitted. CNF gates on explicit admission booleans; it does not negate an unproven Horn fact. EP-GRM projects verified proof steps into actual in-memory versioned graph primitives without executing its simulator; focus cardinality is observed per local rewrite, not evidence of total bounded memory or real hardware movement.

## Final acceptance evidence

Accepted implementation [`15b7ad0beeeaebba9966720aebe4bc6196cc736b`](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/15b7ad0beeeaebba9966720aebe4bc6196cc736b), [CI run 48808197000](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48808197000). A subsequent documentation-only closeout records the tested implementation's evidence, not a distinct runtime run on the closeout commit.

| Gate | Evidence |
|---|---|
| R1 — symbolic inference | [Reference job](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48808197000/job/150064241075): 18 new focused cases, 72 independent generated fixed points, all proofs replayed. |
| R2 — Boolean decisions | Same reference job: 72 generated exact truth-table decisions; fixed empty, contradiction, duplicate/tautology, budget and final-mask controls. |
| R3 — native Aether | [Aether job](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48808197000/job/150064241105): 10 Horn and 10 CNF fixtures passed; 54 native proof steps, 257 exact report fields, 9 Horn and 10 CNF negatives, 14.19 s elapsed and 24,940 KiB reported peak RSS. [Native observations](M3-NATIVE-RESULTS.json). |
| R4 — actual sibling and memory adapters | Same Aether job: 10 decisions, 7 adapter negatives, actual M2 separate-process storage/native recall, TSAM four HARD structural checks, native Horn and CNF decisions, EP-GRM Tier2 real proof rewrites. 1 eligibility and 9 refusals, 16 actual versioned rewrites, observed focus peak 3, 10 native memory batches; 11.40 s elapsed and 29,368 KiB reported peak RSS. [Complete pipeline observations](M3-ADAPTER-RESULTS.json). |
| R5 — empirical and regression | 144/144 exact reference cases; 59 total tests, all inherited Aether and M2 empirical/native checks; [CGP browser](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48808197000/job/150064240981), [SEF Windows](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48808197000/job/150064240365) passed. |

### Empirical counts

| Seed | Horn cases | Derived atoms | Rule evaluations | CNF cases | SAT | UNSAT | UNKNOWN | Assignments |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11 | 24 | 58 | 1,190 | 24 | 15 | 7 | 2 | 1,502 |
| 23 | 24 | 49 | 1,121 | 24 | 11 | 9 | 4 | 1,352 |
| 47 | 24 | 100 | 2,040 | 24 | 14 | 7 | 3 | 991 |
| Total | 72 | 207 | 4,351 | 72 | 40 | 23 | 9 | 3,845 |

All parity exact. The CI reference workload elapsed 0.04s, GNU time reported maximum RSS 14,596 KiB; native and adapter measurements include fresh compile/run processes and child durable writers where applicable, not physical hardware energy or total simultaneously resident process-tree memory. [All three per-seed records](M3-EMPIRICAL-RESULTS.json) include exact verdicts and observed wall time. At most 32 atoms/64 rules and 8 variables/32 clauses, finite budgets; brute-force constraint search is exponential in variable count. No comparative efficiency claim.

### Evidence admission observations

TSAM's actual pinned raw checker was directly exercised locally: an unsupported HARD check kind returned satisfied=True. The adapter refuses this kind before calling it. An invalid AST also returned raw no_forbidden=True (empty inventory), while parse=False; the pipeline preserved the raw report and admitted no structural facts. A partial memory cue produced a zero-distance hit over known positions, yet was not authorized as a full-key fact; duplicate exact hits likewise did not grant admission. The CNF constraints are explicit policy admission flags, not negative Horn entailments. Therefore the eligible fixture reaches atom 8 only after actual input facts and four rule derivations; all nine refusal fixtures fail the eligibility gate. The graph provides in-memory version history, not a durable EP-GRM storage or simulator performance claim.

### Governance

All 155 original blob paths retained, 153 unchanged; 10 changed paths (8 added), no removals, exact changed file hashes matched local bytes, 163 total blobs at the tested implementation. All original M1/M2 workflow lines preserved, 33 new lines. Only main exists, zero open PRs, and the current project has no branch-creation budget ruleset. Law manifest 26/26 raw blob hashes compared to canonical accepted v7.18.0. The local materialized subset passed the adoption scanner; complete frozen-load checkout, installed mirrors, pinned adoption CI, indirect consumers, branch enforcement and independent steward review remain unaccepted. [Partial workflow record](M3-WORKFLOW-RECORD.json) structurally validated, not a full compliance certificate.

Keeper proposal [M3-KEEPER-VERDICT-ADMISSION.patch](M3-KEEPER-VERDICT-ADMISSION.patch) extends existing ENG-FW-001 on raw verifier reports versus admitted evidence; the two observed TSAM default/missing-prerequisite cases establish the need. The exact patch passed git apply --check and applied to a disposable copy of hash-verified canonical source. Queued for Keeper, not a canonical versioned amendment, no upstream mutation.

**M3 bounded technical acceptance: complete.** Actual specialized components exchange verified facts, verdicts and proof records. This does not establish generalized semantic reasoning, scalable solving, arbitrary source synthesis or verification, full EP-GRM simulation/physical memory, generalized TSAM integration, GUI, production deployment, or AGI. M4 isolated THCE falsification against simple baselines is the next boundary; not started here.
