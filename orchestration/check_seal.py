"""Offline audit for recorded M8 native seal data. Optional live comparison."""
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import median
import sys

from pilot import oracle, expected
from seal import VECTORS

DOCS = Path(__file__).resolve().parents[1]/'docs'


def check(test, label):
    if not test:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def audit(data):
    check(not data['dev'] and data['phase'] == 'finished', 'primary')
    check(data['launches'] == dict(build=7, digest=522, compatibility=567, trial=432), 'coverage')
    check(len(data['digests']) == 261, 'digest count')
    for i, answer in enumerate(data['digests']):
        if i < 4:
            message, fixed = VECTORS[i]
            check(answer == fixed, 'known answer')
        else:
            n = i-4
            message = bytes((157*j+71*n) & 255 for j in range(n))
        check(sha256(message).hexdigest() == answer, 'hash')
    pilot = read(DOCS/'M8-results.json')
    check(data['build']['stock'] == pilot['build'], 'baseline')
    saved = data['compatibility']
    for field in ('controls', 'host_denial', 'recovery'):
        check(saved[field] == pilot[field], field)
    history = b''.join(bytes.fromhex(c['receipt']) for c in pilot['cases'])
    check(sha256(history).hexdigest() == saved['original_receipt_sha256'], 'M8 history')
    journal = saved['recovery']
    check(saved['exchanges'] == [[journal[k], journal['terminal']]
                                 for k in ('after_crash', 'after_restart', 'terminal')]*2, 'exchange')
    rows = data['cases']
    check([r['seed'] for r in rows] == [881]*24+[883]*24+[887]*24, 'seeds')
    all_goals = b''.join(bytes.fromhex(r['goal']) for r in rows)
    check(sha256(all_goals).hexdigest() ==
          'c64bb3c20065bc618703bbe58afde49f2b908ba33c0fa69efcc03d50db6c1d76', 'corpus')
    elapsed, counts = [], []
    for i, row in enumerate(rows):
        goal = bytes.fromhex(row['goal'])
        check(row['receipt'] == expected(goal, oracle(goal)[2]).hex(), 'trace')
        check(row['first'] == i % 2 and len(row['elapsed_us']) == 2, 'order')
        check(all(len(r) == 2 and min(r) > 0 for r in row['elapsed_us']), 'timings')
        means = [round((a+b)/2, 2) for a, b in zip(*row['elapsed_us'])]
        check(means == row['mean_us'], 'round means')
        elapsed.append(100*(1-means[1]/means[0]))
        a, b = row['instructions']
        counts.append(100*(1-b/a))
    s = data['summary']
    check(s['goals'] == 72 and s['faster'] == sum(e > 0 for e in elapsed), 'wins')
    check(s['time_cut_pct'] == median(elapsed), 'elapsed median')
    check(s['instructions_cut_pct'] == median(counts), 'counter median')
    rng = random.Random(907)
    samples = sorted(median(rng.choices(elapsed, k=72)) for _ in range(5000))
    check(s['time_interval_pct'] == [samples[124], samples[4874]], 'interval')
    check(s['target_met'] == (median(elapsed) >= 15 and median(counts) >= 25 and samples[124] > 0),
          'thresholds')
    for name in ('instructions', 'byte_work', 'mean_us'):
        check([median(c) for c in zip(*(r[name] for r in rows))] == s[name], name)
    return [(r['receipt'], r['instructions'], r['byte_work']) for r in rows]


if __name__ == '__main__':
    saved = read(DOCS/'M8-seal-results.json')
    verified = audit(saved)
    if len(sys.argv) == 2:
        live = read(Path(sys.argv[1]))
        check(audit(live) == verified, 'deterministic output')
        for field in ('stock', 'tables', 'generator', 'candidate_source', 'candidate', 'sizes'):
            check(live['build'][field] == saved['build'][field], field)
        for field in ('aether', 'meter', 'digests', 'compatibility'):
            check(live[field] == saved[field], field)
    print(saved['summary'])
