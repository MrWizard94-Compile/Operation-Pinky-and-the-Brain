"""Run a data-driven, bounded Aether scalar DAG against the independent oracle.

The host encodes fixtures and compares results. It does not generate the graph
arithmetic, evaluate a guest node or substitute for execution.
"""
import argparse
from dataclasses import dataclass
from pathlib import Path
import random
import re
import subprocess
import tempfile

from fixed_experiment import S, checked, evaluate, gradient, mul
from reference_graph import Graph, Node
from xor_experiment import SEEDS, SAMPLES, initialize, network

KERNEL = Path(__file__).resolve().parents[1] / 'probes/aether/scalar_graph.ae'
OPS = {'input': 0, 'parameter': 1, 'add': 2, 'mul': 3, 'sigmoid': 4}
MAX_NODES, MAX_BINDING, UNUSED = 64, 10*S, 255
FOOTER = 'Aether 0.37.0 exited with '


@dataclass(frozen=True)
class Case:
    name: str
    graph: Graph
    inputs: dict
    parameters: dict
    target: int


def binding(value):
    if type(value) is not int or not -MAX_BINDING <= value <= MAX_BINDING:
        raise ValueError('binding outside admission range')
    return value


def row(op, a=UNUSED, b=UNUSED, value=0):
    binding(value)
    return bytes((op, a, b, int(value < 0))) + abs(value).to_bytes(4, 'big')


def descriptor(case):
    g = case.graph
    if not 1 <= len(g.nodes) <= MAX_NODES:
        raise ValueError('node budget')
    if set(case.inputs) != g.inputs or set(case.parameters) != g.parameters:
        raise ValueError('incorrect binding inventory')
    binding(case.target)
    indices = {node.name: i for i, node in enumerate(g.nodes)}
    data = bytearray()
    for n in g.nodes:
        args = [indices[x] for x in n.args] + [UNUSED]*(2-len(n.args))
        value = case.inputs[n.name] if n.op == 'input' else (
            case.parameters[n.name] if n.op == 'parameter' else 0)
        data.extend(row(OPS[n.op], *args, value))
    return bytes(data), indices[g.output], case.target


def full_adjoints(graph, values, target):
    """Separate full-node inspection oracle; original parameter oracle retained."""
    g = {n.name: 0 for n in graph.nodes}
    g[graph.output] = checked(values[graph.output]-target)
    for n in reversed(graph.nodes):
        d = g[n.name]
        if n.op == 'add':
            terms = [(n.args[0], d), (n.args[1], d)]
        elif n.op == 'mul':
            a, b = n.args
            terms = [(a, mul(d, values[b])), (b, mul(d, values[a]))]
        elif n.op == 'sigmoid':
            y = values[n.name]
            terms = [(n.args[0], mul(d, mul(y, S-y)))]
        else:
            terms = []
        for name, contribution in terms:
            g[name] = checked(g[name]+contribution)
    return g


def expected(case):
    g = case.graph
    values = evaluate(g, case.inputs, case.parameters)
    adjoints = full_adjoints(g, values, case.target)
    if {p: adjoints[p] for p in g.parameters} != gradient(g, values, case.target):
        raise ValueError('independent reference parameter disagreement')
    return [(values[n.name], adjoints[n.name]) for n in g.nodes]


def positive_cases():
    g = network()
    for seed in SEEDS:
        p = {n: int(x*S) for n, x in initialize(g, seed).items()}
        for x, y, target in SAMPLES:
            yield Case(f'xor-{seed}-{x}{y}', g, {'x0': x*S, 'x1': y*S}, p, target*S)
    yield Case('single-leaf', Graph([Node('x', 'input')], 'x'), {'x': -S}, {}, S)
    yield Case('shared-multiply', Graph([
        Node('x', 'input'), Node('p', 'parameter'), Node('square', 'mul', ('p', 'p')),
        Node('product', 'mul', ('x', 'square')), Node('sum', 'add', ('product', 'product')),
    ], 'sum'), {'x': S//2}, {'p': -S//2}, 0)
    yield Case('nonlast-disconnected', Graph([
        Node('x', 'input'), Node('p', 'parameter'), Node('first', 'add', ('x', 'p')),
        Node('unused', 'parameter'), Node('later', 'mul', ('first', 'unused')),
    ], 'first'), {'x': S//2}, {'p': -S//4, 'unused': 3*S}, -S)
    for sign in (-1, 1):
        yield Case(f'saturation-{sign}', Graph([
            Node('x', 'input'), Node('p', 'parameter'), Node('z', 'add', ('x', 'p')),
            Node('y', 'sigmoid', ('z',)),
        ], 'y'), {'x': sign*8*S}, {'p': sign*8*S}, (0 if sign > 0 else S))
    # Exercise both signs beyond 32 bits while avoiding checked multiplication
    # overflow in the backward pass. This extends the original corpus.
    yield Case('wide-whole', Graph([
        Node('x', 'input'), Node('p', 'parameter'), Node('negative', 'mul', ('x', 'p')),
        Node('positive', 'mul', ('x', 'x')), Node('z', 'add', ('negative', 'positive')),
        Node('y', 'sigmoid', ('z',)),
    ], 'y'), {'x': 10*S}, {'p': -10*S}, S)
    # Capacity edge with safe growth: one leaf, 63 sigmoid nodes.
    nodes = [Node('x', 'input')]
    for i in range(1, MAX_NODES):
        nodes.append(Node(f'n{i}', 'sigmoid', (nodes[-1].name,)))
    yield Case('capacity-64', Graph(nodes, nodes[-1].name), {'x': S//3}, {}, S)
    # Reproducible alternative DAGs: one operation sequence, many actual edge
    # lists and lengths; force shared/overlapping branches without huge values.
    for seed in (101, 203, 307, 409, 503):
        rng = random.Random(seed)
        nodes = [Node('x', 'input'), Node('p', 'parameter')]
        for i in range(2, rng.randint(8, 21)):
            op = rng.choice(('add', 'mul', 'sigmoid'))
            args = tuple(rng.choice(nodes).name for _ in range(Graph.ARITY[op]))
            nodes.append(Node(f'n{i}', op, args))
        yield Case(f'dag-{seed}', Graph(nodes, nodes[-1].name),
                   {'x': rng.randint(-S//4, S//4)}, {'p': rng.randint(-S//4, S//4)}, S//2)


def negative_cases():
    leaf = row(0, value=S)
    bad = [
        ('empty', b'', 0, 0, 10),
        ('truncated', leaf[:-1], 0, 0, 10),
        ('over-capacity', leaf*(MAX_NODES+1), 0, 0, 10),
        ('negative-output', leaf, -1, 0, 11),
        ('output-out-of-range', leaf, 1, 0, 11),
        ('target-low', leaf, 0, -MAX_BINDING-1, 12),
        ('target-high', leaf, 0, MAX_BINDING+1, 12),
        ('unknown-op', row(5), 0, 0, 13),
        ('leaf-operands', row(0, 0), 0, 0, 14),
        ('self-dependency', leaf+row(2, 0, 1), 1, 0, 14),
        ('forward-dependency', leaf+row(3, 2, 0)+leaf, 1, 0, 14),
        ('unary-extra-edge', leaf+row(4, 0, 0), 1, 0, 14),
        ('binary-missing-edge', leaf+row(2, 0), 1, 0, 14),
        ('operation-payload', leaf+row(4, 0, value=1), 1, 0, 15),
        ('invalid-sign', bytes((0, 255, 255, 2))+bytes(4), 0, 0, 15),
        ('negative-zero', bytes((0, 255, 255, 1))+bytes(4), 0, 0, 15),
        ('excess-magnitude', bytes((0, 255, 255, 0))+(MAX_BINDING+1).to_bytes(4,'big'), 0, 0, 15),
    ]
    yield from bad
    yield ('arithmetic-overflow', row(0, value=MAX_BINDING)+row(1, value=MAX_BINDING)
           +row(3, 0, 1)+row(3, 2, 2), 3, 0, 'overflow')


def guest_source(data, output, target):
    if type(data) is not bytes or len(data) > 8*(MAX_NODES+1):
        raise ValueError('fixture envelope')
    if type(output) is not int or type(target) is not int:
        raise ValueError('invalid integer literal')
    checked(output)
    checked(target)
    return KERNEL.read_text(encoding='utf-8') + (
        f'\nweave main [] -> Whole:\n  bind descriptor <- bytes "{data.hex()}"\n'
        f'  yield call execute_graph borrow descriptor {output} {target}\n')


def parse_success(stdout, count, output):
    lines = stdout.splitlines()
    if len(lines) != 2*count+4 or lines[:3] != ['graph-v1', str(count), str(output)] or lines[-1] != FOOTER+'0':
        raise ValueError(f'invalid graph report: lines={len(lines)}, expected={2*count+4}, footer={lines[-1:]!r}')
    tokens = lines[3:-1]
    if not all(re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})', v) for v in tokens):
        raise ValueError('invalid graph result integer')
    values = [checked(int(v)) for v in tokens]
    return list(zip(values[::2], values[1::2]))


def run_guest(cli, directory, label, data, output, target, *,
              compile_timeout=60, run_timeout=60):
    source = directory / f'{label}.ae'
    artifact = directory / f'{label}.aeth'
    source.write_text(guest_source(data, output, target), encoding='utf-8')
    compiled = subprocess.run([str(cli), 'compile', str(source), '--output', str(artifact)],
                              timeout=compile_timeout, capture_output=True, text=True)
    if compiled.returncode or compiled.stderr:
        raise RuntimeError(f'{label}: seed compile failed: {compiled.stderr!r} {compiled.stdout!r}')
    return subprocess.run([str(cli), 'run', str(artifact)], timeout=run_timeout,
                          capture_output=True, text=True)


def experiment(cli, directory):
    count = fields = rejected = 0
    for case in positive_cases():
        data, index, target = descriptor(case)
        result = run_guest(cli, directory, case.name, data, index, target)
        if result.returncode or result.stderr:
            raise RuntimeError(f'{case.name}: guest execution failed: {result.stderr}')
        rows = parse_success(result.stdout, len(case.graph.nodes), index)
        want = expected(case)
        if rows != want:
            mismatches = [(n.name, a, b) for n, a, b in zip(case.graph.nodes, rows, want) if a != b]
            raise ValueError(f'{case.name}: {mismatches}')
        count += 1
        fields += 2*len(rows)
        print(f'PASS {case.name}: nodes={len(rows)} fields={2*len(rows)} output={rows[index][0]}', flush=True)
    for label, data, output, target, status in negative_cases():
        result = run_guest(cli, directory, label, data, output, target)
        if status == 'overflow':
            if not result.returncode or 'overflow' not in result.stderr.lower() or result.stdout:
                raise ValueError(f'{label}: expected checked runtime overflow, got {result.stderr!r}')
        elif result.returncode or result.stderr or result.stdout.splitlines() != [FOOTER+str(status)]:
            raise ValueError(f'{label}: expected native rejection {status}, got {result.stdout!r}, {result.stderr!r}')
        rejected += 1
        print(f'PASS reject {label}: {status}', flush=True)
    print(f'PASS: {count} graphs, {fields} exact node values/adjoints, {rejected} negative cases', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='pinky-graph-') as directory:
        experiment(args.cli.resolve(strict=True), Path(directory))


if __name__ == '__main__':
    main()
