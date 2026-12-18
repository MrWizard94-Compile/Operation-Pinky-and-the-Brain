# Selective memory integration audit · 18 December 2026

[Study and commands](../../docs/SELECTIVE-TRIAL.md) · [Four reviewed revisions](revisions.json) · [Partial workflow record](workflow.json)

OPB's 133 tests and 11 exact archive replays passed on Linux. Windows CPU regression and the capability probes passed on aff4c1b. The registration check also passed. All four published trees matched their reviewed files, with zero open pull requests observed.

- Aether's local 16-test C99 VM suite passed. [Linux and Windows CI](https://github.com/MrWizard94-Compile/Aether/actions/runs/50241815889) was still running when recorded.
- SEF passed all five workflows. The local durable suite ran 46 tests with one platform skip. Running the separate Windows package verifier on Linux failed because the catalog exposed only repo_health_v1. Package inputs were unchanged and the Windows checks passed.
- CMSP passed all three workflows and both targeted local playback tests. Its historical Constitution pointer 087717b0 was separately validated.
- The new combined diagnostic ran locally on Linux only. It exercises trusted local dispatch and verified storage, leaving managed execution and Windows end-to-end parity open.

## Setup versus runtime

Run from OPB root with the pinned checkouts available.

```bash
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 timeout 120 python -B -W error audits/selective/measure.py ../ae ../sef ../cmsp
```

All three outputs matched the archived diagnostic. [Timings](local-timings.jsonl) record elapsed milliseconds, with function entries as call count and cumulative milliseconds. Categories overlap. Each fresh run took 1.27 to 1.44 seconds including 0.82 to 0.97 seconds compiling the VM. All 32 VM calls together took 40 to 50 ms. Reusing a verified VM build is the first optimization to benchmark. This small sample measures local setup cost only. It cannot attribute learning limitations to a platform.

## Governance

The Aether project gate verified the 26 frozen Constitution files. The broader adoption scan [reported 60 historical references](aether-adoption.log), identical byte for byte to findings on parent 1f22bd7. No exemption or change to historical records was made. The other three adoption scans passed. Gate integrity screens found no undisclosed weakening.

Keeper.diff is a staged proposal against 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6. It adds per-category diagnostic totals and preserves individual findings and failure status. Apply with git apply --unidiff-zero in a separate checkout. Candidate validation passed with 225 tests run and one skip. Reconcile pending proposals before adoption.
