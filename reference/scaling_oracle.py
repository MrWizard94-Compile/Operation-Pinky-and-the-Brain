"""Independent graph-level reference and numerical checks for native scaling."""

from __future__ import annotations

from collections import defaultdict

from scaled_neural import Q, State


def trunc(value, divisor):
    return (abs(value) // divisor) * (-1 if value < 0 else 1)


def quantized(left, right):
    return trunc(left * right, Q)


def graph_forward(layout, bindings, weights, multiply):
    activations = dict(zip(layout.inputs, bindings))
    for neuron in layout.neurons:
        activation = weights[neuron.bias] + sum(
            multiply(weights[edge.parameter], activations[edge.source]) for edge in neuron.edges
        )
        activations[neuron.id] = max(0, activation) if neuron.operation == "relu" else activation
    return activations


def oracle_update(layout, state, training, rate, loss):
    keys = layout.compile().parameters
    weights = dict(zip(keys, state.weights))
    combined = defaultdict(int)
    for item in training:
        saved = graph_forward(layout, item.features, weights, quantized)
        derivatives = defaultdict(int)
        for name, expected in zip(layout.outputs, item.targets):
            error = saved[name] - expected
            derivatives[name] = min(Q, max(-Q, error)) if loss else error
        for neuron in reversed(layout.neurons):
            delta = derivatives[neuron.id]
            if neuron.operation == "relu" and saved[neuron.id] == 0:
                delta = 0
            combined[neuron.bias] += delta
            for edge in neuron.edges:
                combined[edge.parameter] += quantized(delta, saved[edge.source])
                derivatives[edge.source] += quantized(delta, weights[edge.parameter])
    velocity = tuple(trunc(old, 2) + trunc(combined[key], len(training))
                     for key, old in zip(keys, state.momentum))
    return State(tuple(weight - quantized(rate, speed) for weight, speed in zip(state.weights, velocity)),
                 velocity)


def oracle_predictions(layout, state, examples):
    weights = dict(zip(layout.compile().parameters, state.weights))
    results = []
    for item in examples:
        saved = graph_forward(layout, item.features, weights, quantized)
        results.extend(saved[name] for name in layout.outputs)
    return tuple(results)


def real_loss(layout, examples, weights, loss=0):
    total = 0.0
    for item in examples:
        saved = graph_forward(layout, tuple(value / Q for value in item.features),
                              weights, lambda a, b: a * b)
        for name, target in zip(layout.outputs, item.targets):
            r = abs(saved[name] - target / Q)
            total += r - 0.5 if loss and r > 1 else 0.5 * r * r
    return total / len(examples)


def finite_difference(layout, examples, state, loss=0):
    weights = dict(zip(layout.compile().parameters, (value / Q for value in state.weights)))
    gradient = []
    epsilon = 1e-5
    for key, value in weights.items():
        weights[key] = value + epsilon
        up = real_loss(layout, examples, weights, loss)
        weights[key] = value - epsilon
        down = real_loss(layout, examples, weights, loss)
        weights[key] = value
        gradient.append((up - down) / (2 * epsilon))
    return tuple(gradient)
