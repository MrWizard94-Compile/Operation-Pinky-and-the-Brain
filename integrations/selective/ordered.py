"""Local read-only sibling imports. Run from OPB root with PYTHONPATH=."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from experiments.delivery import SEEDS, decode, restore, summarize, trial
from .check import materialize

PINS = ("10e58f70b41bdc2d59f275871b08b1e83bb71e3b",
        "aeef98b52360bb0de52fb4497d5d3d87c731c19c",
        "c60bb2d483738840587ca0fba80877f580516742")


def check(tmp, ae, sef, cmsp):
    materialize(ae, PINS[0], tmp, [
        "seed/aether_seed.aeth", "runtime/aether_vm.c", "event-projection.project.json",
        "stdlib/event_projection.ae", "stdlib/event_stream.ae",
        *["tools/stage0/"+s+".py" for s in ("aether_zero","aeth11","forge_primitive","verify_primitive")]])
    materialize(sef, PINS[1], tmp, ["work/wpai-exec-durable/"+s+".py" for s in ("journal","result_snapshot")])
    materialize(cmsp, PINS[2], tmp, ["src/foundations/event-replay.ts"])
    sys.path[:0] = [str(tmp/"tools/stage0"), str(tmp/"work/wpai-exec-durable")]
    from aether_zero import build_project_catalog
    from result_snapshot import ExecutionIdentity, Journal, ResultPin, digest, read_for_input
    from journal import JournalRefusal

    vm = tmp/"vm"
    artifact = tmp/"projection.aeth"
    catalog = tmp/"projection.catalog"
    catalog.write_bytes(build_project_catalog(tmp/"event-projection.project.json")[1])
    subprocess.run(["cc", "-std=c99", "-O2", tmp/"runtime/aether_vm.c", "-o", vm],
                   timeout=30, check=True)
    subprocess.run([vm, "forge", tmp/"seed/aether_seed.aeth", catalog, artifact, "--modules"],
                   timeout=30, check=True, stdout=subprocess.PIPE)
    program = digest(artifact.read_bytes())
    store = tmp/"private"
    store.mkdir(mode=0o700)
    traces = []
    path = tmp/"input"

    def call(name, data):
        path.write_bytes(data)
        return subprocess.check_output([vm, "call", artifact, name, path], timeout=5)

    def transport(raw, keys):
        missing = raw[:-4]
        duplicate = raw[:5]+raw[1:5]+raw[9:]
        for bad in (missing, duplicate):
            if call("ordered_frames", bad) != b"\0":
                raise ValueError("bad ordinal accepted")
        ident = ExecutionIdentity("OPB", "order-"+str(len(traces)), "order", "1.0.0",
                                  program, digest(b"offline"), digest(b"local"), digest(raw), 1)
        def auth(asked, action):
            return asked == ident and action in {"admit", "start", "commit", "inspect"}
        journal = Journal(store, auth, create=not traces)
        journal.admit(ident, expected_generation=0)
        journal.start(ident)
        expected = b"\3"+restore(raw)
        pin = ResultPin(digest(ident.canonical()), digest(expected), len(expected))
        result = call("ordered_frames", raw)
        if result != expected:
            raise ValueError("reconstruction")
        journal.commit_result(ident, result)
        cold = Journal(store, auth)
        # A different wire permutation gives the same history but is not this delivery.
        substitute = raw[:1]+raw[5:9]+raw[1:5]+raw[9:]
        try:
            read_for_input(cold, ident, pin, substitute)
        except JournalRefusal as exc:
            if exc.code != "input_mismatch":
                raise
        else:
            raise ValueError("changed input accepted")
        verified = read_for_input(cold, ident, pin, raw)
        terminal = call("live_frames", verified[1:])
        current = {}
        for offset in range(1, len(verified), 3):
            frame = verified[offset:offset+3]
            current.pop(frame[0], None)
            if frame[1:] != b"\xff\xff":
                current[frame[0]] = frame
        if terminal != b"\2"+b"".join(current.values()):
            raise ValueError("terminal mismatch")
        traces.append([raw.hex(), verified.hex(), terminal.hex()])
        return decode(verified[1:], keys), np.isin(np.arange(keys), list(terminal[1::3]))

    rows = {seed: trial(seed, transport) for seed in SEEDS}
    archive = Path(__file__).resolve().parents[2]/"docs/DELIVERY-RESULTS.json"
    if json.loads(json.dumps(dict(rows=rows, metrics=summarize(rows)))) != json.loads(archive.read_bytes()):
        raise ValueError("score divergence")
    (tmp/"ordered.mjs").write_bytes(Path(__file__).with_suffix(".mjs").read_bytes())
    observed = subprocess.check_output(["node", "--experimental-strip-types", tmp/"ordered.mjs"],
                                       input=json.dumps(traces).encode(), timeout=15)
    print(json.dumps(dict(program=program, pins=PINS, traces=len(traces), input_refusals=len(traces),
                          ordinal_refusals=2*len(traces), observer=json.loads(observed),
                          archive=digest(archive.read_bytes())), sort_keys=True))


if __name__ == "__main__":
    np.seterr(all="raise")
    with TemporaryDirectory() as folder:
        check(Path(folder), *sys.argv[1:])
