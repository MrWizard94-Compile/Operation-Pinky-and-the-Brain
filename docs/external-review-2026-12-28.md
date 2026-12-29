# OPB external review, 2026-12-28

> **Dated review snapshot.** This is a read-only review of commit
> `2336f3d7b926f4bfe8787143e62619f95ac4f4f1` (2026-12-18, "Audit combined
> platform recovery and addressed write replay"). It changes no experiment,
> workflow, pin, archive or evidence file. The living plan stays in
> [DEVELOPMENT](../DEVELOPMENT.md).

Scope: this repository, and how it ties Aether, SEF and CMSP together. It is the
last of four read-only reviews the project owner requested, in the order Aether,
SEF, CMSP, OPB. Each review is published as one write-up in its own repository,
and nothing else was changed.

| Repository | Reviewed commit | Review write-up |
|---|---|---|
| Aether | `4090171abb8c` (2026-12-21) | `docs/historical docs/AUDIT_REPORT-2026-12-28-EXTERNAL-REVIEW.md` |
| SEF (`WPAI-Shared-Execution-Framework`) | `aeef98b52360` (2026-12-18) | `docs/external-review-2026-12-28.md` |
| CMSP (`Composable-Modularized-Software-Platform`) | `c60bb2d48373` (2026-12-18) | `docs/external-review-2026-12-28.md` |
| OPB (this repository) | `2336f3d7b926` (2026-12-18) | this file |

## Verdict

OPB is a disciplined research laboratory. It publishes negative results next to
positive ones, replays its archives byte for byte, and pins every sibling
repository by commit. Its headline integration claim reproduces: the M8
three-agent pilot gave 72 of 72 matching decisions, and the build digests
and recovery records matched the archive exactly. The main weakness is
the combination of the three repositories. Each pairwise integration is proved
at an older, different snapshot, and no check exercises the three at their
current heads together (O1).

## Method and governing law

- WPAI Constitution frozen at `6c4995cc6e5c786c3df5f0835832c4bac46f7868`
  (accepted `main`, skill and pack 7.19.0), verified byte-exact with the
  canonical `check-frozen-load.py`.
- Reviewed from a clean clone. Everything ran in a separate scratch copy.
  The reviewed commit was still the remote `main` head when I finished.
- Read the README, development plan, regression audit, `AGENTS.md`, all 14
  workflows and the integration loaders, and compared the pins across the four
  repositories.

## Verification results

Python 3.13.18 and NumPy 2.5.3 on Linux. The repository pins NumPy 2.3.5; the
newer NumPy was what the sandbox had.

| Check | Result |
|---|---|
| `python -B -W error -m experiments` | PASS: checkpoints recomputed, paged replay peaks 68.45 and 68.97 MiB, exhaustive routing counts printed |
| `python -B -W error -m experiments.regression` | PASS (exit 0): 14 exact byte-for-byte archive replays, from CONDITIONING-RESULTS to ROUTED-RESULTS |
| M8 pilot, `orchestration/pilot.py`, against Aether at its pinned `a8d9ec541bdf` | PASS: 72 of 72 decisions exact, the `aether`, `build`, `controls` and `recovery` records equal the archive, and no differing field in any of the 72 cases, using the same comparison as `m8.yml` |
| Local Markdown links (75 files, 402 links) | 0 broken |
| Source scan | 0 TODO/FIXME/HACK in tracked `.py`, `.ae` and `.mjs` files; no `shell=True`, `os.system` or `pickle.load`; three `exec(compile(...))` sites (O3) |
| Cross-repository pins among the four repositories | All 9 distinct pinned commits resolve (matrix below) |

### Verification limits

- The Windows regression job and the governance-record checks from the
  2026-12-18 audit were not re-run; I rely on that audit for them.
- Not run: the other 13 workflows' experiments (`independent`, `neural-coupling`,
  `m8-*`, `family`, `capability-probes`, `platform`), the G1 inspector
  (needs the CMSP Electron desktop build and a virtual display), and the Topological
  Hydro Computational Engine falsification job.
- The `experiments.regression` summary line with a test count was not captured, so
  I report the exit status and the 14 replays, not the audit's 98 plus 16 tests.
- The M8 run was timing-independent for the checked fields; the timing medians
  are machine dependent and were not compared.
- GitHub Actions status was not read.

## The three repositories together: pin matrix

Every consumer pins its siblings by full commit. Commit dates in 2026-12.

| Consumer | Aether | SEF | CMSP | Constitution |
|---|---|---|---|---|
| Aether CI | itself | `4c2bfaca` (12-07) | `0deefa50` (12-06) | `6c4995cc` (7.19.0) |
| SEF workflows | `90d18661` (12-08) and `a8d9ec54` (12-11) | itself | none | none |
| (SEF also pins OPB) | | | | OPB `6ce7124e` (12-15) |
| CMSP workflows | `90d18661` (12-08) | none | itself | none |
| OPB workflows | `a8d9ec54` (12-11) and `a8ce09e4` (12-10) | `024745cd` (12-16) and `586f3e06` (12-08) | `91a4c261` (12-08) | `0b9c52ee` (7.18.0), in `AGENTS.md` only |
| Heads when reviewed | `4090171a` (12-21) | `aeef98b5` (12-18) | `c60bb2d4` (12-18) | `6c4995cc` |

## Findings

Severity is the reviewer's judgment: Medium means fix soon, Low means fix when
touching the area, Info means no action required.

### O1 (Medium): no check proves the three repositories work together at current heads

Aether is pinned at three different commits by its consumers (`90d18661`,
`a8ce09e4`, `a8d9ec54`), SEF at three (`4c2bfaca`, `586f3e06`, `024745cd`),
and CMSP at two (`0deefa50`, `91a4c261`). The pins are all dated between 12-06 and 12-16, while Aether
`main` moved to `4090171a` on 12-21 and is pinned nowhere. OPB's M8 harness
also refuses to run against any other Aether: `orchestration/runtime.py`,
function `build`, raises "requires Aether" plus the pinned commit when `HEAD`
differs. That is the right choice for reproducible evidence, but it means a claim
such as "OPB works with current Aether, SEF and CMSP" cannot be tested without
editing the harness.

Recommendation: keep the evidence pins, and add one scheduled, non-blocking job
that builds the heads of all three and runs a small shared smoke test, plus a
README table naming the combination last tested together and its date. Treat a
red result there as a prompt to refresh pins, not a failure of past evidence.

### O2 (Low): the Constitution pointer is historical and CI never verifies law

`AGENTS.md` records v7.18.0 (`0b9c52ee`) as the "source commit for initial work"
and says to resolve accepted `main` for each invocation, which is correct. It
also says that full adoption and pinned CI verification remain open, and the
2026-12-18 audit lists the gaps: 19 workflow records fail `--require-complete`,
and one proposal-register entry is unresolved. I did not re-run those
checks. The honest statement is a good start; Aether's pin file plus a CI
check against a literal SHA is the pattern to copy when this is closed.

### O3 (Low): one loader executes bytes it did not verify

`integrations/reasoning/sibling_adapters.py`, `load_epgrm`, verifies the pinned
file with `verify_files` and then calls `exec(compile(path.read_bytes(), ...))`,
which reads the file again. The other two loaders,
`integrations/thce/experiment.py` and `reference/verified_sef.py`, execute the
very bytes they hashed. A checkout that changes between the two reads would be
verified clean and run modified. The risk needs write access to a local
sibling checkout, so it is low, but the fix is one line: compile the bytes that
were hashed. The checks also use git SHA-1 blob IDs; SHA-256 would be stronger.

### O4 (Low): 113 MB of binary evidence lives in git

Nineteen `.xz` files under `docs/` (for example `docs/s4-ranked-5.bin.xz`, 9.3 MB
each) total about 113 MB. They are documented evidence, but every clone pays for
them and each revision adds more. Consider release assets or Git LFS, keeping
the recorded digests in the repository.

### O5 (Low): one action is pinned by tag

Every action in the 14 workflows is pinned by full commit SHA with
`permissions: contents: read`, except `actions/upload-artifact@v6` in
`trace.yml`. That workflow also runs `npm ci --no-audit` and
`playwright install --with-deps`.

### O6 (Info): the README is dense

The README opens with several long result paragraphs and about forty inline
links before the one-line "Try it locally" command. The content is honest and
well sourced, but a first-time reader has to scroll a long way to reach the
command that reproduces anything.

## What is working well

- Negative and open results are stated first: neural scaling is OPEN, the 5%
  target was missed, learned-link value is open, governance is partial.
- Reproduction is a single stdlib command, and the archive replays are exact,
  not approximate. They also passed on a NumPy newer than the pinned one.
- All pinned commits resolve, all workflows have read-only tokens and SHA-pinned
  actions apart from O5, and every experiment runs with `-W error` and a timeout.
- The sibling loaders verify content hashes before executing anything, and the
  M8 pilot reproduces end to end from the pinned Aether source.
- Documentation links are clean across 75 files.

## Suggested order of work

1. O1: add the heads-together job and record the last tested combination.
2. O3: execute the verified bytes in `load_epgrm`.
3. O2: finish the governance records, then add a pinned law check to CI.
4. O4, O5 and O6: housekeeping.

Review run under the WPAI Constitution frozen at `6c4995cc6e5c`; none of the
items above has been applied.
