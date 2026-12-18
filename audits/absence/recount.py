"""Recompute registered decisions and exploratory errors independently from raw counts."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[2]
pilot = json.loads((root/"docs/ABSENCE-RESULTS.json").read_bytes())
live = json.loads((root/"integrations/selective/live.json").read_bytes())
roles = ("deleted", "never", "live", "restored")
for length in ("16","48"):
    for name, expected in pilot["metrics"][length]["counts"].items():
        actual = {r: sum(pilot["rows"][str(seed)][length][name][r] for seed in range(9801,9811))
                  for r in roles}
        if actual != expected:
            raise ValueError("unmatched totals")
    d = pilot["metrics"][length]["counts"]["dual"]
    passed = all(d[r]/640 >= cutoff for r, cutoff in zip(roles, (.95,.95,.90,.90), strict=True))
    if passed != pilot["metrics"][length]["passed"]:
        raise ValueError("gate mismatch")
    print("pilot", length, passed)

for start in (9901,9902):
    for model in ("neural","hybrid"):
        totals = [sum(live["scores"][str(seed)][length][model][role]
                      for length in ("16","48") for seed in range(start,9911)) for role in roles]
        print(start, model, totals, sum(totals), "of", (9911-start)*512)
