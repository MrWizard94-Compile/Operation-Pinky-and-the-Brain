# Ordered recall verification · 18 December 2026

[Registered experiments](../../docs/ORDERED-RECALL.md) · [Reviewed revisions and file inventory](revisions.json) · [Partial workflow record](workflow.json)

## Combined diagnostic

This is exploratory. It reuses the original ten delivery seeds after the independent routed trial. The eight-slot failure in the original dense experiment remains recorded. The wrapper captures the verified chronological events and the membership set returned by the pinned platform path. It runs the original scorer unchanged, retrains the sign gate deterministically with the same seeds, and applies addressed writes to those events.

The first [output](combined.jsonl) line matches the archived platform result exactly. The second gives seed, slot count, active count, correct active values and false present answers per cell. The combined method returned 438/438 active values at four slots, 853/853 at eight and no false answers across 629 absent slots. This does not establish a production reliability bound. It depends on a trusted event count, complete histories, explicit key matches and correct membership. A conventional dictionary also solves the task. A next test should use new histories with late corrections and conflicting source versions.

Run from OPB with the three checkouts in the study guide.

```bash
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 timeout 120 python -B -W error audits/ordered/combined.py ../ae ../sef ../cmsp > combined.jsonl
cmp combined.jsonl audits/ordered/combined.jsonl
```

## Verification limits

The prior Aether and OPB workflow runs finished successfully. New Linux results include 138 OPB tests and 14 exact archive replays, all 16 C99 VM tests, 48 SEF durable tests with one platform skip and four CMSP replay tests. The five hosted SEF workflows passed. This integrated harness uses direct Linux dispatch, without a managed OS worker or end-to-end Windows qualification.

Gate-integrity screens passed and published trees matched the reviewed copies. The Aether adoption checker still reports the same 60 [historical references](../selective/aether-adoption.log). Other adoption scans passed. Keeper.diff is a separate proposed amendment to reject padded identifiers, checked using git apply --check --unidiff-zero at frozen law 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6. Candidate validation passed with 225 tests run and one skip. Reconcile pending proposals before adoption. No change to canonical law.

All three CMSP workflows and the three OPB Windows CPU runs passed. At recording time [Aether CI](https://github.com/MrWizard94-Compile/Aether/actions/runs/50332991165) and [OPB capability probes](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/50333567018) were still running.
