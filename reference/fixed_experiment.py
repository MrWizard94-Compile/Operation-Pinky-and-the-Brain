"""Exploratory Whole-compatible fixed-point graph training (not Aether VM)."""
import json
import math
from xor_experiment import network, initialize, SAMPLES, SEEDS, MAX_EPOCHS

S = 100_000_000
MIN, MAX = -(1 << 63), (1 << 63) - 1


def checked(n):
    if type(n) is not int or not MIN <= n <= MAX:
        raise OverflowError('Whole range')
    return n


def div(a, b):
    checked(a)
    checked(b)
    q = abs(a) // abs(b)
    return checked(-q if (a < 0) != (b < 0) else q)


def mul(a, b):
    return div(checked(a * b), S)


def sigmoid(z):
    if z >= 16*S:
        return S
    if z <= -16*S:
        return 0
    r = div(abs(z), 32)
    term = S
    e = S
    for k in range(1, 9):
        term = div(mul(term, -r), k)
        e = checked(e + term)
    for _ in range(5):
        e = mul(e, e)
    return div(checked(S*S if z >= 0 else e*S), checked(S+e))


def evaluate(graph, inputs, params):
    v = {}
    for n in graph.nodes:
        if n.op == 'input':
            value = inputs[n.name]
        elif n.op == 'parameter':
            value = params[n.name]
        elif n.op == 'add':
            value = checked(v[n.args[0]] + v[n.args[1]])
        elif n.op == 'mul':
            value = mul(v[n.args[0]], v[n.args[1]])
        elif n.op == 'sigmoid':
            value = sigmoid(v[n.args[0]])
        else:
            raise ValueError(n.op)
        v[n.name] = checked(value)
    return v


def gradient(graph, v, target):
    g = dict.fromkeys(v, 0)
    g[graph.output] = checked(v[graph.output] - target)
    for n in reversed(graph.nodes):
        d = g[n.name]
        if n.op == 'add':
            terms = [(a, d) for a in n.args]
        elif n.op == 'mul':
            a, b = n.args
            terms = [(a, mul(d, v[b])), (b, mul(d, v[a]))]
        elif n.op == 'sigmoid':
            y = v[n.name]
            terms = [(n.args[0], mul(d, mul(y, S-y)))]
        else:
            continue
        for a, delta in terms:
            g[a] = checked(g[a] + delta)
    return {p: g[p] for p in graph.parameters}


def train(seed):
    graph = network()
    params = {p: int(x*S) for p, x in initialize(graph, seed).items()}
    for epoch in range(MAX_EPOCHS+1):
        rows = [evaluate(graph, {'x0': x*S, 'x1': y*S}, params) for x,y,_ in SAMPLES]
        outputs = [v[graph.output] for v in rows]
        passed = all(p <= S//10 if row[2] == 0 else p >= 9*S//10 for p,row in zip(outputs,SAMPLES))
        if passed or epoch == MAX_EPOCHS:
            return {'seed': seed, 'epochs': epoch, 'outputs_whole': outputs, 'passed': passed}
        total = dict.fromkeys(params, 0)
        for v, (_, _, target) in zip(rows, SAMPLES):
            for p, d in gradient(graph, v, target*S).items():
                total[p] = checked(total[p] + d)
        params = {p: checked(value - div(checked(2*total[p]), 4)) for p,value in params.items()}


def main():
    error = max(abs(sigmoid(i*S//100)/S - 1/(1+math.exp(-i/100))) for i in range(-1600,1601))
    results = [train(seed) for seed in SEEDS]
    print(json.dumps({'scale': S, 'grid_max_sigmoid_error': error, 'results': results}, indent=2))
    return 0 if error <= 1e-5 and all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
