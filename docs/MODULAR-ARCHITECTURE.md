# WPAI Modular Architecture and Governed Evolution Principle

**Status:** Director-directed architectural principle; recorded in OPB. Proposed for canonical Constitution adoption through Keeper. Not an amendment to accepted constitutional law, a new runtime capability, or a grant of operational authority.

**Canonical law baseline (orientation):** Agents-Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (v7.18.0). **OPB baseline:** 10830b15c4121b8e6672c7b36fabef502bb2d2d8.

## 1. Purpose

Design the WPAI ecosystem so that both human and machine developers can understand, diagnose, test, maintain and improve individual components without unnecessarily disrupting the rest of the system. Preserve CMSP as a foundational composable application and environment platform, not merely a rendering layer or game-specific dependency. Aether, SEF, CMSP and OPB remain independently evolving systems with explicit interoperability contracts.

Modularity supports the research hypothesis that intelligence and its computational environment can co-evolve. It is not evidence that OPB can currently develop software independently or improve itself or its substrate autonomously.

## 2. Governing engineering principle

Every significant computational, operational and environmental capability MUST be independently identifiable, observable, testable, composable, versionable and replaceable wherever technically feasible. Design for localized change, fault isolation, explicit dependencies, and continuity of unaffected functions. Require a documented technical justification and bounded transition plan for material inseparable coupling.

Use the smallest cohesive boundary that serves a real responsibility. Do not turn every function into a service or package, invent duplicate frameworks, or add abstraction merely to satisfy a module count. Existing cohesive implementations may remain until a demonstrated maintenance, integration, isolation or research need warrants extraction. Apply the accepted Constitution's maintainability and quality requirements.

## 3. Ownership and composition

| Platform | Primary responsibility | Examples of independently evolvable units |
|---|---|---|
| Aether | Language semantics, verified computation, compiler and runtime contracts, portable data abstractions | Compiler stages, libraries, numeric kernels, runtime capabilities |
| SEF | Governed operational execution and independent resource/authority enforcement | Backends, job lifecycle, persistence, execution receipts, resource accounting |
| CMSP | Composable application and environment foundations, lifecycle, observation, interaction and simulation | Providers, services, event pipelines, state slices, sensory and action interfaces, inspectors |
| OPB | Cognitive policy, neural and symbolic computation, memory, reasoning and governed research | Neural subgraphs, memory strategies, cognitive operators, agent capabilities, decision and evaluation interfaces |

CMSP supplies reusable composition and environment mechanisms; it does not become the owner of language semantics, cognitive truth or process authorization. SEF supplies operational execution; OPB chooses cognitive work. Use existing qualified primitives before extending the platform that owns a missing capability. A module can itself be a composition. No module may acquire authority merely by becoming a provider or dependency.

## 4. Minimum material module contract

Every newly introduced or materially changed replaceable capability MUST document and verify, proportionate to its actual risk:

- Stable identity, accountable owner, purpose, version and exact artifact/source identity.
- Typed inputs and outputs, errors, invariants, deterministic or nondeterministic behavior, and supported compatibility ranges.
- Explicit dependency graph, resolution rules and resource obligations; reject missing, incompatible or ambiguous providers before effects.
- State ownership, schema, persistence, initialization, migration and recovery semantics; identify shared state and coordination requirements.
- Declared authority, permitted effects and trust boundary; no ambient privileges or implicit permission expansion.
- Observable behavior, diagnostic provenance, failure classification and independent correctness oracles; avoid exposing secrets or private state.
- Lifecycle and replacement policy: whether restart, quiescence, parallel evaluation, or a separately qualified live transition is required.
- Compatibility, integration, negative and regression tests plus a recovery path.

Publish manifests and contract versions using the owning platform's established mechanisms. Keep one source of truth and record the exact resolved composition. Do not impose an unqualified universal ABI on all platforms.

## 5. Operational continuity and replacement

Prefer maintaining unaffected functionality while a candidate is evaluated separately. Where replacement is technically feasible, require a known-good composition, explicit dependency compatibility, independently verified state handling, a bounded transition, and recovery or rollback evidence before acceptance. Preserve historical artifacts and reader compatibility where promised.

For stateful components, assess in-flight work, outstanding effects, resource ownership, schema and numerical compatibility, and irreversible operations. If live replacement cannot preserve those invariants, use a documented quiescent or offline maintenance boundary. A replaceable interface is not proof of hot swapping, zero downtime, isolation, transactional migration, or exactly-once effects. Make only the claims actually tested on the intended runtime.

Do not change shared trust anchors, acceptance gates, authorization policy, or the accepted production compiler/runtime as a side effect of candidate evaluation. A failure must not silently change other components or authorize fallback outside the admitted configuration.

## 6. Research direction and constraints

The long-term research question is whether a specialized intelligence can identify limitations in itself and its native environment and contribute useful, independently assessed improvement proposals. Modularity makes causal attribution and independent evaluation more tractable. It does not establish intelligence, software engineering competence, sustained improvement, or a guarantee of safe replacement.

Keep candidate evaluation separate from production state and independent acceptance. A proposed change cannot modify its own evaluator, permission boundary, trusted baseline, held-out data, or promotion criteria. The Human Director and existing authorized governance remain the authority over consequential changes. Preserve negative findings and reject unsupported improvement claims.

This principle does not lift OPB's pause on continuous experiential learning, authorize self-modifying code, autonomous deployment or publication, external actions, purchases, or a new execution route. Existing research bounds and project-level gates remain intact.

## 7. Adoption and verification

Apply this principle incrementally to new and materially changed components. Review existing boundaries when touched or when a demonstrated defect warrants action; avoid an ecosystem-wide rewrite for cosmetic compliance.

| Review question | Required evidence when applicable |
|---|---|
| Can the capability be understood and tested independently? | Published contract and independent behavioral tests |
| Can a consumer resolve a compatible component? | Exact-version composition and real consumer test; missing/ambiguous/incompatible dependency negatives |
| Can a fault be located? | Actual diagnostic and trace identifying the failing component and effect boundary |
| Can a replacement preserve the supported contract? | Matched baseline/candidate and downstream regression evidence |
| Can unaffected functions remain available? | Measured lifecycle/availability evidence on the actual supported route, or explicit maintenance boundary |
| Can persistent state survive the transition? | Migration, interruption, recovery and applicable rollback tests with retained old reader or state |
| Can a candidate remain within authority? | Denial tests and independent enforcement evidence; no evaluator or gate weakening |

Record PASS, FAIL or reasoned N/A for applicable checks. A component that is tightly coupled by necessity must document the coupling, change impact and supported maintenance boundary. Do not equate a clean module test with end-to-end acceptance.

Use the next real platform integration to qualify these requirements; do not add speculative infrastructure merely to formalize the principle. Current technical evidence and outstanding platform defects remain in [CONVERGENCE.md](CONVERGENCE.md). Existing charter and prior evidence remain in force.

## 8. Keeper proposal — canonical engineering law

Proposed canonical home: `law/ENGINEERING.md`, under existing `ENG-CODE-001` (not a new protected rule or parallel law). The following text is proposed for review, reconciliation with adjacent rules and versioning by the authorized Keeper:

> Design significant computational, operational and environmental capabilities as cohesive, independently identifiable, observable, testable, composable, versionable and replaceable modules wherever technically feasible. Document stable contracts, explicit dependencies, state ownership, authority and effects, compatibility, supported lifecycle and recovery boundaries. Prefer localization of changes and continuity of unaffected functionality; justify necessary coupling and maintenance boundaries. Verify material replacements at the intended consumer with independent behavioral, compatibility, failure and applicable state migration and recovery evidence. Do not claim live replacement or uninterrupted availability without demonstrated lifecycle evidence. Keep candidate evaluation independent from production authority and acceptance criteria. Modular decomposition does not authorize new capabilities, weaken verification, or justify speculative abstraction.

Rationale: the G1 convergence assessment documents redundant or incomplete platform responsibilities, bounded graph recovery, and a managed-execution capability mismatch. The Director's explicit modularity direction generalizes the ownership and replaceability lesson across WPAI. A falsifier is a component described as replaceable that fails its actual consumer contract, loses committed state, requires undocumented shutdown, or expands authority through substitution. Review against ENG-CODE-001, ENG-FW-001, TEST-BEHAVIOR-001, DOC-ADR-001 and the accepted security/lifecycle requirements; do not weaken Rule of Three or other protected requirements.

Keeper alone integrates canonical amendments. This document records the proposed wording and review oracle, not an accepted version or validated release patch. Keeper must reconcile existing queued proposals, validate the actual amendment and source snapshot, publish through the canonical review slot, verify exact-head checks and propagate mirrors before claiming adoption.

## 9. Publication and evidence boundary

This is a documentation-only architectural decision, not implementation or technical acceptance. The proposed principle is grounded in the Director's instruction to retain CMSP and modularize the ecosystem, the existing charter, and the convergence assessment. No executable behavior, research freeze, acceptance gate, authority, dependency pin, or canonical law is changed by this document. The canonical text was inspected through the GitHub connector; full byte-exact mirror validation and the canonical amendment suite are not established by this publication. Independent Keeper acceptance and downstream adoption remain open.
