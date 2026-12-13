"""Independent graph comparison, cold continuation, corrupt input and rollback probes."""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from million import dataset, packed
from paged import Checkpoint, Pager, digest_file
from precision import load_master, promote, save_master
from standalone import Standalone
from standalone_s4 import CheckedS4


def rejected(iterator, exception):
    try:
        next(iterator)
    except exception:
        return
    raise AssertionError('unexpected acceptance')


def check(vm, seed, root):
    train, valid, held = dataset(457)
    train = train[:16]
    rows = train+valid+held
    data = train, valid, held
    model = promote(packed(457, 17, data))
    template = promote(packed(457, 1, data))
    path = root/'state'
    save_master(path, model)
    initial = Checkpoint(path, digest_file(path), 0)
    whole = Standalone(vm, seed, root, 2, 4)
    engine = CheckedS4(vm, seed, root, 3, 3)
    pager = Pager(engine, template, 17, 5)
    deadline = time.monotonic()+120
    _, predictions, residuals = whole.execute(model, rows, deadline)
    history = pager.train(initial, rows, 16, (path, path))
    if next(history)[:2] != (initial, predictions):
        raise AssertionError('initial predictions')
    first = None
    for step in (1, 2):
        model, predictions, residuals = whole.execute(model, rows, deadline, train, residuals[:16])
        current, scores, phases, _ = next(history)
        if (scores != predictions or load_master(path, model) != model or
                current.epoch != step or not phases['updated'] or digest_file(path) != current.digest):
            raise AssertionError('page parity')
        if step == 1:
            saved = root/'saved'
            saved.write_bytes(path.read_bytes())
            first = replace(current, path=saved)
    # Recompile and reload under different boundaries. Check every output byte.
    cold = Pager(CheckedS4(vm, seed, root, 1, 2), template, 17, 7)
    result = list(cold.train(first, rows, 16, (root/'cold',)))[-1]
    if result[0].digest != current.digest or result[1] != predictions:
        raise AssertionError('cold restart')
    original = path.read_bytes()
    for raw in [original[:-1], original+b'!', bytes(32)+original[32:],
                original[:-1]+bytes([original[-1]^1])]:
        path.write_bytes(raw)
        forged = replace(current, digest=digest_file(path))
        rejected(pager.train(forged, rows, 16, ()), ValueError)
    path.write_bytes(original)
    for bad in [replace(current, epoch=1), replace(current, digest='0'*64)]:
        rejected(pager.train(bad, rows, 16, ()), ValueError)
    wrong = Pager(engine, replace(template, seed=458), 17, 5)
    rejected(wrong.train(current, rows, 16, ()), ValueError)
    # Simulate failure after writing some banks and again at the final reduction.
    before = set(root.iterdir())
    for method in ('compute_banks', 'reduce'):
        stream = pager.train(current, rows, 16, (path,))
        next(stream)
        real = getattr(engine, method)
        calls = 0

        def interrupt(*args):
            nonlocal calls
            calls += 1
            if method == 'reduce' or calls == 2:
                raise InterruptedError('injected')
            return real(*args)

        with patch.object(engine, method, interrupt):
            rejected(stream, InterruptedError)
        if path.read_bytes() != original or set(root.iterdir()) != before:
            raise AssertionError('incomplete rollback')
    # The verified file may have changed while the generator was suspended.
    resume = pager.train(first, rows, 16, (path,))
    next(resume)
    saved.write_bytes(original)
    rejected(resume, ValueError)
    if path.read_bytes() != original:
        raise AssertionError('stale residual committed')
    print('PASS paged global mean, graph parity, restart, tampering and interrupted writes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('vm', 'seed'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        check(args.vm, args.seed, Path(folder))
