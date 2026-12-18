"""Local timing diagnostics for the Linux sibling probe. No acceptance thresholds."""
import cProfile
import json
from pathlib import Path
import pstats
import sys
import subprocess
from unittest.mock import patch
from tempfile import TemporaryDirectory
from time import perf_counter

from integrations.selective.check import check

if __name__ == "__main__":
    for _ in range(3):
        with TemporaryDirectory() as folder:
            start = perf_counter()
            phases = {}
            run = subprocess.run
            def timed(command, *args, **kwargs):
                key = Path(command[0]).name
                if key == "vm":
                    key = command[1]
                before = perf_counter()
                result = run(command, *args, **kwargs)
                phases[key] = phases.get(key, 0)+(perf_counter()-before)
                return result
            with patch.object(subprocess, "run", timed), cProfile.Profile() as profiler:
                check(Path(folder), *sys.argv[1:])
            times = {"total": round(1000*(perf_counter()-start), 2)}
            times["children_ms"] = {k: round(1000*v, 2) for k,v in phases.items()}
            for (path, _, fn), (_, calls, _, cumulative, _) in pstats.Stats(profiler).stats.items():
                name = Path(path).name
                if (name == "subprocess.py" and fn == "run" or
                    name == "selective.py" and fn == "fit" or
                    name == "journal.py" and fn in ("admit", "start", "commit_result", "inspect")):
                    times[fn] = [calls, round(1000*cumulative, 2)]
            print(json.dumps(times, sort_keys=True), file=sys.stderr)
