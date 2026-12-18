# Reproducing OPB probe checks

Use the repository root for the CPU reference and archive replay.

```sh
python -B -W error -m experiments.regression
```

Use little-endian Linux, Python 3.12.16 and the [locked NumPy requirement](../../experiments/requirements.txt). The runner checks the reference suite, top-level experiment tests, quick checkpoint and routing study, and five exact JSON replays. A mismatch stops the command. It reads the archived results without updating them.

## Windows CPU regression (PowerShell)

Use x64 CPython 3.13.12 and a fresh checkout. The Windows wheel is pinned by
SHA-256; no global package changes or Linux subsystem are needed. From the
repository root, with that Python selected:

```powershell
python -m venv C:\WPAI\OPB-Regression\venv
$py = 'C:\WPAI\OPB-Regression\venv\Scripts\python.exe'
& $py -m pip --isolated install --require-hashes --no-deps --only-binary=:all: -r experiments/requirements-windows-cp313.txt
if ($LASTEXITCODE) { throw "OPB dependency installation failed ($LASTEXITCODE)" }
& $py -B -W error -m experiments.regression
```

The same assertions and five byte-for-byte CPU archive comparisons apply.
The checkout must preserve the archives' LF bytes; if this is an older
Windows checkout that still has CRLF copies, use a fresh checkout rather
than changing the published archives. This covers Python reference code,
not the real Windows Aether/SEF training route. Historical scale
measurements that depend on Unix process counters still require Unix.

## Native coverage

The CPU command does not build the native probes. In GitHub Actions run the following workflows on the same revision using **Run workflow**. Ordinary pushes filter by path. Record the revision, run IDs, job results and skips separately.

- Reference and Aether capability probes covers the native M1–M7 path, THCE comparison, Windows SEF pilot and CMSP graph viewer.
- Independent Aether block training and Coupled Aether graph parity exercise separate numerical paths using the earlier training pin. Neural measurements viewer checks the embedded historical measurements.
- M8 bounded executive, matched receipts, native SHA-256 comparison, file-backed recovery, lost acknowledgement, and supervisor and graphs cover the orchestration studies.
- O1 family search and module replay, Platform candidate checks and G1 read-only inspector cover the platform handoffs. The historical patches run only on their original disposable checkouts.

Run each workflow with its own pinned dependency revisions. Substituting a current sibling head changes the experiment. Keep measured negative findings in the archived results even when reproduction succeeds.
