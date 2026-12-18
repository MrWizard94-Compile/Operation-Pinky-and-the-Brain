# Boundary sampling · 18 December 2026

**Decision.** End the sampling series. Keep uniform sampling as the default, retain shallow as the baseline for delayed-cue work and leave N2 and larger coupled training open. One of four primary comparisons met the registered criterion. These synthetic tasks give no evidence about long-term memory.

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/d46965762ab91156e9281e083e2d7e500913462d) preceded all primary observations. [Manifest](../experiments/boundary.json) and [raw results](BOUNDARY-RESULTS.json) cover 20 independent draws, six trained models per draw, and linked reset controls. Every comparison uses the same evaluation groups within a draw. All four signs stay together. The uniform arm uses 96 training groups outside the high-high corner. The alternative replaces its last 24 with groups just across one threshold and just below the other, balanced across axes. The 72 shared draws can also fall near a boundary. Each model sees 192 batches of 48 rows with Adam 0.01. No retries or selection.

## Boundary versus uniform for the linked network

Positive gain means lower mean squared error. The rule requires ten wins and at least 5% median paired gain per cell. Worst ratio is boundary MSE divided by uniform MSE.

| Task | Evaluation | Wins | Median gain | Worst ratio (seed) | Pass |
|---|---|---:|---:|---:|---|
| Product | Ordinary | 4/10 | −12.00% | 1.94 (8101) | No |
| Product | Withheld corner | 8/10 | +38.79% | 1.64 (8107) | No |
| Signed minimum | Ordinary | 2/10 | −45.47% | 1.77 (8201) | No |
| Signed minimum | Withheld corner | 10/10 | +51.21% | 0.87 (8201) | Yes |

The shallow network beat linked in 36/40 boundary-arm evaluations. Linked beat reset in all 40. These evaluations share training draws across regions. The reset result shows sensitivity to learned weights and cannot establish superiority over other trained models. No trained model made a sign error on either evaluation split. Per-model interaction residual energy and all six sampling and model comparisons per cell are archived. Reconstructed energy agreed with MSE within 1e-14.

## Reproduction

Use the repository root and NumPy 2.3.5. The original Linux run used Python 3.12.16 on AMD EPYC 9V74 with one worker, 9.54 seconds wall time and 33,440 KiB peak RSS. A subprocess enforced 120 seconds and a 256 MiB address-space limit. All 20 journal rows matched the archive. Windows replay checks numerical identity only.

```bash
(ulimit -v 262144 && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 120 python -B -W error -m experiments.boundary --journal > result.json 2> rows.jsonl)
cmp result.json docs/BOUNDARY-RESULTS.json
python -B -W error -m experiments.regression
```

Expected SHA-256 is ae25280e40700b7e368ca58e27a61dbe3255f7e067937388215f9b44a6e353f0. On interruption retain the partial journal and withhold scoring. Rollback restores the pre-study runner at 50248c1 and leaves the evidence intact. No production weights or platform pins changed.
