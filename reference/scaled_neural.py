"""Sparse feed-forward layouts, native execution and resumable optimizer state."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from itertools import islice
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import time

from native_memory import child_env
from native_scalar_graph import FOOTER

Q = 4096
KERNEL = Path(__file__).resolve().parents[1] / "probes/aether/scaled_neural.ae"
OPERATORS = {"linear": 0, "relu": 1}


def pack(values):
    values = tuple(values)
    return struct.pack(f"<{len(values)}i", *values)


def unpack(data):
    return tuple(value for (value,) in struct.iter_unpack("<i", data))


@dataclass(frozen=True)
class Edge:
    id: str
    source: str
    parameter: str


@dataclass(frozen=True)
class Neuron:
    id: str
    module: str
    operation: str
    bias: str
    edges: tuple[Edge, ...]


@dataclass(frozen=True)
class Layout:
    inputs: tuple[str, ...]
    neurons: tuple[Neuron, ...]
    outputs: tuple[str, ...]

    def compile(self):
        if not self.inputs or not self.neurons or not self.outputs:
            raise ValueError("layout requires inputs, neurons and outputs")
        if (any(type(name) is not str or not name for name in self.inputs)
                or len(set(self.inputs)) != len(self.inputs)):
            raise ValueError("invalid or duplicate input")
        positions = {name: 4 * i for i, name in enumerate(self.inputs)}
        parameters = {}
        edge_ids = set()
        rows, edges = [], []

        def parameter(name):
            if type(name) is not str or not name:
                raise ValueError("parameter identity")
            return parameters.setdefault(name, 4 * len(parameters))

        for neuron in self.neurons:
            if neuron.id in positions or not neuron.id or not neuron.module or neuron.operation not in OPERATORS:
                raise ValueError("invalid or duplicate neuron")
            start = 4 * len(edges)
            for edge in neuron.edges:
                if not edge.id or edge.id in edge_ids or edge.source not in positions:
                    raise ValueError("duplicate connection or nonpreceding source")
                edge_ids.add(edge.id)
                edges.extend((positions[edge.source], parameter(edge.parameter)))
            rows.extend((start, 4 * len(edges), parameter(neuron.bias), OPERATORS[neuron.operation]))
            positions[neuron.id] = 4 * len(positions)
        computed = {neuron.id for neuron in self.neurons}
        if len(set(self.outputs)) != len(self.outputs) or not set(self.outputs) <= computed:
            raise ValueError("outputs must identify distinct computed neurons")
        # Interior outputs are permitted and their gradients also receive downstream contributions.
        return Compiled(self, tuple(parameters), len(edge_ids),
                        pack((*rows, *edges, *(positions[name] for name in self.outputs))))

    def digest(self):
        return sha256(json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Compiled:
    layout: Layout
    parameters: tuple[str, ...]
    connections: int
    packet: bytes


@dataclass(frozen=True)
class Sample:
    features: tuple[int, ...]
    targets: tuple[int, ...]


@dataclass(frozen=True)
class State:
    weights: tuple[int, ...]
    momentum: tuple[int, ...]


@dataclass(frozen=True)
class PackedBanks:
    """Immutable linear storage with lazy decoding for individual tile reads."""
    data: bytes
    width: int

    def __post_init__(self):
        if self.width <= 0 or len(self.data) % (8 * self.width):
            raise ValueError("packed bank shape")

    def __len__(self):
        return len(self.data) // (8 * self.width)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return tuple(self[i] for i in range(*index.indices(len(self))))
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        values = struct.unpack_from(f"<{2 * self.width}i", self.data, index * 8 * self.width)
        return State(values[:self.width], values[self.width:])

    @classmethod
    def build(cls, states, width):
        payload = bytearray()
        for bank in states:
            payload.extend(encode_states((bank,), width))
        return cls(bytes(payload), width)


@dataclass(frozen=True)
class Snapshot:
    layout: Layout
    dataset: str
    seed: int
    epoch: int
    loss: int
    rate: int
    banks: tuple[State, ...] | PackedBanks


def encode_samples(layout, samples):
    if not samples:
        raise ValueError("empty batch")
    for row in samples:
        if len(row.features) != len(layout.inputs) or len(row.targets) != len(layout.outputs):
            raise ValueError("sample shape")
        if any(type(value) is not int or abs(value) > Q * 8 for value in (*row.features, *row.targets)):
            raise ValueError("sample value outside checked Q12 envelope")
    return pack(value for row in samples for value in (*row.features, *row.targets))


def optimizer_states(data, width, count):
    if len(data) != width * count * 8:
        raise ValueError("state packet length mismatch")
    values = unpack(data)
    return tuple(State(values[i:i + width], values[i + width:i + 2 * width])
                 for i in range(0, len(values), 2 * width))


def encode_states(states, width):
    if isinstance(states, PackedBanks):
        if states.width != width:
            raise ValueError("parameter packet width mismatch")
        return states.data
    if any(len(s.weights) != width or len(s.momentum) != width for s in states):
        raise ValueError("parameter packet width mismatch")
    return pack(value for state in states for value in (*state.weights, *state.momentum))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def save_checkpoint(path, state):
    model = state.layout.compile()
    header = canonical(dict(
        format="pinky-sparse-q12/v1", layout=state.layout.digest(), dataset=state.dataset,
        seed=state.seed, epoch=state.epoch, loss=state.loss, rate=state.rate,
        optimizer="momentum-half", banks=len(state.banks), parameters=len(model.parameters),
    ))
    body = struct.pack("<I", len(header)) + header + encode_states(state.banks, len(model.parameters))
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
            pending = Path(stream.name)
            stream.write(sha256(body).digest())
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        # Windows cannot replace a temporary file while its writer is open.
        os.replace(pending, path)
        if hasattr(os, "O_DIRECTORY"):
            fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def load_checkpoint(path, expected):
    width = len(expected.layout.compile().parameters)
    bank_count = len(expected.banks)
    data_size = width * bank_count * 8
    with path.open("rb") as stream:
        payload = stream.read(36 + 4096 + data_size + 1)
        if stream.read(1):
            raise ValueError("checkpoint exceeds expected envelope")
    checksum, body = payload[:32], payload[32:]
    if len(body) < 4 or sha256(body).digest() != checksum:
        raise ValueError("checkpoint checksum")
    size, = struct.unpack_from("<I", body)
    if not 1 <= size <= 4096:
        raise ValueError("checkpoint header size")
    header = json.loads(body[4:4 + size])
    epoch = header.get("epoch") if type(header) is dict else None
    if type(epoch) is not int or epoch < 0:
        raise ValueError("checkpoint epoch")
    contract = dict(
        format="pinky-sparse-q12/v1", layout=expected.layout.digest(), dataset=expected.dataset,
        seed=expected.seed, epoch=epoch, loss=expected.loss, rate=expected.rate,
        optimizer="momentum-half", banks=bank_count, parameters=width,
    )
    if canonical(contract) != body[4:4 + size]:
        raise ValueError("checkpoint identity")
    raw = body[4 + size:]
    if len(raw) != data_size:
        raise ValueError("state packet length mismatch")
    banks = (PackedBanks(raw, width) if isinstance(expected.banks, PackedBanks)
             else optimizer_states(raw, width, bank_count))
    return replace(expected, epoch=epoch, banks=banks)


class Native:
    """Private file transport. All predictions, gradients and updates run in Aether."""

    def __init__(self, cli, root):
        self.cli = cli.resolve(strict=True)
        self.root = root.resolve()
        self.artifact = self.root / "scaled.aeth"
        args = [str(self.cli), "compile", str(KERNEL), "--output", str(self.artifact)]
        built = subprocess.run(args, capture_output=True, timeout=60, env=child_env())
        if built.returncode or built.stderr:
            raise RuntimeError(f"native compile failed: {built.stderr.decode(errors='replace').strip()}")

    def _tile(self, cfg, model, train, evaluate, states, remaining, out_count):
        width = len(model.parameters)
        with tempfile.TemporaryDirectory(dir=self.root, prefix="tile-") as folder:
            root = Path(folder)
            incoming, outgoing = root / "input", root / "result"
            incoming.mkdir()
            outgoing.mkdir()
            for name, payload in (
                ("cfg", cfg), ("net", model.packet), ("train", train),
                ("eval", evaluate), ("state", encode_states(states, width)),
            ):
                if len(payload) > 1_000_000:
                    raise ValueError("Aether host file transport limit")
                (incoming / f"{name}.bin").write_bytes(payload)
            wanted = len(states) * (8 * width + 4 * out_count)
            run = subprocess.run(
                [str(self.cli), "run", str(self.artifact), "--grant-read", str(incoming),
                 "--grant-write", str(outgoing)], cwd=root, capture_output=True,
                timeout=remaining, env=child_env(),
            )
            if run.returncode or run.stderr or run.stdout.decode().splitlines() != [FOOTER + str(wanted)]:
                raise RuntimeError(f"native runtime rejected tile: {run.stdout!r} {run.stderr!r}")
            predictions = (outgoing / "predictions.bin").read_bytes()
            if len(predictions) != len(states) * out_count * 4:
                raise ValueError("prediction packet length mismatch")
            result = optimizer_states((outgoing / "learned.bin").read_bytes(), width, len(states))
            return result, unpack(predictions)

    def execute(self, state, train, evaluate, epochs, *, tile=32, workers=1, timeout=120):
        if (type(epochs) is not int or epochs < 0 or state.loss not in (0, 1)
                or not 0 < state.rate <= Q or tile < 1 or workers < 1 or not state.banks):
            raise ValueError("execution options")
        model = state.layout.compile()
        train_data = encode_samples(state.layout, train)
        eval_data = encode_samples(state.layout, evaluate)
        cfg = pack((4 * len(state.layout.inputs), len(state.layout.neurons), 8 * model.connections,
                    len(model.parameters), 4 * len(state.layout.outputs), len(train),
                    state.loss, epochs, state.rate))
        deadline = time.monotonic() + timeout
        out_count = len(evaluate) * len(state.layout.outputs)

        def dispatch(start):
            remaining = min(60, deadline - time.monotonic())
            if remaining <= 0:
                raise TimeoutError("aggregate native execution deadline")
            return self._tile(cfg, model, train_data, eval_data, state.banks[start:start+tile],
                              remaining, out_count)

        starts = range(0, len(state.banks), tile)
        packed = isinstance(state.banks, PackedBanks)
        banks, predictions = bytearray() if packed else [], []
        self.completed_banks = 0

        def collect(results):
            for new_banks, outputs in results:
                banks.extend(encode_states(new_banks, len(model.parameters)) if packed else new_banks)
                predictions.extend(outputs)
                self.completed_banks += len(new_banks)

        if workers == 1:
            collect(map(dispatch, starts))
        else:
            pending = iter(starts)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                while window := tuple(islice(pending, workers)):
                    collect(pool.map(dispatch, window))
        result = PackedBanks(bytes(banks), len(model.parameters)) if packed else tuple(banks)
        return replace(state, banks=result, epoch=state.epoch + epochs), tuple(predictions)
