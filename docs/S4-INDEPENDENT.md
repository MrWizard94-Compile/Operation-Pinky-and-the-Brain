# S4 independent block training

## Registration

Continue from 2a98a8304b15cb26540be3ba97b47f69d3484347. Retain the
radial seed 331 regression task and training prefix of 16. Compare
10,310 blocks (1,000,070 neurons) with one block and the affine fit.
Use four full batch updates, Q12 rate 1/4 and half momentum, 16
validation and 32 held-out examples. Preserve the exact model and
optimizer layout. Check the single block against the existing update
four digest. Use fixed Aether mean reduction and a specialized Aether
kernel with packed storage and bounded tiles. Recompute all block
predictions independently, verify all updates for the small control
and at least first, middle and last banks on every large step.
Save and restore at two and four steps. Recompute training predictions
after the midpoint reload. Require at least 50% lower held-out squared
error than zero prediction, changed parameters in both layers and
exact state recovery. Compare control wins separately. One familiar
seed measures training capacity only. Cap execution at eight workers,
60 seconds per guest process, 1800 seconds per trial, 384 MiB host
and 256 MiB per child peak RSS. Preserve negative results. No
continuous experiential learning.

## Observed result

The registered four-update S4 training and recovery test passed.
[Raw results](S4-RESULTS.json) · [Offline inspector](S4-INSPECTOR.html) ·
[Compressed final checkpoint](s4-10310-4.bin.xz)

| Seed 331 | Training MSE | Validation MSE | Held-out MSE | Fresh MSE |
|---|---:|---:|---:|---:|
| 1,000,070 neurons | 0.031371 | 0.037043 | 0.030250 | 0.037368 |
| 97 neurons | 0.030971 | 0.037208 | 0.030776 | 0.037899 |
| Affine fit | — | — | 0.032442 | 0.039429 |

The large model reduced held-out error by 91.6% from 0.360025. Its
advantage over one block was only 1.7% on this split. Four updates
on one familiar seed cannot establish a general width advantage.
The [prior 100,007-neuron run](BLOCK-CONVERGENCE.md) reached 0.030225
at four updates and 0.007594 at twelve. The small model remains much
cheaper. No structural adaptation occurred in this trial.

All 10,310 blocks ran and changed. The model executed 989,760 rectifiers
and 10,310 linear heads per example with 2,969,280 learned edges and
10,310 fixed reduction inputs. Among 3,969,350 weight and bias slots,
2,019,189 hidden and 998,719 readout slots differed from their starting
values. The 15,877,400 bytes of parameters have an equally large momentum
buffer. Runtime was 388.34 seconds with checks, including 1,236.90 child
CPU seconds. Peak host RSS was 214,772 KiB and largest child RSS was
195,836 KiB. The training process met the registered bounds.

Independent replay matched all 7,938,700 cells at both checkpoints.
A second Aether process restored the midpoint, changed the schedule
from eight workers and eight blocks per tile to four workers and six
blocks per tile and reproduced the final SHA-256. Its fresh error
also matched the audit. Decompress the 9,259,088-byte XZ file for the
31,755,122-byte standard checkpoint. Verify its uncompressed SHA-256
`f440a9185168ea8af1f83a1c35f7e1d61676b35f1fdabeb9220f453bda760850`.
The inspector uses absolute Q12 histograms of the final checkpoint,
grouped by layer and consecutive ranges of up to 100 blocks. All 315
filter combinations passed scripted count checks. CI passed on
[staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49015890054)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49016125904).

## Execution and reproduction

The [registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/b3c865429c29b9270e0ce66949a7c993b7e60592)
preceded implementation. The [tested source](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/ed7ed9bb30972dbcd4a73eb5f3aa1b58aaff62b5)
specializes the existing independent-block graph. It preserves the Q12
checkpoint format. The number of blocks is configurable. This fast path
accepts the 96-ReLU two-input block with one linear head, squared loss,
one-quarter local step and half momentum. The generic VM remains available
for other graphs. Total neurons include each block's linear output. The
arithmetic mean adds one reduction operator. The count excludes the two
input ports, fixed reduction links and the reduction operator.

Each hidden unit has two incoming weights and a bias. Its activation is
recomputed on demand during backpropagation. The Aether guest accumulates
four gradients per unit across the batch, then updates that unit and its
readout weight. It reads the original weights throughout. The block output
bias uses the sum of the common errors. The mean derivative and the
block-count learning-rate multiplier cancel as in the previous protocol.
The output biases are independently stored but follow identical trajectories.

The Aether reduction returns one prediction and one signed error per row.
The host forwards those errors to every tile, eliminating the previous
per-block target arrays. It packs parameters and velocities as signed
32-bit words, schedules bounded windows and compares every block prediction
with the graph oracle. Separate guest processes receive isolated directories.
The host still stores block predictions for a batch and uses a complete
packed copy for checkpoint validation. This is linear in block count for a
fixed batch. Timings include orchestration, checks and recovery. Peak RSS
is reported for the parent and largest child separately. It is not the sum
of all simultaneous processes. Local jobs overlapped so these timings are
unsuitable for CPU speedup claims.

Build Aether at `a8ce09e46d1bcfec0347fb5538ee69edb408bc80` using the
[existing workflow](../.github/workflows/independent.yml). Run from the
repository root with Bash. NumPy 2.3.5 was used only in the optional
independent audit. The trainer requires the standard library and Aether.

```bash
set -euo pipefail
export PYTHONPATH=reference:experiments
cli=../aether-m7-upstream/target/release/aether
dir=$(mktemp -d)
python3 -B -W error experiments/independent/check_tiles.py --cli "$cli"
for n in 1 17 10310; do
  python3 -B -W error experiments/independent/million.py --cli "$cli" \
    --directory "$dir" --blocks "$n" > "$dir/$n.json"
  python3 -B -W error experiments/independent/audit_million.py \
    --directory "$dir" "$dir/$n.json"
done
```

The audit shares the dataset and initial packed state, then independently
evaluates the four updates with signed 64-bit array arithmetic and explicit
truncation toward zero. It compares all weights and velocities at both
saved epochs, the full training loss series and both final evaluation losses.
Intermediate epochs one and three have loss and sampled optimizer checks,
without saved full-state comparisons. The audit also evaluates the same
32 fresh examples from seed 359 used in the earlier study. These supplemental
scores are computed by the oracle.

## Compatibility and negative observations

The first compiler attempt rejected the reserved name `cut`. The corrected
kernel uses `boundary`. The audit initially failed to serialize integer
counters on the two small cases. Explicit integer conversion fixed this.
Neither failure yielded an accepted run. The single-block control reproduced
the historical four-step digest. With 17 blocks, the generic Aether engine
restored the packed midpoint, completed training and reproduced the entire
packed final state. An alternate partition of five blocks with one worker
also reproduced generic held-out predictions. The checks reject unsupported
loss, learning rate and residual dimensions. The legacy suite passed 98
tests in a clean archive. Large trials are local, outside the CI smoke test.

## Supplemental interaction regression

Can the packed path learn an interaction beyond the original piecewise
linear target? On three previously unused datasets we trained fresh
models to predict the product of two input coordinates. Each used 32
training examples, 16 validation examples, 32 held-out examples and 12
updates. A matched negative control shuffled only the training labels.
The affine comparator below uses the correct training labels. The
supplemental trials are exploratory and do not establish transfer of
learned state.

| Seed | Blocks | Held-out MSE | Shuffled MSE | Affine MSE | Zero MSE |
|---|---:|---:|---:|---:|---:|
| 367 | 1 | 0.04463 | 0.07971 | 0.12760 | 0.10191 |
| 367 | 8 | 0.04536 | 0.08141 | 0.12760 | 0.10191 |
| 373 | 1 | 0.02998 | 0.06285 | 0.11706 | 0.09063 |
| 373 | 8 | 0.02828 | 0.06327 | 0.11706 | 0.09063 |
| 379 | 1 | 0.04173 | 0.09514 | 0.11588 | 0.10053 |
| 379 | 8 | 0.04220 | 0.09674 | 0.11588 | 0.10053 |

All six correctly labeled trials beat all three comparators. Eight blocks
beat one on only one seed. Even shuffled labels beat zero on these finite
splits. Improvement over zero alone would be a weak learning criterion.
The wider model consumes more resources. The comparison matches information
and update counts, without matching total computation.

## Additional drivers

The following supplemental commands assume the repository root and the
variables from the reproduction instructions. They use the exact S4
implementation above. The restart reads only the original midpoint and
recomputes residuals before training. Compare its printed digest with the
recorded final digest.

```bash
export PYTHONPATH=reference:experiments:experiments/independent
python3 -B -W error - "$cli" "$dir" <<'PY'
"""Resume the registered S4 midpoint in a separate process on different tiles."""
from hashlib import sha256
from pathlib import Path
import resource
import sys
import tempfile
import time
from million import Tiles, packed
from neural_scaling_experiment import dataset, mse, utilization
from scaled_neural import canonical, load_checkpoint, save_checkpoint

directory = Path(sys.argv[2])
start = time.monotonic()
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
deadline = start + 1200
train, valid, hold = dataset(331)
train = train[:16]
fresh = dataset(359)[0]
assert not {r.features for r in fresh} & {r.features for r in train+valid+hold}
parent = packed(331, 10310, (train,valid,hold))
state = load_checkpoint(directory/'s4-10310-2.bin', parent)
if state.epoch != 2:
    raise ValueError('wrong cursor')
del parent
with tempfile.TemporaryDirectory() as tmp:
    vm = Tiles(Path(sys.argv[1]), Path(tmp), 4, 6)
    state, pred, errors = vm.execute(state, train, deadline)
    losses = [mse(pred, train)]
    print('restored', losses, file=sys.stderr, flush=True)
    for epoch in (3,4):
        state, pred, errors = vm.execute(state, train if epoch == 3 else train+fresh,
                                         deadline, train, errors)
        losses.append(mse(pred[:16], train))
        print(epoch, losses[-1], file=sys.stderr, flush=True)
    path = Path(tmp)/'replayed.bin'
    save_checkpoint(path, state)
    digest = sha256(path.read_bytes()).hexdigest()
    print(canonical(dict(epoch=state.epoch, sha256=digest, fresh=mse(pred[16:],fresh),
                         losses=losses, workers=vm.workers, tile=vm.tile,
                         **utilization(usage,time.monotonic()-start))).decode(),flush=True)
PY
python3 -B -W error - "$cli" <<'PY'
"""Exploratory interaction regression. No parameter transfer from the original task."""
from pathlib import Path
from tempfile import TemporaryDirectory
from random import Random
import sys
import time
from million import Tiles, packed
from neural_scaling_experiment import dataset, mse, affine_baseline
from scaled_neural import Sample, canonical, Q

def interaction(rows):
    return tuple(Sample((x,y), (round(x*y/Q),)) for x,y in (r.features for r in rows))

def run(vm, seed, count, shuffled):
    train, valid, test = map(interaction, dataset(seed))
    if shuffled:
        labels = [r.targets for r in train]
        Random(seed+1).shuffle(labels)
        train = tuple(Sample(r.features, y) for r,y in zip(train,labels))
    state = packed(seed, count, (train, valid, test))
    start = time.monotonic()
    deadline = start+180
    state, pred, errors = vm.execute(state, train, deadline)
    losses = [mse(pred, train)]
    for epoch in range(1, 13):
        rows = train if epoch < 12 else train+valid+test
        state, pred, errors = vm.execute(state, rows, deadline, train, errors)
        losses.append(mse(pred[:32], train))
    return dict(seed=seed, blocks=count, shuffled=shuffled, training=losses,
                validation=mse(pred[32:48], valid), heldout=mse(pred[48:], test),
                zero=mse((0,)*len(test), test), affine=affine_baseline(train, test),
                seconds=time.monotonic()-start)

with TemporaryDirectory() as tmp:
    vm = Tiles(Path(sys.argv[1]), Path(tmp), 2, 4)
    for seed in (367, 373, 379):
        for n in (1, 8):
            for shuffled in (False, True):
                print(canonical(run(vm, seed, n, shuffled)).decode(), flush=True)
PY
```
