"""Reconstruct disk trial receipts, call counts and paired estimates offline."""
import json
from pathlib import Path
import sys

from disk import corpus, require, summarize


def audit(path):
    d = json.loads(path.read_text())
    require(d['dev'], False, 'primary')
    records = d['cases']
    for i, ((seed, goal, journal), row) in enumerate(zip(corpus(False), records, strict=True)):
        require((row['seed'], row['goal'], row['first'], row['crash']),
                (seed, goal.hex(), i % 2, 2+(i//2)%2), 'schedule')
        require(row['receipts'], [v.hex() for _, v in journal], 'receipts')
        for key in ('clean', 'interrupted'):
            require(len(row[key]), 2, 'rounds')
            for pair in row[key]:
                require(len(pair) == 2 and min(pair) > 0, True, 'timings')
    require(sum(batch[-1] for batch in d['calls']), 2592, 'calls')
    require(summarize(records), d['summary'], 'recomputed summary')
    print(d['summary'])
    return [d['build'][k] for k in ('stock', 'candidate', 'tables', 'sizes')]


if __name__ == '__main__':
    saved = audit(Path(__file__).resolve().parents[1]/'docs/M8-disk-results.json')
    if len(sys.argv) == 2:
        require(audit(Path(sys.argv[1])), saved, 'live builds')
