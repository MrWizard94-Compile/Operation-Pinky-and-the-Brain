"""M8 file-backed study. Each observation uses its own private SQLite file."""
import argparse
import json
import os
from pathlib import Path
import random
import sqlite3
import subprocess
from statistics import median
import tempfile
import time

from cost import check_limits, goals, predictions
from pilot import cases, expected, oracle, require, rows
from runtime import PIN, Runtime, commit
from seal import SEEDS as PREVIOUS
from seal_build import build_pair

SEEDS = (911, 919, 929)


def corpus(dev, *, seeds=SEEDS):
    data = list(goals(dev, seeds=seeds))
    require([s for s, *_ in data], [103]*24 if dev else [s for s in seeds for _ in range(24)], 'split')
    cues = {g[25:57] for _, g, *_ in data}
    require(len(cues), len(data), 'unique')
    if not dev:
        older = {g[25:57] for mode in (False, True) for _, g, _ in cases(mode)}
        for group in (goals(True), goals(False), goals(False, seeds=PREVIOUS)):
            older.update(g[25:57] for _, g, *_ in group)
        require(cues.isdisjoint(older), True, 'overlap')
        require(len({c[:4] for c in cues}), 16, 'prefixes')
    for seed, goal, bits, _ in data:
        steps = oracle(goal)[2]
        journal = [(i, expected(goal, steps[:i])) for i in range(1, 4)]
        require(journal[-1][1], predictions(goal, bits)['E'], 'answer')
        yield seed, goal, journal


def observe(vm, path, goal, journal, crash):
    require(path.exists(), False, 'fresh file')
    start = time.monotonic_ns()
    observed = []
    for tick in range(1, 4):
        if tick == crash:
            pid = os.fork()
            if pid == 0:
                try:
                    commit(vm, path, goal, tick-1, tick, interrupt=True)
                finally:
                    os._exit(74)
            status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
            require(status, 73, 'interruption')
            require(rows(path), journal[:tick-1], 'uncommitted row')
        observed.append((tick, commit(vm, path, goal, tick-1, tick)))
    elapsed = time.monotonic_ns()-start
    require(observed, journal, 'receipts')
    require(rows(path), journal, 'reopen')
    require(commit(vm, path, goal, 3, 3), journal[-1][1], 'duplicate')
    require(rows(path), journal, 'duplicate rows')
    check_limits(vm)
    return elapsed, path.stat().st_size


def summarize(records):
    result = {}
    for name in ('clean', 'interrupted'):
        pairs = [[sum(column)/2e6 for column in zip(*row[name])] for row in records]
        gains = [100*(1-b/a) for a, b in pairs]
        rng = random.Random(937)
        boot = sorted(median(rng.choices(gains, k=len(gains))) for _ in range(5000))
        result[name] = dict(median_ms=list(map(median, zip(*pairs))), saving_pct=median(gains),
                            interval_pct=[boot[124], boot[4874]], wins=sum(x > 0 for x in gains),
                            target=median(gains) >= 10 and boot[124] > 0)
    return result


def run(root, args, report):
    paths = root/'stock', root/'optimized'
    report['build'] = build_pair(args.aether, *paths)
    deadline = time.monotonic()+600
    tasks = list(corpus(args.dev))
    records = report['cases'] = [dict(seed=s, goal=g.hex(), receipts=[v.hex() for _, v in j],
                                    crash=2+(i//2)%2, first=i%2, clean=[], interrupted=[])
                                 for i, (s, g, j) in enumerate(tasks)]
    batches = report['calls'] = []
    sizes = set()
    for rnd in range(2):
        for name in (('clean', 'interrupted') if rnd == 0 else ('interrupted', 'clean')):
            for offset in range(0, len(tasks), 24):
                vms = [Runtime(path) for path in paths]
                for vm in vms:
                    vm.deadline = deadline
                children = 0
                for i in range(offset, offset+24):
                    row = records[i]
                    _, goal, journal = tasks[i]
                    crash = row['crash'] if name == 'interrupted' else 0
                    first = row['first'] ^ rnd
                    pair = [None, None]
                    row[name].append(pair)
                    for arm in (first, 1-first):
                        if sum(len(v.calls) for v in vms)+children+4+bool(crash) > 240:
                            raise TimeoutError('batch limit')
                        path = root/f'{rnd}-{name}-{i}-{arm}.db'
                        pair[arm], size = observe(vms[arm], path, goal, journal, crash)
                        sizes.add(size)
                        children += bool(crash)
                count = children+sum(len(v.calls) for v in vms)
                require(count, 240 if name == 'interrupted' else 192, 'batch coverage')
                batches.append([rnd, name, tasks[offset][0], count])
    report['db_bytes'] = sorted(sizes)
    report['summary'] = summarize(records)
    report['rss_kib'] = check_limits(vms[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--aether', type=Path, required=True)
    parser.add_argument('--dev', action='store_true')
    args = parser.parse_args()
    report = dict(pin=PIN, dev=args.dev, sqlite=sqlite3.sqlite_version, kernel=os.uname().release)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            fs = subprocess.check_output(['/usr/bin/stat', '-f', '-c', '%T', tmp],
                                         text=True, timeout=5).strip()
            report['filesystem'] = fs
            if fs not in ('ext2/ext3', 'ext4', 'xfs', 'btrfs'):
                raise ValueError('use a local ext4, XFS or Btrfs working directory: '+fs)
            run(Path(tmp), args, report)
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        report['seconds'] = time.monotonic()-start
        print(json.dumps(report, separators=(',', ':')))


if __name__ == '__main__':
    main()
