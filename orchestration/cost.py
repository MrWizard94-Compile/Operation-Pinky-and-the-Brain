"""M8 equal-receipt experiment. Run from OPB with --aether PATH [--dev]."""
import argparse
from itertools import product
import json
import os
from pathlib import Path
import random
import resource
from statistics import median
import subprocess
import sys
import tempfile
import time

from pilot import cases, conventional, expected, flip, oracle, refused, require
from runtime import ENV, PIN, READ_ONLY, Runtime, build, digest

ARMS = dict(D='direct', T='traced', S='matched', E='executive')
ORDERS = ('DTES', 'TSDE', 'SETD', 'EDST')
CONTRASTS = ('ES', 'TD', 'ST', 'ED')
CONTROL = READ_ONLY + bytes([3, 0])


class CostVM(Runtime):
    entries = tuple(ARMS.values())


def goals(dev, *, seeds=(829, 839, 853)):
    # Reserve both original M8 sets. No scores are read.
    used = {g[25:57] for mode in (True, False) for _, g, _ in cases(mode)}
    negatives = [bytes(p) for p in product(range(2), repeat=4) if p != (1, 0, 1, 0)]
    rng = random.Random(103)
    rng.shuffle(negatives)
    for suite, seed in enumerate([103] if dev else [103, *seeds]):
        rng = random.Random(seed)
        offset = (suite-1)*12 if suite else 0
        for i, (m, n, c, priority) in enumerate(product(range(2), range(2), range(2), range(3))):
            if n:
                prefix = bytes([1, 0, 1, 0])
            else:
                prefix = negatives[offset % len(negatives)]
                offset += 1
            while True:
                cue = prefix + bytes(rng.randrange(2) for _ in range(28))
                if cue not in used:
                    used.add(cue)
                    break
            j, k = rng.sample(range(4, 32), 2)
            hit = (cue, 0) if m else ((cue, 1) if priority else (flip(cue, j), 0))
            bank = [hit, (flip(cue, k), 1)]
            rng.shuffle(bank)
            a, b, z = rng.sample([1, 2, 3], 3)
            p, q = [(0, 2), (2, 0), (1, 1)][priority]
            rows = [bytes([a, 1, 11, 21, p, 0, 0]), bytes([b, 2, 12, 22, q, 0, 0]),
                    bytes([z, 3, 13, 23, 0, a, b])]
            rng.shuffle(rows)
            goal = (bytes([1, 97+24*suite+i, 3, c]) + b''.join(rows) + cue
                    + b''.join(key for key, _ in bank)
                    + b''.join(v.to_bytes(4, 'little') for _, v in bank))
            # Reserve development cues before generating unseen suites.
            if dev or suite:
                yield seed, goal, (m, n, c), priority == (i//3+suite) % 3


def predictions(goal, factors):
    bits, verdict, steps = oracle(goal)
    require(bits, factors, 'factor check')
    require(conventional(goal), steps, 'graph comparator')
    receipt = expected(goal, steps)
    return dict(D=bytes([0, *bits[:2], verdict]), T=receipt[:-32], S=receipt, E=receipt)


def controls(vm):
    _, goal, factors, _ = next(goals(True))
    packet = CONTROL + goal
    parent = Runtime(vm.work)
    tests = [(packet[1:], 9), (packet+b'x', 9), (flip(packet, 0), 27),
             (flip(packet, 1), 26), (flip(packet, 2), 20), (flip(packet, 15), 15),
             (flip(packet, 17), 16), (flip(packet, 6), 24), (flip(packet, 7), 24)]
    results = {}
    for name in ('traced', 'matched'):
        refused(lambda: parent.call(name, packet), 'transport denied')
        results[name] = []
        for bad, code in tests:
            answer = vm.call(name, bad)
            require(answer, bytes([code]), name)
            results[name].append(code)
    sealed = vm.call('matched', packet)
    require(sealed, predictions(goal, factors)['S'], 'development seal')
    require(vm.execute(goal, 3, 3, sealed), sealed, 'cross replay')
    results['replay'] = sealed.hex()
    return results


def meter_build(work):
    # One observation at normal VM return. No changes to dispatch or resource debits.
    original = (work/'vm.c').read_bytes()
    marker = b'*out_spoken_len = spoken_len;'
    require(original.count(marker), 1, 'VM return site')
    observation = (b'fprintf(stderr, "%llu %llu\\n", (unsigned long long)(MAX_FUEL-fuel),'
                   b' (unsigned long long)(MAX_WORK-work));')
    source = original.replace(marker, marker+b'\n                '+observation)
    (work/'meter.c').write_bytes(source)
    subprocess.run(['/usr/bin/cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                    'meter.c', '-o', 'meter'], cwd=work, env=ENV, timeout=90, check=True)
    return digest(source)


def measure_work(vm, arm, packet, response):
    (vm.work/'input.bin').write_bytes(packet)
    remaining = vm.deadline-time.monotonic()
    if remaining <= 0:
        raise TimeoutError('diagnostic budget')
    proc = subprocess.run(['./meter', 'call', 'pilot.aeth', ARMS[arm], 'input.bin'],
                          cwd=vm.work, env=ENV, capture_output=True, check=True,
                          timeout=min(30, remaining))
    require(proc.stdout, response, 'diagnostic output')
    instructions, work = map(int, proc.stderr.split())
    if min(instructions, work) <= 0:
        raise ValueError('counter range')
    return instructions, work


def check_limits(vm):
    host, child = (resource.getrusage(who).ru_maxrss
                   for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))
    if max(host, child) > 524288 or host+child > 786432:
        raise MemoryError('RSS budget')
    if time.monotonic() >= vm.deadline:
        raise TimeoutError('evaluation limit')
    return host, child


def compare(rows, arm_pair):
    a, b = arm_pair
    deltas = [(row['seed'], row['mean_us'][a]-row['mean_us'][b]) for row in rows]
    values = [d for _, d in deltas]
    rng = random.Random(877)
    boot = sorted(median(rng.choices(values, k=len(values))) for _ in range(5000))
    return dict(median_us=round(median(values), 4),
                interval_us=[round(boot[i], 4) for i in (124, 4874)],
                median_by_seed_us={s: round(median(v for k, v in deltas if k == s), 4)
                                   for s in sorted(set(k for k, _ in deltas))},
                positive=sum(v > 0 for v in values))


def summary(rows, calls):
    samples = [r['work'] for r in rows if 'work' in r]
    deltas = {a+b: [median(w[a][k]-w[b][k] for w in samples) for k in (0, 1)]
              for a, b in CONTRASTS}
    dominant = sum(2*(w['S'][0]-w['T'][0]) > w['E'][0]-w['D'][0] > 0 for w in samples)
    return dict(goals=len(rows), measured_calls=8*len(rows), stock_calls=len(calls),
                diagnostic_calls=4*len(samples), launches=2+len(calls)+4*len(samples),
                measured_in=8*len(rows)*137, measured_out=2*len(rows)*(4+23+55+55),
                median_us={a: round(median(r['mean_us'][a] for r in rows), 4) for a in ARMS},
                median_ratio_ES=median(r['mean_us']['E']/r['mean_us']['S'] for r in rows),
                paired={k: compare(rows, k) for k in CONTRASTS},
                median_work={a: [median(w[a][k] for w in samples) for k in (0, 1)] for a in ARMS},
                median_work_delta=deltas, seal_majority=dominant)


def evaluate(report, vm, dev):
    for column in zip(*ORDERS, strict=True):
        require(sorted(column), sorted(ARMS), 'position balance')
    require(len({o[i:i+2] for o in ORDERS for i in range(3)}), 12, 'carryover balance')
    report['calls'] = vm.calls
    report['controls'] = controls(vm)
    pool = list(goals(dev))
    require(len(pool), 24 if dev else 72, 'suite size')
    require([seed for seed, *_ in pool],
            [103]*24 if dev else [829]*24+[839]*24+[853]*24, 'seed partition')
    if not dev:
        reserved = {goal[25:57] for _, goal, _, _ in goals(True)}
        require(any(g[25:57] in reserved for _, g, _, _ in pool), False, 'development leakage')
    require(len({g[25:29] for _, g, _, _ in pool}), 13 if dev else 16, 'neural prefixes')
    probes = sum(flag for _, _, _, flag in pool)
    require(probes*3, len(pool), 'counter sample')
    if 2+len(vm.calls)+len(pool)*8+4*probes > 700:
        raise ValueError('launch budget')
    rows = report['cases']
    answers = []
    for i, (seed, goal, factors, _) in enumerate(pool):
        answers.append(predictions(goal, factors))
        rows.append(dict(seed=seed, goal=goal.hex(), order=ORDERS[i % 4], starts=[]))
    for reverse in (False, True):
        for row, (_, goal, _, _), predicted in zip(rows, pool, answers, strict=True):
            order = row['order'][::-1] if reverse else row['order']
            row['starts'].append(len(vm.calls))
            for arm in order:
                response = vm.call(ARMS[arm], CONTROL+goal)
                require(response, predicted[arm], (goal[1], arm))
                if arm == 'S':
                    row['receipt'] = response.hex()
    for row, (_, goal, _, inspect), predicted in zip(rows, pool, answers, strict=True):
        first, second = row['starts']
        row['mean_us'] = {}
        for i, arm in enumerate(row['order']):
            pair = vm.calls[first+i], vm.calls[second+3-i]
            require([x[0] for x in pair], [ARMS[arm]]*2, 'pair identity')
            row['mean_us'][arm] = round(sum(x[3] for x in pair)*500000, 4)
        if inspect:
            row['work'] = {}
            for arm in ARMS:
                row['work'][arm] = measure_work(vm, arm, CONTROL+goal, predicted[arm])
                check_limits(vm)
    report['summary'] = summary(rows, vm.calls)
    report['rss_kib'] = check_limits(vm)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--aether', type=Path, required=True)
    parser.add_argument('--dev', action='store_true')
    args = parser.parse_args()
    report = dict(dev=args.dev, aether=PIN, cases=[], python=sys.version.split()[0],
                  machine=os.uname().machine, kernel=os.uname().release)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            report['build'] = build(args.aether, work, comparison=True)
            report['meter_sha256'] = meter_build(work)
            report['build_s'] = time.monotonic()-start
            evaluate(report, CostVM(work), args.dev)
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        report['total_s'] = time.monotonic()-start
        print(json.dumps(report, separators=(',', ':')))


if __name__ == '__main__':
    main()
