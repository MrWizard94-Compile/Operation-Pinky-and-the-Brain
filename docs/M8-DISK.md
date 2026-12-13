# M8 · File-backed recovery comparison

## Registration · 2026-12-13

Follow [M8 sealing](M8-SEAL.md) at 3643de465d15fadb21d77686e50b2cde46a07ab9.
Keep the standard provider, all prior evidence and authority boundaries.
Freeze source before the primary trial.

1. Use fresh seeds 911, 919 and 929, 24 M8 factorial goals each. Require
   disjoint cues from previous studies and development (103). Verify the
   same 16 neural prefixes collectively. No learning or mutation.
2. For every goal exercise both providers in two schedules, each twice
   with reversed order. Start a separate SQLite file per execution. Use
   the actual FULL synchronous commit path at ticks 1, 2 and 3. In the
   interrupted schedule exit the writer after INSERT before COMMIT at
   tick 2 or 3, balanced by goal. Require only the prior rows on reopen,
   then retry. Require exact oracle receipts and a duplicate terminal
   commit with no additional row. Stop at first mismatch.
3. Time from first commit through terminal commit including creation,
   fork, crash, prefix verification and recovery where applicable. Exclude
   build, final audit and duplicate test. Report each schedule separately.
   Compute median paired percentage saving after averaging rounds per
   goal, 95% descriptive bootstrap (5,000 goal resamples, seed 937).
   Target at least 10% saving and positive lower bound on both schedules.
   Retain regressions. No automatic default change.
4. Linux CPU, pinned M8 builds. At most 700 VM calls per schedule per
   round including duplicates, 30 s per call, 90 s per build operation,
   600 s trial, 512 MiB host or child peak and 768 MiB summed RSS proxy.
   Keep raw observations. Recheck all three earlier workflows. No claim
   of power-loss safety. Revert this additive study to roll back.

**Budget correction before implementation or data collection.** The
interrupted round needs 72 × 2 × 5 = 720 calls, exceeding 700. Keep all
cases and enforce a tighter 240-call limit per seed batch in each schedule
and round (192 clean, 240 interrupted), 2,592 total excluding build.

## Observations · 2026-12-13

**Both schedules met the registered latency and correctness criteria.**
The faster Aether seal also reduced time when a goal committed three times
and when a failed writer required a retry. The stock build remains the
default. The study did not authorize a provider change.

[Registration and budget](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/07f2210099bd48e677f130e0ed0a28e94cbaa06c)
· [Executable freeze](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/18f71870dbb9fc379456588ae147eb17614aa9e8)
· [Raw local evidence](M8-disk-results.json)
· [CI summary in job log](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49111396594)

| Schedule | Stock ms | Candidate ms | Median paired saving (95% interval) | Faster pairs |
|---|---:|---:|---:|---:|
| Local clean | 52.01 | 40.13 | 22.37% (20.77–23.44%) | 71/72 |
| Local interrupted | 72.30 | 56.64 | 21.38% (19.86–22.10%) | 72/72 |
| CI clean | 54.41 | 39.06 | 28.14% (27.81–28.85%) | 72/72 |
| CI interrupted | 77.86 | 56.75 | 26.85% (26.44–27.49%) | 72/72 |

Columns are medians of two-round means. Percentages use within-goal ratios.
The CI run repeats the same inputs on another host. Seed 929 run 183 lost
locally on clean commits. Its second candidate observation took 98.40 ms
against 55.65 ms stock. Keep this outlier. Two rounds cannot qualify tail
latency. Timings include all lifecycle costs inside the registered window,
including the prefix audit after a crash. They cannot isolate SQLite cost.

Each full trial used 576 fresh database files, 288 forced writer exits
(144 per interruption tick), 576 terminal retries and 2,592 guest launches
plus seven build VM operations. After each exit 73, reopening showed
exactly the earlier rows. All three receipts per execution matched the
analytical oracle and terminal replay preserved exactly three rows.
Each completed database occupied 8,192 logical bytes. State was checked
before the temporary directories were removed.

The [first development run](M8-disk-tmpfs.json) used memory-backed
`/tmp`. It is excluded. The [corrected development run](M8-disk-dev.json)
and primary trial used the working directory on ext4 (`df -T` reported
`/dev/vdb`, GNU stat reports the ext family as `ext2/ext3`). The runner
rejects tmpfs and unknown filesystem types. The VM disk's underlying
hardware and write cache remain unknown. SQLite 3.53.1 used FULL synchronous
mode. Exit after INSERT and before COMMIT tests a process interruption.
SQLite may still have dirty pages in memory. This gives no evidence of
power-failure resilience, post-commit acknowledgement recovery or
concurrent writer safety. The trusted generation remains outside SQLite.

Local AMD EPYC 9V74, Linux 6.18.64, clean Git archive, 41.80 s overall.
Host and maximum child high-water marks were 15,104 and 46,244 KiB.
Their sum is a proxy, without synchronized process-tree sampling.
All 98 inherited tests, quick check and the three previous M8 workflows
passed. The existing CI checkout pin is v5.0.1.

### Reproduce

Use the [M8 Linux setup](M8-PILOT.md#reproduce-and-inspect) with the
pinned sibling checkout, GNU stat and a writable local ext4, XFS or Btrfs
working directory. From OPB run

```sh
python3 -B -W error orchestration/disk.py --aether ../m8-aether > /tmp/m8-disk.json
python3 -B -W error orchestration/check_disk.py /tmp/m8-disk.json
```

Without an argument the checker reconstructs published goals, receipts
and estimates offline using the same oracle and statistics code. It cannot
independently observe past file operations. In each case, clean and
interrupted contain two rounds of [stock, candidate] nanoseconds. First
identifies the first provider in round one (0 stock, 1 candidate).
Round two reverses both provider order and schedule order.
[Runner](../orchestration/disk.py) · [Checker](../orchestration/check_disk.py).

### Governance and next question

[Partial workflow record](M8-disk-workflow.json) covers the tested freeze.
Canonical v7.18.0 at `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6` and all
26 isolated mirror files matched. Other client installs and independent
review remain open. Both branch scripts hit unauthenticated gh (exit 4).
Remote names and PR inventory do not establish enforcement. The
[Keeper proposal](M8-disk-Keeper.patch) requires verifying actual storage
backing. Source validation, evolution guard, apply-check with
`--unidiff-zero` and 224 tests including one Windows-specific skip passed.
The proposal is staged only. Keeper must reconcile concurrent proposed
versions. No upstream changes.

[Follow-up results](M8-ACK.md) · Can the supervisor reconcile an exit immediately after COMMIT
but before acknowledgement without trusting stale state or duplicating
effects? Preserve the existing generation check. Learning remains paused.
