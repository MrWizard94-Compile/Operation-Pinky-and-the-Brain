"""Preregistered M2 corpus and independent exact-scan baseline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import tempfile
import time

from memory_ledger import DIMENSION, Hit, Ledger, Record, choose

SEEDS = (11, 23, 47)
SIZES = (16, 64, 256)
K, LIMIT, WINDOW = 4, 6, 16


def corpus(seed, size):
    rng = random.Random(seed)
    keys = rng.sample(range(2**DIMENSION), size)
    records = tuple(Record(i, bytes(int(x) for x in f"{key:032b}"),
                           rng.randrange(-(2**31), 2**31))
                    for i, key in enumerate(keys, 1))
    # Generate cues only after the population and payloads were fixed.
    cues = []
    for record in records:
        cue = bytearray(record.key)
        erased = set(rng.sample(range(DIMENSION), 8))
        for i in erased:
            cue[i] = 2
        for i in rng.sample([i for i in range(DIMENSION) if i not in erased], 3):
            cue[i] ^= 1
        cues.append(bytes(cue))
    return records, tuple(cues)


def oracle(records, cue, k=K, limit=LIMIT):
    # Independent packed bitwise computation and full sort, not bounded insertion.
    mask = int.from_bytes(bytes(int(v != 2) for v in cue), "big")
    query = int.from_bytes(bytes(v if v != 2 else 0 for v in cue), "big")
    ranked = sorted(Hit(((int.from_bytes(r.key, "big") ^ query) & mask).bit_count(),
                        r.id, r.value) for r in records)
    return [h for h in ranked if h.distance <= limit][:k]


def benchmark(directory):
    rows = []
    for seed in SEEDS:
        for size in SIZES:
            records, cues = corpus(seed, size)
            db = directory / f"{seed}-{size}.db"
            ledger = Ledger(db)
            ledger.create()
            if ledger.remember_many((r.key,r.value) for r in records) != list(range(1,size+1)):
                raise ValueError("persisted ID sequence mismatch")
            restored, head = Ledger(db).snapshot()
            if restored != records:
                raise ValueError("restored record mismatch")
            hits = window_hits = shuffled_hits = abstained = exact = audited = compared = window_compared = max_retained = 0
            t0 = time.perf_counter()
            for r,cue in zip(records,cues):
                got = Ledger(db).recall(cue, K, LIMIT)
                wanted = oracle(records,cue)
                if got["hits"] != wanted or got["head"] != head:
                    raise ValueError(f"ranked mismatch {seed}/{size}/{r.id}")
                max_retained = max(max_retained,got["retained"])
                exact += 1
                audited += got["audited"]
                compared += got["compared"]
                if got["hits"]:
                    best = got["hits"][0]
                    hits += best.id == r.id and best.value == r.value
                    shuffled_hits += best.id == r.id % size + 1
                else:
                    abstained += 1
                recent = choose(records[-WINDOW:],cue,K,LIMIT)
                window_compared += recent["compared"]
                window_hits += bool(recent["hits"] and recent["hits"][0].id == r.id
                                    and recent["hits"][0].value == r.value)
            row = dict(seed=seed, records=size, queries=size, exact_ranked_queries=exact,
                       top1=hits, recent16=window_hits, shuffled=shuffled_hits,
                       abstained=abstained, audit_rows=audited, compared=compared,
                       recent_compared=window_compared, known_per_query=24,
                       max_retained=max_retained, database_bytes=db.stat().st_size, head=head,
                       query_wall_seconds=round(time.perf_counter()-t0,6))
            rows.append(row)
            print(json.dumps(row, sort_keys=True),flush=True)
    if sum(r["queries"] for r in rows)!=1008 or any(r["exact_ranked_queries"]!=r["queries"]
            or 10*r["top1"]<9*r["queries"] or 10*r["shuffled"]>r["queries"]
            or r["compared"]!=r["records"]**2 or r["audit_rows"]!=r["compared"] for r in rows):
        raise ValueError("preregistered accuracy, parity or workload gate failed")
    biggest=[r for r in rows if r["records"]==256]
    if 2*sum(r["top1"]-r["recent16"] for r in biggest)<sum(r["queries"] for r in biggest):
        raise ValueError("preregistered recent-window gain gate failed")
    print("PASS M2 empirical: 1008 ranked queries, three seeds, three sizes, fixed thresholds",flush=True)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pinky-memory-") as directory:
        rows=benchmark(Path(directory))
    if args.report:
        with args.report.open("x",encoding="utf-8") as f:
            json.dump({"schema":"pinky.memory-experiment/v1","rows":rows},f,indent=2)
            f.write("\n")


if __name__=="__main__":
    main()
