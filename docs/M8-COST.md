# M8 · What does delegation cost with identical receipts?

## Registration · 2026-12-13

Baseline [7af84ba](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/7af84ba5212da327e8331567c4ec2d5689e3496a)
reported a 5.3× cold-call ratio comparing 55-byte and 4-byte outputs.
This follow-up narrows attribution on the [same fixed M8 graph](M8-PILOT.md).
It leaves the original experiment and durable checkpoint format intact.

**C1 · Matched work.** Run four entries of one AETH artifact in the pinned
unmodified C99 VM. Supply identical 137-byte authorized full-call packets.
D is original direct (4 bytes). T performs static dispatch in actual
priority/ID order and emits the 23-byte trace body. S does the same and uses
the executive's seal (55 bytes). E is the original executive (55 bytes).
Require D and all traces and seals to match independent analytical predictions
on every call. Check the conventional executor too. Require S receipts to
replay through E on a development example. Exercise denial, cancellation,
type, graph, size and budget violations on both new entries. Expose neither
entry in the normal pilot. No recovery, disk commit or asynchronous work in
timed decisions. No learning, mutation, external actions or upstream edits.

**C2 · Fresh inputs.** Development seed 103 only. Then freeze code before
running 829, 839 and 853. Per seed balance the eight factor combinations
and three priority treatments as before, shuffle IDs and descriptors, vary
keys and distractors. Cover all 16 binary neural prefixes across the held-out
pool. Reject repeated cues including those from the original study and new
development set. No training. Require 72/72 goals in two complete rounds.
Use a balanced four-order design in round one and reverse each order in
round two. No timing-based exclusions or adaptive reruns.

**C3 · Attribution.** Primary endpoint is the median across goals of the
paired E minus S elapsed time, averaging both observations per arm per
goal. Report a descriptive 95% percentile interval from 5,000 paired goal
bootstrap draws (seed 877), per-seed medians, raw observations, medians per
arm, and E/S. Compare T minus D, S minus T and E minus D the same way.
A positive interval entirely above zero supports a detectable residual on
this host. Crossing zero is inconclusive. No required performance win.
Timer includes input write, process start, VM execution and output capture.
Timing cannot identify a single function or imply throughput in a warm VM.

**C4 · Diagnostic.** Separately observe consumed VM fuel and byte-work for
all four arms on one goal per factor triple per seed, rotating priorities
(24 goals). Use a temporary diagnostic build reporting the existing counters
at successful return. Require identical response bytes to stock. Never use
diagnostic times as primary timings. Record counter differences and whether
sealing accounts for more than half the E minus D instruction gap on each
sample. Counts are interpreter operations, not CPU cycles or memory traffic.

**C5 · Bounds.** Linux serial CPU, same trusted compiler and Aether pin as
M8. Per run stop on first mismatch, more than 700 VM launches including
forge and verify, 30 s per call, 90 s per build step, 600 s evaluation,
512 MiB host or child or 768 MiB summed high-water proxy. Preserve failures.
Run the original pilot with published receipt comparisons, inherited
reference tests and quick check. Rollback removes the additive comparison,
its build option and CI job. No original result is superseded.

## Preflight correction before measurement

[First freeze](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/5e882d8960448582d2c98fbb951f2b8eedca397b)
failed the size gate [in CI](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49104295366)
and [locally](M8-cost-failed.json). Seed 103 had been yielded along with
the reserved primary suites. There were zero measured primary calls before
the stop. Keep the original 72-goal check. Suppress the development yield
after reserving its cues and require the exact seed sequence and disjoint
cue sets. All 72 originally intended tuples including diagnostic selection
matched the original generator's last 72 tuples. Concatenated binary goals
SHA-256 `dfaa4919c617442f832b530e1d6d8ea731596e29d7ad260e6072947d0844d89a`.
No computational, ordering, timing or threshold change.
