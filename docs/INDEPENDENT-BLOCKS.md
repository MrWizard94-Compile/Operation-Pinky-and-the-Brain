# Scaling independently trained blocks

## Registration

Continue from fc4174b85c78b55e6315312190c64c0585eeaa86. Keep experiential
learning paused. Test a mean of 1, 16 and 128 independently parameterized
96-ReLU blocks with one linear output each. All blocks train on one common
squared residual. Multiply the learning rate on the mean gradient by block
count to compensate for the mean derivative. Implement the reduction,
residual transport, gradients, momentum and updates in pinned Aether.

Use the established nonlinear regression fixture with fresh seeds 307, 311
and 313. Each width starts with the same prefix of random directions and
zero readout. Use batches of 32, eight updates with half momentum and local
step 1/4, validation 16, held-out 32, no tuning. Compare the single block and
affine fit. Require 20% improvement from initialization per seed, changes
in hidden and output slots, exact checkpoint restoration halfway and at the
end, and exact independent checks of predictions and updates. Report
activation and parameter counts separately. Use up to eight workers, 60 s
per process, 240 s per training trial and 256 MiB peak child RSS. Retain
misses. Treat a width benefit as exploratory.

Test one manual M6 expansion across 128 blocks on seed 307. Verify exact
validation and held-out predictions, preservation of compatible optimizer
state, reversal by pruning before further training, rejection of a damaged
readout and a matched continuation against the static parent. Use a separate
240 s budget. Keep automatic mutation and autonomous improvement unclaimed.

## Results

All nine registered runs passed the learning, checkpoint and resource checks.
Increasing the trainable slots by 128× reduced held-out mean squared error
on two of three seeds. The smallest model was slightly better on seed 313.
On seed 311 the affine fit beat all three widths. The larger networks also
used more compute, so these comparisons do not establish better efficiency.

[Preregistration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/d78d55aba333a04c324f60dead2cdaeedf5294a6) ·
[Implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/b2c801df9e35bc5747b242ad5b174d4de1462b3c) ·
[Raw data](INDEPENDENT-RESULTS.json) · [Nine checkpoints](independent-checkpoints.zip)

Each block has 96 hidden rectifiers, one linear neuron, 288 edges and
97 biases. Each pair of block index and local slot ID owns an independent
weight and momentum lane. The final mean is a fixed reduction. Its inputs
are counted separately. The 128 output biases have redundant effects on
the mean, so slot counts do not measure functional degrees of freedom.

| Blocks | Neurons | Edges | Trainable slots | Final checkpoint bytes |
|---:|---:|---:|---:|---:|
| 1 | 97 | 288 | 385 | 3,398 |
| 16 | 1,552 | 4,608 | 6,160 | 49,599 |
| 128 | 12,416 | 36,864 | 49,280 | 394,560 |

The hidden weights vary independently across blocks. Per-example predictions
are reduced in signed Q12 with truncation toward zero. If pᵢ is a partial
prediction and m is their mean, the local target is pᵢ − (m − y). Every
local gradient sees the common error m − y. The local step compensates for
the reciprocal block count in the mean derivative. As in the scalar kernel,
fixed-point backpropagation uses the underlying continuous derivative with
quantized operations. The per-block bias gradients coincide.

Aether computes means and targets in reduce.ae and all neural operations
in scaled_neural.ae. Python dispatches bounded CPU work, serializes state
and validates each block's predictions, weights and momentum against a
graph evaluator. The verifier checks the signed mean and residual identity.
No validation or test target is supplied to a training update. After step
four the runner reloads the checkpoint and regenerates the next residuals.
At epoch eight a separate process reloads all models, rejects incorrect
dataset identities and altered bytes, and reproduces every held-out MSE.

### Error and cost

The fresh set is an additional diagnostic using the first 48 examples from
seed 317. No feature pair overlaps the original train, validation or test
splits. The target function is unchanged. The linear baseline has an
intercept and uses exactly the training data. Changed counts compare
final versus initial parameters. Seconds include verification and I/O.

| Blocks | Seed | Held-out | Affine | Fresh | Fresh affine | Validation | Changed | Seconds |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 307 | 0.048316 | 0.058615 | 0.040001 | 0.046009 | 0.014128 | 286 | 1.39 |
| 1 | 311 | 0.042371 | 0.031652 | 0.101563 | 0.036197 | 0.104787 | 290 | 1.42 |
| 1 | 313 | 0.022382 | 0.041948 | 0.020678 | 0.035395 | 0.022785 | 313 | 1.39 |
| 16 | 307 | 0.043094 | 0.058615 | 0.033257 | 0.046009 | 0.009320 | 4586 | 5.70 |
| 16 | 311 | 0.044068 | 0.031652 | 0.087479 | 0.036197 | 0.099404 | 4646 | 5.57 |
| 16 | 313 | 0.021779 | 0.041948 | 0.019720 | 0.035395 | 0.024855 | 4801 | 5.67 |
| 128 | 307 | 0.042623 | 0.058615 | 0.032747 | 0.046009 | 0.009235 | 36679 | 43.10 |
| 128 | 311 | 0.040955 | 0.031652 | 0.083052 | 0.036197 | 0.093543 | 37019 | 60.72 |
| 128 | 313 | 0.022548 | 0.041948 | 0.021710 | 0.035395 | 0.027927 | 38537 | 56.70 |

Some trials overlapped with independent checks. Host and child RSS values
in the log are Linux lifetime high-water marks per process, excluding
concurrent totals. Four-worker clean replays through 16 blocks matched all
six eight-worker midpoint and final hashes and all recorded losses. The
existing 98 host regression tests passed on the clean candidate.

### Manual structural changes

The seed-307 governor added one rectifier, one input edge and one readout
edge per block, with a new bias and the readout edge initialized to zero.
It preserved all 49,280 compatible weight and momentum pairs. Removing the
new edges and neurons before further training recovered the parent exactly.
An output bias of 2 failed all 16 validation and 32 held-out cases, and
the governor denied publication.

After one additional update, all 128 new output weights changed. The grown
model and unchanged model both scored 0.0347004086 on the held-out split.
The governor also allowed pruning after training because predictions
matched on both finite sets. This leaves the behavior outside those sets
unverified. The 16-block check likewise found no measurable improvement.
No autonomous adaptation is claimed.

### Reproduce the registered runs

Use Aether a8ce09e46d1bcfec0347fb5538ee69edb408bc80 with Rust 1.88.0.
Run in the repository root. The archive can also be extracted into an empty
checkpoint directory to run verification and mutation without retraining.

```bash
(cd ../aether-m7-upstream && cargo +1.88.0 build --release --locked -p aether-cli)
cli=../aether-m7-upstream/target/release/aether
export PYTHONPATH=reference:experiments
python3 -B -W error experiments/independent/train.py --cli "$cli" --max-blocks 128 --checkpoint-dir ../independent-state
python3 -B -W error experiments/independent/verify.py --cli "$cli" --max-blocks 128 --checkpoint-dir ../independent-state
python3 -B -W error experiments/independent/plasticity.py --cli "$cli" --blocks 128 --checkpoint ../independent-state/mean-128-307.bin
```

### Exploratory extension beyond 100,000 neurons

A separate run used seed 331, the first 16 training rows, four updates and
a 240-second budget per trial. The model with 1,031 blocks had 100,007
neurons, 296,928 learned edges, 1,031 fixed reduction inputs and 396,935
trainable slots. It changed 276,133 slots. The 3,175,801-byte checkpoint
round-tripped at the final epoch. Midpoint restoration also reproduced
training predictions. Wall time was 131.44 seconds, including verification.
Peak host RSS was 131,088 KiB and peak child RSS was 117,136 KiB.

Held-out MSE fell from 0.360025 to 0.101349. The matched single block
reached 0.084451 and the affine fit reached 0.032442. The wide model
underperformed both controls. The smaller training set and shorter budget
preclude comparing this result directly with the nine registered trials.
These temporary checkpoints were validated in process. Only their hashes
and the measurements are retained for the exploratory comparison.

Save the following driver outside the checkout and run with
`PYTHONPATH=reference:experiments:experiments/independent python3 -B -W error ../wide-independent.py`
from the repository root, using the same sibling Aether checkout.

```python
"""Exploratory 100k trial and small control. Separate four-step budget."""
import resource
import tempfile
import time
from pathlib import Path
from train import (Engine, initial, dataset, mse, affine_baseline, canonical, sha256,
                   save_checkpoint, load_checkpoint, utilization)

with tempfile.TemporaryDirectory() as tmp:
    engine = Engine(Path('../aether-m7-upstream/target/release/aether'), Path(tmp), 8)
    train, val, test = dataset(331)
    train = train[:16]
    for count in (1, 1031):
        start = time.monotonic()
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        deadline = start+240
        parent = state = initial(331, count, (train,val,test))
        scores, targets = engine.infer(parent, train, deadline)
        losses = [mse(scores, train)]
        for epoch in range(1,5):
            rows = train if epoch < 4 else train+val+test
            state,(scores,targets) = engine.step(state, train, targets, rows, deadline)
            losses.append(mse(scores[:16], train))
            if epoch in (2,4):
                path = Path(tmp)/'trial.bin'
                save_checkpoint(path,state)
                restored = load_checkpoint(path,parent)
                if restored != state:
                    raise AssertionError('state recovery')
                state = restored
                if epoch == 2:
                    after,targets = engine.infer(state,train,deadline)
                    if after != scores:
                        raise AssertionError('midpoint recovery')
            print(count,epoch,losses[-1],time.monotonic()-start,file=__import__('sys').stderr,flush=True)
        changed = sum(a!=b for x,y in zip(parent.banks,state.banks) for a,b in zip(x.weights,y.weights))
        stats = utilization(usage,time.monotonic()-start)
        print(canonical(dict(blocks=count, neurons=97*count, parameters=385*count, changed=changed,
            connections=288*count, reduction_inputs=count, batch=16, seed=331, epochs=4,
            training=losses,initial_heldout=mse((0,)*32,test),validation=mse(scores[16:32],val),
            final_heldout=mse(scores[32:],test),affine=affine_baseline(train,test),
            checkpoint_bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),
            resource_pass=stats["wall_s"]<=240 and stats["peak_child_rss_kib"]<=262144,**stats)).decode(),flush=True)
```

The [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/b2c801df9e35bc5747b242ad5b174d4de1462b3c) passed the independent block workflow on [staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48990826134) and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48990987486).
