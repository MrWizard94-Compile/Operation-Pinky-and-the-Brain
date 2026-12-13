# Paged S4 training

## Registration

Continue from d3e2c78e587b9d5252f41bd58077337acd93da80 with the same
pinned Aether interpreter, seed and Q20 arithmetic. A prior continuation
exceeded the 256 MiB individual child RSS budget at update nine.
Stream parameter and momentum banks from a verified checkpoint into an
atomic replacement, retain global Aether reduction and verify every bank.
Reject identity, corruption and interruption failures without replacing
good state. Test uneven pages and alternate schedules against whole
model execution. Carry the last verified residual only between consecutive
steps of the same process. Recompute it after every cold restore.

Replay seed 331 from the published ranked update six through ten with
default allocation, at most eight workers, 24 blocks per tile and 768
blocks per page. Require exact prediction and checkpoint digests at every
step, including the interrupted run's update nine. Target both host and
child high-water RSS under 192 MiB. Keep 512 MiB host, 256 MiB child,
60 seconds per guest and 1,200 seconds per update as hard trial criteria.
Report peak RSS by process and disclose initialization and verification
costs. Keep all timed failures.

Separately test fresh radial Q20 learning at seeds 457, 461 and 463 on
the existing regression task with 10,310 and 16 static blocks. Use the
first 16 training examples, 16 validation and 32 held-out examples, three
updates, fixed half momentum and quarter step. Compare with zero and
training-only affine fits. Report all outcomes and paired final differences.
Require falling training and held-out MSE relative to initialization on
each large trial for replication of early learning. Require three paired
wins and a median relative held-out reduction of at least 5% to count a
preliminary size benefit. This tests the original static architecture
across new seeds. It does not replicate the effect of ranked growth.
Keep continuous experiential learning suspended.

## Results

[Offline comparison](PAGED-S4.html) · [Raw runs, diagnostics and file digests](PAGED-S4.json) · [Previous memory failure](AETHER-EXECUTION.md)

The [registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/b69d96be2ce02663150efe278966f3654d788c61)
preceded the [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/dee7cc243ffc867a51a3a8e1e6e46fe487961fce).
The two replay runs met the memory and identity requirements. Early
learning replicated. The size advantage criterion failed.

## Recovery and memory

The old continuation exceeded its child budget at update nine with a
peak of 268,904 KiB. Other default runs passed. Two new paged runs with
default allocation peaked at 70,092 and 70,628 KiB respectively for both
host and child. They reproduced every published prediction and file
digest for updates six through ten. Direct file comparisons also matched.

| Ranked update | Weights changed | Held-out MSE | First run, s | Clean repeat, s | First run verification, s |
|---:|---:|---:|---:|---:|---:|
| 6, restored inference | 0 | 0.01720115 | 17.86 | 34.68 | 0.97 |
| 7 | 3,998,564 | 0.01511792 | 21.38 | 39.20 | 0.84 |
| 8 | 3,995,381 | 0.01227842 | 24.02 | 40.29 | 0.93 |
| 9 | 3,994,188 | 0.00987088 | 22.29 | 37.38 | 0.99 |
| 10 | 3,985,167 | 0.00841310 | 24.98 | 40.02 | 0.96 |

These runs used 1,010,380 neurons, 3,000,210 trainable connections and
4,010,590 parameters. The expanded model used the existing M6 layout.
No additional structural edits were proposed. Restoring the initial file
and preparing the template took 0.614 and 0.695 seconds respectively.
Wall times include I/O, verification, global reduction and save where
applicable. The verification column isolates bank-level numerical checks.
One-time VM compilation is outside these timers. Several runs competed
for CPU, especially the clean repeat. Timings do not establish a
controlled speedup. RSS measures cumulative process peaks including
initialization. Child RSS can reflect inherited memory. Neither column
measures total resident memory across all workers.

### What changed

1. The reader validates the expected SHA-256, internal checksum, epoch,
   data identity, layout, count and exact length before calling Aether.
   It hashes the same bytes again as it consumes them.
2. Each page holds at most 768 banks. Eight workers process 24 banks per
   tile. The unchanged Aether kernels compute the gradients, velocities,
   parameter values and per-block predictions. Every block is exercised.
   An independent integer oracle checks every update and prediction.
3. Predictions from all pages enter one global Aether mean per example.
   Rounding page means first would change results on uneven pages.
   Residuals from the training prefix carry forward only within the
   same verified chain. A cold start always recomputes them.
4. The single writer stages new banks in the destination directory.
   It verifies the candidate, flushes and syncs the file, uses atomic
   replacement, syncs the directory where supported and verifies the
   published digest. Pre-replacement failures leave prior state intact.

Parameter working storage is bounded by page size. The prediction matrix
still costs eight bytes per block per evaluation row, or 5,278,720 bytes
here. Initializing a fresh radial network still builds full packed arrays.
Checkpoint files consume disk space, including temporary output during a
write. The current reduction needs one full row to fit the standalone
one-megabyte frame. Hard process termination can leave a temporary file.
Concurrent writers, power loss and errors after replacement were not
tested. No allocator setting, new runtime or upstream patch was needed.

## Fresh static networks

The primary comparison uses equal training examples and updates. The
larger model spends more computation on each example. All readouts
and biases at the output start at zero, so initialization gives the
zero-prediction control. Both sizes use the identical first 16 blocks
for a given seed. Different seeds change initialization and sample draw.
The reported losses are mean squared errors. Negative paired changes
favor the larger population.

| Size | Blocks | ReLU neurons | Linear neurons | Trainable connections | Parameters | Checkpoint bytes |
|---|---:|---:|---:|---:|---:|---:|
| Small | 16 | 1,536 | 16 | 4,608 | 6,160 | 49,624 |
| Large | 10,310 | 989,760 | 10,310 | 2,969,280 | 3,969,350 | 31,755,147 |

There is one independently stored bias per neuron. The fixed reduction
links are excluded from trainable connections. Each parameter has a
32-bit Q20 master value and a separate 32-bit velocity. Inference uses
rounded Q12. The 16 training, 16 validation and 32 held-out examples
remain disjoint. Only training errors feed optimization.

| Seed | Initial held out | Small held out | Large held out | Relative change | Affine held out |
|---:|---:|---:|---:|---:|---:|
| 457 | 0.27929760 | 0.00943763 | 0.00991946 | +5.105% | 0.06565016 |
| 461 | 0.34203572 | 0.09244478 | 0.08850340 | -4.263% | 0.05957808 |
| 463 | 0.38693108 | 0.11414857 | 0.11299737 | -1.009% | 0.04181960 |

All three large models reduced training and held-out error relative to
initialization. S4 won two of three paired trials. The median relative
change in held-out MSE was -1.009%. A larger population
alone did not meet the registered criterion. On seeds 461 and 463, fitting a
plane to the training data beat both networks. These three short runs
on one task do not establish a general relationship between size and
quality. They do not isolate structural adaptation.

| Seed | Blocks | Train at start | Train at 3 | Validation at 3 | Changed at 3 | Active hidden at 3 | Initialization, s | Three steps, s | Host / child MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 457 | 16 | 0.6198727 | 0.0350064 | 0.0198626 | 6,144 | 1,536 | 0.028 | 1.09 | 30.8 / 30.8 |
| 457 | 10,310 | 0.6198727 | 0.0363469 | 0.0218674 | 3,963,811 | 989,760 | 3.229 | 118.64 | 117.9 / 117.9 |
| 461 | 16 | 0.3255511 | 0.0422043 | 0.0350082 | 6,150 | 1,536 | 0.017 | 0.86 | 30.8 / 30.8 |
| 461 | 10,310 | 0.3255511 | 0.0416524 | 0.0322959 | 3,960,693 | 989,760 | 4.196 | 69.00 | 117.9 / 117.9 |
| 463 | 16 | 0.4135643 | 0.1091846 | 0.1597070 | 6,150 | 1,536 | 0.011 | 0.71 | 30.7 / 30.7 |
| 463 | 10,310 | 0.4135643 | 0.1082244 | 0.1585488 | 3,960,292 | 989,760 | 2.947 | 96.17 | 117.9 / 117.9 |

An active hidden neuron had at least one positive ReLU response on the
16 training examples in the final state. Changed counts compare Q20
weights and biases before and after update three. The three-step time
excludes the initial inference. The raw records include every step,
timings, CPU seconds, loss histories, velocity checks via the checkpoint
digest and peak memory. The small seed 457 smoke test repeated the same
initialization and final state. It is excluded from the three-pair result.

### Independent checks and exploratory controls

A separate integer audit loaded all six initial and 18 updated files,
verified their digests, compared predictions against the exact fixed-point
reference and checked every parameter and momentum update. A float64
control used the same initialization, global residual and per-block
learning rate without subsequent quantization. The extra 32 examples
came from the held-out split of seed 467 and were shared between seeds.
Both controls were added after registration and excluded from acceptance.

| Seed | Blocks | Float64 held out | Q20 extra | Float64 extra |
|---:|---:|---:|---:|---:|
| 457 | 16 | 0.00941240 | 0.02360888 | 0.02328240 |
| 457 | 10,310 | 0.00983572 | 0.02533938 | 0.02493296 |
| 461 | 16 | 0.09180126 | 0.14969267 | 0.14892439 |
| 461 | 10,310 | 0.08787976 | 0.14394178 | 0.14318768 |
| 463 | 16 | 0.11279193 | 0.15050990 | 0.14878926 |
| 463 | 10,310 | 0.11175434 | 0.14927017 | 0.14765404 |

### Download trained models

| Seed | 1,552 neurons | 1,000,070 neurons |
|---:|---|---|
| 457 | [Small](paged-457-16-1.xz) | [Part one](paged-457-10310-1.xz) · [Part two](paged-457-10310-2.xz) |
| 461 | [Small](paged-461-16-1.xz) | [Part one](paged-461-10310-1.xz) · [Part two](paged-461-10310-2.xz) |
| 463 | [Small](paged-463-16-1.xz) | [Part one](paged-463-10310-1.xz) · [Part two](paged-463-10310-2.xz) |

All six restored archives matched their uncompressed update-three files.
The earlier ranked update-ten archive remains unchanged. A separate
recovery probe loaded seed 457 from both large archive parts, recomputed
its update-three predictions and continued to update four. That probe
is outside the registered comparison. Rows give epoch, digest, changed
weights and elapsed seconds. The final row gives independent training,
validation and held-out MSE.

```text
3 bfbd1de10e8801fe9bb704946e609bd173a0949c9327146ab347bdb705be8fb4 0 34.4293982600002
4 8302fdd67037757318f4e95c485b2c6ab726894a69ea1eb77761a7f6dd9b95ef 3962900 38.28934929099978
Independent update-four MSE 0.010883495211601257 0.013890713453292847 0.02014278993010521
```

On this additional step, training MSE fell from 0.03635 to 0.01088
while held-out MSE rose from 0.00992 to 0.02014. Recovery preserved
state, but further training hurt the unseen examples in this trial.

## Restoration and checks

A clean checkout passed 98 reference tests plus the tile, direction,
precision, standalone and paged checks. The uneven-page test compares
a 17-bank model with whole-model Aether execution and independent graph
checks. It changes page, tile and worker sizes across a cold restart.
Corrupt length, checksum, stale digest, wrong seed and wrong epoch were
rejected. Injected interruption during the second page and at reduction
left the previous file and directory inventory intact. The first local
test mistakenly supplied a one-bank expectation to the whole-model
loader for a 17-bank file. The loader rejected it. The corrected test
uses the actual full model and retains the strict identity check.

[Staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49048331884)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49048635949)
checked implementation dee7cc243ffc867a51a3a8e1e6e46fe487961fce.
The large trials ran locally. The offline viewer was tested over all
48 selections in Node using a simulated document. The chart was
rendered separately. Browser layout remains unverified.

### Reproduction

Use a Linux CPU environment with the [same Aether checkout and build](AETHER-EXECUTION.md#reproduction)
at a8ce09e46d1bcfec0347fb5538ee69edb408bc80. The measurements used
Python 3.12.16, NumPy 2.3.5 and GCC 14.2. The standalone path requires
no Rust CLI. Output directories must be new. Allow about 0.7 GB for the
uncompressed checkpoints including a second replay.

```bash
set -eu
export PYTHONPATH=reference:experiments:experiments/independent
a="$PWD/../Aether"
ind=experiments/independent
out=$(mktemp -d)
vm="$out/aether_vm"
seed="$a/seed/aether_seed.aeth"
cc -std=c99 -O2 -Wall -Wextra -Werror "$a/runtime/aether_vm.c" -o "$vm"
python -B -W error "$ind/check_paged.py" --vm "$vm" --seed "$seed"
for name in primary repeat; do
  python -B -W error "$ind/paged_study.py" --vm "$vm" --seed "$seed" \
    --trial 331 --directory "$out/$name" > "$out/$name.jsonl"
done
for epoch in 7 8 9 10; do
  cmp "$out/primary/epoch-$epoch.bin" "$out/repeat/epoch-$epoch.bin"
done
for trial in 457 461 463; do
  for blocks in 10310 16; do
    name="$trial-$blocks"
    python -B -W error "$ind/paged_study.py" --vm "$vm" --seed "$seed" \
      --trial "$trial" --blocks "$blocks" --directory "$out/$name" > "$out/$name.jsonl"
    python experiments/independent/bounded.py docs/paged-"$name"-*.xz > "$out/restored.bin"
    cmp "$out/restored.bin" "$out/$name/epoch-3.bin"
  done
done
```

Each large file is split in two before compression. Decompress and
concatenate the halves in numerical order. Use the raw file SHA-256
from the matching final record in PAGED-S4.json. The checkpoint format
is unchanged. To continue directly from a published file, the following
example uses a fresh process and the same directory variables.

```bash
python experiments/independent/bounded.py docs/paged-457-10310-*.xz > "$out/resume.bin"
python -B -W error - "$out" "$vm" "$seed" <<'PY'
import json, sys, tempfile
from pathlib import Path
from million import dataset, packed
from paged import Checkpoint, Pager
from precision import promote
from standalone_s4 import CheckedS4

out, vm, seed = map(Path, sys.argv[1:])
trial = json.loads(Path('docs/PAGED-S4.json').read_text())['trials'][0]
record = trial['large']['runs'][-1]
train, valid, held = dataset(trial['seed'])
train = train[:16]
template = promote(packed(trial['seed'], 1, (train, valid, held)))
source = Checkpoint(out/'resume.bin', record['digest'], record['epoch'])
with tempfile.TemporaryDirectory() as tmp:
    pager = Pager(CheckedS4(vm, seed, Path(tmp), 8, 24), template, record['blocks'], 768)
    for state, values, phases, elapsed in pager.train(source, train+valid+held, 16, [out/'continued.bin']):
        print(state.epoch, state.digest, phases['updated'], elapsed)
PY
```

<details>
<summary>Independent audit and exploratory float64 control</summary>

Save this block as audit.py and run it after the trials with
`python -B -W error audit.py "$out/457-10310" 457 10310`, adjusting the
seed and block count for each model. The file with suffix .jsonl must
sit alongside the matching output directory. Float64 arrays in the
output are ordered by training, validation, held-out and extra-set MSE.

```python
"""Exploratory audit. Run after the registered trials from the project root."""
import json
from pathlib import Path
import resource
import sys
import time
import numpy as np
from audit_million import pages, predict, activations
from fine_experiment import audit, cells, dataset, mse, project
from million import packed
from paged import digest_file
from precision import load_master, promote
from scaled_neural import Q, canonical, pack
from hashlib import sha256


def conventional(model, rows):
    # Full-precision positive-part network with the same global residual and per-block rate.
    x, y, target = np.array([(*r.features, r.targets[0]) for r in rows]).T / Q
    w, v = cells(model).astype(np.float64).transpose(1, 0, 2) / (Q*256)
    history = []
    for step in range(4):
        total = np.zeros(len(rows))
        for p in pages(len(w)):
            a = w[p, :288].reshape(-1, 96, 3)
            h = np.maximum(0, a[:, None, :, 0]*x[None, :, None]
                           + a[:, None, :, 1]*y[None, :, None] + a[:, None, :, 2])
            total += ((h*w[p, None, 288:384]).sum(axis=2) + w[p, None, 384]).sum(axis=0)
        err = total / len(w) - target
        history.append([float(np.mean(s*s)) for s in np.split(err, [16, 32, 64])])
        if step == 3:
            break
        for p in pages(len(w)):
            a = w[p, :288].reshape(-1, 96, 3)
            h = np.maximum(0, a[:, None, :, 0]*x[None, :16, None]
                           + a[:, None, :, 1]*y[None, :16, None] + a[:, None, :, 2])
            delta = err[None, :16, None]*(h>0)*w[p, None, 288:384]
            g = np.empty_like(w[p])
            g[:, :288:3] = (delta*x[None, :16, None]).mean(axis=1)
            g[:, 1:288:3] = (delta*y[None, :16, None]).mean(axis=1)
            g[:, 2:288:3] = delta.mean(axis=1)
            g[:, 288:384] = (h*err[None, :16, None]).mean(axis=1)
            g[:, 384] = err[:16].mean()
            v[p] = .5*v[p]+g
            w[p] -= .25*v[p]
    return history


def check(folder, seed, count):
    start = time.monotonic()
    train, valid, hold = dataset(seed)
    train = train[:16]
    extra = dataset(467)[2]
    rows = train+valid+hold+extra
    assert len(set(r.features for r in rows)) == 96
    x = np.array([r.features for r in rows], dtype=np.int64)
    records = list(map(json.loads, Path(str(folder)+'.jsonl').read_text().splitlines()))
    assert len(records) == 4
    initial = promote(packed(seed, count, (train, valid, hold)))
    baseline = conventional(initial, rows)
    activity = []
    for i, record in enumerate(records):
        file = folder/(f'epoch-{i}.bin' if i else 'initial.bin')
        assert digest_file(file) == record['digest']
        state = load_master(file, initial)
        assert state.epoch == i
        if i:
            audit(before, state, train, errors)
        else:
            assert initial == state
        data = np.zeros_like(cells(state))
        active = fired = feedback = visible = 0
        for p in pages(count):
            w = project(cells(state)[p, 0])
            data[p, 0] = w
            visible += int(np.count_nonzero(w))
            h = activations(w, x[:16])
            active += int((h>0).any(axis=1).sum())
            fired += int((h>0).sum())
            feedback += int(((h>0) & (w[:, None, 288:384]!=0)).any(axis=1).sum())
        scores = predict(data, x).tolist()
        assert sha256(pack(scores[:64])).hexdigest() == record['prediction_digest']
        assert mse(scores[32:64], hold) == record['heldout']
        errors = [s-r.targets[0] for s,r in zip(scores[:16], train)]
        activity.append(dict(epoch=i, active_hidden=active, positive_events=fired,
                             active_with_readout=feedback, nonzero_projected_slots=visible,
                             extra=mse(scores[64:], extra)))
        before = state
    return dict(seed=seed, blocks=count, activity=activity, float64=baseline,
                wall_s=time.monotonic()-start, peak_host_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    print(canonical(check(Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))).decode())
```

</details>
