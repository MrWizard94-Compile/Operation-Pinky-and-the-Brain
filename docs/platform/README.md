# Coordinated platform trials · 2026-12-13

Base OPB 0e0312ca38eac943499543622e8b6c5dc174fb18. Sibling pins as in
[convergence](../CONVERGENCE.md). Candidate checks operate on temporary
checkouts only. No publication to siblings without owner coordination.
No staging imports. Preserve the fixed G1 archive and all negative results.

## Registration before primary observations

**Linux S1.** Require a delegated cgroup v2 leaf controlled only by the
host, with writable cgroup.kill, pids.max, memory.max and cgroup.procs.
No test process may start outside containment and then move itself in.
Require pre-launch refusal without delegation. With prerequisites require
kernel placement before helper code, a synthetic child retaining stdout
after its parent exits, cancellation, timeout, failed attachment, output
flood capped at 16 KiB, memory and PID limit events, independently sampled
pids via pidfds plus populated=0 twice after termination. Stop without
authority or on any mismatch. No managed Linux admission or S2 until
qualification and approval. Windows retains the existing suite. The
SEF patch changes Linux W2 expectations to mandatory early refusal
because W2 requires Class B. Prior successes remain mandatory on Windows.
Linux discovery must exclude W2 and preserve W1 policy. Initial negative
suite and corrected observations are retained.

**C1.** Pin G1 by archive SHA-256 and validate 48 records, including 24
committed, 16 unresolved and 8 empty. Reject changed bytes and malformed
records. Verify selection, event ordering, cursor navigation and playback
in Chromium and a CMSP Electron desktop checkout. Deny commands and require
no guest calls. Read-only module only.

**O1.** Study recurring five-option deployment configurations. Training
is disabled. For each independent family draw a base of six random clauses
(1–3 distinct variables, uniform signs), then two extra clauses per request.
Keep unsatisfiable families. Use 16 unseen families per seed 1021, 1031,
1033 and four requests per family. Develop only on 107. All arms see the
same eight clauses and immutable catalog of solutions for the base alone.
Form each family's catalog before drawing requests. No evaluation answer
enters memory. Exhaust all 32 masks offline for independent scoring only.
Compare ascending enumeration, descending literal agreement score, fixed
associative recall followed by score ordering, and the same recall plus
a fixed neural choice between two base solutions followed by score ordering.
Match eight distinct full-mask checks, stop at first verified solution.
Score counts satisfied literal occurrences. Break ties by lower mask.
Charge preprocessing separately. A neural cue encodes whether positive
occurrences outnumber negative for each option, in option order. Use the
unchanged M7 neural_signal and associative operator. Require exact trace
parity with independent enumeration and no invalid answers. Require both
a five percentage point feasible solved gain over the strongest conventional
arm and fewer mean checks for a positive result. Report all seeds and
adverse outcomes. No learning or intelligence claim. CPU only, 600 s,
512 MiB per process, 30 s per call, 90 s per build command, at most 800
VM calls. Stop and preserve mismatches. Freeze implementation before use.

### O1 implementation freeze

The base memory key is the low bit of each of 32 SHA-256 bytes.
Every arm receives the same immutable four-family shard and two 5-bit
values per key. These are the lowest and highest satisfying base masks
(or sentinel 32 twice). Aether uses OPB Hamming distance and requires
exactly one exact hit. Recall prefers the lower, neural chooses upper
on a positive response. The existing four-weight classifier consumes
the first four of five majority bits. No retraining. Score ordering
ranks all masks by occurrence counts without checking conjunctions.
The eight-check budget covers complete formula queries only. Catalog
setup exhausts 32 masks per family and is reported separately. Families
are structurally shared synthetic constraints with random updates.
No assumption that actual deployments share this distribution.
Order rotates per request. A failed cutoff is unknown, never proof of
infeasibility. Compare mean checks over all requests, fraction solved
over feasible requests and measured end-to-end launch times. A dev run
on 107 passed all 256 comparisons before freezing.

### O1 correction before replacement evaluation · December 17

[Invalid primary](invalid-catalog.json) and original development data
used an eight-clause feasibility predicate on six-clause bases. Two empty
clauses made every bank empty. The three scored arms therefore produced
identical traces. Discard that comparison. Use untouched seeds 1049,
1051 and 1061 with original thresholds and budgets. Require nonempty
banks, disjoint prior keys and independently check each six-clause pair
by repeating two clauses in the eight-clause predicate.

### SEF consumer regression registration

Use accepted main 024745cda05a16fe2a0abba146c35dc2edbc1311, private S3a
result journal only. All 24 archived G1 terminal fixtures, each at six
process exits and two independent reads. Require exact verified bytes,
unchanged read dispositions, explicit absence or unresolved status
before commit, duplicate refusal and stale transition refusal. No worker
launch. Use the native G1 verification and separate conventional DAG.
Budget 30 s per process and 600 s total. This is replay of disclosed
results, never fresh learning data or production Linux qualification.

## Findings and reproduction · December 17

**O1 did not meet the usefulness gate.** [Corrected freeze](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/60caf354ece19fe7c8283bc246aca156f0553ef4)
· [raw evidence](search.json) · [development](development2.json).
Of 192 requests, 114 had solutions. All 768 native traces matched the
independent candidate ordering and validity checks. A cutoff reports no
solution found under budget. There were no invalid returned masks.

| Arm | Solved by seed 1049 / 1051 / 1061 | Solved of 114 | Total complete checks | Median ms | Reply bytes |
|---|---|---:|---:|---:|---:|
| Ascending | 26 / 11 / 10 | 47 | 1340 | 1.812 | 1532 |
| Literal score | 47 / 37 / 24 | 108 | 919 | 1.816 | 1111 |
| Recall then score | 47 / 36 / 27 | 110 | 848 | 4.759 | 1040 |
| Recall and neural then score | 47 / 36 / 27 | 110 | 841 | 4.755 | 1033 |

The hybrid gained 1.75 percentage points against score ordering and
reduced mean checks from 4.79 to 4.38. The threshold was five points
plus fewer checks. It took about 2.62 times the median wall time.
Recall changed 133 traces. The fixed neural rule changed six relative
to recall and saved seven checks in aggregate without increasing the
solved count. The result varied by family suite. The catalog had at
least one solution for 38 of 48 families. Exact family metadata was
available up front, so this tests recurrence within previously unseen
families with known bases. It cannot establish generalization to unseen
base constraints without provisioning. Workload is synthetic.

Catalog preparation took 4.36 ms and 1,536 base mask checks. Total
wall time 3.974 s, peak host and child 16,768 and 46,248 KiB. Each arm
sent 30,912 bytes across 192 launches. Measurements include launch and
transport. Input is a closed trusted research fixture. The exhaustive
oracle is for scoring only. Each trace ends in the result byte or 32.
Run from OPB with the historic Aether checkout a8d9ec541bdff26c697c367536490dfbc7afc8b2
using Python 3.11+, cc and Linux.

```sh
python3 -B -W error orchestration/family_trial.py --aether ../m8-aether > /tmp/search.json
python3 -B -W error docs/platform/modules.py ../m8-aether
```

### Aether handoff

The [source patch](Aether.patch) reports AE-SEED-020 before emitting an
artifact for a continuing branch bind. Unit-local coordinates are
preserved by scanning reachable module bodies before flattening.
The standalone checker still owns its root rule. No new lexical lifetime
or verifier relaxation. The first seed built itself but failed two
product checks because the source syntax guard treats literal braces
outside a diagnostic SPEAK statement as legacy syntax. The correction
serializes the JSON delimiters as bytes when building the message.
A synthetic terminal yield in canonical truth choose was independently
refused by AE-SEED-013. The positive control instead uses the shipped
Gate Drill terminal branch in its five-unit project. [Evidence](seed.json)
checks exact and nested coordinates, absence of refused artifacts,
hoisted execution, terminal parity and a two-generation seed fixed point.

Use only a clean, disposable Aether checkout. The script writes the
rebuilt seed in that checkout. Original test pin above. Current main
c98ddaf8a0ae16b3859690b94a1698a86176ca22 has identical seed and lib.rs
inputs. Full upstream acceptance on the maintainer's chosen base, including
the native gates, remains required. The diagnostic is a conservative
line-based check for a continuing bind. Complex new control-flow forms
require separate review. The compiler packet carries line and column
without a new module path field.

```sh
opb=$PWD
cd ../disposable-aether
git apply --check --unidiff-zero "$opb/docs/platform/Aether.patch"
git apply --unidiff-zero "$opb/docs/platform/Aether.patch"
cc -std=c99 -Wall -Wextra -Werror -O2 runtime/aether_vm.c -o vm
python3 -B "$opb/docs/platform/check_seed.py"
cargo test --locked --workspace --no-fail-fast
```

[Module replay](modules.py) qualifies 73 weaves across ten seed-resolved
units with 24 exact legacy and graph pairs and 48 exact recovery states
([digests](modules.txt)). The opt-in adapter extracts declarations and
qualifies references from the frozen sources, then uses --modules.
It still depends on host catalog preparation. Preserve the original
single-world artifact for G1 readers and rollback. No default migration,
foreign package qualification or staging pin.

### CMSP inspector

[Rendered checks and screenshots](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/49149871102)
covered Chromium and the CMSP Electron shell on Linux with Xvfb. The
local Chromium wrapper lacked its binary. All 48 selections, cursor
navigation, actual playback, details and invalid archive refusal passed
on both CI surfaces. No installation or Windows desktop claim. The OPB
presentation and data service use CMSP Foundations composition, publish
and callService to export an immutable projection. The browser only
reads that pinned projection. The nine refusals are independent controls.
No fabricated sensor values. The main CMSP revision dfbe533688d8ee73290dca74888b245e341b9f7a
also produced identical data locally. Keep the rendered-test pin
91a4c261cc5004dec520fe9eae9a295256b87f61 pending full shell retest.

For a read-only local view with Node 24 and a trusted pinned CMSP checkout,
generate the three static files in a new directory. Serve only on loopback.

```sh
out=$(mktemp -d)
node integrations/cmsp/trace/project.mjs ../Composable-Modularized-Software-Platform "$out"
python3 -m http.server 8048 --bind 127.0.0.1 --directory "$out"
```

Open http://127.0.0.1:8048/. For rendered regression use a fresh CMSP
checkout, npm ci, Playwright Chromium and npm run desktop:build as in
[the workflow](../../.github/workflows/trace.yml). The test creates an
isolated dist/console and refuses to overwrite one.

### SEF migration

The [historical patch](SEF.patch) was tested against 586f3e060ed14c3e147a684bbbf3b72122bde106.
[First failure](initial.log.txt) · [Linux](linux.log.txt).
The initial Windows checkout had CRLF patch conflicts. LF restoration
allowed the unmodified Windows checks to run. **Do not apply the old
patch to current SEF.** Its maintainer already corrected admission.
The new consumer uses accepted main 024745cda05a16fe2a0abba146c35dc2edbc1311.
[Upstream kernel evidence](https://github.com/MrWizard94-Compile/WPAI-Shared-Execution-Framework/actions/runs/49954363845/job/153973783437)
shows PASS for the private delegated route and production admission false.
Its trusted bootstrap is parked before payload release. General Linux
Class B admission stays closed. [Local probe](linux-probe.json) lacked
a writable unified hierarchy. No privileged mount or authority change.

[Private SEF integration](../../integrations/sef/g1.py) uses the verified
S3a journal source only. The existing 39-test durable suite passed locally.
The adapter independently reconstructs the M8 witness and graph trace,
checks the published bytes, then uses an independently supplied identity
and authorization callback. Test instrumentation exits in the actual
commit_result transaction immediately after the state transition.
[Raw output](recovery.txt) records 24 absent, 48 unresolved and 72
verified results across 144 exits, each inspected twice in new processes.
Every retired identity refused redelivery and a second result transition.
This qualifies a private archived result write, with no live job
submission, no application of new effects and no new production route.
Retain existing G1 stores separately. Roll back by deselecting this adapter.

```sh
python3 -B -W error integrations/sef/g1.py ../sef > /tmp/journal.txt
diff -u docs/platform/recovery.txt /tmp/journal.txt
(cd ../sef/work/wpai-exec-durable && python3 -B -W error -m unittest discover -v)
```

### Publication and governance

The original baseline was 0e0312ca38eac943499543622e8b6c5dc174fb18.
During an interruption another writer advanced main to 6ce7124.
The local tree fast-forwarded before further edits. Preserve that author's
charter, modular architecture and platform advancement plan. No upstream
write, external communication or production policy change. OPB contains
the handoffs. Upstream maintainer agreement and Keeper decisions remain
outstanding. No claims of independent steward approval.

The 26-file isolated mirror matched canonical 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6
(v7.18.0). Other installations remain unverified. CLI branch enforcement
audits returned gh exit 4. Inventory alone cannot establish enforcement.
All five projects had zero open PRs on review. SEF and CMSP had main
and staging. OPB, Aether and Constitution had only main. No branch changes.

[Seven Keeper proposal hashes](queue.txt) preserve the previously staged
work. Independently checked application on the pin. For Keeper, consolidate
the three interruption and freshness clauses while retaining their
different negative tests. Keep storage, comparison, codec and OS cleanup
proposals separate. Resolve version metadata once at integration.
[New exposure-check proposal](Keeper.diff) passed isolated source,
evolution, apply and 224 suite checks with one platform skip. All eight
are proposals only. [Partial implementation record](workflow.json).

**Next owner action.** The Aether maintainer can run the seed handoff
against the current base. For OPB, the next bounded test is a live
reviewed graph result in SEF's qualified private runtime with a verified
CMSP projection, retaining refusal on hosts without delegation. No
automatic retries, production admission or learning.
