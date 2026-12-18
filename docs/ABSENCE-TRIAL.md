# Deletion, abstention and recall · 18 December 2026

**Decision.** The neural presence predictor missed both [registered](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/0b85f0d5440a0df57b9521bba49c5f2180fdeef9) gates. In a separate exploratory comparison, supplying verified key membership improved answers from 4,491 to 5,099 of 5,120. Keep membership explicit for this task. A deterministic latest-event dictionary already solves the entire task. This result supports a specific integration benefit and cannot establish a general neural advantage.

## Registered pilot

[Protocol](../experiments/ABSENCE-PROTOCOL.md) · [All controls and outcomes](ABSENCE-RESULTS.json)

Separate 192-parameter recurrent gates predict presence and sign. An explicit slot match is provided. The sign model is trained with absent slots coded as negative. A positive presence decision permits the sign prediction. Both absent roles should receive no value. Counts below are correct out of 640 for each role.

| Updates | Deleted | Never assigned | Live | Reinstated |
|---|---:|---:|---:|---:|
| 16 | 484 | 581 | 579 | 518 |
| 48 | 487 | 565 | 590 | 504 |
| Required | 608 | 608 | 576 | 576 |

Forcing the sign prediction at 48 updates recovered 1,270 of 1,280 active signs but answered every absent query. The register ignoring deletions failed every deleted key. See the archive for the shared-slot control.

## Exploratory Linux follow-up

[Harness](../integrations/selective/live.py) · [Observed scores and source pins](../integrations/selective/live.json)

This comparison was added after the pilot. The initial smoke seed 9901 was perfect for both arms. The expanded run includes that seed and nine fresh seeds 9902–9910. Each model pair sees identical observations. Every history has exactly four supplied addresses with one of each role. Counts out of 640 per cell are correlated within training seeds.

| Updates | Decision rule | Deleted | Never assigned | Live | Reinstated |
|---|---|---:|---:|---:|---:|
| 16 | Neural | 472 | 638 | 592 | 558 |
| 16 | Hybrid | 640 | 640 | 636 | 637 |
| 48 | Neural | 470 | 639 | 583 | 539 |
| 48 | Hybrid | 640 | 640 | 633 | 633 |

Aether live_frames uses header 02 and reserves u16 value 65535 for deletion. Original header 01 retains ordinary maximum values. A Python reducer independently validates the entire projected byte stream. SEF reads committed bytes under an independent pin and refuses retired generations. Only the keys from that verified projection enter the hybrid rule. The original trained sign gate supplies all reported values. No ground-truth values are copied into predictions. The rule depends on the supplied event semantics, complete history and trusted host. Neither neural addressing nor autonomous forgetting is claimed.

SEF rejected 1,280 retired reads while preserving historical verification. CMSP checked 40,960 events and rejected 1,280 altered projections. Replay verifies consistency and cannot authenticate intermediate events. Dispatch is local and direct. No managed launch, training recovery or Windows integration qualification. Next test variable key counts and missing or reordered events. Keep scaling blocked.

## Reproduction

From OPB root on Linux with NumPy 2.3.5, Python 3.12, Node 24, Git, a C99 compiler and the three local sibling checkouts containing the archived revisions. The primary run took 3.73 seconds and 40,976 KiB peak RSS, one worker. All ten journal rows matched. Preserve partial rows on failure.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.absence --journal > absence.json 2> absence.jsonl)
cmp absence.json docs/ABSENCE-RESULTS.json
OPENBLAS_NUM_THREADS=1 timeout 120 python -B -W error -m integrations.selective.live ../ae ../sef ../cmsp > live.json
cmp live.json integrations/selective/live.json
python -B -W error -m experiments.regression
```

The integration is opt-in. The prior selective harness and pins remain unchanged. Roll back to the c5f513a regression runner if needed.
