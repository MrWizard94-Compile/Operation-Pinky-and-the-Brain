# Ordered recall and selective writes · 18 December 2026

**Decision.** Use verified ordering and test addressed writes in the next integrated workload. Neither pilot establishes a learned addressing capability. The host supplies the addresses, sequence metadata and current membership. A conventional ordered dictionary remains perfect for these synthetic tasks.

## Recovering shuffled events

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/1d69a8b5dfb751564da4b784ac52c27dcf5f217f) · [Protocol](../experiments/DELIVERY-PROTOCOL.md) · [Results](DELIVERY-RESULTS.json)

The same trained sign gate processed 32 updates in chronological order, shuffled arrival order and restored order. The corresponding membership masks came from the latest updates in each ordering. Ten seeds, 16 histories per seed and size. Each raw triple counts correct answers, false answers on absent keys and correct active values.

| Slots | Arrival order | Recovered and clean | False presence before → after | Correct active after | Pilot |
|---|---:|---:|---:|---:|---|
| 4 | 261/640 | 634/640 | 114 → 0 | 432/438 | Pass |
| 8 | 688/1280 | 1204/1280 | 184 → 0 | 777/853 | Fail |

The recovered decisions equaled clean decisions exactly. Eight-slot accuracy was 94.06%, below the 95% threshold. Correct ordering removed the stale answers while leaving the original value errors. An arrival-order dictionary also failed, at 264/640 and 714/1280. No claim about the prevalence of delivery faults follows from deliberately shuffling every batch.

## Platform replay

[Linux harness](../integrations/selective/ordered.py) · [Output and pins](../integrations/selective/ordered.json)

- [Aether](https://github.com/MrWizard94-Compile/Aether/commit/10e58f70b41bdc2d59f275871b08b1e83bb71e3b) restores 0–128 frames. A count byte precedes four-byte records with a zero-based ordinal, key and little-endian unsigned 16-bit value. Success is byte 03 plus chronological three-byte frames. Byte 00 signals refusal. Every ordinal must occur exactly once. The bounded scan is quadratic. All 320 histories matched Python, and all 640 truncated or duplicate batches were refused.
- [SEF](https://github.com/MrWizard94-Compile/WPAI-Shared-Execution-Framework/commit/aeef98b52360bb0de52fb4497d5d3d87c731c19c) compares immutable delivery bytes against a SHA-256 pinned before the read, retaining current-generation and output checks. It rejected 320 different permutations even though their logical histories were equivalent. The harness admits the original wire input. A trusted prior digest is required to detect changes before admission.
- [CMSP](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform/commit/c60bb2d483738840587ca0fba80877f580516742) matched all 10,240 updates with their delivery positions and terminal state. It refused 960 malformed cases, including alterations to overwritten events that preserve the final state.

All seed counts matched the archived experiment. Numbering alone cannot detect a rewritten count with a consistent truncated prefix. Refusal does not retrieve missing data. This is direct local dispatch, without managed execution or end-to-end Windows qualification.

## Addressed writes on fresh histories

[Follow-up registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/b8f3b88b169cafb21b2d1ec2b23c4d8b62fd53dc) · [Results](ROUTED-RESULTS.json)

On new chronological histories, both arms used the same trained weights, exact membership and inputs. The dense gate processes every update at every slot with a match bit. Routed inference leaves nonmatching states untouched. This is an architectural intervention. Only active values count. Missing keys and transport recovery are outside this comparison.

| Slots | Dense correct | Routed correct | Mean gain in points | Paired 95% interval |
|---|---:|---:|---:|---:|
| 4 | 430/439 | 439/439 | 1.98 | 0.47 to 3.71 |
| 8 | 789/858 | 858/858 | 8.04 | 5.32 to 10.41 |
| 16 (stress) | 1241/1493 | 1493/1493 | 16.79 | 12.48 to 20.99 |

The eight-slot gate and four-slot guard passed. Gains weight ten seeds equally. Bootstrap samples preserve each seed. Divide archived gain sums by 100,000 for percentage points. Perfect pilot scores leave uncertainty on new histories. The separate eight-slot failure above remains recorded. Next combine verified transport with routed inference and vary address ambiguity, missing markers and delayed corrections.

## Reproduction

Linux Python 3.12, NumPy 2.3.5, C99 compiler, Git and Node 24. Primary and follow-up runs used one worker, took 2.93 and 2.63 seconds and peaked at 29,716 and 32,060 KiB RSS respectively. Both journals matched the archives. Preserve partial journals on failure. From OPB root with sibling clones containing the pinned Git objects run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -v 262144 && timeout 120 python -B -W error -m experiments.delivery --journal > delivery.json 2> delivery.jsonl)
cmp delivery.json docs/DELIVERY-RESULTS.json
(ulimit -v 262144 && timeout 120 python -B -W error -m experiments.routed --journal > routed.json 2> routed.jsonl)
cmp routed.json docs/ROUTED-RESULTS.json
timeout 120 python -B -W error -m integrations.selective.ordered ../ae ../sef ../cmsp > ordered.json
cmp ordered.json integrations/selective/ordered.json
python -B -W error -m experiments.regression
```

Rollback uses the earlier runner eb2a99f and the original live projection harness. Existing sibling pins and production models remain unchanged.
