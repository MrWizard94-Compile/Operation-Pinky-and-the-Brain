# Reproducing OPB probe checks

Use the repository root for the CPU reference and archive replay.

```sh
python -B -W error -m experiments.regression
```

Use little-endian Linux, Python 3.12.16 and the [locked NumPy requirement](../../experiments/requirements.txt). The runner checks the reference suite, top-level experiment tests, quick checkpoint and routing study, and five exact JSON replays. A mismatch stops the command. It reads the archived results without updating them.

## Native coverage

The CPU command does not build the native probes. In GitHub Actions run the following workflows on the same revision using **Run workflow**. Ordinary pushes filter by path. Record the revision, run IDs, job results and skips separately.

- Reference and Aether capability probes covers the native M1–M7 path, THCE comparison, Windows SEF pilot and CMSP graph viewer.
- Independent Aether block training and Coupled Aether graph parity exercise separate numerical paths using the earlier training pin. Neural measurements viewer checks the embedded historical measurements.
- M8 bounded executive, matched receipts, native SHA-256 comparison, file-backed recovery, lost acknowledgement, and supervisor and graphs cover the orchestration studies.
- O1 family search and module replay, Platform candidate checks and G1 read-only inspector cover the platform handoffs. The historical patches run only on their original disposable checkouts.

Run each workflow with its own pinned dependency revisions. Substituting a current sibling head changes the experiment. Keep measured negative findings in the archived results even when reproduction succeeds.
