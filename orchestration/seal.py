"""Bounded M8 seal comparison. No production provider switch."""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
from statistics import median
import sys
import tempfile
import time

from cost import CONTROL, check_limits, goals, measure_work, meter_build, predictions
from pilot import boundary, cases, check_case, controls, recovery, require
from runtime import PIN, ROOT, Runtime, digest
from seal_build import build_pair

SEEDS = (881, 883, 887)
VECTORS = (
    (b'', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),
    (b'abc', 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'),
    (b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq',
     '248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1'),
    (b'abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmn'
     b'hijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrstnopqrstu',
     'cf5b16a778af8380036ce59e7b0492370b249b11e8f07a51afac45037afee9d1'),
)


class DigestVM(Runtime):
    entries = ('sha256_bytes',)


def digest_phase(pair, record):
    vectors = list(VECTORS)
    for length in range(257):
        data = bytes((i*157+length*71) % 256 for i in range(length))
        vectors.append((data, digest(data)))
    require(len(vectors)*2 <= 700, True, 'digest launches')
    observed = record['digests'] = []
    for data, answer in vectors:
        require(digest(data), answer, 'fixed vector')
        left, right = [vm.call('sha256_bytes', data).hex() for vm in pair]
        require(left, answer, ('stock digest', len(data)))
        require(right, answer, ('candidate digest', len(data)))
        observed.append(right)


def compatibility(pair, record):
    stock, opt = pair
    saved = json.loads((ROOT.parent/'docs'/'M8-results.json').read_text())
    fixture = next(cases(True))[1]
    results = record['compatibility'] = {}
    for key, observation in [('host_denial', boundary(opt.work)),
                             ('controls', controls(opt, fixture)), ('recovery', recovery(opt, fixture))]:
        require(observation, saved[key], key)
        results[key] = observation
    receipts = []
    for args, prior in zip(cases(False), saved['cases'], strict=True):
        actual = check_case(opt, *args)
        for field in ('seed', 'goal', 'receipt', 'trace', 'prefixes', 'direct', 'call', 'bits', 'decision'):
            require(json.loads(json.dumps(actual[field])), prior[field], field)
        receipts.append(bytes.fromhex(actual['receipt']))
    require(len(receipts), 72, 'original cases')
    require([list(call[:3]) for call in opt.calls], [call[:3] for call in saved['calls']], 'wire')
    results['original_receipt_sha256'] = digest(b''.join(receipts))
    # Both directions, including already completed receipts. The old stock VM
    # must also accept newly produced prefixes.
    exchanges = results['exchanges'] = []
    for source, dest in ((stock, opt), (opt, stock)):
        for tick in (1, 2, 3):
            prefix = source.execute(fixture, tick)
            full = dest.execute(fixture, 3, tick, prefix)
            require(full.hex(), saved['recovery']['terminal'], 'cross build')
            exchanges.append([prefix.hex(), full.hex()])


def pool(dev):
    tasks = list(goals(dev, seeds=SEEDS))
    seeds = (103,) if dev else SEEDS
    require([s for s, *_ in tasks], [s for s in seeds for _ in range(24)], 'partition')
    cues = {g[25:57] for _, g, *_ in tasks}
    require(len(cues), len(tasks), 'repeat cue')
    if not dev:
        reserved = {g[25:57] for mode in (True, False) for _, g, *_ in goals(mode)}
        reserved.update(g[25:57] for mode in (True, False) for _, g, _ in cases(mode))
        require(cues.isdisjoint(reserved), True, 'prior cue')
        require(len({cue[:4] for cue in cues}), 16, 'prefix coverage')
    return tasks


def reductions(rows, field):
    return [100*(1-b/a) for a, b in (r[field] for r in rows)]


def summarize(rows):
    times = reductions(rows, 'mean_us')
    instructions = reductions(rows, 'instructions')
    rng = random.Random(907)
    boot = sorted(median(rng.choices(times, k=len(times))) for _ in range(5000))
    summary = dict(goals=len(rows), faster=sum(t > 0 for t in times),
                   time_cut_pct=median(times), instructions_cut_pct=median(instructions),
                   time_interval_pct=[boot[124], boot[4874]],
                   time_cut_by_seed_pct={str(s): median(t for r, t in zip(rows, times) if r['seed'] == s)
                                         for s in sorted({r['seed'] for r in rows})})
    for field in ('mean_us', 'instructions', 'byte_work'):
        summary[field] = [median(r[field][i] for r in rows) for i in (0, 1)]
    summary['target_met'] = median(times) >= 15 and median(instructions) >= 25 and boot[124] > 0
    return summary


def trial(pair, record, dev):
    tasks = pool(dev)
    require(len(tasks)*6 <= 700, True, 'trial launches')
    expected = [predictions(goal, bits)['E'] for _, goal, bits, _ in tasks]
    rows = record['cases'] = [dict(seed=s, goal=g.hex(), first=i % 2, elapsed_us=[])
                              for i, (s, g, *_) in enumerate(tasks)]
    for rnd in (0, 1):
        for row, (_, goal, *_), answer in zip(rows, tasks, expected, strict=True):
            first = row['first'] ^ rnd
            elapsed = [None, None]
            for arm in (first, 1-first):
                vm = pair[arm]
                raw = vm.execute(goal, 3)
                require(raw, answer, ('full receipt', rnd, arm, goal[1]))
                elapsed[arm] = round(vm.calls[-1][3]*1e6, 1)
            row['elapsed_us'].append(elapsed)
            row['receipt'] = raw.hex()
    for row, (_, goal, *_), answer in zip(rows, tasks, expected, strict=True):
        row['mean_us'] = [round(sum(col)/2, 2) for col in zip(*row['elapsed_us'])]
        work = [measure_work(vm, 'E', CONTROL+goal, answer) for vm in pair]
        row['instructions'], row['byte_work'] = zip(*work)
        check_limits(pair[0])
    record['summary'] = summarize(rows)


def run(args, report, root):
    dirs = root/'stock', root/'candidate'
    report['build'] = build_pair(args.aether, *dirs)
    report['meter'] = meter_build(dirs[0])
    shutil.copy(dirs[0]/'meter', dirs[1]/'meter')
    deadline = time.monotonic()+600
    record = report['launches'] = dict(build=7)
    for name, cls, action in [('digest', DigestVM, digest_phase),
                              ('compatibility', Runtime, compatibility),
                              ('trial', Runtime, trial)]:
        pair = [cls(p) for p in dirs]
        for vm in pair:
            vm.deadline = deadline
        report['phase'] = name
        start = time.monotonic()
        if name == 'trial':
            action(pair, report, args.dev)
        else:
            action(pair, report)
        count = sum(len(vm.calls) for vm in pair)
        if name == 'trial':
            count += len(report['cases'])*2
        if name == 'compatibility':
            count += 1  # denied forge
        record[name] = count
        require(count <= 700, True, name+' launch limit')
        report[name+'_s'] = time.monotonic()-start
        report['rss_kib'] = check_limits(pair[0])
    report['phase'] = 'finished'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--aether', type=Path, required=True)
    parser.add_argument('--dev', action='store_true')
    args = parser.parse_args()
    report = dict(dev=args.dev, aether=PIN, machine=os.uname().machine, kernel=os.uname().release,
                  python=sys.version.split()[0], phase='build')
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory() as directory:
            run(args, report, Path(directory))
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        report['total_s'] = time.monotonic()-start
        print(json.dumps(report, separators=(',', ':')))


if __name__ == '__main__':
    main()
