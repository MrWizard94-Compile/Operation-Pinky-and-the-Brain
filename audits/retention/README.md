# Memory retention review · 18 December 2026

Candidate a4daeb273dba744fad145166bae0413157b660dd. The [retention study](../../docs/RETENTION-TRIAL.md) and [mixed follow-up](../../docs/MIXED-TRIAL.md) use separate, preregistered seed ranges. One of four initial and one of two follow-up comparisons passed. No production promotion. Linux regression passed 130 tests and all ten archive replays. The following additional checks are Linux diagnostics outside the primary score.

## Paired evidence

From the repository root run the commands below with Python 3.12 and NumPy 2.3.5.

```bash
python -B -W error audits/retention/recalculate.py
(ulimit -v 262144 && PYTHONPATH=. OPENBLAS_NUM_THREADS=1 timeout 120 python -B -W error audits/retention/restart.py)
```

The independent calculation groups raw counts by seed and resamples indices. The counts, bootstrap endpoints and decisions matched. Early mixed write scored 128/128 on all ten seeds. It improved over short on nine seeds and tied one. Fixed-length training scored only 64/128 on nine seeds and 128/128 on one. Preserve this variability in any replication.

## Cold restart

Fresh diagnostic seed 9501, mixed write model, 192 zigzag sequences. A separate Python process restored weights and scalar state at cuts 1, 17 and 49. It received only the remaining observations. At each cut the SHA-256 digest of all remaining state values matched uninterrupted inference exactly. Each truncated checkpoint was rejected using a separately supplied expected digest. Test files were temporary. This checks local inference continuity, excluding optimizer restoration, durable storage, hostile checkpoint handling and managed SEF recovery.

## Governance

Keeper.diff applies with git apply --unidiff-zero to 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6. The candidate requires three distinct audit observations and rejects duplicate padding. Source validation passed and 225 tests ran with one skip. Reconcile other queued proposals before adoption. The installed mirror and historical record issues from the earlier audit are outside this experiment and remain open.
