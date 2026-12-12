# Governed structural change at S4

## Registration

Start from 7e6dbeeec98ef93d32e27b187392b956a77705c8 and its published
seed 331 radial epoch-four checkpoint. Keep experiential learning paused.
Manually add one two-input rectifier per block via three M6 edits.
Set the new x weight to 0.5 with all other new slots zero. Require all
3,969,350 weight and momentum pairs to survive by identity. Require exact
validation (16) and held-out (32) predictions under the existing M6
governor, a byte-identical checkpoint after immediate pruning and refusal
of a +2 readout bias assignment. Test the gate again after training.
Report either decision on the learned structure without altering the gate.

Continue both the unchanged and the expanded network for one native Q12
step with the same 16 examples, rate 1/4 and half momentum. Require an
updated new edge, exact replay of weights and velocities by a separate
integer oracle and expanded checkpoint recovery. Report training,
validation and held-out error even on regression. No quality advantage
required. Keep identities, selection splits and topology distinct.
This is a capacity test using one previously inspected seed. No automatic
proposal generation, adaptation claim or promotion to a deployment.

Limit the local comparison to 1,800 seconds with eight workers, a
60-second guest deadline, 512 MiB peak host and 256 MiB peak individual
child RSS. Use smaller generic-VM comparisons and negative controls in CI.

## Results

The registered manual growth and recovery test passed. The static model
had slightly lower held-out error. [Inspect the decisions](S4-PLASTICITY.html)
or download the [raw measurements](S4-PLASTICITY.json) and
[expanded checkpoint](s4-expanded-5.bin.xz).

| Architecture | Training MSE | Validation MSE | Held-out MSE |
|---|---:|---:|---:|
| Original at update 4 | 0.03137085 | 0.03704288 | 0.03024967 |
| Static at update 5 | 0.01802600 | 0.02081200 | 0.01964933 |
| Expanded at update 5 | 0.01798870 | 0.02073483 | 0.01966741 |

Adding 10,310 hidden units brought the network to 1,010,380 neurons,
3,000,210 learned edges, 10,310 fixed reduction links and 4,010,590
parameters. M6 accepted growth and immediate reversal with zero mismatches.
Reversal reproduced the exact original checkpoint. M6 refused a damaging
bias assignment on all 48 probes. After the fifth update, removing the
added structure changed 11 of 16 validation predictions and 14 of 32
held-out predictions, so M6 refused it. This is a preservation rule.
It can reject pruning even when the static architecture scores better.

Every original parameter and optimizer pair survived growth. After
training, all 3,969,350 retained pairs still matched the static model.
Zero initial outgoing weights prevented the new units from propagating
feedback into their input parameters on this first update. All 10,310
new outgoing weights changed. The expanded model's held-out MSE exceeded
the static model's by 0.092%. These one-seed results support reversible
editing and continued training. They do not demonstrate autonomous
adaptation or a general benefit from growth.

The comparison took 362.89 seconds, with 1,082.86 child CPU seconds,
287,544 KiB peak host RSS and 236,920 KiB peak individual child RSS.
These process peaks are not aggregate memory. The 32,085,042-byte
uncompressed checkpoint has SHA-256
`dbbab93ceca5dac33e6a302a16519ed07ab2eb8a03c6e00c32562c5360f038d6`.
The [staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49017527593)
and [main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49017764564)
workflows passed on the implementation commit.

On 160 additional examples, mean squared error was 0.02482896 expanded
and 0.02487496 static. The expanded model changed 65 predictions and
had lower error in four of the five groups. This small exploratory
difference runs opposite to the held-out result. Each added unit had
the same input weights, bias and shared error. All new readout weights
became −13/4096. Thus 10,310 stored additions learned a repeated feature.
The cold Aether run matched the oracle on all 32 examples from seed 383.

## What changed

The [registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/efe4195e671fc6c1d4897d77f5bd14dc25456450)
predates the [implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/0bf67e3444403214ce59e0e0654784b1cd20336e).
The original packed kernel assumed 96 hidden units and identical hidden
and output edge order. M6 inserts the proposed neuron ahead of the original
features and adds its output edge at the end. The host now compiles an
offset for each hidden unit from the source identity of its readout edge.
The Aether kernel derives row lengths and momentum offsets from the frame.
Both passes use the same routing table. The checkpoint format is unchanged.

This optimization supports a variable-width rectified layer over x and y
with unshared parameters and one linear output. Each block uses the same
layout. Unsupported layouts stay on the generic execution path and are
rejected by the specialized runner. The CI check compares both 95 and 97
hidden units to the generic VM for two steps and rejects duplicated
readout sources and shared parameter slots. The unmodified 96-unit case
must still reproduce the earlier reference digest.

The manual proposal adds one rectifier with two incoming weights and a
bias and connects it to the output with a zero weight. Old and new slots
are matched by parameter identity within each numbered block. The trusted
M6 scorers use an independent NumPy Q12 implementation that walks from
the output edges to the hidden nodes, independently of the Aether offset
table. Publication here means acceptance by the in-memory M6 controller.
Only exact agreement on both splits permits it. The damage control assigns
the output bias to +2. All gate counts describe differences from the
proposal's parent on finite probes, not errors against the task labels.

Native Aether computes forward passes, reductions, gradients, momentum
and updates for the static and expanded models. Every block prediction
is checked by the scalar graph oracle. NumPy independently checks each
updated parameter, momentum value and final mean prediction. The array
checks are separate from execution. The reference suite passed 98 tests
in a clean source archive. The new CI checks use small graphs. The full
mutation and independent numerical checks ran locally.

## Reproduction

Build Aether revision `a8ce09e46d1bcfec0347fb5538ee69edb408bc80` as in
[the workflow](../.github/workflows/independent.yml). The local audit used
NumPy 2.3.5. These commands assume Bash at the repository root with the
original archived checkpoint intact.

```bash
set -euo pipefail
export PYTHONPATH=reference:experiments:experiments/independent
cli=../aether-m7-upstream/target/release/aether
dir=$(mktemp -d)
python3 -B -W error experiments/independent/check_tiles.py --cli "$cli"
python3 -B -W error experiments/independent/plastic_s4.py --cli "$cli" \
  --directory "$dir" | tee "$dir/decision.json"
sha256sum "$dir/rollback.bin" "$dir/expanded.bin"
```

## Supplemental cold evaluation

This exploratory check uses five new groups of 32 examples each, outside
the selection and registration criteria. The groups share the same trained
model. The independent evaluator reconstructs the unchanged architecture's
fifth update directly from epoch four and checks all retained slots before
comparing scores. The grown checkpoint runs natively on the first group
with a different worker count and tile size. All five groups are evaluated
by the independent oracle. Predictions and targets in the raw records use
signed Q12 units.

To reproduce the independent cold evaluation, run the following in the
same shell. The compressed model is included in this repository. The
original graph supplies the identity mapping used to restore it.

```bash
digest=$(python3 -c "import json; print(json.load(open('docs/S4-PLASTICITY.json'))['large']['checkpoint_sha256'])")
python3 -B -W error - "$cli" docs/s4-expanded-5.bin.xz "$digest" <<'PY'
"""Read the archived model in a new process. Compare fresh rows to an audited static control."""
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys
import tempfile
import time
import numpy as np

from audit_million import predict, update
from million import Tiles, packed
from neural_plasticity import mutate
from neural_scaling_experiment import dataset, mse
from plastic_s4 import GROW, SOURCE, matrix, verify
from scaled_neural import canonical, load_checkpoint

root = Path('docs')
train, valid, hold = dataset(331)
train = train[:16]
seen = {r.features for r in train+valid+hold}
start = time.monotonic()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'state.bin'
    path.write_bytes(lzma.decompress((root/'s4-10310-4.bin.xz').read_bytes()))
    if sha256(path.read_bytes()).hexdigest() != SOURCE:
        raise ValueError('parent digest')
    parent = load_checkpoint(path, packed(331, 10310, (train, valid, hold)))
    template = mutate(parent, GROW)
    path.write_bytes(lzma.decompress(Path(sys.argv[2]).read_bytes()))
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != sys.argv[3]:
        raise ValueError('grown digest')
    state = load_checkpoint(path, template)
    del template
    if state.epoch != 5:
        raise ValueError('unexpected cursor')
    # Reproduce the control from the original weights without accessing a rejected candidate.
    static = matrix(parent).copy()
    x = np.array([r.features for r in train], dtype=np.int64)
    update(static, x, predict(static, x)-np.array([r.targets[0] for r in train]))
    keys = state.layout.compile().parameters
    keep = [keys.index(k) for k in parent.layout.compile().parameters]
    cells = matrix(state)
    for offset in range(0, len(static), 64):
        if not np.array_equal(static[offset:offset+64],cells[offset:offset+64][:,:,keep]):
            raise AssertionError('static control differs')
    extra = {k: np.unique(cells[:,0,keys.index(k)]).tolist()
             for k in ('extra.x','extra.y','extra.bias','extra.out')}
    vm = Tiles(Path(sys.argv[1]), Path(tmp), 4, 6)
    results = []
    for seed in (383,389,397,401,409):
        rows = dataset(seed)[0]
        if any(r.features in seen for r in rows):
            raise ValueError('sample overlap')
        seen.update(r.features for r in rows)
        target = np.array([r.features for r in rows], dtype=np.int64)
        baseline = predict(static,target).tolist()
        expanded = verify(state, rows)
        if seed == 383:
            _, actual, _ = vm.execute(state, rows, start+600)
            if actual != expanded:
                raise AssertionError('cold inference')
        results.append(dict(seed=seed, static=mse(baseline,rows), expanded=mse(expanded,rows),
                            different=sum(a!=b for a,b in zip(baseline,expanded)),
                            raw_static=baseline, raw_expanded=expanded,
                            labels=[row.targets[0] for row in rows]))
    print(canonical(dict(sha256=digest, extra_q12=extra, results=results,
                         native_seed=383,wall_s=time.monotonic()-start)).decode())
PY
```

## Smaller control

A separate 17-block check on the same seed produced the same final
checkpoint digest in both the initial development run and a clean archive.
All 17 new output weights changed. Growth and immediate rollback passed.
The damaged output failed on all 48 probes. Removing the learned structure
failed on 11 validation and 14 held-out probes. Training and validation
errors fell slightly relative to the static model, while held-out MSE
rose from 0.01925064 to 0.01926794.

```bash
python3 -B -W error - "$cli" <<'PY'
"""Supplemental 17-block M6 fixture used to check the full controller before S4."""
from pathlib import Path
import sys
import tempfile
import time
from plastic_s4 import compare
from million import dataset, packed, Tiles, trial
from scaled_neural import canonical, load_checkpoint
train,valid,hold = dataset(331)
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    vm = Tiles(Path(sys.argv[1]), folder, 2, 5)
    trial(vm, folder, 17)
    parent = load_checkpoint(folder/'s4-17-4.bin', packed(331,17,(train[:16],valid,hold)))
    print(canonical(compare(vm,parent,folder,time.monotonic()+120)).decode())
PY
```
