# Delayed instructions · 18 December 2026

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/00e83f72959525423bbae39fa5a92bcffb0a906c) · [Manifest](../experiments/temporal.json) · [Results](TEMPORAL-RESULTS.json)

**Decision.** The network retained one instruction through 16 distractions. The shallow history model matched it perfectly. All four comparisons missed the required ten-point advantage. Preserve the baseline and test revised instructions separately. Scaling stays on hold.

Ten training seeds each used 192 matched updates. Test events had 12 or 16 distracting observations after a single signed cue, followed by a fork. Corridor distractor signs varied independently. The unseen zigzag family alternated signs. These are abstract event streams with no geometry or physical navigation. Each opposite-cue pair had byte-identical observations after the cue. The shallow model saw all 18 slots with trailing zeros, keeping the cue at a stable position. All models used the same visible information except the current-only diagnostic. The register read observations directly. The current-only policy predicts the balanced prior.

| Policy or intervention | Correct decisions / 5,120 | Both directions correct / 2,560 |
|---|---:|---:|
| Learned exchange | 5,120 | 2,560 |
| Fixed exchange | 5,120 | 2,560 |
| Isolated halves | 5,120 | 2,560 |
| Exchange reset to initialization after training | 5,120 | 2,560 |
| Shallow history | 5,120 | 2,560 |
| Cue register | 5,120 | 2,560 |
| Current only | 2,560 | 0 |
| State cleared before fork | 2,560 | 0 |
| Shuffled instructions against original labels | 2,588 | 665 |
| Carry from unrelated episodes | 2,564 | 646 |

The trained exchange model scored 1,280/1,280 in each cell. Clearing state reduced accuracy by 50 points. Unrelated carry was damaging, so reset at episode boundaries. Neither exchange nor recurrence demonstrated an accuracy advantage. Decisions are paired and repeated within ten training seeds. Treat these counts as pilot evidence only.

## Reproduction and limits

Use Python 3.12.16, NumPy 2.3.5 on Linux, one worker. The AMD EPYC 9V74 run took 1.42 seconds and 26,604 KiB peak RSS. All ten journal entries matched. The result stores counts and Brier losses rounded to six decimals. Exact archive replay applies to these metrics. Inference state is bound to the weights. Each trained exchange model reproduced the next state and probabilities after serialization. A separate child-process test checks the restart path with fixture weights. This does not qualify durable training recovery.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.temporal --journal > temporal.json 2> journal.jsonl)
cmp temporal.json docs/TEMPORAL-RESULTS.json
python -B -W error -m experiments.regression
```

Archive SHA-256 is 6cdcc91de9f419d9617a235472f86640b62d2689a5fb7b2105bdf7aadb17419d. Retain partial journals on failure. The pre-pilot runner is at cdc82a5. No deployed models changed.
