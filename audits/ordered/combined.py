"""Exploratory matched replay on the original delivery histories, no new scoring gate."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from experiments import delivery
from experiments.routed import routed
from integrations.selective import ordered

ROOT = Path(__file__).resolve().parents[2]


def main():
    rows = []
    original_trial = delivery.trial

    def observe(seed, transport):
        # Capture only verified frames, before the independent scorer consumes them.
        accepted = {4: [], 8: []}

        def record(packet, keys):
            events, active = transport(packet, keys)
            accepted[keys].append((events.copy(), active.copy()))
            return events, active

        scores = original_trial(seed, record)
        weights = delivery.fit(seed)[0]
        rng = np.random.default_rng(seed+200000)
        for keys in (4, 8):
            batches = []
            for _ in range(16):
                batches.append(np.column_stack((rng.integers(0, keys, 32),
                                                rng.choice([-1, 0, 1], 32))))
                rng.permutation(32)
            events, masks = zip(*accepted[keys])
            data = np.stack(events, axis=1)
            np.testing.assert_array_equal(data, np.stack(batches, axis=1))
            active = np.stack(masks)
            y = np.stack([delivery.latest(sequence, keys) for sequence in batches])
            np.testing.assert_array_equal(active, y != 0)
            pred = routed(weights, data, active)
            rows.append([seed, keys, int(active.sum()), int(np.sum((pred == y) & active)),
                         int(np.count_nonzero(pred[~active]))])
        return scores

    # The wrapper calls the unmodified transport for every packet and returns
    # original scores. All archived comparison and refusal checks still run.
    with TemporaryDirectory() as temp, patch.object(ordered, "trial", observe):
        ordered.check(Path(temp), *sys.argv[1:])
    print(json.dumps(rows))


if __name__ == "__main__":
    np.seterr(all="raise")
    main()
