# Aether execution study

## Registration

Continue from 1ff307612415527ad5ed62cf87979e59386debc9. Freeze Aether
a8ce09e46d1bcfec0347fb5538ee69edb408bc80 and compare its release CLI
with the same project's standalone C99 AETH-v11 verifier and interpreter.
The native executable compiler rejected the file-based tile entry with
AE-NATIVE-002. Test the pure byte-buffer interface first. Do not replace
the numerical kernels with host calculations. Preserve the existing CLI
route, independent oracles and Q12 and Q20 checkpoint formats.

Profile the original path before selecting optimizations. On a 96-block
radial seed 331 fixture, take one Q20 training step with 16 examples
and 64 evaluation rows. Measure native dispatch separately from host
verification, reduction and checkpoint handling. Compare three paired
runs of each viable route, with alternating order and identical input.
Use four workers and six blocks per tile for the primary comparison.
Include a single-worker control and an alternative partition. Require
identical predictions, errors, weights, velocities and checkpoint bytes.
Report failures, arithmetic controls and associated costs. Only call an
execution improvement if median end-to-end time falls at least 10% at
matched settings. Keep the alternative optional even if it wins.

At S4 repeat the published Q20 update from the exact ranked epoch-five
parent and require the epoch-six file to match SHA-256
4ad9cf74e44c0ac55b353ead8d619c3c58943132ab35c8fd9de9525c4bea7d9c.
Run one further update from a cold restore if the path qualifies for
numerical use. Record all changes, validation and held-out errors.
Treat these large runs as compatibility and sustained training checks.
Use at most eight workers per trial, 60 seconds per guest, 300 seconds
per fixture and 1,200 seconds per large update. Track peaks against
512 MiB host and 256 MiB individual child. Separate time to check results
from time to compute them. Continue to suspend experiential learning.

## Findings

[Offline training inspector](AETHER-EXECUTION.html) · [Measurements and receipts](AETHER-EXECUTION.json) · [Update 10, first half](s4-standalone-10-part1.xz) · [Second half](s4-standalone-10-part2.xz)

The [registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/4f3693d2389fe8bcb396acb9b351deb9a0ea7c4b)
preceded the [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/717a407cdf1587399ec8e626006409c8885f63f1).
The standalone route passed the 10% threshold. It also reproduced the
published S4 update exactly and trained through a cold restart. These
results support retaining both execution paths. Continuous experiential
learning remains paused.

### Which dependency needed work?

The pinned Aether compiler's native executable pilot rejected the
file-based tile with `AE-NATIVE-002: M35 pilot rejects host and task weaves`.
The existing standalone VM already supports a pure byte-buffer call.
Both numerical entry points now expose `evaluate`. The release CLI keeps
its filesystem wrapper. The standalone loader removes only the exact
wrapper and host declarations, validates the seed hash, then uses the VM
to run the Aether compiler seed, verify each artifact and call it.

The forward, backward, optimizer and reduction kernels stay in Aether.
This path needs the upstream C99 interpreter, a compiled seed and Python
for scheduling, transport, storage and independent verification. It runs
without invoking the Rust CLI. It does not compile these kernels to
machine code. No upstream code or dependency revision changed.

An initial CLI profile recorded 1.946 s in graph prediction checks during
a 3.913 s instrumented execution. Threaded timings overlap. The matched
comparison retained those checks. At S4 a separate paged NumPy integer
oracle verified every block prediction, every optimizer pair and the
aggregate predictions. NumPy supplied no parameter updates to the model.

### Matched execution costs

Median seconds across three runs per cell for 96 blocks, seed 331.
Each used the same 16 training examples and evaluated 64 rows including
those examples, 16 validation rows and 32 held-out rows. Times include
dispatch, prediction checks, sampled gradient checks, reduction and
checkpoint save and reload. Initial residuals and one-time engine setup
were outside the timed step. Setup took 0.146 s for CLI and 0.072 s for
standalone. All 18 prediction/residual and checkpoint digest pairs agreed.

| Workers | Blocks per tile | CLI | Standalone | CLI / standalone |
|---:|---:|---:|---:|---:|
| 4 | 6 | 2.1066 | 0.9778 | 2.15× |
| 1 | 6 | 5.9459 | 1.9207 | 3.10× |
| 4 | 12 | 2.1816 | 0.9393 | 2.32× |

At the registered setting wall time fell 53.6%. Dispatch, including
process launches, framing, file transport and gathering, went from 1.528
to 0.424 s. Graph checks took 0.529 and 0.542 s, reduction 0.0153 and
0.0057 s and checkpoint handling 0.0024 and 0.0025 s respectively.
Median child CPU seconds fell from 5.668 to 1.560. Four workers gave
1.96× standalone throughput over one at tile size six. The comparison
does not isolate compiler speed or generalize to all workloads.

### Sustained S4 training

The [ranked update-five model](S4-DIRECTIONS.md) has 10,310 blocks,
1,010,380 neurons, 3,000,210 trainable connections plus 1,010,380
biases, and 4,010,590 independent parameter slots. Fixed reduction links
are excluded. All blocks ran forward and backward. Updated counts are
individual Q20 parameter values changed since the preceding step, excluding
momentum. Visible inputs count the 16 distinct x/y coordinates across
eight added groups whose rounded Q12 values differ from update five.
The group values repeat across blocks despite independent storage.

The registered update six replay wrote the published 32,085,067-byte
[Q20 checkpoint](S4-PRECISION.md) in a 47.30 s trial. A new process
restored it and completed update seven in 46.28 s. Held-out MSE dropped
from 0.01720115 to 0.01511792 and the first new input coordinate changed
in Q12. There was no same-budget S4 comparison to another training method.
Differences in oracle, tile size and host load preclude applying the
matched speed ratio to S4.

The table uses the original update six followed by a memory-adjusted
replay starting from that file. Updates eight through ten were exploratory.
Each step reloaded the preceding checkpoint. Each used eight workers
and 24 blocks per tile, with 430 tile calls and 22 reduction calls for
each of inference and training. Times include preparation, inference,
training, independent validation and recovery checks. Some local trials
ran concurrently and competed for CPU.

| Update | Train MSE | Validation | Held out | Updated | Visible inputs | Seconds | Host / child peak MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 0.01550286 | 0.01615389 | 0.01720115 | 4,001,530 | 0 | 47.30 | 205.9 / 178.2 |
| 7 | 0.01476760 | 0.01396766 | 0.01511792 | 3,998,564 | 1 | 80.84 | 204.2 / 176.4 |
| 8 | 0.01325557 | 0.01153355 | 0.01227842 | 3,995,381 | 2 | 81.14 | 206.8 / 204.2 |
| 9 | 0.01151529 | 0.00938697 | 0.00987088 | 3,994,188 | 6 | 80.40 | 206.8 / 206.8 |
| 10 | 0.01003177 | 0.00787469 | 0.00841310 | 3,985,167 | 7 | 76.36 | 208.6 / 206.8 |

Held-out error decreased 51.1% between updates six and ten. This is
continued learning on one regression task at seed 331. It cannot
establish whether growth, scale or precision caused the improvement.
The final checkpoint SHA-256 is
`91cd7ae652e6b847bd32952fa9e275447023e51578620f3a475f91926804d90b`.

The clean default run reached update ten with a peak child RSS of
241,212 KiB. Each file agreed byte for byte with the adjusted run. A
separate clean process also loaded update nine via `checked_step` with
its recorded identity and preceding predictions, using six workers and
16 blocks per tile. Update ten reproduced the same state and predictions.
Reassembling the compressed archive and applying the independent integer
reference reproduced its held-out score.

The clean checkout passed 98 reference tests and the standalone,
tile, direction, precision and inspection checks. Four upstream VM
tests passed, including two generations of seed compilation. Local
checks covered all 40 inspector selections using Node with a simulated
document and rendered the chart separately. Full browser layout was
not verified. GitHub Actions passed on the implementation revision on
[staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49046754732)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49046981495).
The large training runs were local. The workflow record remains partial.

### Memory and reproducibility

The original extended run stopped at update nine. Child high-water RSS
rose from 208,260 through 240,788 to 268,904 KiB, exceeding 262,144 KiB.
The arithmetic and checkpoint were correct. This is a failed budget test.
A clean replay with default allocation stayed below the threshold at
update nine. The failure varies across runs.

The adjusted run set `MALLOC_TRIM_THRESHOLD_=0 MALLOC_ARENA_MAX=2` on
the Python host under glibc 2.41. Neither the guest count nor the limits
changed. This is a host-specific mitigation. The measurements use
`getrusage` process high-water marks, cumulative across steps in a
process. Child peaks may include memory inherited at process launch.
They cannot establish an interpreter leak, a total RAM bound or a
portable memory guarantee.

### Read-only SEF and CMSP integration

The pinned SEF execution host inspected each checkpoint under a private
trusted operation with a cooperative deadline. It checked the exact
layout, operator-supplied digest, internal checksum, full length and
agreement of the added weights and velocities in every group. Invalid
path input was refused and pre-cancelled calls were cancelled. A
corrupted update-six checkpoint failed verification. Successful
receipts show zero subprocess launches. Training remains outside SEF.

CMSP Foundations composed two modules and served summary and group
queries over the verified local projection. All eight groups matched
each checkpoint. Mutation, an extra path and an out-of-range group
were rejected. The projection is trusted local data, without a signed
attestation. The in-process policy reports `limitsEnforced: false`.
The offline inspector displays captured results and has no live model
access. General architectures and interactive CMSP editing remain open.

### Reproduction

From this repository, use sibling checkouts of Aether at the registration
pin, WPAI-Shared-Execution-Framework at
`586f3e060ed14c3e147a684bbbf3b72122bde106` and Composable-Modularized-Software-Platform at
`91a4c261cc5004dec520fe9eae9a295256b87f61`. The local run used Linux,
GCC 14.2, Python 3.12.16, NumPy 2.3.5 and Node 24.24.0. Rust is needed
only for the CLI comparison. The Aether source file for the interpreter
had SHA-256 `07353d61c2e36bb328239aae52fff0bac4eb21b0a9cbab14338258112dbeef61`.

```bash
set -eu
export PYTHONPATH=reference:experiments:experiments/independent
ind=experiments/independent
a="$PWD/../Aether"
sef="$PWD/../WPAI-Shared-Execution-Framework"
cmsp="$PWD/../Composable-Modularized-Software-Platform"
out=$(mktemp -d)
vm="$out/aether_vm"
seed="$a/seed/aether_seed.aeth"
cli="$a/target/release/aether"
cc -std=c99 -O2 -Wall -Wextra -Werror "$a/runtime/aether_vm.c" -o "$vm"
(cd "$a" && python -B -W error tools/stage0/test_c99_vm.py --vm "$vm" --require-vm -v)
(cd "$a" && cargo +1.88.0 build --release --locked -p aether-cli)
python -B -W error "$ind/check_standalone.py" --cli "$cli" --vm "$vm" --seed "$seed"
python -B -W error "$ind/runtime_study.py" --cli "$cli" --vm "$vm" --seed "$seed"
python -B -W error "$ind/standalone_s4.py" --vm "$vm" --seed "$seed" --directory "$out"
python -B -W error "$ind/standalone_s4.py" --vm "$vm" --seed "$seed" --directory "$out" --resume "$out/standalone-6.bin"
MALLOC_TRIM_THRESHOLD_=0 MALLOC_ARENA_MAX=2 python -B -W error "$ind/standalone_s4.py" \
  --vm "$vm" --seed "$seed" --directory "$out/adjusted" --resume "$out/standalone-6.bin" --additional 3
cmp "$out/standalone-7.bin" "$out/adjusted/standalone-7.bin"
python experiments/independent/bounded.py docs/s4-standalone-10-part{1,2}.xz > "$out/published.bin"
cmp "$out/published.bin" "$out/adjusted/standalone-10.bin"
digest=$(python -c 'import json; print(json.load(open("docs/AETHER-EXECUTION.json"))["runs"][-1]["digest"])')
python -B -W error "$ind/sef_inspect.py" --sef "$sef" --checkpoint "$out/published.bin" --sha256 "$digest" > "$out/receipt.json"
node --experimental-strip-types "$ind/cmsp_inspect.mjs" "$cmsp" "$out/receipt.json" "$digest"
```

To reproduce the default allocation test, omit the two allocator settings
and use a fresh destination directory. The runner exits on an observed
budget overrun. The evidence includes intermediate digests and complete
measurements. Intermediate checkpoints can be regenerated from update
six. The final archive is split at the midpoint before compression.
