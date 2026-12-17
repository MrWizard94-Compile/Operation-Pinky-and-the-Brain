# Research charter and first delivery boundary

## Hypothesis

A heterogeneous computational architecture combining specialized learning, reasoning, memory and field dynamics may offer useful capabilities or resource advantages over homogeneous alternatives. This is a working hypothesis, not a claim of AGI, novelty, superiority or validated integration.

## Target architecture

The executable graph defines typed ports and explicit state boundaries; composite subgraphs may expose the same interface as primitive operators. Begin with scalar DAGs, then add recurrent/stateful execution under explicit tick semantics. Rendering is an observer, not the computational source of truth. Training, evaluation, mutation and publication are separate authority domains. Architectural edits are candidate data, validated before execution; no unrestricted self-modifying code, credential access or autonomous deployment.

| Project | Candidate responsibility | Status |
|---|---|---|
| [Aether](https://github.com/MrWizard94-Compile/Aether) | Preferred computation and verified execution | 0.37.0 documented; numeric, resource and interoperability probes needed |
| [SEF](https://github.com/MrWizard94-Compile/WPAI-Shared-Execution-Framework) | Bounded run orchestration and receipts | 1.0.0 documented; adapter and target policy needed |
| [CMSP](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform) | Desktop graph interaction and simulated environments | capability inspection pending |
| [EP-GRM](https://github.com/MrWizard94-Compile/Grok-Playground) | Symbolic graph rewriting and learned nogoods | experimental |
| [LWF](https://github.com/MrWizard94-Compile/Claude-Playground) | Bounded workspace and persistent ledger | experimental |
| [THCE](https://github.com/MrWizard94-Compile/Topological-Hydro-Computational-Engine) | Alternative field and discrete topological computation | experimental, independent reproduction needed |
| TSAM / Hephaestus | Constraint-driven synthesis | integration unverified |

Research repositories remain independently testable. Pin and validate an integration at the time it is introduced; no need to complete every substrate before starting.

## Modular architecture and governed evolution

The Director-directed [WPAI Modular Architecture and Governed Evolution Principle](MODULAR-ARCHITECTURE.md) establishes the design direction for OPB and proposes ecosystem-wide adoption through Keeper. Retain CMSP as a foundational composition and environment platform. Design significant capabilities for explicit contracts, localized change, independent testing, versioned composition and qualified replacement. This does not authorize live substitution, continuous learning, or autonomous modification or deployment; existing gates and research boundaries remain in force.

## First milestone M1 — trainable, observable scalar graph

The first milestone is complete only when a real consumer can construct, evaluate, differentiate, train, inspect and restore a small network on CPU. No GPU, speculative infrastructure or advanced editor is a prerequisite. The reference oracle is the first implementation slice, not the whole milestone.

1. Reference scalar DAG: ordered unique node names; input, parameter, add, multiply, stable sigmoid; exact binding names; reject unknown operations, missing/forward dependencies and nonfinite inputs/outputs. Compare gradients to a closed-form oracle and central finite differences; exercise fan-out and negative paths. Scope: trusted in-memory inputs, not a serialized/untrusted graph parser.
2. Aether feasibility: pin source SHA; compile and run real seed→AETH→VM probes for numeric values, deterministic bounded arrays/records, loops and the required math. Record commands, versions, outputs and unsupported features. If the required numerical representation is unsupported, report the actual blocker and seek an approved production approach; do not silently substitute the reference.
3. XOR: fixed 2–3–1 sigmoid topology, seeded initialization and declared loss/update rules. Pre-register a maximum of 20,000 full-batch epochs and require every one of the four XOR outputs to fall on the correct side of 0.1/0.9 thresholds on three fixed seeds. Record loss, predictions, epoch counts and peak memory. This is a toy fit, not generalization evidence. Validate gradients before training.
4. Checkpoint: save graph schema, parameters, optimizer state, seed, step and format version; reject malformed or incompatible state; restore and match uninterrupted training within declared numeric tolerance. No external writes without scoped authority.
5. CMSP consumer: graph view shows actual nodes, edges, activations and parameter values, with step/run/pause/reset controls; validate the real consumer against the graph and exercise invalid edits. Do not claim GUI acceptance from a model-only test.
6. SEF: execute the same bounded task through an authorized, pinned integration, capture its receipt, and exercise cancellation/ceiling paths. Distinguish host-enforced and cooperative limits.

Acceptance: reproduce all six items in a clean checkout with commands and exact inputs. Any unavailable prerequisite remains open, never counted as passed. First slice does not pre-decide the full serialization protocol or substrate ABI.

## Subsequent progression

M2 persistent memory and associative retrieval; M3 symbolic and constraint adapters; M4 isolated THCE falsification against simple baselines; M5 heterogeneous composition; M6 governed mutation with held-out evaluation; M7 bounded simulated embodiment. These are provisional dependency-ordered research directions, not a demand to plan them all now. Each next slice must have a bounded question, runnable artifact, acceptance oracle and termination rule. New planning must answer a material implementation or evidence question.

## Research rules

Preregister metrics, baselines, thresholds, budget and stop conditions before each experiment. Keep failed runs and distinguish exploratory from confirmatory tests. Compare against strong conventional alternatives, including simple algorithms, rather than intentionally weak baselines. Measure wall time, peak RAM/VRAM, accuracy and data movement where observable. Avoid claiming measured silicon energy from modeled data. Target consumer hardware, begin CPU-first and measure before adding GPU requirements. Use held-out tasks and independent validation; a successful toy run does not establish intelligence.
