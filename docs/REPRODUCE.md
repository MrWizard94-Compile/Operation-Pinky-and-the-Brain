# Reproduce the CPU experiments

For the later matched graph, precision and stability trials, use the
[three reproduction commands](EXCHANGE.md#limits-and-reproduction)
with the same Aether checkout and CPU environment.

## Small public check

Use a checkout containing this document, on Linux with Python 3.11+
including SQLite and LZMA. No packages or network access are needed
after checkout. From the project root run

```sh
python3 -B -W error -m experiments
```

The command verifies the archived bytes of three 16-block models, checks
the hash of all 64 predictions per model and recomputes the 32 original
held-out scores. Expect 0.00943763, 0.09244478 and 0.11414857. The S4
figures printed alongside them come from [stored measurements](PAGED-S4.json).
The last line exercises actual SQLite recall and Horn closure. Expect
9,216 correct joined answers and 7,488 for a single conjunction.

Open [FRESH.html](FRESH.html) from disk for the test points, predictions
and scores. The [paged inspector](PAGED-S4.html) shows the earlier
training curves. Neither viewer needs a server.

## Replay all six S4 scores and train the new task controls

Use Git, a C99 compiler available as `cc`, and a Python virtual
environment. The recorded run used Linux, Python 3.12.16 and NumPy 2.3.5.
In a clean directory with this project as the current working directory,
prepare a separate Aether checkout once. Leave any existing working copy
alone and use another sibling name if necessary.

```sh
git clone https://github.com/MrWizard94-Compile/Aether.git ../Aether
git -C ../Aether switch --detach a8ce09e46d1bcfec0347fb5538ee69edb408bc80
python3 -m venv ../wpai-eval-env
../wpai-eval-env/bin/python -m pip install -r experiments/requirements.txt
```

One command runs the full numerical study. Use the actual sibling path
after `--aether`. Redirect into a new file for each run.

```sh
../wpai-eval-env/bin/python -B -W error -m experiments --full --aether ../Aether > replay.jsonl
```

The entry point checks Aether HEAD and the interpreter and compiler seed
hashes, builds the C99 VM in temporary storage and runs the Aether kernels.
It uses up to eight workers. No Rust CLI, GPU or paid service is needed.
The numerical oracle and three comparison arms use NumPy. The structural
enumeration runs separately in the small check.

The ten JSON lines correspond to `runs` in [FRESH-RESULTS.json](FRESH-RESULTS.json).
Expect both final decision flags to be false. Compare input digests, restored
model hashes, integer predictions and decisions. Allow normal floating-point
variation across NumPy builds. Timings and process high-water marks will
vary. The default draw uses the published scoring revision, including on
later documentation commits. At the scoring revision itself, before the
results file existed, we supplied
`--revision e9cf901bff8eea4d00c9f8c1352da3207f042ec4` explicitly.
These are now public regression inputs. New design decisions need a new
frozen study and disjoint inputs.

This command evaluates trained S4 checkpoints. For the earlier paged
training and peak memory experiment see [the original run instructions](PAGED-S4.md).

## Optional integration checkouts

These are the tested sibling revisions under [MrWizard94-Compile](https://github.com/MrWizard94-Compile).
Only Aether is required for the full numerical run. No siblings are needed
for the quick check.

| Repository | Git commit | Use |
| --- | --- | --- |
| Aether | `a8ce09e46d1bcfec0347fb5538ee69edb408bc80` | Standalone VM and seed, optional CLI with Rust 1.88.0 |
| Composable-Modularized-Software-Platform | `91a4c261cc5004dec520fe9eae9a295256b87f61` | Local graph viewer, Node 24.24.0 |
| WPAI-Shared-Execution-Framework | `586f3e060ed14c3e147a684bbbf3b72122bde106` | Private Windows execution pilot and inspection |
| Grok-Playground | `ecaa9b709d1f6f2b1f2c659343b90e5cd2292324` | EP-GRM comparison |
| TSAM | `ea7c3fcd66accd17f1361e474966ee05b527b2c6` | Constraint adapter |
| Topological-Hydro-Computational-Engine | `b96b03358873ed711ebdc4a6c90cd7abecc77f66` | Field falsification tests |

## Boundaries

CMSP binds to 127.0.0.1 and checks Host and the POST origin. Reads and
mutations share a queue capped at 16 outstanding operations. A rejected
operation cannot block the next request indefinitely by leaving a rejected
promise at the head. The service assumes a trusted local machine. Do not
expose or proxy it off-host. That would require authenticated access,
transport protection and versioned state serialization with validation.
The queue orders requests within one process. It supplies no persistence.

The SEF adapter checks the pinned commit and hashes four source modules
before executing the verified bytes. It permits CRLF conversion and
rejects module conflicts. Local XZ readers accept at most two parts,
32 MiB of aggregate compressed input, 32 MiB of aggregate output and a
96 MiB decoder memory limit. The small tar reader further restricts the
decoded archive to 4 MiB and 64 unique flat regular members of up to
128 KiB each. Use the provided readers when restoring archived models.

With the SEF sibling checked out at its pin, run the refusal controls from
the project root with

```sh
PYTHONPATH=reference python3 -B -W error experiments/independent/check_boundaries.py ../WPAI-Shared-Execution-Framework
node integrations/cmsp/check_queue.mjs
```

## Optional independent S4 arithmetic audit

This standalone NumPy calculation reproduces all 576 predictions from
the six saved weight arrays and 96 published coordinates. It shares only
the bounded archive reader with the study. It reads each saved output
bias once per block, sums the individual hidden contributions across all
blocks, then truncates the mean once per point. Run with assertions
enabled from the checkout root in the environment prepared above.

```sh
../wpai-eval-env/bin/python -B -W error - <<'PY'
import json
from hashlib import sha256
from pathlib import Path
import numpy as np
from experiments.independent.bounded import read_xz

docs = Path('docs')
data = json.loads((docs/'FRESH-RESULTS.json').read_text())
points = data['examples']['teacher']
assert len(points) == 96

def trunc(a, divisor):
    return np.sign(a) * (np.abs(a) // divisor)

for run in data['runs'][:3]:
    seed = run['seed']
    for arm, count in [('small', 16), ('large', 10310)]:
        expected = run[arm]
        files = sorted(docs.glob(f'paged-{seed}-{count}-*.xz'))
        raw = read_xz(*files)
        assert sha256(raw).hexdigest() == expected['checkpoint']
        assert sha256(memoryview(raw)[32:]).digest() == raw[:32]
        assert int.from_bytes(raw[32:40], 'little') == 3
        offset = len(raw) - count * 385 * 8
        header = json.loads(raw[40:offset])
        assert (header['count'], header['seed'], header['width']) == (count, seed, 385)
        cells = np.frombuffer(raw, '<i4', offset=offset).reshape(count, 2, 385)
        scores = np.zeros(96, dtype=np.int64)
        for page in range(0, count, 256):
            weights = cells[page:page+256, 0].astype(np.int64)
            w = np.sign(weights) * ((np.abs(weights)+128) // 256)
            a, b, bias = w[:, :288].reshape(-1, 3).T
            out = w[:, 288:384].reshape(-1)
            for i, (x, y, target) in enumerate(points):
                z = trunc(a*x, 4096) + trunc(b*y, 4096) + bias
                scores[i] += trunc(np.maximum(z, 0)*out, 4096).sum() + w[:, 384].sum()
        predicted = trunc(scores, count).tolist()
        assert predicted == expected['predictions']
        mse = sum(((p-t)/4096)**2 for p, (_, _, t) in zip(predicted, points)) / 96
        assert mse == expected['mse']
        print(seed, arm, f'{mse:.8f}')
PY
```
