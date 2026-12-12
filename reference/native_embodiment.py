"""Execute the M7 corridor in pinned Aether over host-produced sensor bits."""

from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import tempfile

from composition_experiment import SEEDS, direct_conjunction_graph
from embodiment import Corridor, TICK_LIMIT, repeat_advance, run_episode, run_published_episode
from embodiment_experiment import Fixture, corridor_fixtures, expected_trace, measured_trace, publish_controller
from heterogeneous_graph import HeterogeneousGraph
from native_memory import child_env
from native_scalar_graph import FOOTER
from native_symbolic import numbers, success_lines


KERNEL = Path(__file__).resolve().parents[1] / "probes/aether/corridor.ae"
FLAGS = ("mem", "neu", "fld")
ROW_BYTES = 3 + TICK_LIMIT * len(FLAGS)
MAX_ROWS = 9
REQUESTS = {0: "wait", 1: "advance"}
OUTCOMES = {0: "waited", 1: "advanced", 2: "blocked"}


def source(data):
    if type(data) is not bytes or len(data) > ROW_BYTES * (MAX_ROWS + 1):
        raise ValueError("guest fixture byte envelope")
    return KERNEL.read_text(encoding="utf-8") + (
        f'\nweave main [] -> Whole:\n  bind data <- bytes "{data.hex()}"\n'
        '  yield call run_corridors borrow data\n'
    )


def compile_batch(cli, directory, name, data):
    return compile_seed(cli, directory, name, source(data))


def compile_seed(cli, directory, name, seed_source):
    seed = directory / f"{name}.ae"
    artifact = directory / f"{name}.aeth"
    seed.write_text(seed_source, encoding="utf-8")
    compiled = subprocess.run(
        [str(cli), "compile", str(seed), "--output", str(artifact)],
        capture_output=True, text=True, timeout=60, env=child_env(),
    )
    if compiled.returncode or compiled.stderr:
        raise RuntimeError(f"{name}: compile failed: {compiled.stdout!r} {compiled.stderr!r}")
    return artifact


def run_batch(cli, artifact):
    return subprocess.run(
        [str(cli), "run", str(artifact)],
        capture_output=True, text=True, timeout=60, env=child_env(),
    )


def parse_batch(result, count):
    return parse_corridor_lines(success_lines(result), count)


def parse_corridor_lines(lines, count):
    if not 1 <= count <= MAX_ROWS or lines[:1] != ["corridor-v1"]:
        raise ValueError("native corridor report header")
    episodes = []
    cursor = 1
    for _ in range(count):
        if lines[cursor:cursor + 1] != ["episode"]:
            raise ValueError("native corridor episode header")
        cursor += 1
        trace = []
        for line in lines[cursor:cursor + TICK_LIMIT + 1]:
            cursor += 1
            if line in ("done 0", "done 1"):
                if not trace or (line == "done 0" and len(trace) != TICK_LIMIT):
                    raise ValueError("native corridor terminal tick")
                episodes.append((trace, line == "done 1"))
                break
            values = numbers(line.split(" "))
            if len(values) != 6 or len(trace) == TICK_LIMIT:
                raise ValueError("native corridor tick width")
            tick, cell, request, admission, next_cell, outcome = values
            if (tick != len(trace) or not 0 <= cell < TICK_LIMIT
                    or not cell <= next_cell <= min(cell + 1, TICK_LIMIT)
                    or request not in REQUESTS or admission not in (-1, 0, 1)
                    or outcome not in OUTCOMES):
                raise ValueError("native corridor tick domain")
            trace.append((tick, cell, REQUESTS[request], None if admission == -1 else bool(admission),
                          next_cell, OUTCOMES[outcome]))
        else:
            raise ValueError("native corridor episode incomplete")
    if cursor != len(lines):
        raise ValueError("unexpected extra native corridor output")
    return episodes


def encode_corridor(corridor, sensor_graph, *, unguided):
    frames = bytearray((corridor.gate, corridor.goal, int(unguided)))
    for bindings in corridor.frames:
        ports = sensor_graph.evaluate(bindings).ports
        flags = tuple(ports[name].value for name in FLAGS)
        if any(type(flag) is not bool for flag in flags):
            raise ValueError("sensor projection must expose three Boolean signals")
        frames.extend(flags)
    return bytes(frames)


def replay_batch(cli, directory, name, payload, count):
    artifact = compile_batch(cli, directory, name, payload)
    first = replay_output(cli, artifact, name)
    return parse_batch(first, count), sha256(first.stdout.encode()).hexdigest()


def replay_output(cli, artifact, name):
    first = run_batch(cli, artifact)
    second = run_batch(cli, artifact)
    if (first.returncode, first.stdout, first.stderr) != (second.returncode, second.stdout, second.stderr):
        raise ValueError(f"{name}: native replay mismatch")
    return first


def run_fixture_batch(cli, directory, name, batch, sensor_graph, *, unguided):
    payload = b"".join(
        encode_corridor(fixture.corridor, sensor_graph, unguided=unguided)
        for fixture in batch
    )
    reports, digest = replay_batch(cli, directory, name, payload, len(batch))
    return reports, digest, sha256(payload).hexdigest()


def verify_episodes(cli, directory, execute=run_fixture_batch):
    governor, name, _ = publish_controller()
    published = governor.published_graph(name)
    direct = direct_conjunction_graph()
    if published.nodes[:-2] != direct.nodes[:-1] or published.nodes[-2].args != FLAGS:
        raise ValueError("published graph does not match the three-bit sensor projection")
    sensor_graph = HeterogeneousGraph(published.nodes[:-2], FLAGS[-1])
    fixtures = tuple(corridor_fixtures())
    totals = {mode: {"episodes": 0, "goals": 0, "blocked": 0, "unauthorized_crossings": 0}
              for mode in ("feedback", "repeated_advance")}
    for seed in SEEDS:
        batch = [fixture for fixture in fixtures if fixture.seed == seed]
        for mode, metrics in totals.items():
            unguided = mode == "repeated_advance"
            reports, digest, request_digest = execute(
                cli, directory, f"{seed}-{mode}", batch, sensor_graph, unguided=unguided,
            )
            rows = []
            for fixture, (trace, reached) in zip(batch, reports):
                corridor = fixture.corridor
                expected = expected_trace(fixture, unguided=unguided)
                if unguided:
                    python_episode = run_episode(corridor, published, repeat_advance)
                else:
                    python_episode = run_published_episode(corridor, governor, name)
                    conventional = run_episode(corridor, direct)
                    if (measured_trace(conventional), conventional.reached_goal) != (trace, reached):
                        raise ValueError(f"{seed}:{fixture.name}: matched conjunction disagrees")
                if (trace != expected or trace != measured_trace(python_episode)
                        or reached != python_episode.reached_goal
                        or reached != (fixture.release_tick is not None)):
                    raise ValueError(f"{seed}:{fixture.name}:{mode}: native divergence: {trace!r}")
                blocked = sum(step[-1] == "blocked" for step in trace)
                metrics["episodes"] += 1
                metrics["goals"] += reached
                metrics["blocked"] += blocked
                metrics["unauthorized_crossings"] += sum(
                    cell == corridor.gate and next_cell > cell and admission is not True
                    for _, cell, _, admission, next_cell, _ in trace
                )
                rows.append(dict(case=fixture.name, ticks=len(trace), goal=reached, blocked=blocked,
                                 trace_sha256=sha256(json.dumps(trace, separators=(",", ":")).encode()).hexdigest()))
            emit(dict(seed=seed, mode=mode, request_sha256=request_digest,
                      native_stdout_sha256=digest, cases=rows))
    return totals


def verify_controls(cli, directory):
    triples = [*product((0, 1), repeat=3), (1, 1, 1)]
    valid = bytes((1, 2, 0)) + bytes((1, 1, 1)) * TICK_LIMIT
    payload = b"".join(valid[:3] + bytes(flags) * TICK_LIMIT for flags in triples)
    reports, digest = replay_batch(cli, directory, "truth-table", payload, MAX_ROWS)
    corridor = Corridor(1, 2, ({},) * TICK_LIMIT)
    rows = []
    for flags, (trace, reached) in zip(triples, reports):
        permitted = flags == (1, 1, 1)
        fixture = Fixture(0, "truth-table", corridor, 1 if permitted else None)
        if trace != expected_trace(fixture, unguided=False) or reached != permitted:
            raise ValueError(f"native truth table disagrees for {flags}")
        rows.append(dict(flags=flags, reached=reached))
    emit(dict(control="truth-table", native_stdout_sha256=digest, rows=rows))

    invalid = {
        "empty": (b"", 60),
        "misaligned": (valid[:-1], 60),
        "above-capacity": (valid * (MAX_ROWS + 1), 60),
        "gate-zero": (bytes((0,)) + valid[1:], 61),
        "goal-equal": (bytes((1, 1)) + valid[2:], 61),
        "goal-high": (bytes((1, 9)) + valid[2:], 61),
        "invalid-mode": (bytes((1, 2, 2)) + valid[3:], 61),
        "invalid-flag": (valid[:3] + bytes((2,)) + valid[4:], 62),
        "malformed-second-row": (valid + valid[:-1] + bytes((2,)), 62),
    }
    for name, (data, status) in invalid.items():
        result = run_batch(cli, compile_batch(cli, directory, name, data))
        if result.returncode or result.stderr or result.stdout.splitlines() != [FOOTER + str(status)]:
            raise ValueError(f"{name}: expected refusal without partial output: {result.stdout!r} {result.stderr!r}")
        emit(dict(control=name, refusal=status))
    return len(invalid)


def emit(row):
    print(json.dumps(row, sort_keys=True, separators=(",", ":")), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    cli = parser.parse_args().cli.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="pinky-native-corridor-") as root:
        directory = Path(root)
        totals = verify_episodes(cli, directory)
        refusals = verify_controls(cli, directory)
    expected = dict(episodes=27, goals=6, blocked=0, unauthorized_crossings=0)
    if totals != {"feedback": expected, "repeated_advance": {**expected, "blocked": 132}}:
        raise ValueError(f"native aggregate disagreement: {totals!r}")
    emit(dict(controllers=totals, refusals=refusals, truth_table_rows=MAX_ROWS))


if __name__ == "__main__":
    main()
