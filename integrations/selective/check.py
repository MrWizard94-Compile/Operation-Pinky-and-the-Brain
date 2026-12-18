"""Local read-only sibling imports. Run from OPB root with PYTHONPATH=."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from experiments.selective import encode, fit, oracle, stream, writes

PINS = ("cbd6c113b795923fbb7844b42f8fb09f975fb1ad",
        "700543140e5d29f14359d5460875b5f1432b8454",
        "b173f6a0d73f11f21ee19363e332564832b56f7d")


def materialize(repo, revision, root, files):
    # Extract only reviewed blobs, independent of the sibling's working tree.
    for path in files:
        dest = root/path
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(subprocess.check_output(
            ["git", "-C", repo, "show", revision+":"+path], timeout=15))


def check(tmp, ae, sef, cmsp):
    materialize(ae, PINS[0], tmp, [
        "seed/aether_seed.aeth", "runtime/aether_vm.c", "event-projection.project.json",
        "stdlib/event_projection.ae", "stdlib/event_stream.ae",
        *["tools/stage0/"+s+".py" for s in ("aether_zero","aeth11","forge_primitive","verify_primitive")]])
    materialize(sef, PINS[1], tmp, ["work/wpai-exec-durable/"+s+".py" for s in ("journal","result_snapshot")])
    materialize(cmsp, PINS[2], tmp, ["src/foundations/event-replay.ts"])
    sys.path[:0] = [str(tmp/"tools/stage0"), str(tmp/"work/wpai-exec-durable")]
    from aether_zero import build_project_catalog
    from result_snapshot import ExecutionIdentity, Journal, ResultPin, digest, read_pinned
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
    rng = np.random.default_rng(9701)
    weights = fit(9701)
    traces = []
    correct = 0
    for n in (16, 48):
        data = stream(rng, 4, n, 1)
        truth = oracle(data, 4)
        logits = writes(weights, encode(data, 4), np.zeros(truth.size))[-1][-1]
        correct += int(np.count_nonzero((logits >= 0) == truth.ravel()))
        for seq, labels in zip(data.transpose(1, 0, 2), truth, strict=True):
            payload = bytes(b for key, sign in seq for b in (int(key), int(sign > 0), 0))
            keys = sorted(range(4), key=lambda k: max(i for i,event in enumerate(seq) if event[0] == k))
            expected = bytes([1]+[b for k in keys for b in (k, int(labels[k]), 0)])
            identity = ExecutionIdentity("OPB", "select-"+str(len(traces)), "projection", "1.0.0",
                                         program, digest(b"offline"), digest(b"local"), digest(payload), 1)
            pin = ResultPin(digest(identity.canonical()), digest(expected), len(expected))
            def authorize(asked, action, bound=identity):
                return asked == bound and action in {"admit", "start", "commit", "inspect"}
            journal = Journal(store, authorize, create=not traces)
            journal.admit(identity, expected_generation=0)
            journal.start(identity)
            path = tmp/"events"
            path.write_bytes(payload)
            result = subprocess.check_output([vm, "call", artifact, "latest_frames", path], timeout=5)
            if result != expected:
                raise ValueError("Aether and oracle differ")
            journal.commit_result(identity, result)
            cold = Journal(store, authorize)
            verified = read_pinned(cold, identity, pin)
            try:
                read_pinned(cold, identity, replace(pin, result_sha256=digest(b"wrong")))
            except JournalRefusal as exc:
                if exc.code != "pin_mismatch":
                    raise
            else:
                raise ValueError("accepted mismatched result")
            traces.append([payload.hex(), verified.hex()])
    (tmp/"observe.mjs").write_bytes(Path(__file__).with_name("observe.mjs").read_bytes())
    observed = subprocess.check_output(["node", "--experimental-strip-types", tmp/"observe.mjs"],
                                       input=json.dumps(traces).encode(), timeout=15)
    print(json.dumps(dict(program=program, pins=PINS, neural_correct=correct, decisions=128,
                          pinned_reads=len(traces), refused_pins=len(traces), observer=json.loads(observed)),
                     sort_keys=True))


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        check(Path(folder), *sys.argv[1:])
