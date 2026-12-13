# OPB as a platform consumer · 2026-12-13

## Source audit and order of work

Frozen main revisions from Git. OPB 4f1f87988026cd342945eb5c3eb816a15eba5d8d,
Aether a8d9ec541bdff26c697c367536490dfbc7afc8b2 (staging 3b5211128001ae5ae9c44c6cf2579242f18277c4
is separate arithmetic work), SEF 586f3e060ed14c3e147a684bbbf3b72122bde106,
CGP 91a4c261cc5004dec520fe9eae9a295256b87f61. Rerun HEAD
bd9b528d0844a62c808fe35961ace50cd3d20fa0 supplies the observation and
replay idea only. No Rerun dependency. OPB had only main, zero open PRs
and two successful applicable workflows. No sibling publication or
maintainer signoff. Use expected-parent writes and stop on concurrent edits.

### Ownership matrix

Paths are relative to the named projects. D means directly observed in
source or tests, H means prospective. Existing behavior is retained until
the listed migration gate passes. OPB entries under orchestration unless
otherwise indicated. A = Aether, S = SEF, C = CGP.

| Capability and current implementation | Owner, classification | Existing support, gap and current handling | Minimal change, migration gate and other users |
|---|---|---|---|
| Cognitive allocation, network.ae | OPB, correctly owned | D typed ready queue over A stdlib/event_stream.ae. Priority and fallback are domain decisions | Keep in guest. Require original three traces on replay. Other consumers reuse event frames |
| Operational scheduling, runtime.py | S, already supported for admitted plans | D execution_core.py and A platforms/sef/scheduler.ae plan steps. Local trials invoke one trusted VM serially | Map a whole graph to one closed operation after qualification. Verify one launch, reject extra steps. Reusable by build jobs |
| Process lifecycle, restart.py | S, platform defect | D Windows Job Object pilot, Linux qualification inconsistent below. Local subprocess exits only | S1 before any managed Linux migration. Every CLI workload benefits |
| Capabilities, configure.py and integrations/sef/pilot.py | OPB + S, correctly owned | D eight guest kinds vs execution_contracts.py sealed registry, execution_policy.py and declarative_plans.py. No client-selected commands | Retain two scopes. Unknown kind or extra field must refuse before dispatch. Pattern for tools |
| Messages and errors, network.ae | A + OPB, integration deficiency | D positional bytes and status codes. stdlib/json.ae, json_canon.ae and integer_result.ae do not define OPB wire schema | Publish typed adapter only when second consumer needs it. Round-trip v1 and reject truncation, extra bytes and port swaps. Useful to trace readers |
| Records, collections, network.ae slot and descriptor | A, speculative future requirement | H generic container need unproven. Bounded Bytes, event stream and graph library suffice here | Keep fixed storage. Benchmark a second consumer before adding generics. Require ordering and bounds parity for shared queues |
| Package composition, runtime.py assemble and persistent.py | A, integration deficiency | D local package projects exist, C99 slice assembles pinned source units into one forge input | Compare native project build and closed imports with current seed on both graphs and legacy receipts before retiring assembly. Benefits CGP and SEF packages |
| Runtime and resources, cost.py and persistent.py | S + A, missing reusable functionality | D subprocess deadlines, call counts, RSS samples. S Class B memory hard cap unavailable. Samples cannot enforce aggregate memory | S1 then require an OS quota breach to terminate the complete job and identify cause before advertising hard limits. Useful for compilers |
| Cancellation, network.ae | OPB + S, correctly owned | D task-boundary stop and exhausted allowance differ from execution_backends.py process cancellation | Preserve both outcomes. Require no further dispatch and independent process cleanup on managed cancellation. Batch consumers |
| Supervisor state, supervisor.ae and persistent.py | S + OPB, missing reusable functionality | D trusted SQLite intent and acknowledgement outside worker. SEF plan receipts alone cannot recover this state | S2 after S1 for operational reuse. Retain OPB verifier. Benefits interrupted workflows |
| Transactions and recovery, runtime.py and restart.py | S for durable job mechanism, integration deficiency | D SQLite FULL, stale generation check, fresh process. No graph attachment at baseline | E first. Then S2 with old journals read-only. Enables verified artifact publication |
| Numerical execution and transfer, docs/EXCHANGE.md and S4-PRECISION.md | OPB + A, speculative future requirement | D trials include partitioned state and precision comparisons. H new tensor runtime needed. Paging remains available | Keep pinned CPU path. Only propose bulk transfer after profiling. Compare bytes, gradients, held-out loss and restart on same checkpoints. Other numeric apps |
| Visualization, integrations/cgp/host.mjs and view.mjs | C + OPB, already supported | D Foundations host.ts, dispatch.ts callService, real browser activation and weight lab in M1. No graph trace consumer | C1 after E. Reuse apps/console and desktop shell contracts. Other simulations gain replay |
| State and events, integrations/cgp/native_view_bridge.py | C for display, integration deficiency | D Foundations save.ts, save-zone.ts, publish and runPipeline. Cognitive snapshots remain external | Save only view cursor and digest. Reject mismatched restore, reproduce event order without rerunning effects. Debuggers |
| Observation and action, M7 and CGP provider | OPB policy + C simulation, correctly owned | D closed local actions and native observations. H interactive teaching | Keep loopback only. Require authenticated serialized commands before wider access, deny unknown effects. Simulation evaluation only, teaching deferred |

### Platform tickets in dependency order

**E now.** Graph identity is missing at the commit boundary. Existing tools
suffice. Reuse the native supervisor, graph, SHA-256 and SQLite write.
No independent process manager, platform API expansion or upstream edit.

**S1 before managed Linux.** From SEF work/wpai-exec on Linux run

```python
import execution_backends as b
g = b._WindowsJobGuard()
print(b.ManagedSubprocessBackend.capabilities.supports_current_platform(),
      g.handle, g.active_and_total(), g.terminate(), g.wait_empty(0))
```

Observed `True None (0, 0) True True` without starting a process.
execution_backends.py lines 152–196 skip OS ownership off Windows, lines
408–436 kill/wait on the direct child and lines 509–523 advertise hard
tree cleanup. This proves a capability mismatch, not a measured orphan.
First require refusal before launch on any unqualified OS and align
metadata with enforcement. Preserve Windows M1 tests. Qualify Linux
separately with a host-owned job boundary established before user code,
a descendant holding a pipe, parent exit, timeout, cancellation, failed
attachment, bounded output and repeated zero-live checks. Deny missing
kernel authority. Never infer cleanup from exit alone. Keep W1/W2,
private registry, Class C and provider gates intact.

**S2 after S1.** Offer an optional durable envelope keyed by owner,
execution, policy, operation version and input digest. Compare-and-set
one intent against acknowledged generation. Atomically attach a result
digest to the effect where supported. On restart return verified,
unresolved or refused with versioned receipt and resource counters.
Require six crashes, stale and substituted records, duplicate delivery,
caller cancellation and read-only legacy receipt import. OPB validates
cognitive truth. SEF cannot authorize an action from its own cache.

**A1 independent diagnostic repair.** [Exact input](convergence/branch.ae.txt).
In a runtime.build directory copy it to branch.ae, then run
`./vm forge seed.aeth branch.ae branch.aeth`. Exit 1, `AETH C99 VM error: conflicting stack or local state at join`.
Moving y above choose as a mutable zero and revising it in the branch
forged and verified (OK weaves=1). crates/aether-core/src/lib.rs:9044
restricts bind to the root. runtime/aether_vm.c:678–694 sets allocation
and liveness only along the taken path. Lines 792–809 require equal
operand types and both bitsets at merge. The emitted branch therefore
fails even with an unused Whole. Aether's
docs/research/cross-package-ledger-calibration records the same diagnostic
split and the valid Gate Drill terminal-return counterexample. This
supersedes M8-EXEC's tentative suggestion to relax joins. Diagnose
continuing branch binds at their source in the seed module path before
emission. Require original and nested cases to refuse with source span,
no artifact, hoisted and terminal controls to retain supported behavior,
move/borrow lifetime errors, uninitialized reads and incompatible live
stacks to remain rejected. Compare seed, bootstrap where supported,
project CLI and independent C99 execution on positive artifacts. Allowing
new lexical locals across joins would require a separate language decision.

**C1 after E.** Consume a verified read-only projection through two
Foundations modules. OPB supplies version, execution, graph digest,
task ID, kind, status, value, receipt and recovery disposition. CGP
subscribes using publish, requests details via callService and renders
grouped graph, lifecycle, message edges and selected sensor or parameter
details only when present. Test actual saved evidence in console and
desktop, cursor scrub, deterministic replay, tamper refusal and zero
worker launches during viewing. No synthetic activation, training or
environment grant. See M1-INTEGRATION.md for prior pilot boundaries.

## Preregistration E

Freeze implementation before primary. Develop on 103. Use fresh suites
1009 and 1013, 48 goals from disk.corpus, exclude previous M8 cues.
Use graph_trial formula sampling on each goal. Cycle the three graphs
by group of six. Each graph sees each boundary at least twice. Start
with an empty acknowledged history and commit a single graph terminal
attachment with generation one of the existing M8 journal. Exit before
intent, after intent, inside the transaction, after commit, after
acknowledgement and after retirement. Two fresh reads per exit.
Compare every committed trace with the independent conventional DAG,
Python SHA-256 and exhaustive mask validity using identical inputs.
Require exact journal, supervisor and recovery bytes, unchanged worker
on both reads, 16 unresolved, 8 idle empty and 24 acknowledged.
Require rejection of graph substitution, execution swap, altered trace,
receipt, stale acknowledged worker and duplicate commit. No unexecuted
acknowledgement. Stop on any mismatch, preserve failures. CPU Linux,
600 s evaluation, 30 s per invocation, 90 s per build command, 700 VM
calls, 512 MiB each and 768 MiB summed peak proxy. Report time, launches,
wire bytes and RSS. No performance comparison between unlike obligations.
Keep M8-EXEC's enumeration result and paused learning unchanged.

Development on 103 passed 24 cases, nine negative controls and 133 VM
calls ([raw](convergence/development.json)). An earlier forge of binding.ae
failed with the same join diagnostic when a conditional consumed values
using move on one path. Borrowing those inputs on both paths verified.
Preserve this ownership check. No legacy transport limit changed. The
two new entry points alone admit up to 768 bytes for paired proofs.
