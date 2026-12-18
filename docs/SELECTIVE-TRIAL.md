# Selective recall and platform replay · 18 December 2026

**Result.** A 192-parameter write network trained with two or three active keys correctly reported all four values on every held-out history. This tests retention with known addresses. The host supplies one scalar state per key and a key-match bit on every update. Matching, key allocation and query routing are explicit. The model learns write fractions and candidate values. A conventional dictionary is also perfect. There is no demonstrated benefit over that solution or evidence of learned address discovery.

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/313af8a90eb28ae885924226a769be8f84ba965e) · [Protocol](../experiments/SELECTIVE-PROTOCOL.md) · [Raw counts](SELECTIVE-RESULTS.json)

## Transfer and interference

Each length uses ten paired seeds and eight random histories per seed. Every history includes all 16 combinations of its four final signs. These are correlated examples. The independent Python oracle reads the final update per key. Every update is valid. The task has no missing keys or ambiguous writes.

| Per length, identical counts at 16 and 48 updates | Correct values / 5120 | Other than last writer / 3840 | All four correct / 1280 |
|---|---:|---:|---:|
| Learned update with matching | 5120 | 3840 | 1280 |
| All slots marked as matching | 3200 | 1920 | 160 |
| Rotated query addresses | 2560 | 1920 | 160 |
| Global latest sign | 3200 | 1920 | 160 |

Both pilot criteria passed. The 50-point advantage over the global latest sign on competing keys was identical across seeds. The descriptive bootstrap interval collapses to that value because the control is exactly balanced. It cannot bound failure rates on new tasks. The all-matching and rotated controls reuse trained weights. No scaling or model promotion.

## Cross-repository check

The [Linux harness](../integrations/selective/check.py) extracts specific source blobs by Git object ID and uses the independent oracle to construct expected result pins. [Observed results](../integrations/selective/result.json) use diagnostic seed 9701 and 32 additional histories. The model scored 128/128 alongside this path. The platform path carries deterministic reference events, without feeding labels into neural inference.

| Component | Check |
|---|---|
| [Aether](https://github.com/MrWizard94-Compile/Aether/commit/cbd6c113b795923fbb7844b42f8fb09f975fb1ad) | The C99 VM forged and executed latest_frames. Each stream has at most 128 three-byte frames (key byte and unsigned little-endian 16-bit value). Output is status 01 plus the last occurrence of each key in final occurrence order. Status 00 refuses invalid framing. All 32 projections matched. |
| [SEF](https://github.com/MrWizard94-Compile/WPAI-Shared-Execution-Framework/commit/700543140e5d29f14359d5460875b5f1432b8454) | Reopened the private SQLite journal after each commit. All 32 authorized reads matched identity, byte length and digest. Rejected 32 wrong result pins. |
| [CMSP](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform/commit/b173f6a0d73f11f21ee19363e332564832b56f7d) | Foundations replayed 1,024 immutable revisions with prior values and rejected 32 modified terminal projections. |

A trusted local harness launches the VM. SEF provides storage verification only. CMSP performs a consistency check, with no UI or execution authority. A terminal projection alone cannot authenticate intermediate changes. This experiment does not establish a live managed SEF route, end-to-end Windows parity or an ecosystem bottleneck. Next compare direct and managed execution of the same workload under the existing grants. Test unknown keys, invalidations and selective abstention separately.

## Reproduce

From OPB root on Linux use Python 3.12.16, NumPy 2.3.5, Node 24, Git and a C99 compiler. Supply local repositories containing the three pinned commits. Primary learning run 1.22 seconds, 59,480 KiB peak RSS, one worker. All ten journal rows matched. Preserve partial journals on failure.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.selective --journal > selective.json 2> selective.jsonl)
cmp selective.json docs/SELECTIVE-RESULTS.json
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 timeout 120 python -B -W error integrations/selective/check.py ../ae ../sef ../cmsp > bridge.json
cmp bridge.json integrations/selective/result.json
python -B -W error -m experiments.regression
```

Archive SHA-256 7871994827e6bb4d0552414373cc88a8f67f4446081c85363706470c851707da. Roll back to runner 56af91c and omit this opt-in integration. No existing consumer pins changed.
