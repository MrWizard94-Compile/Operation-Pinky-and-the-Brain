"""Recount both studies from seed rows, independently resampling by index."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]/"docs"


def check(name):
    study = json.loads((ROOT/(name+"-RESULTS.json")).read_text())
    mixed = name == "MIXED"
    start = 9401 if mixed else 9301
    seeds = [study["rows"][str(s)] for s in range(start, start+10)]
    indices = np.random.default_rng(859).integers(0, 10, size=(10000, 10))
    for key, summary in study["metrics"].items():
        def values(row, model):
            if mixed:
                return sum(row[layout+"_"+key][model] for layout in ("zigzag", "corridor"))
            return sum(pair[model] for label, group in row[key[:-2]].items()
                       if label.endswith(key[-2:]) for pair in group.values())
        counts = {m: np.array([values(row, m) for row in seeds]) for m in summary["correct"]}
        if {m: int(v.sum()) for m,v in counts.items()} != summary["correct"]:
            raise ValueError("count mismatch")
        if mixed:
            target, controls = "mixed_write", summary["delta"]
        elif key.endswith("16"):
            target, controls = "exchange", {"shallow": summary["delta"]}
        else:
            target, controls = "write", {"exchange": summary["delta"]}
        total = 1280 if key == "early" else 2560
        passed = bool(counts[target].sum()/total >= .9)
        for m, expected in controls.items():
            diff = counts[target]-counts[m]
            ordered = sorted(diff[indices].sum(axis=1))
            if [diff.sum(), ordered[249], ordered[9749]] != expected:
                raise ValueError("paired interval mismatch")
            passed = passed and expected[0]/total >= .1 and expected[1] > 0
        if passed != summary["passed"]:
            raise ValueError("decision mismatch")
        print(name, key, passed)


if __name__ == "__main__":
    for archive in ("RETENTION", "MIXED"):
        check(archive)
