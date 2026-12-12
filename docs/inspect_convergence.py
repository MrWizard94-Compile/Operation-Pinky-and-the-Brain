"""Offline diagnostics for the registered S3 checkpoints. Uses the independent oracle."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, sys
from convergence import initialize
from neural_scaling_experiment import dataset
from scaled_neural import Q, load_checkpoint
from scaling_oracle import graph_forward, quantized

train, valid, hold = dataset(331)
train = train[:16]
parent = initialize(331, 1031, (train, valid, hold), False)
keys = parent.layout.compile().parameters
for filename in sys.argv[1:]:
    path = Path(filename)
    state = load_checkpoint(path, parent)
    groups = {}
    active = Counter()
    for bank, original in zip(state.banks, parent.banks, strict=True):
        for key, w, m, old in zip(keys, bank.weights, bank.momentum, original.weights, strict=True):
            layer = 'readout' if key.startswith('o') or key == 'bias' else 'hidden'
            g = groups.setdefault(layer, Counter())
            g['total'] += 1
            g['changed'] += int(w != old)
            g['momentum_nonzero'] += int(m != 0)
            g['square'] += w*w
            g['abs_max'] = max(g['abs_max'], abs(w))
        weights = dict(zip(keys, bank.weights, strict=True))
        tally = Counter()
        for example in train:
            values = graph_forward(parent.layout, example.features, weights, quantized)
            for n in parent.layout.neurons[:-1]:
                tally[n.id] += int(values[n.id] > 0)
        active.update(tally.values())
    assert sum(active.values()) == 1031*96
    for g in groups.values():
        g['rms'] = (g.pop('square')/g['total'])**0.5/Q
        g['abs_max'] /= Q
    print(json.dumps(dict(epoch=state.epoch, sha256=sha256(path.read_bytes()).hexdigest(),
                          layers=groups, firing_histogram=[active[k] for k in range(17)])))
