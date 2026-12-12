"""Run native memory and neural admission ahead of the M7 corridor loop."""

from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
import tempfile

from composition_experiment import PATTERN
from embodiment import TICK_LIMIT
from heterogeneous_graph import HeterogeneousGraph, default_neural_graph, high_score_parameters
from memory_ledger import DIMENSION, Record, validate_key, validate_value
from native_embodiment import (
    FLAGS, KERNEL, MAX_ROWS, compile_seed, emit, encode_corridor,
    parse_corridor_lines, replay_output, run_batch, verify_episodes,
)
from native_scalar_graph import FOOTER
from native_symbolic import success_lines


MAX_RECORDS = 2
KEY_START = 4
VALUE_START = KEY_START + DIMENSION * MAX_RECORDS
FRAME_START = VALUE_START + 4 * MAX_RECORDS
FRAME_BYTES = DIMENSION + 1
ROW_BYTES = FRAME_START + TICK_LIMIT * FRAME_BYTES
UNITS = ("associative_memory.ae", "scalar_graph.ae", "corridor.ae", "corridor_sensors.ae")


def sensed_source(data):
    if type(data) is not bytes or len(data) > ROW_BYTES * (MAX_ROWS + 1):
        raise ValueError("sensor fixture byte envelope")
    bodies = []
    for unit in UNITS:
        world, _, body = KERNEL.with_name(unit).read_text(encoding="utf-8").partition("\n")
        if not world.startswith("world "):
            raise ValueError(f"missing source world: {unit}")
        bodies.append(body)
    return "world sensed_corridor\n" + "\n".join(bodies) + (
        f'\nweave main [] -> Whole:\n  bind data <- bytes "{data.hex()}"\n'
        '  yield call run_sensor_corridors borrow data\n'
    )


def encode_row(gate, goal, mode, records, frames):
    if len(records) > MAX_RECORDS or len(frames) != TICK_LIMIT:
        raise ValueError("sensor row record or frame count")
    keys = b"".join(validate_key(record.key) for record in records)
    values = b"".join(validate_value(record.value).to_bytes(4, "little", signed=True)
                      for record in records)
    payload = bytearray((gate, goal, mode, len(records)))
    payload.extend(keys.ljust(DIMENSION * MAX_RECORDS, b"\0"))
    payload.extend(values.ljust(4 * MAX_RECORDS, b"\0"))
    for cue, field_bit in frames:
        if type(cue) is not bytes or len(cue) != DIMENSION or type(field_bit) is not bool:
            raise ValueError("sensor cue width or field type")
        payload.extend(cue)
        payload.append(field_bit)
    return bytes(payload)


def encode_sensor_corridor(corridor, field_graph, *, unguided):
    records = corridor.frames[0]["_records"]
    model = default_neural_graph()
    parameters = high_score_parameters()
    frames = []
    for bindings in corridor.frames:
        neural = bindings["neural_bundle"]
        if (bindings["_records"] != records or neural["graph"].nodes != model.nodes
                or neural["graph"].output != model.output
                or neural["parameters"] != parameters):
            raise ValueError("unsupported memory changes or neural model")
        frames.append((bindings["cue"], field_graph.evaluate(bindings).eligible))
    return encode_row(corridor.gate, corridor.goal, int(unguided), records, frames)


def parse_sensed_batch(result, count):
    lines = success_lines(result)
    if not 1 <= count <= MAX_ROWS or lines[:1] != ["sensor-v1"]:
        raise ValueError("native sensor report header")
    projected = lines[1:count + 1]
    if len(projected) != count or any(
        len(line) != TICK_LIMIT * len(FLAGS) or set(line) - {"0", "1"} for line in projected
    ):
        raise ValueError("native sensor report width/domain")
    flags = [bytes(int(digit) for digit in line) for line in projected]
    return flags, parse_corridor_lines(lines[count + 1:], count)


def execute_sensed(cli, directory, name, data, count):
    artifact = compile_seed(cli, directory, name, sensed_source(data))
    output = replay_output(cli, artifact, name)
    flags, reports = parse_sensed_batch(output, count)
    return flags, reports, sha256(output.stdout.encode()).hexdigest()


def run_sensed_fixtures(cli, directory, name, batch, sensor_graph, *, unguided):
    nodes = {node.name: node for node in sensor_graph.nodes}
    if (dict(nodes["mem"].config) != {"k": 2, "max_errors": 0, "require_value": 0}
            or dict(nodes["neu"].config) != {"threshold": 0.9}):
        raise ValueError("native sensing requires the published fixed admission policy")
    field_graph = HeterogeneousGraph((nodes["field_bundle"], nodes["fld"]), "fld")
    data = b"".join(
        encode_sensor_corridor(fixture.corridor, field_graph, unguided=unguided)
        for fixture in batch
    )
    flags, reports, digest = execute_sensed(cli, directory, name, data, len(batch))
    for fixture, actual in zip(batch, flags):
        # Compute the reference bits after native execution, never as guest inputs.
        expected = encode_corridor(fixture.corridor, sensor_graph, unguided=unguided)[3:]
        if actual != expected:
            raise ValueError(f"{name}:{fixture.name}: individual native sensor mismatch")
    emit(dict(sensor_batch=name, frames=len(flags) * TICK_LIMIT,
              flags_sha256=sha256(b"".join(flags)).hexdigest()))
    return reports, digest, sha256(data).hexdigest()


def check_neural(cli, directory):
    cues = [bytes(bits) + bytes(28) for bits in product(range(3), repeat=4)]
    padding = (-len(cues)) % TICK_LIMIT
    frames = [(cue, True) for cue in cues + [bytes(DIMENSION)] * padding]
    rows = [encode_row(1, 2, 0, (), frames[start:start + TICK_LIMIT])
            for start in range(0, len(frames), TICK_LIMIT)]
    model = default_neural_graph()
    parameters = high_score_parameters()
    observed = []
    for start in range(0, len(rows), MAX_ROWS):
        batch = rows[start:start + MAX_ROWS]
        projections, reports, _ = execute_sensed(
            cli, directory, f"neural-domain-{start}", b"".join(batch), len(batch),
        )
        if any(reached for _, reached in reports):
            raise ValueError("empty memory allowed a neural control to cross")
        signals = b"".join(projections)
        observed.extend(signals[offset:offset + len(FLAGS)]
                        for offset in range(0, len(signals), len(FLAGS)))
    for (cue, _), (memory, neural, field_bit) in zip(frames, observed):
        inputs = {name: float(digit) for name, digit in zip(sorted(model.inputs), cue[:4])}
        score = model.evaluate(inputs, parameters)[model.output]
        if memory or neural != (score >= 0.9) or field_bit != 1:
            raise ValueError(f"neural domain mismatch for {tuple(cue[:4])}")
    emit(dict(control="neural-domain", checked=len(cues), padded_frames=padding,
              admitted=sum(neural for _, neural, _ in observed[:len(cues)])))


def check_memory(cli, directory):
    near = bytes((0,)) + PATTERN[1:]
    samples = [
        ("empty", (), False),
        ("negative-value", (Record(1, PATTERN, -7),), False),
        ("exact-and-near", (Record(1, near, 0), Record(2, PATTERN, 0)), True),
    ]
    rows = [encode_row(1, 2, 0, records, [(PATTERN, True)] * TICK_LIMIT)
            for _, records, _ in samples]
    flags, reports, _ = execute_sensed(cli, directory, "memory-controls", b"".join(rows), len(rows))
    for (label, _, eligible), projection, (_, reached) in zip(samples, flags, reports):
        if projection != bytes((eligible, 1, 1)) * TICK_LIMIT or reached != eligible:
            raise ValueError(f"memory control disagrees: {label}")
        emit(dict(control=label, admitted=reached))
    return rows[-1]


def check_refusals(cli, directory, valid):
    def replace_byte(data, index, value):
        return data[:index] + bytes((value,)) + data[index + 1:]

    invalid = {
        "empty-request": (b"", 70),
        "misaligned": (valid[:-1], 70),
        "over-capacity": (valid * (MAX_ROWS + 1), 70),
        "record-count": (replace_byte(valid, 3, 3), 71),
        "key-symbol": (replace_byte(valid, KEY_START, 2), 71),
        "key-padding": (replace_byte(replace_byte(valid, 3, 0), KEY_START, 1), 71),
        "cue-symbol": (replace_byte(valid, FRAME_START, 3), 72),
        "field-symbol": (replace_byte(valid, FRAME_START + DIMENSION, 2), 73),
        "second-row-invalid": (valid + replace_byte(valid, ROW_BYTES - 1, 2), 73),
    }
    for name, (data, status) in invalid.items():
        result = run_batch(cli, compile_seed(cli, directory, name, sensed_source(data)))
        if result.returncode or result.stderr or result.stdout.splitlines() != [FOOTER + str(status)]:
            raise ValueError(f"{name}: expected complete refusal: {result.stdout!r} {result.stderr!r}")
        emit(dict(control=name, refusal=status))
    return len(invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    cli = parser.parse_args().cli.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="pinky-native-sensing-") as folder:
        directory = Path(folder)
        totals = verify_episodes(cli, directory, run_sensed_fixtures)
        check_neural(cli, directory)
        valid = check_memory(cli, directory)
        refusals = check_refusals(cli, directory, valid)
    expected = dict(episodes=27, goals=6, blocked=0, unauthorized_crossings=0)
    if totals != {"feedback": expected, "repeated_advance": {**expected, "blocked": 132}}:
        raise ValueError(f"native sensed aggregate disagreement: {totals!r}")
    emit(dict(controllers=totals, frames=TICK_LIMIT * 54, neural_domain=81, refusals=refusals))


if __name__ == "__main__":
    main()
