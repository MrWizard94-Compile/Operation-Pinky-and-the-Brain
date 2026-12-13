# M8 · A bounded Aether executive

## Registration before evaluation

The [Director handoff](AETHER-COGNITIVE-ORCHESTRATION.md) at
9872548d76fdc04c930647ec224e2356df53fe88 follows M7. This pilot
leaves the neural studies, memory contents and mutation authority unchanged.
There is no model training, external action, cognitive service or M9 work.

Can a grant-free Aether guest delegate two independent observations and
use both results to resolve a constraint, with deterministic recovery?
A fixed offline decision asks whether at least two of three observations
support admission. M7 exact associative recall over two M2 keys, M7 neural
admission over the cue and a context bit feed a three-clause M3 Boolean
constraint. The output is a bit in a receipt, never an actuator command.

### Frozen criteria

* M8-1. Exercise all eight combinations of evidence, each with three
  priority conditions (memory first, neural first, equal priority).
  Use three distinct suites seeded 811, 821 and 823. Shuffle descriptor
  order and task IDs, vary cues, distractors and key order. Exclude all
  development cues and repeated cues. Develop on seed 101 only.
  Freeze generator and implementation in Git before any primary run.
  Require exact per-agent results, directed message order and decisions
  on all 72 cases against a separate analytical oracle. No fitting.
* M8-2. Compare all cases with the same native calls in direct order,
  an independent conventional ready-queue executor, and single-bit
  controls. Report negative findings. No superiority threshold.
* M8-3. Require byte-identical final receipts when continuing from both
  nonterminal prefixes in cold VMs, and idempotent terminal replay.
  Check actual disk recovery after process interruption, duplicate
  commits, corruption, wrong input and stale generations. Keep the trusted
  generation outside the guest checkpoint.
* M8-4. Require typed refusal and no journal change on malformed, oversized,
  duplicate, unknown, cyclic, mistyped, unauthorized, over-budget, stale,
  corrupt and cancelled work. No host grants, no arbitrary worker paths.
* M8-5. Linux CPU only. Three registered workers, three tasks, two ready
  slots, six messages, two levels, three logical dispatches per invocation
  including replay, no retries. Stop on first mismatch or exhausted limit.
  At most 700 VM calls, 30 s per call, 90 s per build step, 600 s for the
  evaluation, 512 MiB per measured host or child peak and 768 MiB combined.
  Record guest launches, wire bytes, timing, RSS and message counts. Keep
  failures. Run inherited reference tests and the existing quick check.

Use accepted Aether a8d9ec541bdff26c697c367536490dfbc7afc8b2, its seed,
standalone C99 VM and standard library. Use only trusted pinned builds.
The host mediates byte I/O, bounded process calls, measurement and durable
storage. Roll back by reverting this additive pilot. Keep existing research
and prior checkpoint formats intact.

## Observations · 2026-12-13

**The pilot met the five technical criteria on the registered workload.
Governance closeout remains open.** The executive provides a record of who
answered, which inputs the solver used and whether a prior result can be
replayed. On this small graph direct dispatch was just as accurate and much
faster. Use it when those records and controls are unnecessary.

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/3dbaa99ac162d8bfe5f4179a6679078aa6565698)
preceded the [frozen implementation and generator](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/be503f51fcafe87b0900cb86ba382a77e4c4b841).
[Native CI](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49102802027)
passed on that implementation. The experiment used a clean Git archive of
that revision. Raw outputs include [development](M8-development.json),
[primary](M8-results.json) and [replication](M8-repeat.json).

| Method | Correct decisions | Median wall time per fresh decision |
|---|---:|---:|
| Aether executive with receipt | 72/72 | 8.533 ms |
| Aether direct, same admitted input and workers | 72/72 | 1.621 ms |
| Python conventional DAG comparator | 72/72 | 0.0485 ms |
| Memory alone, neural alone, context alone | 54/72 each | Derived from input factors |

The native times include input write, a cold VM launch and response, excluding
compilation and SQLite commit. First position alternates. The conventional
comparator runs in process without validation, VM startup or durable receipts.
Its time is descriptive. The native difference includes hashing and extra
output. These measurements do not isolate scheduling cost. The design forces
each observation to matter on some cases, since any two can outvote the third.
A simple majority function with the same observations also suffices. This
experiment cannot establish a need for multiple agents, intelligent planning,
generalization to other tasks or a learning advantage.

* Each seed passed 24/24. Recall went first 41 times and inference 31.
  All 432 messages in the 72 full traces matched the predicted order,
  delegation and results. The two partial histories per goal yielded 144/144
  byte-identical final recoveries. All 72 terminal retries matched too.
* The interrupted writer exited 73 between INSERT and COMMIT. The reopened
  database retained only generation 1. Continuing to 2 and 3 agreed with
  an uninterrupted guest. A second terminal commit left exactly three rows.
  A mismatched expected generation, cancellation, a changed goal and a
  corrupted stored digest could not advance the journal.
* All 32 named packet controls gave the expected single-byte status.
  The direct arm also refused all eight control-policy violations. No
  refused work added a row. Oversized host input and a non-allowlisted
  entry were rejected before launch. The host-read fixture failed to
  forge with `only total guest weaves are supported`. Its canary was
  unchanged. Observations cover these effects within the private workspace.
* One primary evaluation took 6.905 s including 0.939 s build. 474 executive
  and 80 direct launches transferred 87,052 bytes in and 23,144 out (VM
  payload only). Add two VM build operations, one denied forge and one C
  compilation. This includes controls, replay and the dying writer.
  Linux high-water observations were 15,360 KiB host and 46,280 KiB
  maximum child including compiler. Their sum of 61,640 KiB is a proxy,
  not a synchronized process-tree sample. The crash test also forks a
  Python writer. No simultaneous RSS measurement or OS memory sandbox is
  claimed. Resource checks sample after calls and stop on excess.
* The repeat took 7.010 s. Goals, build hashes, oracle results, every
  trace and stored receipt, recovery, denial and call sizes matched after
  dropping timing and RSS. Native medians were 8.704 and 1.693 ms.
  The repeat measures determinism on the same cases. Reserve new seeds for
  future design decisions.
* Environment reported AMD EPYC 9V74 x86-64, Linux 6.18.64, GCC 14.2.0,
  Python 3.12.16 and SQLite 3.53.1. Execution is serial, CPU only.
  No GPU, LLM, provider, new credentials or external service participated.

## Reproduce and inspect

Use Linux with Git, `/usr/bin/cc`, Python 3.11+ with SQLite and a trusted
Git checkout of [Aether at the M8 pin](https://github.com/MrWizard94-Compile/Aether/tree/a8d9ec541bdff26c697c367536490dfbc7afc8b2)
at `../m8-aether`. In a fresh sibling checkout select that commit with
`git -C ../m8-aether switch --detach a8d9ec541bdff26c697c367536490dfbc7afc8b2`.
Leave older research checkouts at their own pins. From OPB run

```sh
python3 -B -W error orchestration/pilot.py --aether ../m8-aether > /tmp/m8.json
```

Add `--dev` for the 24 development cases. No packages need downloading
during execution. Inspect a published case without compiling anything with

```sh
python3 -c 'import json; d=json.load(open("docs/M8-results.json")); print(d["summary"]); print(d["cases"][0])'
```

In the first case, run 25, memory task 2 returns 0, neural task 1 returns
0, then symbolic task 3 returns 0. Each `trace` entry is
`[agent,task,result]` verified against the native receipt. `goal`,
`prefixes`, `direct` and `receipt` hold the actual bytes in hex.
`call` indexes `calls` starting at zero. Each call lists entry, input
bytes, output bytes, seconds, host and maximum child KiB. The first two
calls in each block are direct and full in alternating order, followed by
prefix 1, resume 1, prefix 2, resume 2 and terminal replay. Named negative
responses are hex in `controls`. `recovery` stores the separate disk trial.

The [runner](../orchestration/pilot.py) builds an analytical oracle from a
unique matching value of zero, the only binary prefix with logit above
log(9), and an integer vote count. The independent conventional executor
uses Hamming ordering, floating logistic inference, Boolean logic and
`TopologicalSorter` with a heap. No comparator output is an input to
the guest. The generator excludes seed 101 cues and repeats, shuffles
IDs separately from rows and varies priority and distractors. Only two
neural prefixes occur in this deliberately balanced factorial experiment.
There is no training set because nothing is fit. Each goal supplies a
read-only memory image. Held-out inputs never enter adaptive state.

Inherited checks passed with `(cd reference && python3 -B -W error -m unittest discover)`
(98 tests) and `python3 -B -W error -m experiments` (existing quick path).
No prior source, research pin, threshold or workflow was replaced. The full
historical scaling program was not repeated.

## Decision record and protocol v1

[executive.ae](../orchestration/executive.ae) implements a closed registry
and an event loop. Agents are distinct logical principals linked to existing
OPB code in one trusted guest. They share an immutable goal and exchange
typed messages. They have no separate OS identities or private persistent
personalities. The executive decomposes only this admitted task shape.

| Principal | Capability | Input | Result | Implementation |
|---|---:|---:|---:|---|
| 1 recall | 11 | 21 cue and bank | 31 exact acceptance | M7 exact_memory_signal and M2 distance |
| 2 inference | 12 | 22 cue | 32 threshold bit | M7 neural_signal and M1 fixed-point sigmoid |
| 3 constraint | 13 | 23 typed replies and context | 33 satisfaction | M3 cnf_holds |

All fields below are unsigned octets unless specified. Identity is scoped to
the protocol, immutable goal, run and task. Each registry entry occurs once.
The operator graph and neural weights are fixed. No task can grant authority.

1. A trusted caller supplies six separate controls, then through-tick and
   previous generation. The mask must equal 7 (all three pure capabilities),
   cancel must be zero, then come work, ready slots, depth and messages.
   Defaults are 3, 2, 2 and 6. Larger values never expand the fixed graph.
   Through is 1–3, previous 0–through. Direct accepts only 3 from 0.
2. The 129-byte goal starts with version 1, nonzero run, count 3 and
   context bit. Three rows each carry task ID, principal, capability,
   input type, priority 0–2 and two dependencies. IDs permute 1–3.
   The first two principals require zero edges. The third requires
   the IDs for recall then inference. This exact edge check rejects
   missing, cross-typed and cyclic graphs without a general DAG library.
   A 32-byte binary cue, two 32-byte binary keys and two little-endian
   32-bit binary values follow. Prior receipt bytes follow only on resume.
3. Blocked tasks become ready when both required typed replies exist.
   The mailbox is rebuilt from unfinished rows each tick. It has at most
   two entries. The lowest priority number wins, then the smallest task ID.
   The executive emits `[capability,task,input type]` and the selected
   worker replies `[result type,task,bit]`. Payloads refer to the validated
   immutable data and earlier replies by task. Completed tasks cannot
   run twice in the same reconstruction. The solver checks
   `(M or N) and (M or C) and (N or C)`. Cancellation is between calls.
4. Direct success is `[0,M,N,decision]`. Executive success is
   `[0,1,run,tick,verdict]` with pending verdict 2 until tick 3, then
   exactly two messages per tick and the 32-byte SHA-256 of goal plus
   preceding receipt bytes. Lengths are 43, 49 and 55. The guest
   reconstructs pure work from the goal and compares the complete prefix
   before advancing. This costs up to three dispatches per call. It
   rejects even a false answer with a recomputed hash. No secret key,
   provenance signature or authority is inferred from that digest.

| Decimal refusal | Reason |
|---|---|
| 9, 10, 11 | Packet length, version, run or count |
| 12, 13, 14, 15 | Invalid or repeated identity, unknown agent, capability, input type or priority |
| 16, 17 | Dependency shape, invalid cue, bank or context |
| 20, 21, 22, 23 | Insufficient work, queue, depth, message allowance |
| 24, 25 | Invalid target, invalid prior position or receipt length |
| 26, 27, 28 | Cancellation, grant mismatch, replay mismatch |

### Boundary and failure model

The [host](../orchestration/runtime.py) checks Git HEAD and exact SHA-256
for every upstream build input. It joins the pinned stdlib and named OPB
weaves into a single world, compiles the C99 VM, runs the seed's `forge`,
verifies AETH and allows only `direct` and `executive` for calls. No shell,
network, credentials, selectable executable or guest host grant is exposed
to a task. The trusted host launches local tools, supplies bytes and limits,
observes time and RSS, checks framing and stores opaque receipts. It cannot
substitute a Python answer on failure. Trust local sources, compiler, host,
private directory and database. The VM invocation is no general OS sandbox.

One SQLite database per immutable goal uses `BEGIN IMMEDIATE` and
`synchronous=FULL`. Only the latest row drives recovery. The owner supplies
the last acknowledged generation independently. A stale request fails
before dispatch. A guest refusal rolls back. A valid new generation inserts
one uniquely keyed row. An identical duplicate is read-only at the logical
level. The only durable effect in scope is that row. A private transport
file and database schema can exist on refusal. The test directory is
discarded after observations. The commit API accepts a durable local path.

An extra development-only check saved a closed generation-1 file, advanced
the live database to 2, then offered the old file with expected generation 2.
The guard raised `stale generation` with the old row unchanged and no
additional VM call. Reproduce from the OPB root with

```sh
PYTHONPATH=orchestration python3 -B -W error - <<'PY'
from pilot import cases, refused, rows, require
from runtime import Runtime, build, commit
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    work = Path(tmp)
    build(Path('../m8-aether'), work)
    vm = Runtime(work)
    goal = next(cases(True))[1]
    live, old = work/'live.db', work/'old.db'
    commit(vm,live,goal,0,1)
    old.write_bytes(live.read_bytes())
    commit(vm,live,goal,1,2)
    before = rows(old)
    refused(lambda:commit(vm,old,goal,2,3),'stale generation')
    require(rows(old),before,'changed older snapshot')
    require(len(vm.calls),2,'unexpected call')
    print('Rejected generation 1 with trusted generation 2 before launching a guest')
PY
```

No guarantee covers power failure, hostile storage, historical row auditing,
loss of the trusted generation, simultaneous rollback of both stores,
post-commit acknowledgement loss, multiwriter liveness or external effects.
A checksum cannot establish freshness. No action, mutation, proposal approval
or learning is authorized.

### Architectural sources and limits

* [Rerun inspection snapshot](https://github.com/rerun-build/rerun/tree/bd9b528d0844a62c808fe35961ace50cd3d20fa0).
  The root and engine READMEs, `apps/engine/src/runtime/scheduler.ts` and
  `run-events.ts` informed lifecycle and event questions. Under that engine,
  `tools/builtin/delegate.ts`, `hitl.ts`, `agents/provider-registry.ts`
  and `skills/apply-proposal.ts` distinguish delegation, human authority,
  providers and changes. `apps/docs/agents/skills.mdx` and
  `apps/ui/lib/mcp/knowledge-tools.ts` informed the separation of reusable
  operations and knowledge. OPB independently uses three fixed descriptors,
  an immutable shared bank and a versioned binary trace. Provider calls,
  approval services, proposals and persistent individual learning are
  excluded. No Rerun source, schema, tests, assets or runtime entered OPB.
  Its AGPL and separate commercial components remain outside this work.
  OPB rights are unchanged.
* Aether `a8d9ec541bdff26c697c367536490dfbc7afc8b2` supplies
  `stdlib/event_stream.ae` for bounded events and `stdlib/sha256.ae` for
  receipts. JSON, graph and window helpers would add generality unused by
  this fixed binary shape. The platform SEF scheduler and Atlas journal
  examples inform lifecycle handling. Neither grants this guest durable
  transactions. A future native persistence request should specify a
  scoped generation compare-and-commit and interrupted-write semantics.
  Existing operators are drawn from `probes/aether` by named weave ranges
  in `assemble`. No upstream compiler change was necessary.
* SEF `586f3e060ed14c3e147a684bbbf3b72122bde106`, specifically
  `work/wpai-exec/execution_backends.py`, owns managed execution.
  This trusted local path runs a synchronous fixed VM and starts no managed
  worker jobs. No managed isolation or SEF integration result is claimed.
  CGP `91a4c261cc5004dec520fe9eae9a295256b87f61` offers service and event
  dispatch in `src/foundations/dispatch.ts`. The JSON trace suffices here.
  CGP remains a possible observer, with no new UI or authority.
* During development, moving an accumulator into its own byte append
  produced `typed dataflow verification failed`. Borrowing the previous
  bytes fixed the pinned standalone path. An exploratory Rust CLI check
  had trouble with event-stream comments. No Rust CLI qualification is
  claimed. Only the unchanged pinned seed and C99 VM produced the evidence.

**Follow-up [measured here](M8-COST.md).** On fresh goals with the same graph and outputs, how much
of the observed overhead remains when direct dispatch must emit the same
replayable trace and digest? Freeze that comparator
before measuring. Continuous experiential learning stays paused.

### Governance

The baseline was `9872548d76fdc04c930647ec224e2356df53fe88`. Its documentation
push had no workflow run. Prior implementation `919b61c` had a successful
[run](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49077734322).
[Workflow record](M8-WORKFLOW-RECORD.json) covers the frozen executable
revision. Canonical v7.18.0 was rechecked at
`0b9c52ee9026bee33aa4a01c5e61c6c2723455d6` and all 26 files in the isolated
mirror matched. Other client installs remain unverified. The two canonical
branch checks could not authenticate via `gh` (exit 4). Remote heads and
open PRs were inspected separately. Observed branch names cannot certify
enforcement. Full adoption and independent steward acceptance remain open.

The [Keeper proposal](M8-Keeper.patch) adds effect counts and independent
freshness tests to TEST-DOMAIN-001. It is staged only. Apply-check with
`git apply --check --unidiff-zero` at the above Constitution SHA. In an
isolated copy, source validation, evolution guard and the test suite passed
(224 tests including one Windows-only skip). No sibling repository was
published or changed upstream.
