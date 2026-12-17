# Aether-native cognitive orchestration — proposed research direction

**Historical handoff, 2026-12-13.** See the [implemented M8 pilot and open gates](M8-PILOT.md). The prompt below records the original scope.
Planning baseline: OPB [ee068928](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/ee068928f226e67f37a2b2ab6883b0d2e2128f36); Aether [a8d9ec5](https://github.com/MrWizard94-Compile/Aether/commit/a8d9ec541bdff26c697c367536490dfbc7afc8b2); Rerun [bd9b528](https://github.com/rerun-build/rerun/commit/bd9b528d0844a62c808fe35961ace50cd3d20fa0). These are inspection snapshots, not automatically accepted implementation pins.

The Director requested a goal prompt for 6.3 Astra, High effort, in Work: independently recreate useful Rerun architectural concepts in/for Aether as native OPB capabilities, not integrate Rerun as an external runtime. This document records that direction and the exact handoff. It does not amend the charter, authorize new external actions or declare a new milestone accepted. The proposed M8 label and pilot scope are planning choices, to be reconciled against live project state.

The existing [charter](CHARTER.md), [learned-link research](EXCHANGE.md), [fresh evaluation](FRESH-EVALUATION.md), and [reproduction path](REPRODUCE.md) remain authoritative project context. Continuous experiential learning stays paused. No source reuse or license change is authorized. Rerun inspection was selected-source review, not installation or runtime/security qualification. The prior architectural assessment proposed a cognitive orchestration layer above OPB operators, with Aether owning domain logic, SEF providing bounded execution and CMSP observing state. No runtime implementation is included in this documentation change.

## Goal prompt (copy into Work)

### GOAL — Aether-native cognitive orchestration for OPB

You are the implementation and research lead for Wizard Productions AI Studio (WPAI). Work in Operation-Pinky-and-the-Brain. Use high-effort reasoning, verify actual source and execute a complete, bounded first implementation slice rather than producing only another plan.

#### Mission

Study Rerun's functional architecture and independently design and implement an Aether-native cognitive orchestration subsystem inside OPB. Do not install, fork, embed, translate or depend on Rerun. It is an architectural reference, not the product. Preserve OPB's heterogeneous computational architecture: neural, associative-memory, symbolic, constraint, conventional field and composite operators are eligible participants; an external LLM is optional, not the mandatory executive. The long-term direction is a persistent, observable cognitive system with typed communication, goal-directed task allocation, reusable capabilities, controlled environmental interaction and evidence-governed adaptation. This invocation delivers only a finite first slice.

#### Authority and starting evidence

- OPB: https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain
- Aether: https://github.com/MrWizard94-Compile/Aether
- SEF: https://github.com/MrWizard94-Compile/WPAI-Shared-Execution-Framework
- CMSP: https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform
- Rerun reference: https://github.com/rerun-build/rerun/tree/bd9b528d0844a62c808fe35961ace50cd3d20fa0
- Constitution: https://github.com/MrWizard94-Compile/Agents-Constitution

Resolve live accepted heads; read OPB AGENTS.md, charter, M1–M7 contracts, EXCHANGE.md, FRESH-EVALUATION.md, reproduction instructions, active workflows and relevant implementation. Inspect the applicable Aether, SEF and CMSP source contracts. Freeze and byte-verify the canonical Constitution and applicable mirrors; execute its workflow and Section 0 gates, including the authorized evolution process. Coordinate existing writers before editing. Keep all durable work committed and pushed to OPB under the applicable branch and review policy; main and optional staging only, no open PR at successful closeout, no force pushes. Inspect exact-head checks and verify publication. No upstream changes outside separately authorized scope, purchases, paid inference, external deployment or new credentials.

OPB evidence at the planning baseline ee068928f226e67f37a2b2ab6883b0d2e2128f36: 1,000,070 neurons and 3,969,350 independent parameter slots are demonstrated capacity, not general intelligence; fresh scaling median improvement is 0.53% versus a 5% target. The shallow arm won all three matched product trials; a 10,001-neuron recovery probe improved over zero but only five cross weights changed. Learned inter-module communication and autonomous structural improvement remain unproven. Continuous experiential learning remains paused. Preserve existing research, results, pins and negative controls. Do not divert, restart or weaken the neural research track.

#### Architecture and scope

Study Rerun's lifecycle, identity, skills, delegation, scheduler, event handling, shared knowledge, proposals, provider abstraction and approvals as functional concepts. Write an original architecture and provenance record. Rerun is AGPL-3.0 with separate commercial components; OPB reserves its rights. No Rerun code, tests, assets, schemas or mechanically translated implementation may enter OPB. Do not assert that an API or language change resolves licensing. Escalate any proposed source reuse separately.

Aether owns domain semantics: agent descriptors, typed message validation, bounded mailbox, task graph, deterministic scheduling decisions, capability dispatch, result aggregation, authority decisions and replay. Reuse qualified Aether and WPAI primitives instead of duplicating SEF scheduling, CMSP rendering or OPB computation. Inspect current Aether stdlib JSON, SHA-256, graph and event helpers, standalone VM, platform scheduler and journal-recovery examples. Pin compatible versions; distinguish available functionality from roadmap.

Host code may supply explicitly scoped input/output, clock observations, persistence and process launch where necessary; it must not implement cognitive scheduling, routing, policy or result semantics on Aether's behalf. Record every boundary and prove denied grants fail closed. Do not rely on bounded task-frame cancellation as OS isolation, atomic persistence or general asynchronous execution. No ambient shell, network, credential access, arbitrary executable selection or external actions. No unrestricted self-editing, live mutation, automatic permission expansion or autonomous publication. Future Pinky/Brain exploratory/executive roles are optional research hypotheses, not prerequisites.

#### First finite milestone — proposed M8 cognitive orchestration pilot

Implement an offline, deterministic, CPU-only multi-agent workload using real existing OPB capabilities. Confirm the milestone identifier does not collide with current roadmap; rename locally if necessary. Use a bounded event loop or replayable tick model, not an always-running service.

1. Specify versioned agent, task, message, capability, result and receipt contracts with explicit identities, state transitions, budgets, provenance and refusal codes. Register at least three different operator kinds, including native neural inference, associative recall and symbolic/constraint reasoning; use a real composite task requiring information from multiple operators. Demonstrate one executive dispatch policy in Aether, not an LLM-generated schedule. Use fixed admitted graphs and weights; no learning or mutation.
2. Implement typed delegation, dependency ordering, result aggregation, resource limits, cancellation/refusal, and deterministic tie-breaking. Bound queue size, task count, messages, depth, work and retries. No dynamic agent spawning or unbounded recursion. Keep external authority and independent validation outside the candidate being evaluated.
3. Implement versioned, integrity-checked journal/checkpoint replay with a host-mediated durable commit protocol where required. Prove cold restart matches uninterrupted execution, duplicate replay cannot duplicate committed effects, and corrupted or stale state is refused. Be precise about atomicity, durability and crash guarantees; do not claim more than tested.
4. Connect the actual Aether seed-to-AETH-to-VM execution path (prefer the qualified standalone C VM where supported). Exercise real OPB operators, not mock output. Keep an independent reference oracle and a simple direct-dispatch baseline. If a missing language or host capability blocks a requirement, investigate bounded authorized alternatives and document the minimal consumer-driven gap; do not silently implement the core in Python or TypeScript.
5. Provide a one-command local reproduction, structured receipts and an inspectable execution trace. CMSP visualization is optional for this slice; if included, it must display real state without becoming computational authority. SEF integration is required only if the selected workload launches managed jobs; qualify the actual route and never substitute a claim of integration for evidence.

#### Acceptance and research design

Freeze the task generator, comparisons, metrics, budgets and stop conditions before primary evaluation. Use disjoint training/development and held-out workloads and preserve all results. Include information-matched direct dispatch, single-operator controls where meaningful, and a homogeneous or conventional orchestration baseline. Do not manufacture a task that structurally favors the proposed system without reporting that limitation.

Require exact oracle parity on the declared valid domain, deterministic replay, correct dependency and authority handling, and zero unauthorized side effects in negative controls. Exercise malformed or oversized messages, unknown agents/capabilities, wrong types, stale versions, missing dependencies/cycles, duplicate IDs, denied authority, exhausted budget, interrupted execution, corrupted checkpoints and cancellation. Report actual wall time, peak process and combined memory where observable, launches, message counts and data movement. Register finite CPU/time/RAM ceilings appropriate to consumer hardware and retain failures; a capacity or correctness pass does not imply superiority. Run existing affected regressions and inspect changed tests and CI for gate weakening. Keep held-out data out of adaptive memory.

The pilot is successful only as a bounded orchestration demonstration, not proof of collective intelligence, learning, general autonomy, AGI or a replacement for language models. If the matched baseline wins, publish that result. Do not introduce M9+ implementation or perpetual infrastructure planning in this invocation.

#### Delivery

Commit a concise design/decision record, original Aether implementation, independent tests, reproducible commands, raw results and failure evidence, a capability/host-boundary inventory, and a clear status/limitations report. Keep existing M1–M7 and neural-scaling work intact. Document any remaining prerequisites, rollback and the next smallest empirical question. Complete the constitutional workflow record, check exact-head CI, verify remote commit/tree, branches and PR state, and disclose any unresolved gate. Stop after the pilot is evidenced or a finite, reproducible blocked checkpoint is published. Do not claim completion where acceptance is open.

