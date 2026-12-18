"""Inference-only cold restart probe for the mixed schedule. No saved production state."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from experiments.retention import balanced, revised, train, writes


def resume(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("checkpoint digest mismatch")
    obj = json.loads(raw)
    if obj["version"] != 1:
        raise ValueError("checkpoint version")
    weights = [np.array(w) for w in obj["weights"]]
    state = np.array(obj["state"])
    suffix = np.array(json.load(sys.stdin))
    trace = writes(weights, suffix, state)[-1]
    print(sha256(trace.tobytes()).hexdigest())


def probe():
    # Fresh diagnostic seed outside both studies. Each checkpoint is transient.
    short, full, test = map(np.random.default_rng, np.random.SeedSequence(9501).spawn(3))
    a = [revised(short, d, 8, "corridor") for _ in range(48) for d in (2, 4, 8)]
    b = [balanced(full, pos, "corridor") for _ in range(24)
         for pos in full.permutation(np.arange(1, 17)).reshape(2, 8)]
    w = train(9501, "write", [batch for i in range(48) for batch in (*a[3*i:3*i+3], b[i])])
    x, y = balanced(test, np.arange(1, 49), "zigzag", delay=48)
    trace = writes(w, x, np.zeros_like(y))[-1]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"state.json"
        for cut in (1, 17, 49):
            obj = dict(version=1, state=trace[cut].tolist(), weights=[p.tolist() for p in w])
            payload = json.dumps(obj, allow_nan=False).encode()
            path.write_bytes(payload)
            command = [sys.executable, "-B", "-W", "error", __file__, str(path), sha256(payload).hexdigest()]
            suffix = json.dumps(x[cut:].tolist())
            actual = subprocess.check_output(command, input=suffix, text=True, timeout=15)
            if actual.strip() != sha256(trace[cut:].tobytes()).hexdigest():
                raise ValueError("resumed state mismatch")
            path.write_bytes(payload[:-1])
            bad = subprocess.run(command, input=suffix, text=True, capture_output=True, timeout=15)
            if bad.returncode == 0 or "checkpoint digest mismatch" not in bad.stderr:
                raise ValueError("truncation control failed")
            print("cut", cut, "all 192 state traces exact, truncation rejected")


if __name__ == "__main__":
    np.seterr(all="raise")
    if len(sys.argv) == 1:
        probe()
    else:
        resume(Path(sys.argv[1]), sys.argv[2])
