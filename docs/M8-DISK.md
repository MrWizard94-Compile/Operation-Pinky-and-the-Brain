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
