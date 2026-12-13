# Persistent supervisor and bounded graph trials · 2026-12-13

## Registration

Starting OPB ab7a4250f35d665207ad5c5a4e49ba1d32aeeb18. Use stock Aether
a8d9ec541bdff26c697c367536490dfbc7afc8b2. No promotion, learning,
publication by the guest or upstream edits. Freeze each implementation
before its primary evaluation. Stop on mismatch, preserve failures.
Use Linux local CPU, file-backed SQLite FULL, 90 s build steps, 30 s per
call, 600 s per study, 512 MiB host or child, 768 MiB summed peak proxy,
at most 700 VM calls per study. Develop on 103 only.

### A · Prerequisite

24 fresh goals (seed 967), four per termination window. Start from one
committed and independently acknowledged generation. Terminate before
intent, after durable intent, inside the second write before commit, after
commit before acknowledgement, after acknowledgement before retirement,
and after retirement. Restart in a new process from separate authority,
supervisor and worker stores. Require exact oracle rows, no change to
committed effects, no acknowledgement of absent work, stable repeated
recovery and explicit unresolved intent when ambiguous. Contrast the
old stale-generation retry. Reject corrupted storage, wrong identity,
changed goal or policy, mismatched history, invalid generation or phase,
malformed intent and stale or advanced worker. No automatic resubmission.

### B/C · Only after A passes

One native executive, at least two distinct admitted graph configurations.
Solve five-variable configuration requests with CNF requirements and
memory and neural hints. Try a proposed configuration, verify and permit
bounded alternative search only under an explicit grant. Require both
successful first choices and failed proposals recovered by an alternative.
Include unsatisfiable cases. Verify returned masks independently.
Compare a single proposal, fixed M8 as a proposal source, direct native
enumeration and a conventional deterministic DAG on identical data.
No speed or heterogeneous superiority claim for unmatched work.

Use fresh suites 971 and 977 (48 total), excluding past cues, with
deterministic randomized constraints. Require exact analytical and
conventional parity on all graphs, identical native replay, durable
readback, typed denials for invalid descriptors, dependencies, authority,
cancellation and budget faults. Report outputs, timings, launches, messages,
wire bytes, RSS and adverse results. Keep earlier studies unchanged.
Rollback by removing this additive study.

**A preflight amendment before any primary restart.** The original
[freeze](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/956c51884b5ea350f63cea56dd4c02de56b962ca)
stopped locally and in CI on 13 of 16 prefixes. A balanced suite has only
12 neural-negative slots and cannot cover 15 distinct negative prefixes.
Keep all seed 967 cases and add 983 and 991 under the same design for
72 total, 12 per window and 610 guest calls plus four build launches.
Keep all 16 prefixes mandatory. [Failure](M8-exec-preflight.json).

### Phase A technical exit and B/C design freeze

[Corrected executable](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/caf00f63e75c3c68200d31d1f14747f3b74559a6)
passed locally and [on CI](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49117263976).
[Raw](M8-exec-A.json) · [Development](M8-exec-A-dev.json) · [Before instrumentation](M8-exec-A-smoke.json).
72 exits, 144 independent cold reads, 24 unresolved cases, 12 idle at
one and 36 idle at two. All 12 negative controls passed. The run took
25.79 s with 490 transition and 120 worker launches, 202,288 bytes in,
31,390 out. Host and maximum child peaks 16,256 and 44,976 KiB.
The individual correction replaced a CI count line and the gate checker
flagged it. The original 24-case/210-call check is restored per suite
including shared controls alongside the aggregate guard. The disclosure
in GATE-CHANGES.json follows the correction, a governance timing gap.

B/C tasks are binary option configuration under eight clauses of one to
three literals. Draw signs and distinct variables independently per clause
using deterministic seeds. Observe satisfiable and unsatisfiable requests
without selecting examples by outcome. Two graphs try a sensor-derived
proposal, with the second also checking its high-bit alternative. A third
uses enumeration alone. Require exact deterministic trace and verified
answer per graph. Compare feasibility and validity, not identical masks
across different strategies. Exhaustive search spans 32 masks. Compare
fixed M8's majority bit as one hint in a proposal on the same data.
Bound graphs at 12 ordered descriptors, 12 ready slots and 24 messages.
Repeat every graph from a saved request. Direct enumeration and proposal
controls have different output obligations, so no timing advantage will
be inferred.

## Results and interpretation

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/61b7fbbdd9e77f6cdee11d4f0ac63e0c0277a4c8) ·
[Graph freeze](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/50799c2d656364d104c2fa3d544e55e61b358cb3) ·
[CI](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49117791409) ·
[Primary](M8-exec-B.json) · [Smoke](M8-exec-B-smoke.json) · [Development](M8-exec-B-dev.json)

All three graphs matched the independent Python topological sort, priority
heap and Boolean oracle on all 48 requests, including every scheduled
result. All 144 saved requests replayed exactly. All 48 retry prefixes
stopped after three tasks and reproduced the full trace on continuation.
The comparator checks every possible mask against every formula. Of 48
formulas, 27 were feasible and 21 had no solution.

| Strategy | Valid choices on 27 feasible requests | Limitation |
|---|---:|---|
| Single context, memory and neural proposal | 2 | No fallback |
| Fixed M8 majority replacing context in the proposal | 3 | Advisory only |
| Proposal then search (retry) | 27 | Required search on 25 feasible requests |
| Parallel candidates in a serial schedule (branch) | 27 | Flipping bit 4 rescued two, search rescued 23 |
| Search and verification (solve) | 27 | No hints |
| Direct Aether enumeration | 27 | No task trace |

The 21 infeasible requests exhausted search on all three graphs and direct
enumeration. A failed hint alone says nothing about feasibility. For example,
seed 971, execution 121, admits masks 7, 10, 11, 14 and 15. Both 0 and 16
failed verification. With permission, search returned 7 and the separate
verifier accepted it. Without permission the denial control propagated an
unavailable input and ended in code 69. No association was built into
the draw between sensor features and constraints. This measures dispatch
and recovery. There is no demonstrated need for heterogeneous hints, no
learning and no evidence of cognitive superiority.

### Local measurements

3.798 s including build and controls. Host and maximum child peaks were
16,384 and 46,220 KiB (separate high-water marks including compilation).
495 guest launches including 15 control calls, 350 graph calls in total,
49 continuations, 48 fixed and 48 direct. VM payloads totaled 91,353 bytes
in and 12,865 out, excluding SQLite and process overhead. Every completed
graph database occupied 8,192 bytes in this run.

| Graph | Logical messages | Native + persist ms | Read + replay ms | Reference ms |
|---|---:|---:|---:|---:|
| retry | 672 | 7.793 | 2.328 | 0.121 |
| branch | 960 | 7.651 | 2.358 | 0.125 |
| solve | 192 | 7.418 | 2.233 | 0.106 |

Medians over 48 requests per row. Messages count one task and one status
per slot on the first execution, including skips and failures. These are
internal events. The host sends one batch per graph. The Python comparator
runs in memory. Fixed and direct controls omit graph persistence and
verification obligations. None of these timing differences isolates the
cost of orchestration. Additional branching increased work even where
the ultimate answer was unchanged.

## Contracts

**A.** The trusted launcher supplies protocol, supervisor, execution,
capability and policy bytes, six read-only controls and a 129-byte goal.
Execution IDs are local to a private run directory. A separate supervisor
database binds this identity to phase, acknowledged generation, outstanding
generation and all acknowledged receipts. The worker stores only ordered
commits. Aether compares both identities, validates transitions and
recomputes the permitted receipt history. The host reads the worker
without write authority during recovery. It persists an intent before
dispatch and an acknowledgement before retirement. One outstanding
generation is permitted, up to three total.

The owner exits in a subprocess at each registered boundary. Each cold
process opens the independent files afresh. An exact prior prefix with
pending intent remains unresolved without retry. One matching new commit
allows acknowledgement and retirement. A mismatch refuses the operation.
An older journal below the acknowledged generation fails. A journal
rolled back to the acknowledged prefix with an outstanding intent cannot
be distinguished from absent work. No new effect is issued in either case.
The tested effect is a local SQLite commit. SHA-256 detects accidental
damage. Freshness depends on retaining the independent trusted state.
Simultaneous rollback, malicious storage, concurrent writers, power loss
and distributed exactly-once effects are outside the evidence.

**B/C.** [Descriptors and adapters](../orchestration/configure.py) supply
data to [one native executive](../orchestration/network.ae). A five-byte
header carries version 1, external search grant, cancellation tick (255
disabled), budget and descriptor count. After the goal come eight
zero-padded literal triples (1–5 positive, 9–13 negative). Each five-byte
descriptor contains version, kind, two earlier source IDs (0 absent) and
priority 0–3. One-based position identifies each logical agent instance
within that graph. The registry admits recall, classification, proposal,
alternative, verification, conditional search, verified choice and
unconditional search under grant. Typed ports separate signals, masks and
verified outputs. The native ready queue selects lowest priority number
then lowest ID. Cancellation and exhaustion stop before the next dispatch.

The response holds code and value followed by four-byte events (ID, kind,
status, value). Statuses 1–5 mean produced, rejected, skipped, denied and
unavailable dependency. Value 32 means no mask. Only exhaustive coverage
justifies infeasibility. Codes 60–68 refuse invalid requests, 69 denies
search, 70 cancels, 71 exhausts budget and 72 refuses a bad continuation.
The adapter saves the request and trace with a checksum. An explicit
continuation rechecks caller scope, replays the saved prefix in Aether
and reruns pure tasks under a fresh allowance of 12. It returns a result
and leaves the prefix intact. This is deterministic reconstruction.
Phase A still journals fixed M8 work. General graphs have no external
effects, independent persistent agent processes or arbitrary code loading.

### Reproduction and remaining work

Use Linux, Python 3.11+, SQLite, a C compiler and a local Aether checkout
at the pin above. Run from the OPB root. The scripts check input hashes
and use disposable local directories. Redirect stdout to preserve raw
records. The workflow additionally compares deterministic fields.

```sh
python3 -B -W error orchestration/restart.py --aether ../m8-aether > /tmp/restart.json
python3 -B -W error orchestration/graph_trial.py --aether ../m8-aether > /tmp/graphs.json
(cd reference && python3 -B -W error -m unittest discover)
python3 -B -W error -m experiments
```

During development a file overwrite broke the GRAPHS import. The adapter
was recovered before the graph freeze. The public experiments command
also failed from the reference subdirectory and passed from the root.

Aether's pinned verifier reported `conflicting stack or local state at join`
when forging this minimal branch using `./vm forge seed.aeth branch.ae branch.aeth`
in a build directory prepared by orchestration/runtime.py.

```text
world test
weave main [] -> Whole:
  bind x <- 1
  choose same x 1:
    bind y <- 2
  yield x
```

The native workaround initializes mutable locals before branches.
A reusable upstream improvement could discard dead branch-local state
at joins. Require this example and nested branches to forge, retain
rejection of uninitialized reads and incompatible live stack types, and
rerun the existing corpus. No upstream change is needed to run this slice.

**SHA-256 decision.** Keep stock as default and retain the qualified
opt-in provider. [Seal](M8-SEAL.md) found 31.19% fewer instructions,
23.60% local and 28.34% CI latency reductions for 5,535 additional
artifact bytes. [Disk](M8-DISK.md) reported 22.37% clean and 21.38%
interrupted local reductions. [ACK](M8-ACK.md) recovered all 144 replies
across both providers. This new supervisor study used stock only.
Default promotion still needs scoped recovery parity and acceptance.

**Governance remains partial.** Canonical main 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6
(v7.18.0) matched 26 isolated mirror files and loader checks. The five
preceding M8 workflow records remain partial. Their five Keeper proposals
apply individually to the pin and overlap in version metadata. The
[new proposal](M8-exec-Keeper.patch) also targets 7.18.1 in isolation.
Source validation, evolution screening, application with --unidiff-zero
and 224 tests (one platform skip) were checked. None is accepted law.
Independent Keeper review, reconciliation, wider installations and branch
enforcement remain open. The branch scripts lacked authenticated gh access.
Remote inspection showed only main and zero open pull requests.
[Workflow record](M8-exec-workflow.json) covers the tested implementation.
No sibling repository was published or modified upstream.

**Next experiment.** Bind one versioned graph digest and its verified
terminal trace to the Phase A supervisor. Kill the owner at the same six
boundaries and require unchanged committed output, rejection of a swapped
graph and explicit unresolved status for absent commits. Keep all learning
paused.
