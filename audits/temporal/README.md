# Temporal pilot review

Candidate 82c7f2a26690b7047cbc4dba7c26427969c45341. Both experiments were registered separately. See [single cue](../../docs/TEMPORAL-TRIAL.md) and [revisions](../../docs/REVISION-TRIAL.md) for reproduction, primary rules and limits. Linux passed 125 tests with warnings treated as errors and reproduced all eight archives. Windows job 154940968431 passed the same runner. Earlier Windows jobs 154940051477, 154940337915 and 154940613514 passed their respective revisions.

## Exploratory breakdown

Across revised-goal training seeds, exchange beat shallow in 10/10 aggregate comparisons by 2.54 to 22.07 percentage points. It beat isolated in five, tied in two and lost in three. Aggregate over both layouts, both delays and both instruction outcomes within each seed before comparing.

All 116 exchange errors occurred at delay 16. Of the 110 confirmation errors, 88 came at positions 9–16 (88/660 decisions), beyond the training cue positions. The other 22 occurred at positions 1 and 2. All six changed-goal mistakes came when the new goal immediately followed the original. These are observed associations. Test spacing and position separately on fresh draws before concluding why they occurred.

From the root on Linux, reproduce [the breakdown](positions.csv) with the following command. The script checks all 80 exchange triples before printing. Position 1 is the event after the initial cue.

```bash
(ulimit -v 262144 && PYTHONPATH=. OPENBLAS_NUM_THREADS=1 timeout 120 python -B -W error audits/temporal/positions.py > positions.csv)
cmp positions.csv audits/temporal/positions.csv
```

The staged Keeper.diff applies with git apply --unidiff-zero to Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6. Validation passed and 225 tests ran with one skip in an isolated copy. Reconcile queued proposals before adoption. Prior governance and installed mirror findings remain open.
