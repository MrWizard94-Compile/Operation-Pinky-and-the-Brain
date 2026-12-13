"""Optional Q20 master state for Q12 tiles. Forward arithmetic stays in Aether."""
from dataclasses import dataclass, replace
from hashlib import sha256
import os
import struct
import tempfile

from scaled_neural import Layout, PackedBanks, Q, Snapshot, State, canonical
from scaling_oracle import graph_forward, quantized, trunc

FACTOR = 256


@dataclass(frozen=True)
class Master:
    layout: Layout
    dataset: str
    seed: int
    epoch: int
    loss: int
    rate: int
    masters: PackedBanks


def promote(state):
    if type(state) is not Snapshot or not isinstance(state.banks, PackedBanks):
        raise ValueError('expected packed Q12 state')

    def convert(values):
        if any(not -(1 << 23) <= v < (1 << 23) for v in values):
            raise ValueError('Q20 promotion overflow')
        return tuple(v*FACTOR for v in values)

    banks = PackedBanks.build((State(convert(b.weights), convert(b.momentum))
                               for b in state.banks), state.banks.width)
    return Master(state.layout, state.dataset, state.seed, state.epoch, state.loss, state.rate, banks)


def validate_range(rows, train, errors, width):
    # Bound |head| by 2^23 after projection. The largest common-denominator
    # contribution is err * activation * Q or err * head * feature.
    peak = max(abs(f) for batch in (rows, train) for row in batch for f in row.features)
    bound = (2*peak + Q)*(1 << 23)
    # Also cover the raw activation * readout product and the sum of
    # width truncated products plus the output bias in the forward pass.
    product = bound*((1 << 23)//Q)
    if max(bound*sum(map(abs, errors)), product, width*(product//Q)+(1 << 23)) >= 1 << 63:
        raise ValueError('unsafe Q20 accumulator range')


def visible(bank):
    return State(tuple(trunc(w + (128 if w >= 0 else -128), FACTOR)
                       for w in bank.weights), ())


def check_update(layout, bank, train, errors):
    """Independent graph traversal using unbounded integers, no tile offsets."""
    keys = layout.compile().parameters
    weights = dict(zip(keys, visible(bank).weights, strict=True))
    gradients = dict.fromkeys(keys, 0)
    for sample, error in zip(train, errors, strict=True):
        acts = graph_forward(layout, sample.features, weights, quantized)
        output = layout.neurons[-1]
        gradients[output.bias] += error*Q*Q
        for edge in output.edges:
            gradients[edge.parameter] += error*acts[edge.source]*Q
        derivatives = {e.source: error*weights[e.parameter] for e in output.edges}
        for node in layout.neurons[:-1]:
            if acts[node.id]:
                delta = derivatives[node.id]
                gradients[node.bias] += delta*Q
                for edge in node.edges:
                    gradients[edge.parameter] += delta*acts[edge.source]
    v = tuple(trunc(old, 2) + trunc(gradients[k]*FACTOR, Q*Q*len(train))
              for k, old in zip(keys, bank.momentum, strict=True))
    return State(tuple(w-trunc(s, 4) for w,s in zip(bank.weights, v, strict=True)), v)


def identity(state):
    if (type(state) is not Master or not isinstance(state.masters, PackedBanks)
            or state.masters.width != len(state.layout.compile().parameters)
            or not len(state.masters) or state.rate != Q//4 or state.loss != 0):
        raise ValueError('Q20 checkpoint contract')
    return canonical(dict(format='pinky-master-q20/v1', projection='q12-nearest-away',
                          optimizer='momentum-half', rate_q12=state.rate, loss=state.loss,
                          seed=state.seed, layout=state.layout.digest(), dataset=state.dataset,
                          width=state.masters.width, count=len(state.masters)))


def save_master(path, state):
    # Fixed-width epoch followed by exact expected identity, then packed signed cells.
    header = struct.pack('<Q', state.epoch) + identity(state)
    digest = sha256(header)
    digest.update(state.masters.data)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        try:
            stream.write(digest.digest())
            stream.write(header)
            stream.write(state.masters.data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(stream.name, path)
            if hasattr(os, 'O_DIRECTORY'):
                fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        finally:
            if os.path.exists(stream.name):
                os.unlink(stream.name)


def load_master(path, expected):
    contract = identity(expected)
    with path.open('rb') as stream:
        checksum = stream.read(32)
        header = stream.read(8+len(contract))
        if header[8:] != contract:
            raise ValueError('Q20 checkpoint identity')
        data = stream.read(len(expected.masters.data))
        if len(data) != len(expected.masters.data) or stream.read(1):
            raise ValueError('Q20 checkpoint length')
    digest = sha256(header)
    digest.update(data)
    if digest.digest() != checksum:
        raise ValueError('Q20 checkpoint integrity')
    return replace(expected, epoch=struct.unpack_from('<Q', header)[0],
                   masters=PackedBanks(data, expected.masters.width))
