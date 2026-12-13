"""One validated sparse graph per standalone Aether frame, including optimizer state."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import time

from scaled_neural import (KERNEL, Q, Snapshot, child_env, encode_samples, encode_states,
                           optimizer_states, pack, unpack)
from standalone import HOSTS, SEED

SOURCE = '33688df51424c1e63f09a7cb9a5a75c8b993ee1e5c0c172c29f750c17e03532a'
LIMIT = 1_000_000


def frame(state, train, rows, epochs):
    if (type(state) is not Snapshot or type(epochs) is not int or not 0 <= epochs <= 256 or len(state.banks) != 1
            or state.loss not in (0, 1) or not 0 < state.rate <= Q):
        raise ValueError('graph frame options')
    graph = state.layout
    net = graph.compile()
    width = len(net.parameters)
    cfg = pack((4*len(graph.inputs), len(graph.neurons), 8*net.connections,
                width, 4*len(graph.outputs), len(train), state.loss, epochs, state.rate))
    stride = 4*(len(graph.inputs)+len(graph.outputs))
    a = 48 + len(net.packet)
    b = a + stride*len(train)
    c = b + stride*len(rows)
    expected = 8*width + 4*len(graph.outputs)*len(rows)
    if max(c + 8*width, expected) > LIMIT:
        raise ValueError('graph exceeds standalone frame')
    data = b''.join((cfg, pack((a,b,c)), net.packet, encode_samples(graph, train),
                     encode_samples(graph, rows), encode_states(state.banks, width)))
    if len(data) != c + 8*width:
        raise ValueError('graph packet shape')
    return data, width, expected


class GraphVM:
    bits = 12

    def __init__(self, vm, seed, folder):
        self.vm = vm.resolve(strict=True)
        self.root = folder.resolve(strict=True)
        self.program = self.root/f'graph{self.bits}.aeth'
        source = KERNEL.read_text(encoding='utf-8')
        if sha256(source.encode()).hexdigest() != SOURCE or sha256(seed.read_bytes()).hexdigest() != SEED:
            raise ValueError('sparse graph kernel or compiler seed identity')
        # Replace only the two file services and file-based entry point.
        body = source.split('weave main []', 1)[0].replace(HOSTS, '')
        # The pinned kernel uses 4096 for the multiply divisor and four Huber constants.
        if self.bits == 20 and body.count('4096') == 5:
            body = body.replace('4096', str(1 << self.bits))
        elif self.bits != 12:
            raise ValueError('unknown precision or kernel specialization')
        wrapper = Path(__file__).with_name('graph_frame.ae').read_text(encoding='utf-8')
        src = self.root/f'graph{self.bits}.ae'
        src.write_text(body+wrapper, encoding='utf-8', newline='\n')
        for args in [('forge', seed.resolve(), src, self.program), ('verify', self.program)]:
            subprocess.run([self.vm,*args], check=True, timeout=60, cwd=self.root,
                           env=child_env(), stdout=subprocess.DEVNULL)

    def execute(self, state, train, rows, epochs, deadline):
        data, width, expected = frame(state, train, rows, epochs)
        banks, scores = self._call(data, width, expected, deadline)
        return replace(state, banks=banks, epoch=state.epoch+epochs), scores

    def _call(self, data, width, expected, deadline):
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            path = Path(tmp)/'request'
            path.write_bytes(data)
            timeout = min(60, deadline-time.monotonic())
            if timeout <= 0:
                raise TimeoutError('graph arm deadline')
            result = subprocess.run([self.vm,'call',self.program,'evaluate',path],
                                    cwd=tmp, capture_output=True, env=child_env(), timeout=timeout)
        if result.returncode or result.stderr or len(result.stdout) != expected:
            raise RuntimeError(('sparse guest', result.returncode, result.stderr[:320],
                                len(result.stdout), expected))
        banks = optimizer_states(result.stdout[:8*width], width, 1)
        return banks, unpack(result.stdout[8*width:])
