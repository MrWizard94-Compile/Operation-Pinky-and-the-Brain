# Revised delivery instructions · 18 December 2026

**Pilot result.** Exchange scored 5,004/5,120 (97.73%), 18.09 percentage points ahead of shallow history (4,078/5,120). All eight registered pooled criteria passed. The deterministic latest-cue register solved every case. The [original single-instruction tie](TEMPORAL-TRIAL.md) stands.

[Registration and generator](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/30f03f29741838733d0ddeaa479c247355d0c00f) · [Raw outcomes](REVISION-RESULTS.json)

## What changed

Each episode now replaces one distractor at a random position with a second instruction. The latest instruction determines the destination. Each group shares distractions and timing across all four combinations of first and second instructions. Half the time the destination changes. The remaining half confirms it. Distractor layout and total delay transfer follow the single-cue protocol. These models were trained afresh on the two-cue task. This is offline supervised learning on abstract sequences.

For each of ten fresh seeds, train each model with identical 192 batches of 32 episodes. The primary network has 12 recurrent units (192 weights). The comparison uses four hidden units and all 18 event slots (220 weights). Each cell combines 640 decisions. The rule requires at least 576 correct and at least 64 more than both shallow and cleared. Counts below are correct decisions. The register scored 640 and cleared state scored 320 in every row.

| Layout | Delay | Second instruction | Exchange | Isolated | Fixed | Shallow |
|---|---:|---|---:|---:|---:|---:|
| Corridor | 12 | Change | 640 | 640 | 640 | 534 |
| Corridor | 12 | Confirm | 640 | 640 | 640 | 534 |
| Corridor | 16 | Change | 634 | 622 | 596 | 487 |
| Corridor | 16 | Confirm | 576 | 601 | 591 | 487 |
| Zigzag | 12 | Change | 640 | 640 | 640 | 545 |
| Zigzag | 12 | Confirm | 640 | 640 | 640 | 545 |
| Zigzag | 16 | Change | 640 | 613 | 596 | 473 |
| Zigzag | 16 | Confirm | 594 | 598 | 591 | 473 |

Each raw triple is correct decisions of 64, both correct of 32 matched pairs, and Brier loss rounded to six decimals. Always following the original cue fails every changed goal. The weakest exchange seed (9210) scored 459/512. One cell only just met the accuracy threshold. Of 116 exchange mistakes, 110 occurred on confirmations. The isolated recurrent baseline scored 4,994 and fixed exchange 4,934. The ten-decision edge over isolated is insufficient to recommend learned exchange.

**Limits and next test.** Shallow history has separate weights for later positions that never received a cue in training. Recurrent weights are shared over time. Evaluate a shared per-event feedforward comparator with recency pooling and matched training exposure before attributing the difference to recurrence. Freeze a fresh replication with seed-level uncertainty and examine repeated confirmations. Keep the register for simple tasks. This pilot cannot authorize N2 promotion, continual learning or scaling.

## Reproduction

Linux, Python 3.12.16, NumPy 2.3.5, AMD EPYC 9V74, one worker, 1.42 seconds, 26,740 KiB peak RSS. All ten journal rows matched the archive. Keep partial rows if interrupted and stop. Use the previous runner at eea1521 for rollback. No external runtime changed.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.revision --journal > revision.json 2> journal.jsonl)
cmp revision.json docs/REVISION-RESULTS.json
python -B -W error -m experiments.regression
```

Expected archive SHA-256 is aa7d1c8d6771f9c236d60a2e4e14df149a44e0005e6cd77087f7c154c1295158.
