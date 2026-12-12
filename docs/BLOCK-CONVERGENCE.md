# Block convergence registration

Baseline 5efdf497ea6564bb8b2c134b7109d8a0c8dece11. Test whether the
four-update budget obscured learning. Reproduce seed 331 with 1,031
independent blocks and the original training prefix of 16, validation 16,
holdout 32. Require the original epoch-four checkpoint hash before
resuming to epoch twelve. Compare to one block and the affine fit.
Keep all losses, inspect at four and twelve without early selection.
Require at least 25% lower held-out MSE relative to four updates, exact
oracle agreement throughout and checkpoint recovery. Report control
wins separately. One S3 seed cannot establish generality.

For seeds 347, 349 and 353 run paired one and sixteen block models with
the same split sizes and budgets. Compare default initialization against
96 evenly spaced hidden directions with independent random rotation per
block, radius 0.4 in Q12, identical biases, zero readout. This jointly
changes scale and coverage. Require lower median paired held-out MSE
difference at epoch twelve for a preliminary initializer benefit.
Report every miss. Use the same rate, momentum and examples for all arms.
Limit trials to eight workers, 600 s per S3 trial and 120 s per smaller
trial, 256 MiB per child peak. Archive metrics and checkpoint digests.

## Reproduction

Use the [original protocol](BLOCK-CONVERGENCE.md) at registration commit
`0e283dd35e74f198c8ede9cef0a1109a0e5c0240`. The implementation is
`d17417084224d99ffde44b117a2f5db4f515d0ae`. Build Aether at
`a8ce09e46d1bcfec0347fb5538ee69edb408bc80` as in the
[workflow](../.github/workflows/independent.yml). From the project root in Bash:

```bash
set -euo pipefail
export PYTHONPATH=reference:experiments:experiments/independent
dir=$(mktemp -d)
cli=../aether-m7-upstream/target/release/aether
args=(--cli "$cli" --directory "$dir")
python3 -B experiments/independent/convergence.py "${args[@]}" --workers 4 > "$dir/small.jsonl"
python3 -B experiments/independent/recover.py "${args[@]}" --workers 2 --records "$dir/small.jsonl" --replay
python3 -B experiments/independent/convergence.py "${args[@]}" --s3 > "$dir/wide.jsonl"
python3 -B experiments/independent/recover.py "${args[@]}" --records "$dir/wide.jsonl"
python3 -B docs/inspect_convergence.py "$dir"/331-1031-default-{4,12}.bin
```

The original Aether kernels perform the forward pass, common residual,
backpropagation, momentum and update. Python prepares initial weights,
schedules workers, checks Q12 results independently and manages checkpoints.
A fresh process repeats the last eight updates of all twelve smaller runs
using two workers instead of four. The S3 and single-block seed 331 runs
reload update four in process and use a fresh process for final inference.
Fresh scores use the first 32 examples from seed 359 as a supplemental
check, outside the registered decision. The layer analysis counts positive
ReLU outputs using the independent Q12 oracle over the 16 training examples.
Momentum contains past gradients and is not a current gradient measurement.

The [raw records](BLOCK-CONVERGENCE.json) include each loss trajectory,
checkpoint sizes and hashes. The [offline viewer](BLOCK-CONVERGENCE.html)
embeds the records. Download it to inspect runs without a server.
Timing includes verification and checkpoint operations. The trial groups
overlapped locally, so wall times are unsuitable for speedup claims.
RSS values are process high-water marks across trials, not an aggregate
of simultaneous workers. The checked binaries can be regenerated above.

## Paired initialization results

| Seed | Blocks | Default MSE | Radial MSE | Affine MSE |
|---|---:|---:|---:|---:|
| 347 | 1 | 0.01331 | 0.00716 | 0.05263 |
| 347 | 16 | 0.01122 | 0.00702 | 0.05263 |
| 349 | 1 | 0.06847 | 0.02782 | 0.06677 |
| 349 | 16 | 0.06388 | 0.03328 | 0.06677 |
| 353 | 1 | 0.16426 | 0.13741 | 0.04693 |
| 353 | 16 | 0.18277 | 0.12510 | 0.04693 |

At update twelve, radial initialization reduced held-out error in all six
pairs. The median paired difference was −0.028725. All six differences
also favored radial initialization on fresh examples. The two widths share
the same three datasets. These comparisons cannot isolate direction coverage
from radius or establish an advantage at S3. The affine fit beat both
initializers at both widths for seed 353. All twelve cold continuations
matched every remaining training loss and final checkpoint digest.

## Continuing the original S3 model

The new run reproduced the complete four-update S3 checkpoint, including
momentum, with digest
`819fe6a9eb54169daa4eb0165a87438a20b19ba750462f7e05db0173a27dde15`.
After recovery, another eight updates reduced held-out MSE by 85.78%,
exceeding the registered 25% threshold. The single block improved by
86.42%. More training explains part of the prior shortfall against the
affine fit. The wider model still trailed its small control.

| Seed 331 | Held out at 4 | Held out at 12 | Validation at 12 | Fresh at 12 |
|---|---:|---:|---:|---:|
| 100,007 neurons | 0.101349 | 0.014413 | 0.013588 | 0.016710 |
| 97 neurons | 0.084451 | 0.011469 | 0.010214 | 0.011800 |
| Affine fit | 0.032442 | 0.032442 | — | 0.039429 |

The large model has 98,976 rectifiers, 1,031 linear outputs, 296,928
learned edges, 100,007 biases and 1,031 fixed mean inputs. Aether executed
all blocks. At update twelve, 291,310 of 396,935 parameters differed from
initialization, including 196,220 hidden and 95,090 readout slots. At both
measurements, 3,380 rectifiers never fired on this batch. Equal counts do
not imply identical membership or inactivity on other inputs. The final
checkpoint used 3,175,802 bytes. The run took 239.40 seconds with eight
workers and 1,068.76 child CPU seconds. Host peak was 130,704 KiB and peak
child memory was 115,544 KiB.

## Exploratory transfer to S3

After inspecting the smaller trials, we repeated the seed 331 comparison
with radial initialization. This follow-up reuses the same examples and
has no independent acceptance gate. Run the following from the same shell
with the existing `PYTHONPATH` and `dir` variables.

```bash
python3 -B - "$dir" "$cli" > "$dir/extra.jsonl" <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from convergence import Engine, trial, canonical

with TemporaryDirectory() as tmp:
    engine = Engine(Path(sys.argv[2]), Path(tmp), 8)
    for count in (1031, 1):
        print(canonical(trial(engine, Path(sys.argv[1]), 331, count, True)).decode(), flush=True)
PY
python3 -B experiments/independent/recover.py "${args[@]}" --records "$dir/extra.jsonl"
```

At update twelve, radial initialization lowered S3 held-out MSE by 47.31%
to 0.007594. The 97-neuron radial control reached 0.006687. Fresh MSE
followed the same ordering at 0.010453 and 0.009296 respectively.
S3 changed 310,074 slots in 228.50 seconds with peak child RSS 118,792 KiB.
This one-seed follow-up supports further testing of initialization.
No consistent quality advantage from extra width has been established.

[All 16 final checkpoints](convergence-final.zip) include both exploratory
models. To verify any subset after extraction, supply the directory to
`recover.py` without `--replay` and pass the corresponding records as JSON
lines (one entry from the JSON file's trials list per line). The activation
panel always describes the original default S3 model.

All 98 local reference tests passed. The independent workflow passed on
[staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48995332626)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48995714056).
CI covers the smaller runs. S3 measurements are local.
