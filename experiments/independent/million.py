"""Packed execution for variable-width two-input ReLU blocks with a linear head (Q12, rate 1/4)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import islice
import math
from pathlib import Path
import random
import resource
import subprocess
import sys
import tempfile
import time

from neural_scaling_experiment import affine_baseline, dataset, mse, utilization
from scaled_neural import (FOOTER, PackedBanks, Q, Sample, State, canonical, child_env,
                           load_checkpoint, pack, save_checkpoint, unpack)
from precision import Master, check_update, validate_range, visible
from scaling_oracle import oracle_predictions, oracle_update, trunc
from train import WIDTH, initial, remaining

SINGLE = '105038db552cd08163672868c1cf8e2d8b938a6c565f7c8919ed943a41cee13b'
WORDS = 4 * WIDTH + 1


def routing(layout):
    """Map each hidden node to its own readout weight, independent of edge order."""
    model = layout.compile()
    hidden, output = layout.neurons[:-1], layout.neurons[-1]
    width = len(hidden)
    if (not width or layout.inputs != ('x', 'y') or layout.outputs != (output.id,)
            or output.operation != 'linear' or len(output.edges) != width
            or len(model.parameters) != 4*width+1
            or any(n.operation != 'relu' or tuple(e.source for e in n.edges) != layout.inputs
                   for n in hidden)):
        raise ValueError('unsupported packed topology')
    offsets = {edge.source: 4*(3*width+i) for i, edge in enumerate(output.edges)}
    if set(offsets) != {n.id for n in hidden}:
        raise ValueError('readout must cover each hidden node once')
    return tuple(offsets[n.id] for n in hidden)


def packed(seed, count, splits):
    template = initial(seed, 1, splits)
    keys = template.layout.compile().parameters
    expected = tuple(f'{k}{i}' for i in range(WIDTH) for k in 'xyb')
    if WIDTH != 96 or keys != expected + tuple(f'o{i}' for i in range(WIDTH)) + ('bias',):
        raise ValueError('incompatible block layout')
    rng = random.Random(seed)
    rotation = random.Random(seed + 17001)

    def banks():
        for _ in range(count):
            phase = rotation.random()
            weights = []
            for i in range(WIDTH):
                # Consume the original x and y draws to preserve the exact bias stream.
                rng.randint(-1400, 1400)
                rng.randint(-1400, 1400)
                angle = math.tau * (phase + i / WIDTH)
                weights.extend((round(.4*Q*math.cos(angle)), round(.4*Q*math.sin(angle)),
                                rng.randint(-640, 640)))
            yield State(tuple(weights) + (0,)*(WIDTH+1), (0,)*WORDS)

    identity = sha256(b'radial-v1' + template.dataset.encode()).hexdigest()
    return replace(template, banks=PackedBanks.build(banks(), WORDS), dataset=identity)


class Tiles:
    def __init__(self, cli, root, workers, tile):
        self.cli, self.root = cli.resolve(), root.resolve()
        self.workers, self.tile = workers, tile
        for name in ('tile', 'residual'):
            source = Path(__file__).resolve().with_name(name+'.ae')
            subprocess.run([self.cli, 'compile', source, '--output', self.root/(name+'.aeth')],
                           check=True, timeout=60, env=child_env(), stdout=subprocess.DEVNULL)

    def guest(self, name, payload, size, deadline):
        with tempfile.TemporaryDirectory(dir=self.root) as path:
            inp, out = Path(path)/'input', Path(path)/'output'
            inp.mkdir()
            out.mkdir()
            (inp/'input.bin').write_bytes(payload)
            proc = subprocess.run([self.cli, 'run', self.root/(name+'.aeth'),
                                   '--grant-read', inp, '--grant-write', out],
                                  cwd=path, env=child_env(), timeout=min(60, remaining(deadline)),
                                  capture_output=True)
            if proc.returncode or proc.stderr or proc.stdout.decode().splitlines() != [FOOTER+str(size)]:
                raise RuntimeError((name, proc.stderr[:500], proc.stdout[:200]))
            result = (out/'output.bin').read_bytes()
            if len(result) != size:
                raise ValueError('tile output length')
            return result

    def reduce(self, parts, rows, deadline):
        count = len(parts)
        means, errors = [], []
        # Each reduction contains complete rows. Never average rounded partial means.
        stride = max(1, 32768 // (count+1))
        for start in range(0, len(rows), stride):
            chunk = rows[start:start+stride]
            cells = [count]
            for i, row in enumerate(chunk, start):
                cells.append(row.targets[0])
                cells.extend(p[i] for p in parts)
            result = unpack(self.guest('residual', pack(cells), 8*len(chunk), deadline))
            for i, row in enumerate(chunk):
                mean, error = result[2*i:2*i+2]
                offset = 2+i*(count+1)
                if mean != trunc(sum(cells[offset:offset+count]), count) or error != mean-row.targets[0]:
                    raise AssertionError('reduction parity')
                means.append(mean)
                errors.append(error)
        return tuple(means), tuple(errors)

    def compute_banks(self, state, rows, deadline, train=(), errors=()):
        """Evaluate and verify independent banks before the global mean."""
        started = time.monotonic()
        fine = isinstance(state, Master)
        source = state.masters if fine else state.banks
        count = len(source)
        routes = routing(state.layout)
        words = 4*len(routes)+1
        bank_size = 8*words
        if (not count or not rows or not isinstance(source, PackedBanks)
                or source.width != words or state.loss != 0 or state.rate != Q//4
                or len(train) != len(errors) or any(len(r.features) != 2 or len(r.targets) != 1
                                                   for r in (*train, *rows))):
            raise ValueError('tile contract')
        if fine:
            validate_range(rows, train, errors, len(routes))
        batch = pack(v for r, e in zip(train, errors) for v in (*r.features, e))
        features = pack(v for r in rows for v in r.features)
        base = 16+4*len(routes)
        boundary = base+len(batch)
        prefix = pack((boundary, boundary+len(features), base, int(fine), *routes)) + batch + features
        stride = bank_size + 4*len(rows)

        def dispatch(i):
            n = min(self.tile, count-i)
            data = source.data[i*bank_size:(i+n)*bank_size]
            return i, self.guest('tile', prefix+data, n*stride, deadline)

        dispatched = time.monotonic()
        learned, parts = bytearray(), []
        starts = iter(range(0, count, self.tile))
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while window := tuple(islice(starts, 4*self.workers)):
                for i, result in pool.map(dispatch, window):
                    if i != len(parts):
                        raise AssertionError('tile order')
                    for j in range(0, len(result), stride):
                        learned.extend(result[j:j+bank_size])
                        parts.append(unpack(result[j+bank_size:j+stride]))
        banks = PackedBanks(bytes(learned), words)
        del learned
        if len(banks) != count or (not train and banks != source):
            raise AssertionError('inference or cardinality')
        checked = time.monotonic()
        self.check_banks(state, rows, train, errors, banks, parts)
        phases = dict(prepare_s=dispatched-started, dispatch_s=checked-dispatched,
                      verify_s=time.monotonic()-checked, tile_calls=(count+self.tile-1)//self.tile)
        return banks, parts, phases

    def execute(self, state, rows, deadline, train=(), errors=()):
        banks, parts, phases = self.compute_banks(state, rows, deadline, train, errors)
        fine = isinstance(state, Master)
        reduced = time.monotonic()
        means, residuals = self.reduce(parts, rows, deadline)
        self.phases = dict(**phases, reduction_s=time.monotonic()-reduced,
                           reduction_calls=math.ceil(len(rows)/max(1, 32768//(len(parts)+1))))
        updated = replace(state, masters=banks) if fine else replace(state, banks=banks)
        return replace(updated, epoch=state.epoch+int(bool(train))), means, residuals

    def check_banks(self, state, rows, train, errors, banks, parts):
        fine = isinstance(state, Master)
        source = state.masters if fine else state.banks
        count = len(source)
        for i, bank in enumerate(banks):
            if oracle_predictions(state.layout, visible(bank) if fine else bank, rows) != parts[i]:
                raise AssertionError(('prediction', i))
            if train and (count <= 32 or i in (0, count//2, count-1)):
                before = source[i]
                if fine:
                    if check_update(state.layout, before, train, errors) != bank:
                        raise AssertionError(('master optimizer', i))
                    continue
                scores = oracle_predictions(state.layout, before, train)
                local = tuple(Sample(r.features, (s-e,)) for r, s, e in zip(train, scores, errors))
                if oracle_update(state.layout, before, local, state.rate, 0) != bank:
                    raise AssertionError(('optimizer', i))


def trial(vm, directory, count):
    start = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = start+1800
    train, valid, hold = dataset(331)
    train = train[:16]
    parent = packed(331, count, (train, valid, hold))
    state, scores, errors = vm.execute(parent, train, deadline)
    if any(scores):
        raise AssertionError('nonzero initial readout')
    history, checkpoints = [mse(scores, train)], []
    for epoch in range(1, 5):
        rows = train+valid+hold if epoch == 4 else train
        state, scores, errors = vm.execute(state, rows, deadline, train, errors)
        history.append(mse(scores[:16], train))
        print(count, epoch, history[-1], time.monotonic()-start, file=sys.stderr, flush=True)
        if epoch in (2, 4):
            path = directory/f's4-{count}-{epoch}.bin'
            save_checkpoint(path, state)
            digest = sha256(path.read_bytes()).hexdigest()
            if count == 1 and epoch == 4 and digest != SINGLE:
                raise AssertionError('historical single block parity')
            restored = load_checkpoint(path, parent)
            if restored != state:
                raise AssertionError('recovery')
            state = restored
            del restored
            checkpoints.append(dict(epoch=epoch, sha256=digest, bytes=path.stat().st_size))
            if epoch == 2:
                state, replay, errors = vm.execute(state, train, deadline)
                if scores != replay:
                    raise AssertionError('midpoint predictions')
    hidden = head = changed_blocks = 0
    for a, b in zip(parent.banks, state.banks, strict=True):
        changed = [x != y for x, y in zip(a.weights, b.weights, strict=True)]
        hidden += sum(changed[:3*WIDTH])
        head += sum(changed[3*WIDTH:])
        changed_blocks += any(changed)
    initial_mse, final = mse((0,)*len(hold), hold), mse(scores[32:], hold)
    stats = utilization(usage, time.monotonic()-start)
    passed = (hidden and head and final <= .5*initial_mse and stats['wall_s'] <= 1800
              and stats['peak_host_rss_kib'] <= 393216 and stats['peak_child_rss_kib'] <= 262144)
    return dict(blocks=count, seed=331, neurons=count*(WIDTH+1), connections=3*WIDTH*count,
                fixed_inputs=count, parameters=WORDS*count, batch=16, workers=vm.workers,
                tile=vm.tile, training=history, validation=mse(scores[16:32], valid),
                heldout=final, initial=initial_mse, affine=affine_baseline(train, hold),
                checkpoints=checkpoints, changed_hidden=hidden, changed_head=head,
                changed_blocks=changed_blocks, passed=bool(passed), **stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--workers', type=int, choices=range(1, 9), default=8)
    parser.add_argument('--tile', type=int, choices=range(1, 17), default=8)
    parser.add_argument('--blocks', type=int, default=17)
    args = parser.parse_args()
    if args.blocks <= 0:
        parser.error('positive block count required')
    args.directory.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        engine = Tiles(args.cli, Path(tmp), args.workers, args.tile)
        record = trial(engine, args.directory, args.blocks)
        print(canonical(record).decode(), flush=True)
        if not record['passed']:
            raise SystemExit('trial gate failed')
