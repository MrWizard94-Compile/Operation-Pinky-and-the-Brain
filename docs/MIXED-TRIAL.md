# Mixed-delay training · 18 December 2026

**Finding.** A learned write gate trained on varied delays answered all 3,840 held-out decisions correctly. The deterministic latest-instruction register did too. The mixed schedule beat both training controls on early revisions and tied short training on later revisions. The requirement to improve both regions remains unmet.

[Prior study](RETENTION-TRIAL.md) · [Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/0cca83867344a45475acaf01324bf73af301b9e4) · [Results](MIXED-RESULTS.json)

## Design and outcomes

Ten fresh seeds, two abstract distractor patterns and all four initial and revised sign combinations at every position. Each trial starts with an instruction, has 48 intervening slots including one second instruction, and ends at a fork. Early revisions leave 32 to 47 distractions before the decision. Later revisions leave 0 to 31. No model trained on positions beyond 16. Models use 192 Adam updates of 32 episodes per seed. Short trains at 2, 4 and 8 slots, covered at 16, and mixed in repeating cycles of 2, 4, 8 and 16. This matches episode counts, though processing time steps differ. The write model learns event values and overwrite fractions with one scalar of recurrent state. The feedforward pool uses shared features and a fixed recency decay.

| Model | Early, positions 1–16 | Later, positions 17–48 |
|---|---:|---:|
| Mixed write | 1280/1280 | 2560/2560 |
| Short write | 1100/1280 | 2560/2560 |
| Covered write | 704/1280 | 1970/2560 |
| Mixed pool | 1033/1280 | 2532/2560 |
| Short pool | 1094/1280 | 2558/2560 |
| Covered pool | 1016/1280 | 2557/2560 |
| Register | 1280/1280 | 2560/2560 |

Early gains were 14.06 points against short (paired 95% bootstrap interval 7.97 to 20.16) and 45.00 against covered (35.00 to 50.00). Later gains were zero against short and 23.05 against covered (16.17 to 28.44). The predeclared threshold was 90% accuracy, a ten-point gain and positive lower bound against each write control in each region. Each resample keeps the full seed together. Intervals are descriptive, and perfect observed performance cannot bound unseen failures.

This is a two-instruction synthetic pilot. The task has a perfect conventional solution. Before adopting the gate, test multiple competing destinations, irrelevant updates and selective recall on fresh trajectories. Preserve the register control and keep scaling blocked. No platform changes or persistent training recovery are claimed.

## Reproduction

Python 3.12.16, NumPy 2.3.5, Linux AMD EPYC 9V74. Primary run 3.88 seconds, 43,716 KiB peak RSS, one worker. Ten journal entries matched. Preserve partial journals and stop on failure. Rollback runner 0cca838.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.mixed --journal > mixed.json 2> mixed.jsonl)
cmp mixed.json docs/MIXED-RESULTS.json
python -B -W error -m experiments.regression
```

Archive SHA-256 7c6870eacef4fef5b8370a2c679187be983e802fd6ba475e7bb5f833a5c7bc96.
