"""Local read-only sibling imports. Run from OPB root with PYTHONPATH=."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from experiments.absence import classify, fit, generate, oracle

PINS = ("4919ca27e16ab240070aef085e76044302352bd1",
        "6d5d0ba79ef16365068ca57246bbad77550f92fd",
        "d554c1e76d35be31d665a0ae77c654e978eed8c9")


from .check import materialize


def check(tmp, ae, sef, cmsp):
    materialize(ae, PINS[0], tmp, [
        "seed/aether_seed.aeth", "runtime/aether_vm.c", "event-projection.project.json",
        "stdlib/event_projection.ae", "stdlib/event_stream.ae",
        *["tools/stage0/"+s+".py" for s in ("aether_zero","aeth11","forge_primitive","verify_primitive")]])
    materialize(sef, PINS[1], tmp, ["work/wpai-exec-durable/"+s+".py" for s in ("journal","result_snapshot")])
    materialize(cmsp, PINS[2], tmp, ["src/foundations/event-replay.ts"])
    sys.path[:0] = [str(tmp/"tools/stage0"), str(tmp/"work/wpai-exec-durable")]
    from aether_zero import build_project_catalog
    from result_snapshot import ExecutionIdentity, Journal, ResultPin, digest, read_current, read_pinned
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
    traces, scores = [], {}
    for seed in range(9901, 9911):
        rng = np.random.default_rng(seed)
        models = fit(seed)
        scores[seed] = {}
        for n in (16, 48):
            data = generate(rng, n, 64)
            truth, roles = oracle(data)
            neural, signs = classify(models, data)
            hybrid = np.zeros_like(signs)
            for i, seq in enumerate(data.transpose(1, 0, 2)):
                # The optional format reserves 65535 for removal. Live bits use 0 and 1.
                payload = b"".join(bytes([int(k)]) + {0: b"\xff\xff", -1: b"\0\0", 1: b"\1\0"}[v]
                                   for k, v in seq)
                path = tmp/"input"
                path.write_bytes(payload)
                identity = ExecutionIdentity("OPB", "live-"+str(len(traces)), "projection", "2.0.0",
                                             program, digest(b"offline"), digest(b"local"), digest(payload), 1)
                def authorize(asked, action, bound=identity):
                    return asked == bound and action in {"admit", "start", "commit", "inspect",
                                                         "acknowledge", "retire"}
                j = Journal(store, authorize, create=not traces)
                j.admit(identity, expected_generation=0)
                j.start(identity)
                result = subprocess.check_output([vm, "call", artifact, "live_frames", path], timeout=5)
                # Construct the independent pin from the event log only.
                current = {}
                for offset in range(0, len(payload), 3):
                    frame = payload[offset:offset+3]
                    current.pop(frame[0], None)
                    if frame[1:] != b"\xff\xff":
                        current[frame[0]] = frame
                expected = b"\2"+b"".join(current.values())
                if result != expected:
                    raise ValueError("projection mismatch")
                pin = ResultPin(digest(identity.canonical()), digest(expected), len(expected))
                j.commit_result(identity, result)
                cold = Journal(store, authorize)
                verified = read_current(cold, identity, pin)
                # Only keys cross this boundary. Never copy the reference values.
                for key in verified[1::3]:
                    hybrid[i, key] = signs[i, key]
                j.acknowledge(identity, pin.result_sha256)
                j.retire(identity)
                try:
                    read_current(cold, identity, pin)
                except JournalRefusal as exc:
                    if exc.code != "stale_result":
                        raise
                else:
                    raise ValueError("retired result remained current")
                if read_pinned(cold, identity, pin) != verified:
                    raise ValueError("lost historical result")
                traces.append([payload.hex(), verified.hex()])
            scores[seed][n] = {name: {r: int(np.sum((pred == truth) & (roles == r)))
                                 for r in ("live", "restored", "never", "deleted")}
                         for name, pred in (("neural", neural), ("hybrid", hybrid))}
    (tmp/"live.mjs").write_bytes(Path(__file__).with_suffix(".mjs").read_bytes())
    observed = subprocess.check_output(["node", "--experimental-strip-types", tmp/"live.mjs"],
                                       input=json.dumps(traces).encode(), timeout=15)
    print(json.dumps(dict(program=program, pins=PINS, scores=scores, retired_refusals=len(traces),
                          observer=json.loads(observed)), sort_keys=True))


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        check(Path(folder), *sys.argv[1:])
