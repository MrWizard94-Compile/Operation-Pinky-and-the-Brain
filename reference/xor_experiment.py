"""Bounded, floating-point XOR experiment using the scalar graph oracle."""
import json
import math
import random
import time
import tracemalloc

from reference_graph import Graph, Node

SAMPLES = ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0))
SEEDS = (11, 23, 47)
MAX_EPOCHS = 20000
RATE = 2.0


def network():
    nodes = [Node('x0', 'input'), Node('x1', 'input')]
    for j in range(3):
        for name in (f'w{j}0', f'w{j}1', f'b{j}'):
            nodes.append(Node(name, 'parameter'))
        nodes.extend([Node(f'a{j}', 'mul', ('x0', f'w{j}0')),
                      Node(f'c{j}', 'mul', ('x1', f'w{j}1')),
                      Node(f'd{j}', 'add', (f'a{j}', f'c{j}')),
                      Node(f'z{j}', 'add', (f'd{j}', f'b{j}')),
                      Node(f'h{j}', 'sigmoid', (f'z{j}',))])
    for name in ('v0', 'v1', 'v2', 'bias'):
        nodes.append(Node(name, 'parameter'))
    nodes.extend([Node(f'p{j}', 'mul', (f'h{j}', f'v{j}')) for j in range(3)])
    nodes.extend([Node('s0', 'add', ('p0', 'p1')),
                  Node('s1', 'add', ('s0', 'p2')),
                  Node('logit', 'add', ('s1', 'bias')),
                  Node('y', 'sigmoid', ('logit',))])
    return Graph(nodes, 'y')


def initialize(graph, seed):
    rng = random.Random(seed)
    return {name: rng.uniform(-1, 1) for name in sorted(graph.parameters)}


def metrics(graph, parameters):
    outputs = [graph.evaluate({'x0': x, 'x1': y}, parameters)['y']
               for x, y, _ in SAMPLES]
    loss = sum((p - row[2]) ** 2 for p, row in zip(outputs, SAMPLES)) / 8
    return loss, outputs


def step(graph, parameters):
    grad = dict.fromkeys(parameters, 0.0)
    for x, y, target in SAMPLES:
        prediction, partials = graph.differentiate({'x0': x, 'x1': y}, parameters)
        for name in grad:
            grad[name] += (prediction - target) * partials[name] / 4
    updated = {name: value - RATE * grad[name] for name, value in parameters.items()}
    if not all(math.isfinite(value) for value in updated.values()):
        raise ArithmeticError('nonfinite update')
    return updated


def accepted(outputs):
    return all(p <= 0.1 if row[2] == 0 else p >= 0.9
               for p, row in zip(outputs, SAMPLES))


def train(seed):
    graph = network()
    parameters = initialize(graph, seed)
    initial, _ = metrics(graph, parameters)
    for epoch in range(MAX_EPOCHS + 1):
        loss, outputs = metrics(graph, parameters)
        if accepted(outputs) or epoch == MAX_EPOCHS:
            return {'seed': seed, 'epochs': epoch, 'initial_loss': initial,
                    'final_loss': loss, 'outputs': outputs, 'passed': accepted(outputs)}
        parameters = step(graph, parameters)


def main():
    start = time.perf_counter()
    tracemalloc.start()
    results = [train(seed) for seed in SEEDS]
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(json.dumps({'results': results, 'elapsed_s': time.perf_counter() - start,
                      'python_traced_peak_bytes': peak}, indent=2, allow_nan=False))
    return 0 if all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
