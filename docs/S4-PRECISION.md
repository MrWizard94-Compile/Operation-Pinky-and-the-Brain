# Preserving sub-Q12 updates

## Registration

Continue from a6090e4c0cbbb67aaa41362befc186ca686b327b. Keep continuous
experiential learning suspended. Use the published ranked checkpoints,
the pinned Aether release and the unchanged regression splits. Keep Q12
as the control. Store signed Q20 weights and half-momentum velocities in
the same 32-bit slots. Project to nearest Q12 for forward evaluation and
the backward pass, ties away from zero. Accumulate unrounded products
before truncating the batch mean to Q20. Use the same quarter step and
shared training residual. Reject overflow and mismatched checkpoint types.

On the S4 seed 331 ranked epoch-five checkpoint, repeat the update that
previously lost all new input and bias gradients. Require exact prediction
preservation on migration, independent integer agreement for every new
weight and velocity, nonzero velocity in at least 20 of the 24 added
direction-group coordinates (x, y, bias), at least one actual input
weight change and exact checkpoint recovery. Compare against the existing
epoch-six run. Distinguish retained fractions from changes visible to the
forward pass. Do not infer a learning advantage from the large trial.

On the six small ranked epoch-eight checkpoints from seeds 419, 421, 431,
433, 439 and 443, run eight further updates in each mode using the first
16 training examples. Record all training losses, validation, held-out
and seed 449 extra-set errors. Resume at the midpoint. Require final
checkpoint identity with uninterrupted execution under a different worker
and tile configuration for the new path. Count a preliminary quality
benefit only if the median paired final held-out MSE difference is negative
and Q20 wins at least five of six. The primary objective is numerical
retention. No selection or retuning on evaluation examples.

Use at most eight workers, 60 seconds per guest, 600 seconds per small
seed and 1,200 seconds for the large trial. Use 512 MiB host and 256 MiB
individual guest RSS as peak budgets. Preserve negative results and
separate exploratory follow-ups from the registered comparison.

## Results

[Offline inspector](S4-PRECISION.html) · [Raw trials](S4-PRECISION.json) ·
[36 small checkpoints](precision-small.tar.xz) · [S4 part 1](s4-master-6-part1.xz) · [S4 part 2](s4-master-6-part2.xz)

The [registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/9e24bd891d56fcfb8c0ee70e486444c3c744a02d)
preceded the [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/b4453428fcd2d8b739c90dd7655bceb412013c78).
The small trials met the preliminary quality threshold. All six reduced
held-out mean squared error (MSE). The median paired difference was
−0.00163258 and the median relative decrease was 6.16%. Each seed changed
both the initial weights and the sample draw for one nonlinear regression
task. The six trials cannot establish generalization to new tasks.

### Equal training budgets

The ranked models came from the [direction study](S4-DIRECTIONS.md).
Each had 16 blocks, 1,568 neurons, 4,656 trainable connections, 1,568 biases
and 6,224 independent parameters. Fixed reduction links are excluded from
trainable connections. The batch contained 16 examples. The table shows
held-out error on 32 examples per seed. Only the two ranked Aether columns
were used for the registered small-model decision.

| Seed | Ranked Q12 | Ranked Q20 | Ranked float64 | Static Q12 | Static Q20 | Affine |
|---|---:|---:|---:|---:|---:|---:|
| 419 | 0.01761341 | 0.01653463 | 0.01653079 | 0.01779092 | 0.01668539 | 0.04294121 |
| 421 | 0.04198875 | 0.04010622 | 0.03994806 | 0.04251778 | 0.04065363 | 0.05465619 |
| 431 | 0.04084077 | 0.03816881 | 0.03807772 | 0.04114912 | 0.03847214 | 0.07845772 |
| 433 | 0.04485017 | 0.04207190 | 0.04216074 | 0.04591567 | 0.04308112 | 0.03205341 |
| 439 | 0.01123537 | 0.01041199 | 0.01045764 | 0.01136586 | 0.01054883 | 0.04072870 |
| 443 | 0.07919680 | 0.07781417 | 0.07774501 | 0.07948536 | 0.07815537 | 0.04938652 |

Mean training MSE fell from 0.01422894 to 0.00651524 for Q20 and
0.00707678 for Q12. Validation and extra-set MSE favored Q20 in all six
trials. The shared extra set contains the same 32 examples from seed 449
for every model. It provides no additional independent training seeds.

Each model has eight groups of added units. Across six models the 96
distinct new x and y coordinates all changed in Q20 storage. Of these,
68 differed from the parent after projecting back to Q12, versus one
under Q12 training. A visible weight change need not alter a prediction.

**Exploratory controls.** Static models without extra units also improved
in six of six trials, with a median relative decrease of 6.19%. This
points to a precision benefit across both architectures. Ranking plus
growth reduced error relative to static Q20 by a median of 1.10%. The
models had different histories before epoch eight. This comparison
cannot isolate which specific updates caused the gain.

A NumPy float64 reference continued from the same stored weights and
momentum using the same effective learning rate and block averaging,
without subsequent quantization. The mean absolute gap in held-out MSE
from that reference fell from 0.00180088 for ranked Q12 to 0.00007612
for ranked Q20. Float64 won four of six comparisons against Q20. An
affine least-squares fit on the same 16 examples beat ranked Q20 on
seeds 433 and 443. Neither reference supplied predictions or gradients
to native training.

**Recovery and timing.** Both native paths saved and reloaded weights and
velocities halfway through the eight steps. After reloading, the VM
recomputed the residual from training examples. All six Q20 checkpoints
matched uninterrupted execution with two workers and four blocks per
tile. A separate process loaded the archived midpoint states with three
workers and five blocks per tile. It reproduced all six final files byte
for byte. Repeating all small trials on a clean export of the published
revision reproduced the checkpoint digests, including both midpoints.

The initial small trials took 84.60 s in total, with a maximum 16.20 s
per seed, including replays and checks. Across 48 steps the Q20 update
calls took 18.53 s and Q12 took 21.69 s. The clean repeat reversed this
order at 23.13 s and 22.72 s respectively. These calls include dispatch,
prediction, reduction and reference checks. Runs overlapped other trials.
No throughput advantage is established. The initial host and individual
child RSS high-water marks were each 34,556 KiB.

### S4 signal retention

The matched S4 trial passed. It used the same seed 331 ranked checkpoint
at update five as the previous precision audit. Promotion preserved all
64 predictions exactly. Independent integer evaluation verified all
4,010,590 updated parameter and velocity pairs. The sixteenth small
update and sixth large update measure different learning histories.

| After one additional update | Archived Q12 | New Q20 |
|---|---:|---:|
| New input and bias coordinates with nonzero velocity | 0/24 | 24/24 |
| New input coordinates changed in storage | 0/16 | 16/16 |
| New input coordinates changed after projection | 0/16 | 0/16 |
| All changed parameters in storage | 2,656,860 | 4,001,530 |
| All changed parameters after projection | 2,656,860 | 3,077,393 |
| Training MSE | 0.01554052 | 0.01550286 |
| Validation MSE | 0.01626828 | 0.01615389 |
| Held-out MSE | 0.01728238 | 0.01720115 |
| Checkpoint bytes | 32,085,042 | 32,085,067 |

The new x and y positions changed by at most 51 Q20 units. From the
exactly promoted weights it takes 128 units to change the visible Q12
value. The improvement in predictions therefore cannot be attributed to
these new input changes. Whether their accumulated motion becomes
visible over longer S4 training is an open question. This single model
provides evidence of signal retention only.

All 10,310 blocks ran. Of 1,010,380 neurons, 1,000,070 were rectifiers and
10,310 were linear readouts. There were 3,000,210 trainable edges,
1,010,380 biases and 10,310 fixed mean links. An independent activation
audit of the 16 training examples found 8,047,576 positive hidden
activations. Every hidden unit activated at least once and 998,695 had a
nonzero residual times readout on an active example before rounding.
Each block holds separate parameters. Only eight directions distinguish
the added units, which repeat within groups.

| Run | Wall seconds | Child CPU seconds | Host peak KiB | Largest child KiB |
|---|---:|---:|---:|---:|
| Initial | 434.10 | 1,276.68 | 209,312 | 205,232 |
| Clean checkout | 424.01 | 1,288.90 | 204,148 | 180,696 |

Both trials stayed within budget and produced byte-identical checkpoints.
Wall time includes pre-update evaluation, verification and serialization.
The initial native update call including dispatch, checks and 64 follow-up
predictions took 215.53 seconds. Individual RSS peaks cannot be summed
to recover total memory. The prior Q12 run used a different verification
workload and is unsuitable for a direct speed comparison.

The single 14,619,204-byte compressed checkpoint upload failed with HTTP
400. The published version splits the raw bytes in half and compresses each
part independently. Decompress in order and concatenate the results.
The reconstructed SHA-256 is
`4ad9cf74e44c0ac55b353ead8d619c3c58943132ab35c8fd9de9525c4bea7d9c`.

## Implementation and limits

The packed Aether kernel keeps an explicit mode in the tile frame. In Q20
mode it projects weights to Q12 using nearest rounding with signed ties
away from zero. Forward activations and common residuals retain the Q12
contract. For an active rectifier, the input gradient numerator is the
sum of residual × projected readout × input, all in integer Q12 units.
The denominator for the Q20 mean is 65,536 times the batch size. The
implementation takes the quotient after summation, adds half the previous
Q20 velocity and subtracts a quarter of the resulting velocity from the
Q20 weight. Each quotient truncates toward zero. Gradients smaller than
one Q20 unit can still vanish, and a nonzero velocity below four units
can leave a weight unchanged.

The host promotes representable signed Q12 values by multiplying them by
256. The Aether VM performs projection, forward evaluation, reduction,
gradient accumulation and updates. Python coordinates tiles, validates
ranges, serializes state and runs controls. An independent graph oracle
checks predictions at every block. A separate NumPy verifier follows
source identities and checks all parameter and momentum cells. No
reference output is used for training. The host float64 run is a separate
comparison.

Storage remains two signed 32-bit values per independent parameter. Q20
reduces the representable real range to [−2048, 2048). Incompatible
promotion and unsafe accumulation are rejected. A native write outside
the signed range fails. The new format binds layout, dataset, seed, shape,
optimizer and projection. SHA-256 covers the epoch, contract and packed
cells. The archived M6 proposal is applied before promotion. The Q20 state
has its own loader and is currently restricted to the two-input rectified
tiles with a mean readout. General mutation of Q20 state and integration
with the generic VM remain open. Q12 stays available unchanged to callers.

## Verification and reproduction

Use Aether CLI 0.37.0 built from the pinned revision
`a8ce09e46d1bcfec0347fb5538ee69edb408bc80`, Python 3.12 and NumPy 2.3.5.
The upstream default branch had moved to `a8d9ec541bdff26c697c367536490dfbc7afc8b2`.
These tests needed no upstream changes. The clean reference suite passed
98 tests. The [staging check](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49044692451)
and [main check](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49044991870)
exercise small fixtures on the tested implementation. The large trials
ran locally. The new CI fixture compares both signs with independent
central differences, checks tie handling, migration, alternate tile
sizes, corrupt checkpoints, incompatible identities and overflow.
A development test initially expected a pack32 error. An out-of-range
native update correctly failed in poke32, and the test now checks that
specific failure.

The registered trials began before tightening the host range check for
extreme forward inputs. Both were repeated from a clean archive of the
tested commit. The Aether code, arithmetic and trial parameters were
identical in both runs. The limits were per process and per trial.
Eight workers with six blocks per tile executed the primary trials.
Use the repository root for all commands.

```bash
set -eu
cli=../aether-m7-upstream/target/release/aether
out=$(mktemp -d)
(cd reference && python3 -B -W error -m unittest)
export PYTHONPATH=reference:experiments:experiments/independent
for name in check_tiles check_directions check_precision
do
  python3 -B -W error "experiments/independent/$name.py" --cli "$cli"
done
study=experiments/independent/fine_experiment.py
python3 -B -W error "$study" --cli "$cli" --directory "$out" > "$out/small.jsonl"
python3 -B -W error "$study" --cli "$cli" --directory "$out" --large > "$out/large.jsonl"
```

The offline inspector was checked across all 28 trial and coordinate
settings in Node. All 28 SVG plots rendered with Inkscape and sample
plots were inspected. Full browser layout testing was unavailable.
Continuous experiential learning remains suspended.

<details>
<summary>Reassemble and verify the S4 model</summary>

```bash
OPENBLAS_NUM_THREADS=1 python3 -B -W error -  <<'PY'
import json,lzma,tempfile
from hashlib import sha256
from pathlib import Path
from fine_experiment import parent,promote,load_master,dataset,reference,mse
docs=Path('docs')
record=json.loads((docs/'S4-PRECISION.json').read_text())['large']['q20']
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    base=parent(331,folder)
    path=folder/'epoch6.bin'
    path.write_bytes(b''.join(lzma.decompress((docs/f's4-master-6-part{i}.xz').read_bytes())
                              for i in (1,2)))
    assert sha256(path.read_bytes()).hexdigest()==record['digest']
    trained=load_master(path,promote(base))
    hold=dataset(331)[2]
    assert trained.epoch==6 and mse(reference(base,trained,hold),hold)==record['heldout']
    print(trained.epoch,record['digest'],record['heldout'])
PY
```

</details>

<details>
<summary>Resume the small checkpoints in a fresh process</summary>

```bash
OPENBLAS_NUM_THREADS=1 python3 -B -W error - "$cli" <<'PY'
"""Cold archive resume with 3 workers, 5 blocks/tile. Run from the repository root."""
from pathlib import Path
import sys, tarfile, tempfile, json, time
from hashlib import sha256
from fine_experiment import parent, dataset, promote, load_master, save_master, Tiles, mse
data=json.loads(Path('docs/S4-PRECISION.json').read_text())
start=time.monotonic()
with tempfile.TemporaryDirectory() as tmp,tarfile.open('docs/precision-small.tar.xz') as archive:
    folder=Path(tmp)
    vm=Tiles(Path(sys.argv[1]),folder,3,5)
    for trial in data['small']:
        seed=trial['seed']
        train,valid,hold=dataset(seed)
        train=train[:16]
        template=promote(parent(seed,folder))
        name=f'{seed}-q20'
        path=folder/name
        path.write_bytes(archive.extractfile(name+'.mid').read())
        assert sha256(path.read_bytes()).hexdigest()==trial['q20']['midpoint']
        model=load_master(path,template)
        assert model.epoch==12
        _,pred,errors=vm.execute(model,train,start+300)
        for i in range(4):
            assert mse(pred[:16],train)==trial['q20']['history'][4+i]
            model,pred,errors=vm.execute(model,train if i<3 else train+valid+hold,
                                         start+300,train,errors)
        assert model.epoch==16 and mse(pred[32:],hold)==trial['q20']['heldout']
        save_master(path,model)
        assert path.read_bytes()==archive.extractfile(name+'.bin').read()
        print(json.dumps(dict(seed=seed,digest=sha256(path.read_bytes()).hexdigest(),
                              elapsed_s=time.monotonic()-start)),flush=True)
PY
```

</details>

<details>
<summary>Audit pre-update S4 activations</summary>

```bash
OPENBLAS_NUM_THREADS=1 python3 -B -W error -  <<'PY'
"""Audit counts on the registered pre-update batch using the exact Q12 parent."""
import json,tempfile
from pathlib import Path
import numpy as np
from fine_experiment import parent, matrix, dataset, indices, verify, pages, div
with tempfile.TemporaryDirectory() as tmp:
    model=parent(331,Path(tmp))
    train=dataset(331)[0][:16]
    x,y=np.array([row.features for row in train],dtype=np.int64).T
    err=np.array(verify(model,train))-np.array([row.targets[0] for row in train])
    ix,iy,ib,io,bias=indices(model.layout)
    active=fired=feedback=nonzero=0
    for p in pages(len(model.banks)):
        w=matrix(model)[p,0].astype(np.int64)
        h=div(w[:,None,ix]*x[None,:,None])+div(w[:,None,iy]*y[None,:,None])+w[:,None,ib]
        active+=int((h>0).any(axis=1).sum())
        fired+=int((h>0).sum())
        feedback+=int(((h>0) & (err[None,:,None]!=0) & (w[:,None,io]!=0)).any(axis=1).sum())
        nonzero+=int(np.count_nonzero(w))
    print(json.dumps(dict(active_hidden=active,positive_events=fired,
                          nonzero_feedback=feedback,nonzero_weights_and_biases=nonzero,
                          examples=len(train),hidden=len(model.banks)*len(ix))))
PY
```

</details>

<details>
<summary>Run exploratory static and floating-point controls</summary>

```bash
OPENBLAS_NUM_THREADS=1 python3 -B -W error - "$cli" "$out/static" <<'PY'
"""Exploratory static controls, float64 reference and affine comparison."""
from hashlib import sha256
import json
from pathlib import Path
import sys, tarfile, tempfile, time
import numpy as np

from fine_experiment import DOCS, SEEDS, Tiles, audit, reference
from million import packed, dataset, mse
from neural_scaling_experiment import affine_baseline
from plastic_s4 import indices, matrix, verify
from precision import promote, save_master, load_master
from scaled_neural import Q, canonical, load_checkpoint, save_checkpoint


def conventional(initial, rows):
    # Same weights, velocity and block learning-rate convention, no subsequent quantization.
    ix,iy,ib,io,bias = indices(initial.layout)
    w,v = matrix(initial).astype(np.float64).transpose(1,0,2)/Q
    x,y,t = np.array([(*r.features,r.targets[0]) for r in rows]).T/Q
    history = []
    for step in range(9):
        h = np.maximum(0,w[:,None,ix]*x[None,:,None]+w[:,None,iy]*y[None,:,None]+w[:,None,ib])
        scores = (w[:,None,bias]+(h*w[:,None,io]).sum(axis=2)).mean(axis=0)
        error = scores-t
        history.append(float(np.mean(error[:16]**2)))
        if step == 8:
            break
        g = np.empty_like(w)
        delta = error[None,:16,None]*(h[:,:16]>0)*w[:,None,io]
        g[:,ix] = (delta*x[None,:16,None]).mean(axis=1)
        g[:,iy] = (delta*y[None,:16,None]).mean(axis=1)
        g[:,ib] = delta.mean(axis=1)
        g[:,io] = (h[:,:16]*error[None,:16,None]).mean(axis=1)
        g[:,bias] = error[:16].mean()
        v = .5*v+g
        w -= .25*v
    return dict(history=history, validation=float(np.mean(error[16:32]**2)),
                heldout=float(np.mean(error[32:64]**2)), extra=float(np.mean(error[64:]**2)))


def static_trial(initial, train, rows, fine, deadline):
    state = promote(initial) if fine else initial
    _,scores,err = vm.execute(state,train,deadline)
    history = [mse(scores,train)]
    for step in range(8):
        evaluation = train if step<7 else rows
        updated,scores,next_err = vm.execute(state,evaluation,deadline,train,err)
        if fine:
            audit(state,updated,train,err)
            expected = reference(initial,updated,evaluation)
        else:
            verify(state,train,updated)
            expected = verify(updated,evaluation)
        assert expected == scores
        state, err = updated,next_err
        history.append(mse(scores[:16],train))
    path = folder/f"{initial.seed}-static-{'q20' if fine else 'q12'}.bin"
    (save_master if fine else save_checkpoint)(path,state)
    assert (load_master if fine else load_checkpoint)(path,state) == state
    return dict(digest=sha256(path.read_bytes()).hexdigest(),history=history,
                heldout=mse(scores[32:64],rows[32:64]), validation=mse(scores[16:32],rows[16:32]),
                extra=mse(scores[64:],rows[64:]))


from fine_experiment import parent
folder=Path(sys.argv[2])
folder.mkdir(exist_ok=True)
records=json.loads((DOCS/'S4-DIRECTIONS.json').read_text())
with tempfile.TemporaryDirectory() as tmp, tarfile.open(DOCS/'direction-small.tar.xz') as archive:
    vm=Tiles(Path(sys.argv[1]),Path(tmp),2,4)
    for seed in SEEDS:
        t=time.monotonic()
        train,valid,hold=dataset(seed)
        train=train[:16]
        rows=train+valid+hold+dataset(449)[0]
        template=packed(seed,16,(train,valid,hold))
        raw=archive.extractfile(f'{seed}-static.bin').read()
        arm=next(r for r in records['small'] if r['seed']==seed)['arms']['static']
        assert sha256(raw).hexdigest()==arm['digest']
        path=Path(tmp)/'static.bin'
        path.write_bytes(raw)
        initial=load_checkpoint(path,template)
        assert initial.epoch==8
        controls=dict(q12=static_trial(initial,train,rows,False,t+300),
                      q20=static_trial(initial,train,rows,True,t+300),
                      static_float=conventional(initial,rows),
                      ranked_float=conventional(parent(seed,Path(tmp)),rows),
                      affine=affine_baseline(train,hold))
        print(canonical(dict(seed=seed,wall_s=time.monotonic()-t,**controls)).decode(),flush=True)
PY
```

</details>
