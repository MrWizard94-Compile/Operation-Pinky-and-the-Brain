# M8 · Recovering an acknowledgement after COMMIT

[Follow-up with supervisor termination and cold restart](M8-EXEC.md)

## Registration · 2026-12-13

Baseline bd49e14473eeeeb4ba6fd3f58c75fceea018c4cc covered writer death
before COMMIT. Test a live supervisor that retains the exact goal,
acknowledged receipts and one pending next tick outside a private SQLite
journal. No new writer until reconciliation finishes. Use the existing
Aether replay and authority checks. Leave normal commit semantics intact.
No learning, external actions, provider promotion or upstream edits.

1. Freeze code before measuring. Seed 103 for development. Fresh seeds
   941, 947, 953, 24 goals per seed with all previous M8 cues excluded.
   Exercise both builds on every goal, balancing lost replies at ticks
   1, 2 and 3. Require exact independently predicted histories.
2. Exit after successful commit before delivery. Require the ordinary
   stale-generation retry to fail. Recover twice through a read-only
   connection without changing journal bytes or row counts. Finish every
   goal with exactly three expected rows and compare terminal replay.
3. Require refusal on missing, earlier or later state, gaps, changed goal,
   damaged prefix, forged reply with fresh checksum, denied grant and
   cancellation. A pre-commit death must never be acknowledged. Fail
   closed and leave the database unchanged. No automatic resubmission.
4. Linux CPU, file-backed workspace and pinned builds from M8-DISK.
   Stop at first mismatch. Limit each 24-goal provider batch to 200 VM
   calls and each provider control suite to 60, 30 s per call, 90 s per
   build step, 600 s evaluation, 512 MiB host or child and 768 MiB summed
   high-water proxy. Record wall time, read latency, launches, receipts
   and failures. No speed target. Recheck prior workflows. Roll back by
   removing the additive recovery API, study and job.

## Results · 2026-12-13

**All 144 lost replies were recovered.** Both providers ran 72 fresh
goals. Each lost 24 acknowledgements per tick. All 144 ordinary retries
were correctly rejected as stale. Two successful readbacks per loss left
the database file byte-identical and its rows equal to the expected prefix.
Every run ended with exactly three correct rows after a terminal retry.

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/d6ea9556c234b44d05a474a3d044da58da979e0f)
· [Implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/4e515b8bcf1690b0456654adaf00c4c71b00af84)
· [Primary evidence](M8-ack-results.json)
· [Development evidence](M8-ack-dev.json)
· [CI](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49112751700)

| Lost reply | Stock median first read | Optimized median first read |
|---|---:|---:|
| Tick 1 | 18.72 ms | 12.96 ms |
| Tick 2 | 38.62 ms | 27.93 ms |
| Tick 3 | 54.54 ms | 41.17 ms |

Times include opening SQLite and launching one cold VM per stored row.
They exclude writer execution, process exit, the intentionally stale retry
and the subsequent file audit. This is a correctness study. No performance
or scaling threshold was applied.

### Using the recovery API

The supervisor retains `Pending(goal, history)` before sending one adjacent
commit to a worker. History is a tuple of previously acknowledged receipt
bytes, initially empty. After a lost reply, stop and join the worker, keep
exclusive ownership of the journal, and call
`reconcile(vm, path, pending, policy)` with the current trusted policy.
Only after success may the supervisor append the returned receipt once
to its prior tuple and retire that intent. An exception leaves it unresolved.
Do not infer a fresh generation from the database or retry blindly.

[Recovery](../orchestration/ack.py) opens an existing file in SQLite
read-only mode, takes one snapshot, bounds the read to four rows and
56 bytes per payload and requires exactly the pending generation.
Rows must be contiguous and match the caller's prior receipts. The same
Aether executive then validates the goal, authority, message flow and seal
of every receipt by replay. There is no new write path or host decision
oracle. The conservative full-prefix verification is bounded by three
ticks. Ordinary commit behavior and default provider are unchanged.

[Trial](../orchestration/ack_trial.py) forks a writer that exits 75 after
commit returns but before handing the result to its parent. Exit status
locates the injected failure and is never supplied to reconciliation.
The parent checks results against the separate analytical oracle.
Both providers passed all 12 controls covering missing files, pre-commit
death, ahead and older states, wrong goal, denied grant, cancellation,
gaps, altered history, oversized payload, damaged digest and a false
result with a recomputed checksum. All refusals preserved file contents.

The only durable effect covered is a receipt row in a private per-goal
file. The supervisor, its intent, policy and prior bytes are trusted.
A byte-identical substituted journal cannot establish who wrote it.
This experiment does not qualify supervisor death, malicious storage,
concurrent writers, power failure or external side effects.

### Reproduction and scope

Use the [M8 Linux setup](M8-PILOT.md#reproduce-and-inspect) on the
[file-backed working directory](M8-DISK.md) with pinned Aether.
Run from the OPB root.

```sh
python3 -B -W error orchestration/ack_trial.py --aether ../m8-aether > /tmp/m8-ack.json
python3 -B -W error orchestration/check_ack.py /tmp/m8-ack.json
```

With no argument the checker audits published receipts and timing medians
offline. It cannot reobserve past exits. In the JSON, providers are ordered
stock then optimized, read times are nanoseconds and image hashes identify
the file after the exit. Development used seed 103. Before primary timing
we corrected the reused disk generator's membership check to use its
supplied seeds and added an explicit check of all 72 new seed assignments.

The clean export ran on ext4 (GNU stat ext2/ext3), SQLite 3.53.1, FULL
synchronous mode. It took 23.56 s. Six batches used 192 guest launches
each including the dead writers. Controls added 12 per build. Host and
maximum child peaks were 16,128 and 46,248 KiB, a 62,376 KiB summed proxy
without simultaneous tree sampling. All 98 reference tests, quick check
and four prior M8 workflows passed.

[Partial workflow record](M8-ack-workflow.json) covers the tested freeze.
Canonical v7.18.0 at `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6` and all
26 isolated mirror files matched. Other clients and independent review
remain unverified. Both branch audits hit unauthenticated gh (exit 4).
Separate inventory verifies names and PR state only. The
[Keeper proposal](M8-ack-Keeper.patch) distinguishes both failure windows.
It passed apply-check with `--unidiff-zero`, source validation, evolution
guard and 224 tests including one platform-specific skip. Staged only.
Keeper must reconcile overlapping proposed versions. No upstream edits.

**Next question.** Can an independently persisted supervisor intent survive
a supervisor restart and still reject an older journal? Keep continuous
learning paused.
