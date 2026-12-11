"""Bounded, grant-free native XOR checkpoint experiment.

The host validates, persists and transports integer state; it never supplies
reference-computed parameters to the resumed guest. The oracle is comparison only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from fixed_experiment import S, evaluate, gradient, checked, div
from xor_experiment import MAX_EPOCHS, SAMPLES, SEEDS, initialize, network

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / 'probes/aether/xor_training_test.ae'
ORDER = ('b0', 'b1', 'b2', 'bias', 'v0', 'v1', 'v2', 'w00', 'w01',
         'w10', 'w11', 'w20', 'w21')
FIELDS = ('epoch', 'passed', 'y00', 'y01', 'y10', 'y11', *ORDER)
SPLITS = (100, 200, 300)
MAX_BYTES = 4096
# A deliberately bounded experiment envelope, not general Whole support.
WEIGHT_LIMIT = 10 * S
CONTRACT = {
    'version': 1,
    'graph': 'xor-2-3-1-sigmoid-v1',
    'numeric': 'whole-fixed-100000000-surrogate-v1',
    'optimizer': 'full-batch-mean-half-squared-rate-2-stateless-v1',
    'parameter_order': list(ORDER),
    'epoch_ceiling': MAX_EPOCHS,
}
MARKER = 'pinky-checkpoint-v1'
FOOTER = 'Aether 0.37.0 exited with 0'


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('integer outside checkpoint contract')
    return value


def validate(state):
    if type(state) is not dict or set(state) != set(CONTRACT) | {'seed', 'epoch', 'parameters'}:
        raise ValueError('unknown or missing checkpoint field')
    # Canonical JSON comparison is type-strict (True is not version 1).
    for key, expected in CONTRACT.items():
        if canonical(state[key]) != canonical(expected):
            raise ValueError(f'incompatible checkpoint {key}')
    integer(state['seed'], min(SEEDS), max(SEEDS))
    if state['seed'] not in SEEDS:
        raise ValueError('unknown initial seed')
    integer(state['epoch'], 0, MAX_EPOCHS)
    params = state['parameters']
    if type(params) is not list or len(params) != len(ORDER):
        raise ValueError('invalid parameter vector')
    for value in params:
        integer(value, -WEIGHT_LIMIT, WEIGHT_LIMIT)
    return state


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate checkpoint key')
        result[key] = value
    return result


def encode(state):
    validate(state)
    return canonical({'payload': state,
                      'sha256': hashlib.sha256(canonical(state)).hexdigest()}) + b'\n'


def decode(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError('checkpoint too large')
    try:
        envelope = json.loads(raw.decode('ascii'), object_pairs_hook=unique_object)
    except RecursionError as error:
        raise ValueError('checkpoint nesting too deep') from error
    if type(envelope) is not dict or set(envelope) != {'payload', 'sha256'}:
        raise ValueError('invalid checkpoint envelope')
    state = validate(envelope['payload'])
    if envelope['sha256'] != hashlib.sha256(canonical(state)).hexdigest():
        raise ValueError('checkpoint checksum mismatch')
    return state


def save(path, state):
    # Exclusive file in a private run directory; no overwriting prior evidence.
    with path.open('xb') as output:
        output.write(encode(state))
        output.flush()
        os.fsync(output.fileno())


def restore(path):
    with path.open('rb') as source:
        return decode(source.read(MAX_BYTES + 1))


def state_from_guest(seed, row):
    if len(row) != len(FIELDS):
        raise ValueError('invalid guest field count')
    integer(row[1], 0, 1)
    for y in row[2:6]:
        integer(y, 0, S)
    return validate({**CONTRACT, 'seed': seed, 'epoch': row[0],
                     'parameters': list(row[6:])})


def parse_guest(stdout, count):
    """The CLI itself may return success for a nonzero guest exit."""
    lines = stdout.splitlines()
    width = len(FIELDS) + 1
    if len(lines) != count * width + 1 or lines[-1] != FOOTER:
        raise ValueError(f'unexpected guest output or nonzero guest exit: '
                         f'{len(lines)} lines (expected {count * width + 1}), '
                         f'zero footer={bool(lines and lines[-1] == FOOTER)}')
    rows = []
    for start in range(0, count * width, width):
        if lines[start] != MARKER:
            raise ValueError('missing guest record marker')
        values = lines[start + 1:start + width]
        if not all(re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})', v) for v in values):
            raise ValueError('invalid guest integer')
        row = [checked(int(v)) for v in values]
        rows.append(row)
    return rows


def guest_source(requests):
    """Generate only integer literals from validated checkpoints and bounded caps."""
    kernel = KERNEL.read_text(encoding='utf-8').split('\nweave compare [', 1)[0]
    if not 1 <= len(requests) <= 9:
        raise ValueError('guest case count outside experiment budget')
    source = [kernel, '']
    for i, (state, cap) in enumerate(requests):
        validate(state)
        integer(cap, state['epoch'], MAX_EPOCHS)
        relative = cap - state['epoch']
        values = ' '.join(map(str, state['parameters']))
        source += [
            f'weave emit{i} [] -> Whole:',
            f'  bind p{i} <- make weights {values}',
            f'  bind t{i} <- call train borrow p{i} {relative}',
            f'  speak "{MARKER}\\n"',
            f'  bind relative{i} <- field borrow t{i} epoch',
            f'  bind absolute{i} <- sum relative{i} {state["epoch"]}',
            f'  speak render absolute{i}',
            '  speak "\\n"',
        ]
        for field in FIELDS[1:]:
            source += [f'  bind value{i}_{field} <- field borrow t{i} {field}',
                       f'  speak render value{i}_{field}',
                       '  speak "\\n"']
        source += ['  yield 0', '']
    source += ['weave main [] -> Whole:', '  bind mutable failures <- 0']
    for i in range(len(requests)):
        source += [f'  bind result{i} <- call emit{i}',
                   f'  revise failures <- sum failures result{i}']
    return '\n'.join(source + ['  yield failures', ''])


def run_guest(cli, directory, label, requests):
    src = directory / f'{label}.ae'
    artifact = directory / f'{label}.aeth'
    src.write_text(guest_source(requests), encoding='utf-8')
    subprocess.run([str(cli), 'compile', str(src), '--output', str(artifact)],
                   check=True, timeout=90)
    output = subprocess.run([str(cli), 'run', str(artifact)], check=True,
                            timeout=180, capture_output=True, text=True)
    if output.stderr:
        raise RuntimeError(f'guest wrote stderr: {output.stderr}')
    return parse_guest(output.stdout, len(requests))


def initial_state(seed):
    params = initialize(network(), seed)
    return validate({**CONTRACT, 'seed': seed, 'epoch': 0,
                     'parameters': [int(params[n] * S) for n in ORDER]})


def oracle(seed, caps):
    """Independent generic graph oracle, computed only for acceptance."""
    graph = network()
    p = {n: int(v*S) for n, v in initialize(graph, seed).items()}
    result = {}
    for epoch in range(max(caps) + 1):
        rows = [evaluate(graph, {'x0': x*S, 'x1': y*S}, p) for x, y, _ in SAMPLES]
        outputs = [v[graph.output] for v in rows]
        passed = all(y <= S//10 if t == 0 else y >= 9*S//10
                     for y, (_, _, t) in zip(outputs, SAMPLES))
        observation = [epoch, int(passed), *outputs, *[p[n] for n in ORDER]]
        if epoch in caps:
            result[epoch] = observation
        if passed:
            for cap in caps:
                if cap >= epoch:
                    result[cap] = observation
            break
        if epoch == max(caps):
            break
        totals = dict.fromkeys(ORDER, 0)
        for v, (_, _, target) in zip(rows, SAMPLES):
            for n, d in gradient(graph, v, target*S).items():
                totals[n] = checked(totals[n] + d)
        p = {n: checked(p[n] - div(checked(2*totals[n]), 4)) for n in ORDER}
    return result


def verify_row(row, seed, cap, expected):
    state_from_guest(seed, row)
    if row != expected:
        mismatches = [name for name, a, b in zip(FIELDS, row, expected) if a != b]
        raise ValueError(f'seed {seed} cap {cap} mismatches: {mismatches}')
    print(f'seed={seed} cap={cap} epoch={row[0]} passed={row[1]} '
          f'outputs={row[2:6]} exact_fields={len(FIELDS)}', flush=True)


def experiment(cli, directory):
    # Compare, never feed oracle values into resumed native computation.
    expected = {s: oracle(s, {split, split+1, MAX_EPOCHS})
                for s, split in zip(SEEDS, SPLITS)}
    before = run_guest(cli, directory, 'producer',
                       [(initial_state(s), split) for s, split in zip(SEEDS, SPLITS)])
    resumed = []
    for seed, split, row in zip(SEEDS, SPLITS, before):
        verify_row(row, seed, split, expected[seed][split])
        path = directory / f'seed-{seed}-partial.json'
        save(path, state_from_guest(seed, row))
        restored = restore(path)
        print(f'restored {path.name} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}',
              flush=True)
        resumed.extend((restored, cap) for cap in (split, split+1, MAX_EPOCHS))
    after = run_guest(cli, directory, 'consumer', resumed)
    terminal = []
    for (state, cap), row in zip(resumed, after):
        seed = state['seed']
        verify_row(row, seed, cap, expected[seed][cap])
        if cap == MAX_EPOCHS:
            if row[1] != 1:
                raise ValueError('resumed training did not converge')
            path = directory / f'seed-{seed}-terminal.json'
            save(path, state_from_guest(seed, row))
            terminal.append((restore(path), MAX_EPOCHS))
            print(f'restored {path.name} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}',
                  flush=True)
    final = run_guest(cli, directory, 'terminal', terminal)
    for (state, cap), row in zip(terminal, final):
        verify_row(row, state['seed'], cap, expected[state['seed']][cap])
    print(f'PASS: {len(before)+len(after)+len(final)} guest states, '
          f'{(len(before)+len(after)+len(final))*len(FIELDS)} exact fields, '
          'three separate compile/run processes, six disk round trips', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='pinky-checkpoint-') as directory:
        experiment(args.cli.resolve(strict=True), Path(directory))


if __name__ == '__main__':
    main()
