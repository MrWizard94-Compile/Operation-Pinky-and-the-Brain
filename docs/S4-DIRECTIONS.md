# Directional growth under M6

## Registration

Continue from 753135fa4669632f58a7d08d12dfedd839728d10. Keep experiential
learning suspended. The previous proposal duplicated one feature in every
block. Compare one added two-input rectifier per block, zero bias and output
weight, input radius 0.5, no change in old weights or velocities. Use the
same common residual, Q12 rate 1/4 and half momentum throughout.

* Uniform uses direction 0 (+x) throughout.
* Diverse cycles through eight equally spaced directions.
* Ranked cycles through the top eight of 16 equally spaced candidates
  by absolute initial output gradient using training residuals only.
  Break ties by lower index.
* Shuffled ranks with the same residuals randomly permuted using the
  trial seed. The actual training labels stay intact.
* Static continues the unchanged model.

Score the candidate pool once per parent for both ranked controls and
reuse it. Count selection separately. Growth hosts may order candidate
scores but Aether must calculate gradients and train the models. Require
M6 exact acceptance on validation and held-out predictions, exact
rollback, preservation of old parameter and optimizer identities and
numerical agreement with an independent oracle. Require more than one
learned outgoing value in the ranked arm and exact final checkpoint
recovery. Proposal selection is a bounded heuristic. No autonomous
improvement claim.

Use radial 16-block parents on seeds 419, 421, 431, 433, 439 and 443 with
the first 16 training examples, 16 validation and 32 held-out. Train four
updates before growth and four after, with identical data and update
budgets for all arms. Report every result. Primary comparison is ranked
minus uniform held-out MSE at eight updates. Call it a preliminary benefit
only if the median difference is negative and ranked wins at least five
of six. Report diverse, shuffled and static comparisons separately.
A shared additional 32 examples from seed 449 are exploratory only.

At 10,310 blocks use the archived seed 331 epoch-four parent. Run ranked
growth and one update against the published identical-budget uniform and
static controls. Require all retained pairs to match the archived uniform
continuation and report the new output distribution. This single case is
a scale check independent of the six-seed quality decision. Use eight or
fewer workers, 60 seconds per guest, 300 seconds per smaller seed, 1,200
seconds for S4, 512 MiB peak host and 256 MiB peak individual child.
Preserve failed trials and negative results. Do not tune on probe results.

## Results

The [registered comparison](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/9f3d570a23cc5e605ec8596f1786af72b178ac58)
met its preliminary threshold. The ranked model had lower held-out mean
squared error than uniform growth on all six small trials. The gains were
small. Shuffling residuals before choosing directions beat the true ranking
on three trials, so the ranking signal itself remains unproven.

[Open the offline inspector](S4-DIRECTIONS.html) · [Raw measurements](S4-DIRECTIONS.json) ·
[Small checkpoints including the pruned model](direction-small.tar.xz) ·
[S4 update 5](s4-ranked-5.bin.xz) · [S4 update 6](s4-ranked-6.bin.xz)

### Small trials

Each seed sets both the initial weights and sampled examples for a single
nonlinear regression task. Each of 16 blocks starts with 96 rectifiers and
one linear readout. Growth takes the model from 1,552 to 1,568 neurons,
4,608 to 4,656 parameterized edges and 6,160 to 6,224 parameters. All arms
use the same 16 training examples within a seed. Validation and held-out
examples are used for the M6 preservation gate and reporting only. Every
growth and immediate reversal passed with zero mismatches.

| Seed | Static | Uniform | Diverse | Ranked | Shuffled |
|---|---:|---:|---:|---:|---:|
| 419 | 0.04026434 | 0.04005582 | 0.03994134 | 0.03990776 | 0.03967426 |
| 421 | 0.06129268 | 0.06099882 | 0.06108434 | 0.06089685 | 0.06133774 |
| 431 | 0.05797411 | 0.05805699 | 0.05790478 | 0.05795879 | 0.05791522 |
| 433 | 0.10107348 | 0.10081666 | 0.10015445 | 0.09937474 | 0.09947125 |
| 439 | 0.02267189 | 0.02246315 | 0.02244266 | 0.02233072 | 0.02219940 |
| 443 | 0.09250436 | 0.09280011 | 0.09236434 | 0.09232548 | 0.09260998 |

| Control | Ranked wins on held-out set | Median paired MSE difference | Wins on shared extra set |
|---|---:|---:|---:|
| Uniform | 6/6 | −0.00014025 | 6/6 |
| Static | 6/6 | −0.00034888 | 6/6 |
| Diverse | 5/6 | −0.00007540 | 5/6 |
| Shuffled | 3/6 | −0.00002647 | 3/6 |

Negative differences favor ranking. The extra set uses the same 32
examples for every seed. It adds no independent training trials. The
ranked and shuffled rules selected between two and seven directions in
common. All ranked runs learned eight distinct readout weights.

The six trials took 58.68 seconds combined. Scoring both pools took
14–35 ms per seed. Update counts are matched. The static model uses fewer
parameters and fixed schedules can skip selection, so total compute varies.
A clean archive rerun reproduced all 30 checkpoint files byte for byte.
Separate cold Aether inference with four workers and six blocks per tile
reproduced every extra-set score on the small checkpoints.

### One million neurons

| Model at update 5 | Training | Validation | Held out | Exploratory 160 |
|---|---:|---:|---:|---:|
| Static | 0.01802600 | 0.02081200 | 0.01964933 | 0.02487496 |
| Uniform | 0.01798870 | 0.02073483 | 0.01966741 | 0.02482896 |
| Ranked | 0.01795871 | 0.02074623 | 0.01963561 | 0.02480991 |

The [earlier comparison](S4-PLASTICITY.md) supplies both controls from the
identical epoch-four checkpoint. Ranked growth reduced held-out MSE by
about 0.07% relative to static. Uniform growth had lower validation error.
On five previously examined groups of 32 examples, ranked beat uniform
in three groups and static in all five. Cold Aether inference matched
independent evaluation on seed 383. The remaining four groups used only
the independent verifier. This one seed cannot establish a scaling advantage.

There are 10,310 blocks with 97 ReLUs and one linear readout each,
1,010,380 neurons in total. Two inputs feed each block. A fixed mean
reduction connects 10,310 outputs. Its links are separate from 3,000,210
trainable edges and 1,010,380 biases. Every block executed in the forward
and training passes. All 3,969,350 original weight and velocity pairs
matched uniform growth after the update. The new readout weights were
nonzero in all blocks. Their eight Q12 values ranged from −29 to 12.
The input weights and biases of the new features initially received zero
gradient because their readout weights started at zero. Within each group,
the new units remain identical despite independent storage.

The registered scale check took 192.01 seconds including scoring (14.8 ms),
M6 checks, native execution and verification. Child CPU time was 541.77 s.
Peak host RSS was 254,828 KiB and peak individual child RSS was 205,440 KiB.
These are separate process high-water marks. Simultaneous runs and other
load affect timing. No multicore speedup is inferred. The 32,085,042-byte
checkpoint has uncompressed SHA-256
`7c7636a1cbf56635b79d348e68f589c427aaa08d1d8543092a382a9f9944d998`.

### Exploratory pruning and resumption

M6 refused removal after training in 24 of 25 growth trials. Removing the
new S4 neurons changed 13 of 16 validation and 20 of 32 held-out predictions.
Only the uniform model on seed 419 passed. Its extra readout weight was
1/4096 and its maximum added activation on the input domain was 0.5.
The Q12 product truncated to zero, even with nonzero optimizer momentum.

The pruned checkpoint shrank from 50,111 to 49,599 bytes and retained all
6,160 compatible weight and velocity pairs. Before further training, all
385 predictions matched across the training, validation, held-out and
extra sets plus a 17 by 17 input grid. After one more update, retained
pairs still matched but 179 predictions differed. Held-out MSE was
0.03233502 intact and 0.03252076 pruned. Both continued to learn.
**Exact current predictions do not guarantee equivalent future training.**
Keep the original checkpoint available when evaluating pruning.

### Exploratory S4 restart and precision audit

A separate process decompressed the ranked checkpoint and resumed training
with six workers and eight blocks per tile. Update 6 changed 2,656,860
weights including all 10,310 added output weights. Training MSE reached
0.01554052, validation 0.01626828 and held-out 0.01728238. All updated
weights and velocities matched the integer oracle. The new checkpoint
restored exactly. M6 refused removal with 15 validation and 27 held-out
mismatches. No static or uniform sixth update was run, so the reduction
in error cannot be attributed to growth.

None of the new input weights or biases moved. Using the actual Q12
activations and residuals, an exact rational calculation found nonzero
unrounded average gradients for all 24 group coordinates. The largest
magnitude was 0.806 of one Q12 unit. After integer products, batch sums
ranged from −9 to 8. Division by 16 toward zero erased every remaining
signal. The previous velocity was zero. This identifies a precision
limit in the new features. Wider accumulation alone would still lose
the fractional average if velocity and updates truncate at the same
points. No alternative optimizer was tested in this comparison.

The restart took 210.54 seconds with a 600-second execution deadline,
570.66 child CPU seconds, 220,772 KiB peak host RSS and 173,868 KiB peak
individual child RSS. The 32,085,042-byte epoch-six checkpoint has SHA-256
`966ed82167e31dd6940ae6ad80f978984f8cc10b26d3ab87cc076b7c208035be`.

## Implementation and reproduction

The [tested revision](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/18af424d27e628412e9d4850585e3176d0826e37)
uses the pinned Aether CLI at `a8ce09e46d1bcfec0347fb5538ee69edb408bc80`.
Aether computes signed candidate gradients from the parent training
residuals using 16 single-feature probes with zero initial readout.
The host orders the scores, applies the bounded M6 edits, coordinates
tiles, stores checkpoints and evaluates an independent NumPy integer
oracle. The oracle checks every updated weight and velocity. Aether
performs forward propagation, reduction and learning. The topology,
number of additions and candidate angles are fixed by design. This is a
bounded proposal heuristic. Learned architecture search remains open.

Each model stores the architecture, dataset identity, parameters,
optimizer and epoch. Different direction schedules share a layout, so
check the digest for the chosen arm before loading. The small archive
contains 30 final checkpoints and the successful pruning result.
Each S4 archive contains one XZ-compressed binary checkpoint.

The local clean checkout passed all 98 reference tests, variable-width
Aether parity and the new direction and mutation controls. The
[staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49018864634)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49019164339)
workflows exercise small fixtures. The full scale runs were local. An
initial 16-block development check on seed 331 passed before the recorded
runs and was excluded from the analysis. Node checked all 25 rule and seed
views. Browser layout testing was unavailable because the local Chromium
launcher lacked its executable.

Use the current repository root with the published archives, the pinned
release CLI and Python with NumPy (tested with Python 3.12.16 and NumPy
2.3.5). Use a new output directory. The supplemental scripts below run
after the registered trials. Only compare deterministic fields on replay.

```bash
set -eu
export PYTHONPATH=reference:experiments:experiments/independent
cli=../aether-m7-upstream/target/release/aether
out=$(mktemp -d)
python3 -B -W error experiments/independent/check_directions.py --cli "$cli"
python3 -B -W error experiments/independent/direction_experiment.py \
  --cli "$cli" --directory "$out" > "$out/small.jsonl"
python3 -B -W error experiments/independent/direction_experiment.py \
  --cli "$cli" --directory "$out" --large > "$out/large.jsonl"
```

<details>
<summary>Cold inference</summary>

```bash
python3 -B -W error - "$cli" "$out" "$out/small.jsonl" "$out/large.jsonl" <<'PY'
import json, sys, time, tempfile
from hashlib import sha256
from pathlib import Path
from directions import validate, propose
from governed_mutation import MutationCandidate
from million import Tiles, packed, dataset, mse
from plastic_s4 import verify
from scaled_neural import load_checkpoint

root = Path(sys.argv[2])
prior = json.loads(Path('docs/S4-PLASTICITY.json').read_text())['cold']['results']
start = time.monotonic()
with tempfile.TemporaryDirectory() as tmp:
    vm = Tiles(Path(sys.argv[1]),Path(tmp),4,6)
    for source in sys.argv[3:]:
        for line in Path(source).read_text().splitlines():
            r = json.loads(line)
            seed = r['seed']
            large = r['blocks'] == 10310
            train,valid,hold = dataset(seed)
            base = packed(seed,r['blocks'],(train[:16],valid,hold))
            seen = {row.features for row in train[:16]+valid+hold}
            for name, arm in r['arms'].items():
                if arm.get('archived'):
                    continue
                template = base
                if name != 'static':
                    change = MutationCandidate('restore',propose(tuple(arm['directions'])))
                    template = validate(change,base,base.layout.outputs).graph
                path = root/f'{seed}-{name}.bin'
                assert sha256(path.read_bytes()).hexdigest() == arm['digest']
                state = load_checkpoint(path,template)
                assert state.epoch == (5 if large else 8)
                tests = []
                for trial in prior if large else [dict(seed=449)]:
                    batch = dataset(trial['seed'])[0]
                    assert all(row.features not in seen for row in batch)
                    if large:
                        assert [row.targets[0] for row in batch] == trial['labels']
                    scores = verify(state,batch)
                    if not tests:
                        assert scores == vm.execute(state,batch,start+600)[1]
                    outcome = dict(seed=trial['seed'],native=not tests,mse=mse(scores,batch))
                    if large:
                        outcome.update(static=trial['static'],uniform=trial['expanded'],raw=scores)
                    else:
                        assert outcome['mse'] == arm['fresh']
                    tests.append(outcome)
                print(json.dumps(dict(seed=seed,arm=name,tests=tests,elapsed_s=time.monotonic()-start)),flush=True)
                del state,template
PY
```

</details>

<details>
<summary>Post-training removal and group inspection</summary>

```bash
python3 -B -W error - "$out" "$out/small.jsonl" "$out/large.jsonl" <<'PY'
"""Exploratory post-training M6 audit. Never publish a rejected edit."""
import json,sys
from pathlib import Path
from hashlib import sha256
from directions import propose, validate, PRUNE
from governed_mutation import MutationCandidate
from million import packed,dataset,mse
from plastic_s4 import verify,decide,matrix
from scaled_neural import load_checkpoint
for file in sys.argv[2:]:
    for row in Path(file).read_text().splitlines():
        record = json.loads(row)
        seed = record['seed']
        train,valid,hold = dataset(seed)
        base = packed(seed,record['blocks'],(train[:16],valid,hold))
        for name, arm in record['arms'].items():
            if 'directions' not in arm:
                continue
            path = Path(sys.argv[1])/f'{seed}-{name}.bin'
            assert sha256(path.read_bytes()).hexdigest() == arm['digest']
            proposal = MutationCandidate(name,propose(tuple(arm['directions'])))
            shape = validate(proposal,base,base.layout.outputs).graph
            state = load_checkpoint(path, shape)
            assert mse(verify(state,hold),hold) == arm['heldout']
            assert mse(verify(state,valid),valid) == arm['validation']
            slots = state.layout.compile().parameters
            table = matrix(state)
            summary = []
            for position, index in enumerate(arm['directions']):
                group = table[position::len(arm['directions'])]
                keys = [slots.index('extra.'+k) for k in ('x','y','bias','out')]
                values = group[0][:,keys]
                assert (group[:,:,keys] == values).all()
                summary.append(dict(index=index,blocks=len(group),weights=values[0].tolist(),
                                    momentum=values[1].tolist()))
            decisions = []
            decide(state,'prune-after-'+name,PRUNE,valid,hold,decisions)
            print(json.dumps(dict(seed=seed,arm=name,groups=summary,**decisions[0])),flush=True)
            del state,shape,group,table
PY
```

</details>

<details>
<summary>Resume both versions of seed 419</summary>

```bash
python3 -B -W error - "$cli" "$out" "$out/small.jsonl" <<'PY'
import json,sys,tempfile,time
from pathlib import Path
from hashlib import sha256
from directions import propose, validate, PRUNE
from governed_mutation import MutationCandidate
from million import packed,dataset,mse,Tiles
from plastic_s4 import verify,decide,preserve
from scaled_neural import load_checkpoint,save_checkpoint,Sample
train,valid,hold = dataset(419)
train = train[:16]
extra = dataset(449)[0]
base = packed(419,16,(train,valid,hold))
template = validate(MutationCandidate('uniform',propose((0,))),base,base.layout.outputs).graph
src = Path(sys.argv[2])/'419-uniform.bin'
assert sha256(src.read_bytes()).hexdigest() == json.loads(Path(sys.argv[3]).read_text().splitlines()[0])['arms']['uniform']['digest']
before = load_checkpoint(src,template)
log = []
after = decide(before,'check-prune',PRUNE,valid,hold,log)
assert after and preserve(after,before) == 6160
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'419-pruned.bin'
    save_checkpoint(path,after)
    restored = load_checkpoint(path,base)
    assert restored == after
    vm = Tiles(Path(sys.argv[1]),Path(tmp),2,4)
    deadline = time.monotonic()+120
    grid = tuple(Sample((x,y),(0,)) for x in range(-4096,4097,512)
                 for y in range(-4096,4097,512))
    rows = train+valid+hold+extra+grid
    handles = {}
    for name,model in [('intact',before),('pruned',restored)]:
        _,pred,errors = vm.execute(model,rows,deadline)
        assert verify(model,rows)==pred
        if handles:
            assert pred == prev
        prev = pred
        learned,scores,_ = vm.execute(model,rows,deadline,train,errors[:16])
        assert verify(model,train,learned)==pred[:16] and verify(learned,rows)==scores
        handles[name]=dict(train=mse(scores[:16],train),validation=mse(scores[16:32],valid),
                           heldout=mse(scores[32:64],hold),fresh=mse(scores[64:96],extra))
        if name=='intact':
            intact = learned
            original = scores
        else:
            assert preserve(learned,intact) == 6160
    print(json.dumps(dict(accepted=log,arms=handles,preserved=6160,identical_before=len(rows),
                          different_after=sum(a!=b for a,b in zip(original,scores)),
                          pruned_bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())))
    (Path(sys.argv[2])/path.name).write_bytes(path.read_bytes())
PY
```

</details>

<details>
<summary>Resume the S4 checkpoint</summary>

```bash
python3 -B -W error - "$cli" "$out/large.jsonl" "$out" <<'PY'
"""Exploratory optimizer continuation from the ranked archive. One additional update."""
import json,sys,time,tempfile,resource
from bounded import read_xz
from hashlib import sha256
from pathlib import Path
import numpy as np
from directions import propose, validate, PRUNE
from governed_mutation import MutationCandidate
from million import packed,dataset,mse,Tiles,utilization
from plastic_s4 import verify,decide,matrix
from scaled_neural import load_checkpoint,save_checkpoint
start=time.monotonic()
usage=resource.getrusage(resource.RUSAGE_CHILDREN)
train,valid,hold = dataset(331)
train=train[:16]
base=packed(331,10310,(train,valid,hold))
record=json.loads(Path(sys.argv[2]).read_text())['arms']['ranked']
proposal=MutationCandidate('ranked',propose(tuple(record['directions'])))
shape=validate(proposal,base,base.layout.outputs).graph
del base
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    path=folder/'restart.bin'
    path.write_bytes(read_xz(Path('docs/s4-ranked-5.bin.xz')))
    assert sha256(path.read_bytes()).hexdigest()==record['digest']
    model=load_checkpoint(path,shape)
    del shape
    assert model.epoch==5
    vm=Tiles(Path(sys.argv[1]),folder,6,8)
    _,pred,errors=vm.execute(model,train,start+600)
    del _
    assert mse(pred,train)==record['train']
    rows=train+valid+hold
    after,scores,_=vm.execute(model,rows,start+600,train,errors)
    assert verify(model,train,after)==pred and verify(after,rows)==scores
    assert after.epoch==6
    slots=model.layout.compile().parameters
    delta=matrix(model)[:,0]!=matrix(after)[:,0]
    changed={k:int(delta[:,slots.index('extra.'+k)].sum()) for k in ('x','y','bias','out')}
    path=Path(sys.argv[3])/'331-ranked-6.bin'
    save_checkpoint(path,after)
    assert load_checkpoint(path,model)==after
    log=[]
    decide(after,'prune-after-six',PRUNE,valid,hold,log)
    print(json.dumps(dict(epoch=after.epoch,changed=changed,updated_weights=int(delta.sum()),
        train=mse(scores[:16],train),validation=mse(scores[16:32],valid),heldout=mse(scores[32:],hold),
        sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,decisions=log,
        **utilization(usage,time.monotonic()-start))))
PY
```

</details>

<details>
<summary>Audit update 6 from the two published S4 archives</summary>

```bash
python3 -B -W error -  <<'PY'
"""Compare the registered Q12 backward rule with an unrounded diagnostic in Q12 units."""
from fractions import Fraction
from pathlib import Path
import json,tempfile
from bounded import read_xz
from hashlib import sha256
from million import dataset,packed
from plastic_s4 import verify,matrix
from directions import propose,validate
from governed_mutation import MutationCandidate
from scaled_neural import load_checkpoint,Q
from scaling_oracle import quantized,trunc
data=json.loads(Path('docs/S4-DIRECTIONS.json').read_text())
record=data['large']['arms']['ranked']
train,v,h=dataset(331)
train=train[:16]
base=packed(331,10310,(train,v,h))
plan=tuple(record['directions'])
layout=validate(MutationCandidate('ranked',propose(plan)),base,base.layout.outputs).graph
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'state.bin'
    def load(step,expected):
        path.write_bytes(read_xz(Path(f'docs/s4-ranked-{step}.bin.xz')))
        assert sha256(path.read_bytes()).hexdigest()==expected
        return load_checkpoint(path,layout)
    before=load(5,record['digest'])
    after=load(6,data['large_continuation']['sha256'])
    assert before.epoch == 5 and after.epoch == 6
    pred=verify(before,train)
    keys=[layout.layout.compile().parameters.index('extra.'+k) for k in ('x','y','bias','out')]
    out=[]
    for i,angle in enumerate(plan):
        wx,wy,b,w=map(int,matrix(before)[i,0,keys])
        assert not any(matrix(before)[i,1,keys[:3]])
        raw=[Fraction(0)]*3
        total=[0]*3
        for row,p in zip(train,pred):
            x,y=row.features
            e=p-row.targets[0]
            if quantized(wx,x)+quantized(wy,y)+b>0:
                for j,f in enumerate((x,y,Q)):
                    raw[j]+=Fraction(e*w*f,Q*Q*16)
                    total[j]+=quantized(quantized(e,w),f)
        velocity=[trunc(t,16) for t in total]
        assert (matrix(after)[i::8,1,keys[:3]]==velocity).all()
        out.append(dict(index=angle,unrounded_mean=list(map(float,raw)),q12_sum=total,velocity=velocity))
    print(json.dumps(out))
PY
```

</details>
