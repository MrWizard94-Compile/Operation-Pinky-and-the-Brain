# M1 — cross-process native XOR checkpoint restoration candidate

Baseline: e5a6da609c9c8b77f88f1ffee884dd7bcf36cb64. Aether source pin: a8ce09e46d1bcfec0347fb5538ee69edb408bc80 (0.37.0). Constitution frozen source: 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (7.18.0); all 26 manifest blobs matched the accepted tree's Git blob identities after local raw-byte hashing.

## Accepted native training evidence

[Exact baseline run 48686290261](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48686290261): both jobs passed. Reference 13 tests. Native five positive probes, including 207 full-batch comparisons, plus six sustained-training cases (114 exact fields). Nonzero, Whole overflow and decimal negative controls rejected. The separate sustained training step took 26.97 s with 18,412 KiB maximum RSS (entire CLI test process, not isolated VM memory). No guest grants. All three convergence targets and final weights were checked in the guest:

| Seed | Epoch | Outputs (scaled Whole integers) |
|---|---:|---|
| 11 | 1917 | 4091007, 92545272, 93580275, 9997449 |
| 23 | 1709 | 7582223, 91939737, 91910168, 9995379 |
| 47 | 1435 | 4415714, 90984301, 92480280, 9997843 |

## Preregistered checkpoint acceptance

This slice builds on the fixed topology, without replacing the general graph oracle or weakening any prior gate. Use three fixed splits (seed 11: 100, seed 23: 200, seed 47: 300). The producer runs the unchanged native kernel from the original initialization vectors to those splits. Compare its actual output to the independent Python DAG oracle, then save the **actual emitted weights** and global epoch to a versioned JSON file. The fresh consumer process receives state solely from reopened checkpoint files, as checked integer source literals; it does not receive oracle-trained weights. Its execution performs all updates within Aether. A third fresh process restores each converged checkpoint and requests the remaining budget; an already accepted state must remain unchanged.

- C1: preserve all original reference and native regression cases.
- C2: strict closed checkpoint schema, graph/numeric/optimizer contract identifiers, seed, global step, ceiling and exact ordered parameter vector; stateless full-batch optimizer has no momentum or hidden state and PRNG is initialization-only. Reject malformed, incompatible, duplicate, oversized, corrupted and wrong-type data before native source generation.
- C3: at each split, compare native producer, zero-update restoration, one-update continuation, resumed convergence and terminal restoration. Five states per seed, each 19 fields (epoch, acceptance flag, four predictions, thirteen parameters): 285 exact comparisons. Final target remains first accepted epoch, 20,000 global epoch ceiling, original 0.1/0.9 thresholds.
- C4: exercise six actual disk save/reopen round trips and three separate native compile/run invocations with no guest capabilities, and require an exact zero guest exit footer. Host failures, missing or extra records and malformed output are fatal. CI step cap 600 seconds; each compile cap 90 seconds and run cap 180 seconds, inside the outer cap. Record wall time and maximum process RSS; not energy or physical hardware evidence.
- C5: use the pinned default product CLI; no bootstrap, no host training in the continuation path, no paid inference.

Checkpoint format is a bounded prototype (4 KiB maximum payload envelope, canonical JSON hash, weights within ±10 in fixed-point units). SHA-256 detects accidental corruption, not malicious replacement by an actor who can recompute it. The exercise writes exclusively to a private temporary directory and removes it at exit. It is not a general untrusted graph loader, authentication protocol, native filesystem API or production crash-consistency mechanism. The host generates source from validated data and uses separate native VM processes; it does not claim Aether-native disk serialization or a reusable general topology runtime.

## Reproduction

```sh
cd reference
python3 -B -W error -m unittest -v
python3 -B -W error native_checkpoint.py --cli /absolute/path/to/pinned/aether
```

The CLI is built in the existing pinned GitHub workflow. Local Python verification does not establish the VM result; native candidate acceptance is pending the exact commit's CI logs. The full M1 charter still requires general graph construction/inspection, consumer integration via CGP and bounded SEF execution, and reproducible loss measurement. Full constitutional adoption, independent review, machine-checkable publication record and steward evolution remain open; this is not a claim of complete M1 or completed governance adoption.

## Observed framing defect and corrective candidate

[Run 48687363339](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48687363339) on commit 27bc284c0c959809f13faf80a6a60ca3a05ef222 passed reference (18 tests), the five prior native probes, three negative controls and sustained training (26.61 s, 18,836 KiB RSS), but failed the new checkpoint producer output contract after successful seed compilation. The host parser expected line-delimited integers while the pinned VM's [Speak implementation](https://github.com/MrWizard94-Compile/Aether/blob/a8ce09e46d1bcfec0347fb5538ee69edb408bc80/crates/aether-core/src/lib.rs#L14696-L14702) appends literal text without a line separator. The correction emits explicit escaped newline delimiters after every marker and numeric value; the strict count, complete footer, checksum, caps and 285 comparisons remain unchanged. The source-generation regression now checks delimiter count. Fresh exact-commit CI is required; a rerun alone would not resolve this cause.
