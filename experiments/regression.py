"""Replay OPB's CPU regression from the root with python -B -m experiments.regression."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPLAYS = {
    "conditioning": "CONDITIONING-RESULTS",
    "channel_trial": "CHANNEL-RESULTS",
    "optimizer_trial": "OPTIMIZER-RESULTS",
    "diversity_trial": "DIVERSITY-RESULTS",
    "diversity_audit": "DIVERSITY-AUDIT",
    "boundary": "BOUNDARY-RESULTS",
    "temporal": "TEMPORAL-RESULTS",
    "revision": "REVISION-RESULTS",
    "retention": "RETENTION-RESULTS",
    "mixed": "MIXED-RESULTS",
    "selective": "SELECTIVE-RESULTS",
    "absence": "ABSENCE-RESULTS",
    "delivery": "DELIVERY-RESULTS",
    "routed": "ROUTED-RESULTS",
}


def main():
    python = [sys.executable, "-B", "-W", "error", "-m"]
    subprocess.run(python + ["unittest", "-v"], cwd=ROOT/"reference", timeout=300, check=True)
    tests = sorted("experiments." + p.stem for p in (ROOT/"experiments").glob("test_*.py"))
    if not tests:
        raise RuntimeError("experiment tests missing")
    subprocess.run(python + ["unittest", "-v", *tests], cwd=ROOT, timeout=120, check=True)
    subprocess.run(python + ["experiments"], cwd=ROOT, timeout=120, check=True)
    for name, archive in REPLAYS.items():
        # Preserve canonical LF bytes in the child pipe on every host.
        replay = "import runpy,sys; sys.stdout.reconfigure(encoding='utf-8', newline='\\n'); runpy.run_module(sys.argv[1], run_name='__main__', alter_sys=True)"
        actual = subprocess.check_output(python[:-1] + ["-c", replay, "experiments."+name],
                                         cwd=ROOT, timeout=120)
        if actual != (ROOT/"docs"/(archive+".json")).read_bytes():
            raise ValueError("archive mismatch: " + archive)
        print("Exact replay", archive, flush=True)


if __name__ == "__main__":
    main()
