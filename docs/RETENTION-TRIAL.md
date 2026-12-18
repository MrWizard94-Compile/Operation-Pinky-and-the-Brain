# Retention study · 18 December 2026

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/77abdce4b9b81fff95a0e6a20f1a4da44a1d64d7) · [Protocol](../experiments/RETENTION-PROTOCOL.md) · [Results](RETENTION-RESULTS.json)

The original recurrent advantage over flat history disappeared with full training coverage. The new scalar memory learned to write and retain a value through long delays after short training. Its advantage was unreliable after fixed-length training. Keep the deterministic register and hold promotion.

Each row counts correct decisions out of 2,560 across ten seeds. Short training uses 2, 4 and 8 slots. Covered training uses 16 slots and equal exposure to every revision position. The same prefixes receive 32 extra distractions in the 48-slot test. One slot contains the revised instruction. Shallow history has only 18 event inputs, including the initial cue and fork. The pool shares a learned encoder across events with fixed recency decay. The write network learns a scalar overwrite fraction from each event. Both models see every event.

| Training | Slots | Exchange | Shallow | Isolated | Pool | Write | Register | Cleared |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Short | 16 | 2290 | 1890 | 2548 | 2555 | 2560 | 2560 | 1280 |
| Covered | 16 | 2560 | 2560 | 2560 | 2559 | 2502 | 2560 | 1280 |
| Short | 48 | 1757 | — | 2007 | 2194 | 2465 | 2560 | 1280 |
| Covered | 48 | 1230 | — | 1647 | 2080 | 1464 | 2560 | 1280 |

Only one of four pilot comparisons passed. At 16, exchange gained 15.63 points over shallow after short training (95% paired seed bootstrap interval 8.83 to 22.27) but scored 89.45%, below 90%. Covered training yielded a tie. At 48, write beat exchange by 27.66 points after short training (17.73 to 38.01), scoring 96.29%. With covered training its gain was 9.14 points (−7.46 to 26.09) and accuracy was 57.19%. The four intervals are descriptive. This fresh-seed test uses balanced positions at 16 and a different pooled criterion from the earlier pilot. The training regimes differ in duration and position coverage, so their effects cannot be attributed to position alone.

## Reproduction

Linux Python 3.12.16, NumPy 2.3.5, AMD EPYC 9V74, one worker. Primary run 4.53 seconds and 37,840 KiB peak RSS. All journal rows matched. Use the repository root and retain partial journals on failure. Rollback runner f18e91c. No deployment or platform changes.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.retention --journal > retention.json 2> retention.jsonl)
cmp retention.json docs/RETENTION-RESULTS.json
python -B -W error -m experiments.regression
```

SHA-256 c07039cd1d5935c529d0b0656dd3613d1b81e9d824e101ec7b63d682552fda9d.
