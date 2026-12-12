"""Manual M6 proposals on the archived S4 model. NumPy is a verifier only."""
import argparse
from hashlib import sha256
import lzma
from pathlib import Path
import resource
import sys
import tempfile
import time

import numpy as np

from audit_million import div, pages
from governed_mutation import Edit, MutationCandidate, ScoreCard
from million import Tiles, packed
from neural_plasticity import neural_governor
from neural_scaling_experiment import dataset, mse, utilization
from scaled_neural import Edge, Neuron, Q, canonical, load_checkpoint, save_checkpoint

SOURCE = 'f440a9185168ea8af1f83a1c35f7e1d61676b35f1fdabeb9220f453bda760850'
EXTRA = Neuron('extra', 'extension', 'relu', 'extra.bias',
               (Edge('extra.x', 'x', 'extra.x'), Edge('extra.y', 'y', 'extra.y')))
GROW = (Edit('add_neuron', 'extra', (EXTRA,)),
        Edit('add_edge', 'z', (Edge('extra.out', 'extra', 'extra.out'),)),
        Edit('set_weight', 'extra.x', (Q//2,)))
PRUNE = (Edit('remove_edge', 'z', ('extra.out',)), Edit('remove_neuron', 'extra'))


def matrix(state):
    return np.frombuffer(state.banks.data, dtype='<i4').reshape(len(state.banks), 2, -1)


def indices(layout):
    """Independent order: follow edges from the output back to their producers."""
    slots = {key: i for i, key in enumerate(layout.compile().parameters)}
    nodes = {node.id: node for node in layout.neurons}
    output = nodes[layout.outputs[0]]
    sources = [nodes[e.source] for e in output.edges]
    x, y = ({n.id: {e.source: slots[e.parameter] for e in n.edges}[key]
             for n in sources} for key in layout.inputs)
    return ([x[n.id] for n in sources], [y[n.id] for n in sources],
            [slots[n.bias] for n in sources], [slots[e.parameter] for e in output.edges],
            slots[output.bias])


def verify(state, rows, updated=None):
    """Check exact predictions and optionally every weight and optimizer cell."""
    x, y = np.array([row.features for row in rows], dtype=np.int64).T
    ix, iy, ib, io, bias = indices(state.layout)
    cells = matrix(state)

    def hidden(w):
        a = div(w[:, None, ix]*x[None, :, None])
        a += div(w[:, None, iy]*y[None, :, None])
        return np.maximum(0, a+w[:, None, ib])

    totals = np.zeros(len(rows), dtype=np.int64)
    for section in pages(len(cells)):
        w = cells[section, 0].astype(np.int64)
        totals += div(hidden(w)*w[:, None, io]).sum(axis=(0, 2)) + w[:, bias].sum()
    scores = div(totals, len(cells))
    if updated is not None:
        target = matrix(updated)
        if (state.layout != updated.layout or cells.shape != target.shape
                or updated.epoch != state.epoch+1):
            raise AssertionError('update identity')
        err = scores-np.array([r.targets[0] for r in rows], dtype=np.int64)
        for section in pages(len(cells)):
            w, old = cells[section].astype(np.int64).transpose(1, 0, 2)
            h = hidden(w)
            delta = div(err[None, :, None]*w[:, None, io])*(h > 0)
            g = np.empty_like(w)
            g[:, ix] = div(delta*x[None, :, None]).sum(axis=1)
            g[:, iy] = div(delta*y[None, :, None]).sum(axis=1)
            g[:, ib] = delta.sum(axis=1)
            g[:, io] = div(h*err[None, :, None]).sum(axis=1)
            g[:, bias] = err.sum()
            v = div(old, 2) + div(g, len(rows))
            if (not np.array_equal(v, target[section, 1])
                    or not np.array_equal(w-div(v, 4), target[section, 0])):
                raise AssertionError('independent update mismatch')
    return tuple(scores.tolist())


def decide(parent, name, edits, valid, hold, log):
    def evaluator(rows):
        expected = verify(parent, rows)

        def score(candidate):
            actual = verify(candidate, rows)
            misses = tuple(str(i) for i, pair in enumerate(zip(expected, actual, strict=True))
                           if pair[0] != pair[1])
            return ScoreCard(len(rows), len(rows)-len(misses), misses)
        return score

    governor = neural_governor(parent, evaluator(valid), evaluator(hold))
    governor.propose(MutationCandidate(name, edits))
    result, _ = governor.validate(name)
    if not result.ok:
        raise AssertionError(result.reason)
    governor.score_select(name)
    scores = governor.score_held_out(name)
    reason = 'exact on both splits'
    try:
        governor.publish(name)
    except ValueError as exc:
        if not str(exc).startswith('publish requires exact'):
            raise
        reason = str(exc)
    accepted = governor.state(name).published
    if accepted != (scores.select.exact and scores.held_out.exact):
        raise AssertionError('gate mismatch')
    log.append(dict(proposal=name, accepted=accepted, reason=reason,
                    validation_misses=len(scores.select.mismatches),
                    heldout_misses=len(scores.held_out.mismatches)))
    return governor.published_graph(name) if accepted else None


def preserve(parent, grown):
    before = parent.layout.compile().parameters
    after = grown.layout.compile().parameters
    keep = [after.index(k) for k in before]
    src, dst = matrix(parent), matrix(grown)
    for section in pages(len(src)):
        if not np.array_equal(src[section], dst[section][:, :, keep]):
            raise AssertionError('compatible pair lost')
    return len(before)*len(src)


def compare(vm, parent, folder, deadline):
    train, valid, hold = dataset(parent.seed)
    train = train[:16]
    rows = train+valid+hold
    log = []
    grown = decide(parent, 'expand', GROW, valid, hold, log)
    if grown is None:
        raise AssertionError('growth rejected')
    kept = preserve(parent, grown)
    rollback = decide(grown, 'undo', PRUNE, valid, hold, log)
    if rollback != parent:
        raise AssertionError('rollback')
    path = folder/'rollback.bin'
    save_checkpoint(path, rollback)
    rollback_sha = sha256(path.read_bytes()).hexdigest()
    del rollback
    if decide(parent, 'damage', (Edit('set_weight', 'bias', (2*Q,)),), valid, hold, log) is not None:
        raise AssertionError('corrupt readout published')

    def metrics(scores):
        return dict(train=mse(scores[:16], train), validation=mse(scores[16:32], valid),
                    heldout=mse(scores[32:], hold))

    def step(state, name):
        print(name, 'forward', file=sys.stderr, flush=True)
        _, pred, residual = vm.execute(state, train, deadline)
        del _
        print(name, 'backward', file=sys.stderr, flush=True)
        updated, scores, _ = vm.execute(state, rows, deadline, train, residual)
        if verify(state, train, updated) != pred or verify(updated, rows) != scores:
            raise AssertionError('native/oracle prediction mismatch')
        print(name, 'verified', file=sys.stderr, flush=True)
        return updated, metrics(scores)

    static, baseline = step(parent, 'static')
    learned, expanded = step(grown, 'grown')
    preserved_after = preserve(static, learned)
    index = learned.layout.compile().parameters.index('extra.out')
    changed = int(np.count_nonzero(matrix(learned)[:, 0, index]))
    if not changed:
        raise AssertionError('added connections never updated')
    path = folder/'expanded.bin'
    save_checkpoint(path, learned)
    restored = load_checkpoint(path, grown)
    if restored != learned:
        raise AssertionError('expanded checkpoint')
    del restored
    pruned = decide(learned, 'prune-learned', PRUNE, valid, hold, log)
    if pruned is not None and pruned != static:
        raise AssertionError('pruning changed retained state')
    n = len(parent.banks)
    return dict(seed=parent.seed, blocks=n, decisions=log, preserved=kept,
                matching_static_after_step=preserved_after, changed_new_edges=changed,
                expanded_neurons=n*len(grown.layout.neurons),
                expanded_parameters=n*grown.banks.width,
                expanded_connections=n*grown.layout.compile().connections,
                original=metrics(verify(parent, rows)), static=baseline, expanded=expanded,
                rollback_sha256=rollback_sha, checkpoint_bytes=path.stat().st_size,
                checkpoint_sha256=sha256(path.read_bytes()).hexdigest())


def run(cli, source, folder):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    train, valid, hold = dataset(331)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'original.bin'
        path.write_bytes(lzma.decompress(source.read_bytes()))
        if sha256(path.read_bytes()).hexdigest() != SOURCE:
            raise ValueError('unexpected parent checkpoint')
        parent = load_checkpoint(path, packed(331, 10310, (train[:16], valid, hold)))
        vm = Tiles(cli, Path(tmp), 8, 8)
        folder.mkdir(parents=True, exist_ok=True)
        result = compare(vm, parent, folder, start+1800)
        if result['rollback_sha256'] != SOURCE:
            raise AssertionError('rollback digest')
    stats = utilization(usage, time.monotonic()-start)
    passed = (stats['wall_s'] <= 1800 and stats['peak_host_rss_kib'] <= 524288
              and stats['peak_child_rss_kib'] <= 262144)
    print(canonical(dict(**result, **stats, passed=passed)).decode())
    if not passed:
        raise SystemExit('budget exceeded')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--source', type=Path, default=Path('docs/s4-10310-4.bin.xz'))
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    run(args.cli, args.source, args.directory)
