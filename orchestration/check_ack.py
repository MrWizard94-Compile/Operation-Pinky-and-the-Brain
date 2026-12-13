"""Verify published receipt identities and coverage. Optionally compare a live run."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

from ack_trial import SEEDS
from disk import corpus
from pilot import require


def audit(path):
    data = json.loads(path.read_text())
    require(data['dev'], False, 'primary')
    require(data['batches'], [[192, 192]]*3, 'calls')
    records = data['cases']
    require(Counter(row['tick'] for row in records), {1: 24, 2: 24, 3: 24}, 'exit balance')
    for i, (row, (seed, goal, journal)) in enumerate(zip(records, corpus(False, seeds=SEEDS), strict=True)):
        require((row['goal'], row['seed'], row['tick']), (goal.hex(), seed, 1+(i//3+i%3)%3), 'input')
        require(len(row['providers']), 2, 'providers')
        for result in row['providers']:
            require(result['exit'], 75, 'writer')
            require(result['receipts'], [r.hex() for _, r in journal], 'journal')
            require(len(result['read_ns']) == 2 and min(result['read_ns']) > 0, True, 'reads')
    for arm in range(2):
        times = [r['providers'][arm]['read_ns'][0] for r in records]
        require(median(times)/1e6, data['first_read_ms'][arm], 'median')
    print(len(records)*2, 'writer exits, median ms', data['first_read_ms'])
    return data['controls'], data['build']['stock'], data['build']['candidate']


if __name__ == '__main__':
    saved = audit(Path(__file__).resolve().parents[1]/'docs/M8-ack-results.json')
    if len(sys.argv) == 2:
        require(audit(Path(sys.argv[1])), saved, 'live controls and providers')
