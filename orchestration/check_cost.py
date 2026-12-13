"""Audit saved M8 observations and, optionally, compare a fresh run to them."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

DOCS = Path(__file__).resolve().parents[1]/'docs'
ARMS = {'direct': 'D', 'traced': 'T', 'matched': 'S', 'executive': 'E'}
LENGTHS = dict(D=4, T=23, S=55, E=55)


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def audit(data):
    rows, calls = data['cases'], data['calls']
    goals = [bytes.fromhex(r['goal']) for r in rows]
    check(sha256(b''.join(goals)).hexdigest() ==
          'dfaa4919c617442f832b530e1d6d8ea731596e29d7ad260e6072947d0844d89a', 'goal identity')
    check(len(rows) == 72 and len(calls) == 596, 'sample size')
    check(Counter(r['seed'] for r in rows) == {829: 24, 839: 24, 853: 24}, 'seeds')
    check(len({g[25:57] for g in goals}) == 72, 'repeated cue')
    earlier = set()
    for name in ('M8-cost-dev', 'M8-results', 'M8-development'):
        earlier.update(bytes.fromhex(r['goal'])[25:57] for r in read(DOCS/(name+'.json'))['cases'])
    check(not earlier.intersection(g[25:57] for g in goals), 'cue leakage')
    used, means, work = [], [], []
    for goal, row in zip(goals, rows, strict=True):
        raw = bytes.fromhex(row['receipt'])
        check(len(raw) == 55 and raw[:4] == bytes([0, 1, goal[1], 3]), 'receipt header')
        check(sha256(goal+raw[:23]).digest() == raw[23:], 'receipt digest')
        totals = dict.fromkeys('DTSE', 0)
        for start, order in zip(row['starts'], [row['order'], row['order'][::-1]], strict=True):
            check(sorted(order) == sorted(totals), 'incomplete order')
            for index, arm in enumerate(order, start):
                used.append(index)
                name, size, length, seconds, host, child = calls[index]
                check((ARMS[name], size, length) == (arm, 137, LENGTHS[arm]), 'packet identity')
                check(0 < seconds <= 30 and max(host, child) <= 524288 and host+child <= 786432,
                      'resource bound')
                totals[arm] += round(seconds*1e7)
        means.append({arm: value/20 for arm, value in totals.items()})
        check(means[-1] == row['mean_us'], 'timing reconstruction')
        if 'work' in row:
            work.append(row['work'])
    check(sorted(used) == list(range(20, 596)), 'missing or repeated observation')
    check(len(work) == 24, 'counter sample')
    s = data['summary']
    for a, b in ('ES', 'TD', 'ST', 'ED'):
        delta = median(round(m[a]-m[b], 4) for m in means)
        check(round(delta, 4) == s['paired'][a+b]['median_us'], 'paired median')
        counts = [median(w[a][k]-w[b][k] for w in work) for k in (0, 1)]
        check(counts == s['median_work_delta'][a+b], 'work contrast')
    return [(r['goal'], r['receipt'], r['order'], r.get('work')) for r in rows]


if __name__ == '__main__':
    saved = read(DOCS/'M8-cost-results.json')
    reference = audit(saved)
    if len(sys.argv) == 2:
        live = read(Path(sys.argv[1]))
        check(audit(live) == reference, 'deterministic outputs')
        for field in ('aether', 'meter_sha256', 'build', 'controls'):
            check(live[field] == saved[field], field)
    print('Verified 72 input identities and receipts, 576 measured calls and 24 counter samples.')
