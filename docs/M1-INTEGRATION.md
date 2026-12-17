# M1 — pinned CMSP consumer and SEF execution qualification

Native baseline b5a965f1fab08cafd19de022f05dc9d9e86db11c, [run 48693805932](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48693805932): 28 reference tests; 1,216 graph comparisons + 606 earlier exact fields; 1,192 new exact training fields across 38 native states and 10 disk round trips, 16 new malformed/unsafe training negatives. XOR epochs 1917/1709/1435, OR 692, signed regression 7 fixed updates. Group wall times 24.30s smoke, 51.02s seed 11, 25.19s seed 23, 21.76s seed 47; peak process RSS at most 24,352 KiB. CPU and host/CLI overhead included, not physical device measurements. No paid inference or guest grants.

Aether pin a8ce09e46d1bcfec0347fb5538ee69edb408bc80 (0.37.0); CMSP pin 91a4c261cc5004dec520fe9eae9a295256b87f61 (0.5.0); SEF pin 586f3e060ed14c3e147a684bbbf3b72122bde106 (1.0.0); Constitution v7.18.0 pin 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6, 26/26 raw blob hashes matched. Each external repository remains untouched.

## CMSP acceptance

Compose two modules with the real pinned CMSP Foundations, using its explicitly trusted in-process policy and one mutating service slot. Graph state is held by the provider, and only complete successful native results are published. Browser control sends closed actions to the loopback-only same-origin host; the provider invokes a fixed Python bridge with a closed graph/epoch/weight data request, not a command or arbitrary path. Both trainer and inspection execute via real seed-compiled Aether. No model/fixture predictions are used as displayed state. A local smoke against 23 pinned Foundations source files verified module registration and callService routing with test-only stub data; it **does not** count toward native GUI acceptance.

Acceptance requires a real headless Chromium browser exercise: graph nodes and repeated edge instances visible, actual activations and adjoints listed, parameters inspectable; step verifies independent analytic output/parameter change, run/pause stops before the fixed budget, reset restores initial state, selection switches actual graph topology, valid parameter edit resets epoch, malformed/out-of-bound edits refused without state mutation, clean CMSP shutdown. Pause is cooperative after the current bounded step, not hard process cancellation. Trusted in-process CMSP does not enforce isolation; each fixed native command has separate 8s compile/run timeouts and 45s outer host cap. Local lab cap is 7 regression or 20 OR updates, not the full training experiment. This is a distinct local CMSP-composed browser lab, not a modification of the upstream CMSP console or Electron package. Unrestricted graph editing and desktop installation not claimed.

Run from a clean checkout with trusted pinned Aether CLI and CMSP source, its locked browser dependencies and Chromium installed:

```sh
node --experimental-strip-types integrations/cmsp/host.mjs /path/to/cmsp /path/to/aether
node --experimental-strip-types integrations/cmsp/check.mjs /path/to/cmsp /path/to/aether
```

## SEF acceptance

The pinned SEF production catalog is sealed and Class B managed process-tree cleanup is Windows-qualified. Follow its offline private-pilot pattern: build immutable small graph artifacts outside the managed operation, pin the trusted executable digest and exact fixture bytes, register a private sealed one-operation host and closed scenario schema. No production catalog change, arbitrary client filesystem/executable, provider or model session. The same bounded native graph step is run directly and through the real SEF host. Require exact output bytes, independent analytic frame parity, real receipt with exactly one host-owned launch and a clean Job Object with zero active processes. Require unknown request field refused before launch, actual second launch refused by the one-launch budget, actual long native training interrupted by timeout and by caller cancellation after launch, clean pipes/process tree, redacted receipts and clean shutdown. A timeout or cancelled graph is not a successful training result. Job Objects govern process lifetime and quotas, not filesystem/network ACLs. The owned artifacts are private temp files; the managed command only runs them.

Run on Windows with trusted pinned CLI, SHA-256 and pinned SEF checkout:

```powershell
python -B -W error integrations/sef/pilot.py --sef <pinned-sef> --cli <aether.exe> --cli-sha256 <trusted-digest>
```

Both integration gates must run and pass on the exact candidate. Local syntax/interface validation is not evidence of browser or Windows runtime success. No paid inference or upstream mutation. Full constitutional adoption and independent steward review remain open; no production-grade performance, general heterogeneous intelligence or desktop-installation claim.

## First integration observation

[Run 48694878683](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48694878683) at 88ee1f327942a63db34db06c7926560988935d6c passed the real CMSP browser integration (native activation/parameter view, repeated edges, step/run/pause/reset, two graph topologies, valid edit and two rejected edits; clean shutdown). The SEF Windows build and direct native graph step succeeded; the sealed workflow admitted the request and reserved one launch, but its first managed operation returned FAILED/operation_exception without process cleanup evidence. This is not an accepted SEF gate. The corrective diagnostic records bounded exception metadata or actual process observations inside the private handler before applying the unchanged hard-control criteria. No production changes, acceptance relaxation or retry without new diagnostic evidence.

[Run 48695184438](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695184438) at 364bc4609a490d16a04492f275210d2686245d85 passed CMSP again. SEF diagnostic for the managed graph step returned exit 0, 105 stdout bytes, no stderr/truncation, signaled process handle, closed pipes, zero active processes and verified tree cleanup. Its cumulative Job TotalProcesses counter was 2, while the SEF host receipt counted exactly one launch. The assertion incorrectly conflated a lifetime accounting counter with the simultaneously-active limit and mediated launch quota. [Microsoft's Win32 accounting contract](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_accounting_information) explicitly includes failed associations in TotalProcesses; the [active-process limit contract](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information) concerns simultaneous active processes. Why two associations occurred is unclassified; it does not demonstrate a second admitted host launch. The correction preserves the actual cumulative value in the private result/observation, requires a positive observed count, still requires one receipt launch/second launch refused, configures OS active cap 1 and requires final active 0, signaled handle, closed/untruncated pipes and verified cleanup. No claim of exact cumulative child count or hidden inferred explanation.

The corrective browser check also compares the actual provider state before and after both rejected edits, not just unchanged rendered DOM.

## Accepted implementation and technical closeout

The exact implementation [3646900a56596e38d5f9143ecf5004668632fde7](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/3646900a56596e38d5f9143ecf5004668632fde7) passed all four jobs in [run 48695549119](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695549119). This is the tested implementation baseline, with a subsequent documentation-only closeout; no inference of a new runtime test on a documentation commit.

| Charter gate | Result | Exact evidence |
|---|---|---|
| Reference scalar DAG | Pass | [reference](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695549119/job/149681618756): 28 tests |
| Aether feasibility / native graph | Pass | [aether](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695549119/job/149681618690): 24 graphs, 1,216 exact node values/adjoints, 18 negative cases |
| XOR / generalized training | Pass | Same Aether job: 38 new states, 1,192 exact fields, 16 new negatives; XOR convergence 1917/1709/1435, OR 692, fixed signed regression 7 epochs |
| Checkpoint | Pass | Same Aether job: 10 new generic disk round trips, plus all inherited restoration tests; 3,014 cumulative exact comparisons across native suites |
| Real CMSP consumer | Pass | [cgp-consumer](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695549119/job/149681618156): Chromium native provider integration, topology selection, step/run/pause/reset, valid edit, two invalid edits preserving actual provider state, no shutdown diagnostics |
| Bounded SEF execution | Pass | [sef-execution](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48695549119/job/149681618711): 10 exact direct/native fields, invalid arguments refused, second launch denied, real timeout and caller cancellation, zero active processes and verified clean shutdown |

For each of the four SEF runtime scenarios (step, quota, timeout, cancel), the observed cumulative Windows Job lifetime count was 2, final active count 0, process handle signaled, pipes closed without truncation and verified cleanup. Each admitted host receipt counted one launch. Step and quota scenarios completed with code 0; timeout and cancellation returned code 124, with separate timeout/cancel flags; the caller cancellation receipt was CANCELLED. The host's timeout-probe receipt SUCCEEDED because its controlled experiment verified the timeout, not because the interrupted training succeeded. The invalid request was REFUSED before launch. Host shutdown reported zero active owned subprocesses, steps and runs. No unexplained cumulative counter is converted into proof of a second host-admitted launch.

**M1 bounded technical acceptance: complete.** The exact runtime implementation was independently compared against the initial repository tree: 144 blobs total, 15 changed paths, no removals, all changed hashes matched local implementation, and all other original blobs preserved. Only main existed and there were no open pull requests. The constitutional source was verified at 26/26 raw blob hashes; full frozen-load/adoption and installed mirror verification, branch-rule enforcement, Keeper-owned evolution and independent steward review remain open. The partial workflow record is available in [M1-WORKFLOW-RECORD.json](M1-WORKFLOW-RECORD.json); structural validation is not proof of execution or full compliance.

The next finite research milestone is M2 (persistent memory and associative retrieval). M1 does not establish production readiness, hardware efficiency, generalization, heterogeneous intelligence or AGI. No paid inference, purchases or changes to external repositories were made.
