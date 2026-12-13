"""Real writer death, independent supervisor, unchanged M8 commit protocol."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
from statistics import median
import subprocess
import tempfile
import time

from ack import Pending, reconcile
from cost import check_limits
from disk import corpus
from pilot import flip, refused, require, rows, signed
from runtime import PIN, READ_ONLY, Runtime, commit, connect, digest
from seal_build import build_pair

SEEDS = (941, 947, 953)


def lose_writer(vm, path, intent, before=False):
    pid = os.fork()
    if pid == 0:
        try:
            value = commit(vm, path, intent.goal, intent.tick-1, intent.tick, interrupt=before)
            if len(value) > 1:
                os._exit(75)  # No receipt sent to parent.
        finally:
            os._exit(76)
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    require(code, 73 if before else 75, 'writer exit')
    return code


def exercise(vm, path, goal, journal, lost):
    history = ()
    times = []
    for tick, answer in journal:
        if tick == lost:
            intent = Pending(goal, history)
            code = lose_writer(vm, path, intent)
            image = path.read_bytes()
            refused(lambda: commit(vm, path, goal, tick-1, tick), 'stale generation')
            for _ in range(2):
                start = time.monotonic_ns()
                value = reconcile(vm, path, intent)
                times.append(time.monotonic_ns()-start)
                require(value, answer, 'readback')
                require(path.read_bytes() == image, True, 'database changed')
                require(rows(path), journal[:tick], 'prefix')
        else:
            value = commit(vm, path, goal, tick-1, tick)
        require(value, answer, 'tick')
        history += (value,)
    require(commit(vm, path, goal, 3, 3), history[-1], 'terminal replay')
    require(rows(path), journal, 'final journal')
    check_limits(vm)
    return dict(exit=code, read_ns=times, image_sha256=digest(image),
                receipts=[r.hex() for r in history])


def controls(vm):
    _, goal, journal = next(corpus(True))
    path = vm.work/'control.db'
    result = {}
    first = journal[0][1]
    intent = Pending(goal, (first,))
    try:
        reconcile(vm, path, intent)
    except FileNotFoundError:
        require(path.exists(), False, 'created missing store')
        result['missing'] = 'absent'
    else:
        raise AssertionError('accepted missing store')

    def reject(name, reason, request=intent, policy=READ_ONLY):
        snapshot = path.read_bytes()
        refused(lambda: reconcile(vm, path, request, policy), reason)
        require(path.read_bytes() == snapshot, True, name)
        result[name] = reason

    require(commit(vm, path, goal, 0, 1), first, 'control prefix')
    lose_writer(vm, path, intent, before=True)
    require(rows(path), journal[:1], 'precommit')
    reject('precommit', 'unexpected generation')
    commit(vm, path, goal, 1, 2)
    reject('ahead', 'unexpected generation', Pending(goal, ()))
    reject('wrong_goal', 'guest refusal 28', Pending(flip(goal, 3), (first,)))
    reject('denied', 'guest refusal 27', policy=flip(READ_ONLY, 0))
    reject('cancelled', 'guest refusal 26', policy=flip(READ_ONLY, 1))
    second = journal[1][1]
    forged = signed(goal, flip(second[:-32], 10))
    for name, altered, reason in [
            ('older', [], 'unexpected generation'),
            ('gap', [(1, first), (3, journal[2][1])], 'journal shape'),
            ('prefix', [(1, flip(first, 12)), (2, second)], 'history mismatch'),
            ('oversized', [(1, first), (2, second+bytes(60))], 'journal shape'),
            ('checksum', [(1, first), (2, flip(second, 48))], 'guest refusal 28'),
            ('rehashed', [(1, first), (2, forged)], 'guest refusal 28')]:
        db = connect(path)
        try:
            db.execute('DELETE FROM commits')
            db.executemany('INSERT INTO commits VALUES (?,?)', altered)
        finally:
            db.close()
        reject(name, reason)
    result['calls'] = len(vm.calls)+1
    require(result['calls'] <= 60, True, 'control budget')
    return result


def run(root, dev, report, aether):
    paths = root/'stock', root/'candidate'
    report['build'] = build_pair(aether, *paths)
    deadline = time.monotonic()+600
    pool = list(corpus(dev, seeds=SEEDS))
    if not dev:
        require([s for s, *_ in pool], [941]*24+[947]*24+[953]*24, "ack seed membership")
        reserved = {g[25:57] for _, g, _ in corpus(False)}
        require(all(g[25:57] not in reserved for _, g, _ in pool), True, 'disk overlap')
    report['controls'] = []
    for path in paths:
        vm = Runtime(path)
        vm.deadline = deadline
        report['controls'].append(controls(vm))
    records = report['cases'] = []
    for offset in range(0, len(pool), 24):
        pair = [Runtime(p) for p in paths]
        for vm in pair:
            vm.deadline = deadline
        for i in range(offset, offset+24):
            seed, goal, journal = pool[i]
            tick = 1+(i//3+i%3)%3
            row = dict(seed=seed, goal=goal.hex(), tick=tick, providers=[None, None])
            records.append(row)
            for arm in (i%2, 1-i%2):
                vm = pair[arm]
                if len(vm.calls)+(i-offset)+4+2*tick > 200:
                    raise TimeoutError('launch budget')
                row['providers'][arm] = exercise(vm, vm.work/f'{i}.db', goal, journal, tick)
        counts = [len(vm.calls)+24 for vm in pair]
        require(counts, [192, 192], 'parent and child launches')
        report['batches'].append(counts)
    report['first_read_ms'] = [median(row['providers'][arm]['read_ns'][0] for row in records)/1e6
                               for arm in (0, 1)]
    report['rss_kib'] = check_limits(pair[0])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--aether', type=Path, required=True)
    parser.add_argument('--dev', action='store_true')
    args = parser.parse_args()
    report = dict(pin=PIN, dev=args.dev, sqlite=sqlite3.sqlite_version, batches=[])
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            fs = subprocess.check_output(['/usr/bin/stat', '-f', '-c', '%T', tmp],
                                         text=True, timeout=5).strip()
            report['filesystem'] = fs
            if fs not in ('ext2/ext3', 'ext4', 'xfs', 'btrfs'):
                raise ValueError('unsupported file system: '+fs)
            run(Path(tmp), args.dev, report, args.aether)
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        report['seconds'] = time.monotonic()-start
        print(json.dumps(report, separators=(',', ':')))
