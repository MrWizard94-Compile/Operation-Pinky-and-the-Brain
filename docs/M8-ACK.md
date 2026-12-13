# M8 · Recovering an acknowledgement after COMMIT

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
