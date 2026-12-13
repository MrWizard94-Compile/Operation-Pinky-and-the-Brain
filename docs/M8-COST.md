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

## Results · 2026-12-13

**With identical receipts, the executive took about 1.3% longer at the
median paired ratio locally and 1.2% longer on GitHub.** Only the GitHub
interval excluded zero. The old 5.3× comparison described two complete
paths with different outputs. Most of the extra interpreter work went
into producing the integrity digest.

[Corrected freeze](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/d04569abbc09f492bc9d0cc12f75b48f312c6b1d)
· [Local raw measurements](M8-cost-results.json)
· [CI summary](M8-cost-ci.json)
· [CI job](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49104392721)
· [Original pilot regression](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49104392593)

All four paths agreed with the independent predictions for 72 fresh goals
in both rounds (576 observations). Each seed passed 24/24, covering all
16 neural prefixes collectively. Every paired S and E receipt was identical.
The original executive also accepted a static receipt on terminal replay.
Both new entries refused all nine invalid development packets each.
The production launcher rejected both experimental names.

| Fresh decision | Output | Local ms | CI ms | VM instructions | VM byte-work |
|---|---:|---:|---:|---:|---:|
| D · direct | 4 B | 1.526 | 1.081 | 8,706.5 | 371 |
| T · direct with events | 23 B | 1.546 | 1.093 | 10,318.5 | 641 |
| S · direct with sealed events | 55 B | 8.591 | 6.976 | 941,575.5 | 108,499 |
| E · executive with sealed events | 55 B | 8.660 | 7.049 | 946,722.5 | 108,539 |

Wall times are medians of the two-round average per goal. Counter medians
use a separate 24-goal sample. The CI summary reproduced every counter
median and contrast. Measured call payloads totaled 78,912 bytes in and
19,728 out. The GitHub runner is a second environment using the same
inputs. Its workflow emitted a summary only. The local raw file retains
individual timings, packet sizes and counters.

### Paired differences

Each row shows the median of within-goal differences in microseconds with
the registered descriptive 95% interval. These medians need not add up.

| Contrast | Local µs [interval] | CI µs [interval] | Median extra instructions |
|---|---:|---:|---:|
| E − S · executive vs fixed order, same seal | 110 [−118, 369] | 87 [63, 127] | 5,147 |
| T − D · ordered event body | 63 [−43, 102] | 17 [2, 25] | 1,611 |
| S − T · seal and return digest | 6,942 [6,833, 7,105] | 5,880 [5,855, 5,902] | 931,257 |
| E − D · complete paths | 7,210 [7,055, 7,271] | 5,964 [5,942, 5,985] | 938,012 |

E − S by seed 829, 839 and 853 was +290, +84 and +29 µs locally and
+61, +111 and +94 µs on CI. E took longer on 39/72 local and 53/72 CI
pairs. The point estimates are small. The local interval cannot establish
a nonzero penalty or equivalence. Bootstrap resampling reflects variation
across these goals, with process launch noise and only two rounds. It
does not establish a portable latency bound.

In **24/24** diagnostic samples S − T accounted for more than half of E − D
by instruction count. The median per-goal fraction was **99.28%**.
S − T includes forming the hash input, SHA-256, joining the digest to the
body and returning 32 more bytes. T − D includes static ordering and trace
construction. E − S includes mailbox traversal, matching dependencies and
other executive checks. No result isolates a single function. No checkpoint
I/O was timed. These are three-task graphs with fixed workers. Scheduling
cost on larger graphs remains unknown.

### Reproduce

Use the [M8 Linux prerequisites and pinned sibling](M8-PILOT.md#reproduce-and-inspect).
The default command runs the complete new evaluation. The second command
checks the published evidence offline without a compiler or Aether checkout.
Give the checker the new JSON path to compare deterministic fields as well.

```sh
python3 -B -W error orchestration/cost.py --aether ../m8-aether > /tmp/m8-cost.json
python3 -B -W error orchestration/check_cost.py
python3 -B -W error orchestration/check_cost.py /tmp/m8-cost.json
```

* [Aether comparison](../orchestration/cost.ae) orders two producers
  by priority then ID. It calls them in the order it records and passes
  their values directly to the solver. It reuses the original authorization,
  admission, worker, registry and sealing weaves. The ordinary M8 artifact
  is unchanged. Only the opt-in experiment includes the two additional entries.
* [Evaluator](../orchestration/cost.py) selects a balanced order from DTES,
  TSDE, SETD and EDST, then reverses it for round two. Each `cases` row
  stores the binary goal and receipt in hex, the order, two start indices
  into `calls`, mean microseconds by arm and, for sampled goals,
  `work` pairs of consumed fuel and byte-work. Call rows record entry,
  input bytes, output bytes, seconds, host KiB and maximum child KiB.
  Intervals use sorted draw indices 124 and 4874 starting at zero.
* The stock pinned VM ran all timed observations. For a separate
  [counter readout](../orchestration/cost.py) a temporary copy of the
  verified C source reports the existing fuel and work debits at successful
  return. No upstream file or resource debit changed. All 96 diagnostic
  outputs matched the stock predictions. Neither byte-work nor fuel measures
  physical memory traffic. The Aether SHA-256 library processes words with
  table-driven nibble operations. Further profiling would be needed to
  attribute work inside that implementation.
* [Offline audit](../orchestration/check_cost.py) checks the frozen corpus
  digest, disjoint cues, receipt hashes, sample coverage and paired timing
  and counter medians. Development fault injections into goal bytes,
  receipt bytes, indices, per-goal timings and counter contrasts all failed
  the audit as intended. Live comparisons also require the same build,
  control responses and individual counters.

Local hardware reported AMD EPYC 9V74, Linux 6.18.64 x86-64, Python 3.12.16
and GCC 14.2.0. The clean archive run took 5.504 s including 1.701 s build.
694 VM launches covered 596 stock calls, 96 diagnostics, forge and verify.
Two separate compiler invocations built the VMs. Linux high-water readings
were 14,720 KiB host and 46,260 KiB maximum child including compilation.
The 60,980 KiB sum is a conservative proxy for this serial workload.
The 98 reference tests, quick experiment check and original M8 comparison
passed. The old guest hashes, packet lengths, control outcomes, recovered
state and all 72 original traces reproduced. No neural study was retrained.

### Failures and limits

The [initial development run](M8-cost-unbalanced.json) used TSED instead
of TSDE, repeating position assignments. It is excluded from inference.
The [corrected development run](M8-cost-dev.json) passed with a check
for all four positions and all twelve directed adjacent pairs. The
separate preflight failure and correction above preceded primary timing.
The two rounds used the registered fresh suites without changing thresholds.

The [workflow record](M8-cost-workflow.json) covers the tested experiment.
Constitution v7.18.0 at `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`
and all 26 isolated mirror files matched. Other installed clients and
branch enforcement remain unverified. Both branch scripts failed GitHub
CLI authentication (exit 4). Git and the GitHub connector independently
provide the observed branch and PR inventory. The [Keeper proposal](M8-cost-Keeper.patch)
would require matched output obligations before attributing latency to
a component. It passed source validation, evolution guard, apply-check
with `--unidiff-zero` and 224 tests with one Windows-specific skip.
It is staged only and shares a base version with the earlier queued proposal.
Keeper must reconcile the version and ledger before accepting either together.

**[Follow-up results](M8-SEAL.md).** Can an Aether-native SHA-256 implementation
reduce measured instruction count on 152-byte receipt inputs while retaining
standard test-vector parity and byte-identical replay? Any upstream change
requires separate authority. Preserve the digest and refusal behavior.
Continuous experiential learning remains paused.
