# M8 · Reducing the cost of SHA-256 receipts

## Registration · 2026-12-13

The [matched experiment](M8-COST.md) at
`700c7540151ff2f8d11bf60321aac349264120cf` identified sealing as the
largest measured source of extra VM instructions. Test a local opt-in
Aether implementation of the same digest. Keep the original M8 build as
the baseline and fallback. No upstream modification, change of hash,
learning, write grant or new authority. Freeze the executable before the
primary trial and retain adverse results.

1. **Exact digest.** Compare the standard empty, abc, 56 and 112 byte
   examples against fixed SHA-256 answers. Require agreement of both
   Aether paths with an independent host digest across lengths 0 through
   256 inclusive, covering padding boundaries, binary values and all M8
   material sizes. Verify every generated truth-table entry independently.
   Restrict the claim to these tests and public, synthetic inputs.
2. **Compatibility.** Run the existing 72-case M8 suite on the candidate,
   including negative controls, interrupted storage and replay. Require
   the same original wire outputs, launch shapes and journal results.
   Exercise both directions of cross-build replay for the two prefixes
   and terminal state. Recheck the original M8 and matched-cost workflows.
3. **Unseen workload.** Use three new deterministic seeds 881, 883 and
   887, each with the same 24-factor design as the matched trial. Exclude
   prior M8 and development cues, retain all 16 neural prefixes across
   the pool, check exact seed membership and compare every output to
   independent predictions. Use seed 103 only for development timing.
   Require all 72 fresh goal pairs twice, alternating stock/candidate
   order within each seed and reversing for round two. No filtering.
4. **Measured improvement.** Compare identical full executive calls on
   the stock C99 VM (137 in, 55 out, 152 bytes hashed). Use the separate
   M8 diagnostic meter on both builds for all 72 goals, demanding exact
   outputs. Target at least 25% fewer median paired VM instructions and
   15% lower median paired elapsed time, computed as the median per-goal
   percentage reduction. Average both rounds per goal before computing
   elapsed ratios. Require a positive lower endpoint of the descriptive
   95% goal bootstrap interval (5,000 draws, seed 907). Negative or
   inconclusive outcomes stay published. No automatic promotion.
5. **Bounds and tradeoffs.** Same Linux CPU, pinned Aether and serial
   private workspace boundary as M8. Record timed calls including process
   start and transport, counters, artifact size, build cost and RSS.
   Exclude compilation and SQLite from the latency endpoint. At most
   700 VM launches **per phase** (build, digest, compatibility, paired
   trial), 30 s per call, 90 s per build operation, 600 s evaluation
   and 512 MiB per host/child high-water, 768 MiB summed proxy. Stop on
   errors or mismatches. Preserve the original tests. Roll back by
   removing the opt-in study. No production cryptography claim.

## Results · 2026-12-13

**Both registered improvement thresholds passed for the opt-in build.**
It produced the same receipts as stock while reducing median paired
end-to-end executive latency by 23.60% locally and 28.34% on GitHub.
The default guest remains unchanged.

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/469add03d6b5cafc2fd461a9802ac0bf57801e47)
· [Frozen implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/fb2dd8b7676152792dc1b89c4fede35ccc78f3c0)
· [Local raw observations](M8-seal-results.json)
· [GitHub summary](M8-seal-ci.json)
· [GitHub run](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49106361302)

| Measure | Stock | Candidate |
|---|---:|---:|
| Local median full decision | 8.867 ms | 6.744 ms |
| GitHub median full decision | 7.029 ms | 5.042 ms |
| Median VM instructions, both environments | 946,719.5 | 651,405.5 |
| Median VM byte-work debits | 108,539 | 108,539 |
| AETH artifact | 17,172 B | 22,707 B |

The paired VM instruction reduction was **31.19%**. Paired latency
reductions by seed were 24.71%, 25.45% and 22.44% locally, in registration
order. The local descriptive 95% interval was 20.74–26.33%, and the CI
interval was 27.91–28.64%. These are medians of within-goal percentages.
Dividing the two columns of medians gives a different statistic.

The candidate won 68/72 local pairs and 72/72 on CI. Local run IDs 124,
159, 165 and 177 slowed down. In the worst pair the two-call mean went
from 8.424 to 23.475 ms. All observations remain in the estimate. Two
rounds per goal do not establish tail latency. CI reproduced the same
workload on another machine. Its logged summary is preserved separately.
The original [executive](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49106361312)
and [cost comparison](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49106361274)
also passed at the freeze.

### What changed

The pinned AETH v11 guest has no bitwise XOR or AND opcode. Its standard
SHA-256 library composes several binary nibble lookups per operation and
decodes a round constant from text each round. The experiment retains
the pinned padding, rotations, modular additions, message schedule, round
sequence and output encoding. The executive, neural inference, memory,
constraint solver and host persistence code are unchanged.

1. [Aether build code](../orchestration/seal_tables.ae) evaluates every
   triple of 4-bit inputs using the original two-input operations. It
   emits 4,096 parity bytes, 4,096 choice bytes and 64 packed constants.
2. The [assembler](../orchestration/seal_build.py) checks every entry
   with independent host bit operations and the original constant text.
   Six single-bit corruptions covering both ends of all three regions
   were rejected. It serializes only these Aether-generated bytes as
   literals and selects whole weaves at the pinned library digest.
   Upstream changes require requalification. No host digest participates
   in producing guest results.
3. [Aether word operations](../orchestration/seal_words.ae) use one
   ternary lookup per nibble. For each bit the count of set inputs is
   parity plus twice the majority bit. Summing those identities by bit
   position allows computing the majority word as
   `(a + b + c − parity) / 2` before any 32-bit truncation. Packed
   constants use `unpack32`. All run in the ordinary grant-free VM.

The tradeoff is 5,535 additional artifact bytes (32.2%) and a separate
build step. Local stock build took 0.884 s including VM compilation.
Generating, validating and forging the alternative added 0.108 s with
that VM already available. The standard byte-work metric stayed flat.
It is a VM accounting measure and cannot quantify physical traffic or
cache behavior. These table lookups are data-dependent. Qualification
covers public synthetic integrity receipts only. It does not cover
secret-dependent workloads, constant-time operation, authentication or
hostile storage.

### Checks, measurements and reproduction

Use the [M8 Linux environment](M8-PILOT.md#reproduce-and-inspect) with
Aether `a8d9ec541bdff26c697c367536490dfbc7afc8b2` in `../m8-aether`.
Run the complete comparison from the OPB root with

```sh
python3 -B -W error orchestration/seal.py --aether ../m8-aether > /tmp/m8-seal.json
```

For a quick offline check with Python 3.11+ run
`python3 -B -W error orchestration/check_seal.py`. Supply
`/tmp/m8-seal.json` as an argument to compare the live deterministic
fields too. Use `--dev` on the full runner for seed 103 timing only.
[Initial development](M8-seal-first-dev.json) and
[development after adding table fault tests](M8-seal-dev.json) used the
same compiled candidate. Both are excluded from primary estimates.

* Each build passed the four known-answer tests and one deterministic
  binary input at each length 0–256. The 261 outputs per build agreed
  with Python hashlib. Duplicate length zero is intentional. The
  standard examples and pattern are in [seal.py](../orchestration/seal.py).
  This is bounded differential evidence, without an exhaustive message
  or cryptographic assurance claim.
* The candidate reproduced all 72 published decisions, intermediate
  receipts, call shapes, refusals, interrupted SQLite recovery and
  duplicate behavior. On one development goal, each build also accepted
  the other's receipts at ticks 1, 2 and 3. All six transfers yielded the
  original terminal bytes. The original guest artifact digest remained
  `8787876bec49e008fa063c8d1f0c2468ead92f593f00e935e39eba78cfea08cf`.
* The fresh 72-goal pool had no earlier M8 cue overlap. The analytical
  oracle and conventional comparator agreed. Each cold guest response
  matched the independent full receipt, including the separate diagnostic
  calls. In `cases` each two-element array is stock then candidate,
  including each round of `elapsed_us`. `first` identifies the first
  arm on round one (0 stock, 1 candidate). Round two reverses this.
  Times include input writing, VM launch, execution and capture. They
  exclude build, reference checks and durable writes. The meter reports
  existing counters from a separate temporary VM at successful return.
* [Offline checks](../orchestration/check_seal.py) reconstruct digest
  answers, receipt expectations, medians, sample order and bootstrap.
  They rejected modified hashes, receipts, exchanges, timing means,
  interval endpoints and gate status. The 98 inherited reference tests
  and `python3 -B -W error -m experiments` passed locally.
* A clean archive on AMD EPYC 9V74, x86-64 Linux 6.18.64, GCC 14.2.0,
  Python 3.12.16 took 13.543 s total. VM launch counts were 7 build,
  522 digest, 567 compatibility and 432 fresh trial (288 timed calls,
  144 diagnostics). High-water readings were 15,104 KiB host and
  46,316 KiB maximum child including compiler. The 61,420 KiB sum is a
  proxy. It does not measure synchronized tree RSS during the forked
  crash test. CI uses the existing checkout v5.0.1 pin.

### Status and next question

[Workflow record](M8-seal-workflow.json) covers the tested implementation.
Canonical v7.18.0 at `0b9c52ee9026bee33aa4a01c5e61c6c2723455d6` and
all 26 isolated mirror files matched. Client-wide installation coverage
and independent review remain open. Both product branch checks hit
unauthenticated `gh` (exit 4). Separate remote branch and PR inventories
verify observed names and open requests only. The
[Keeper proposal](M8-seal-Keeper.patch) requires cross-reader evidence
for claimed rollback directions. It passed source validation, evolution
guard, `git apply --check --unidiff-zero` and the 224-test suite with
one platform-specific skip. It is staged for review. Keeper must reconcile
the shared proposed version with earlier proposals before acceptance.
No upstream repository was modified.

**[Follow-up measured here](M8-DISK.md).** How much time does this save when the actual workload
commits each tick to disk and sometimes resumes from a prefix? Compare
both providers under identical commit and interruption schedules on new
goals before considering default adoption. Continuous learning remains
paused.
