# M1 — data-driven native scalar graph candidate

Project baseline: 576f85837b948d47fc8b9ce1410f8ed69c26e09d. Pinned Aether source a8ce09e46d1bcfec0347fb5538ee69edb408bc80 (0.37.0, Rust 1.88.0, default seed product path). Frozen Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (7.18.0; 26/26 local raw Git blob hashes matched the accepted tree). No purchases, inference calls, guest grants or upstream edits.

## Accepted predecessor

[Exact run 48687748535](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48687748535) passed all regressions, including 18 reference tests, 207 native batch comparisons, 114 sustained-training comparisons, and 285 checkpoint comparisons across 15 observed states and six saved/restored checkpoints. The checkpoint experiment took 16.34 seconds and 22,648 KiB maximum RSS for the host/CLI process tree; all three seeds converged at 1917, 1709 and 1435 epochs. This is fixed-topology evidence, not a general native graph execution engine.

## What changes

The graph becomes immutable data rather than topology-specific arithmetic. One Aether executor admits a graph descriptor, computes forward activations, seeds the output adjoint with prediction minus target, traverses all nodes in reverse topological order and accumulates contributions through shared edges. All values and adjoints are stored in bounded native byte vectors (two little-endian signed Whole vectors) reconstructed inside the VM. The actual node order determines computation at runtime. The host supplies a bounded byte literal and two integer arguments to the **unchanged** Aether executor; it does not emit per-node arithmetic, perform guest computation, or supply expected values to the VM.

This is a scalar DAG research slice, not a deployed framework. The executor returns a complete inspection report; optimizer steps, dynamic training over arbitrary graphs, durable generic serialization, native external I/O, graph editing, multiple outputs, recurrent nodes, heterogeneous types, CGP, and SEF remain open.

## Provisional descriptor v1

Each positional node occupies exactly 8 bytes (max 64 nodes, 512 bytes). Byte 0 opcode (0 input, 1 parameter, 2 add, 3 multiply, 4 sigmoid); bytes 1/2 are ordered predecessor indices (255 denotes unused); byte 3 sign (0 nonnegative, 1 negative); bytes 4–7 unsigned big-endian magnitude. Only leaves carry payload, bounded to +/-1,000,000,000 scaled Whole units (real +/-10); canonical zero has sign 0. Output index need not be last. Target is admitted within the same magnitude bound. Raw malformed graphs are deliberately sent to the guest without host validation for rejection tests.

Every operator dependency must be strictly earlier in the descriptor, preventing cycles and forward references. Repeated edges are legal and each receives its contribution. The fixed-point scale, truncation, checked arithmetic, sigmoid approximation and surrogate gradient are unchanged. Overflow traps instead of wrapping, even on disconnected forward nodes. Two eight-byte Whole vectors use at most 1024 bytes of logical cell payload; the runtime may allocate temporary copies during append/splice, and this is not an isolated memory bound. This is a bounded fixture format, not authenticated or a general untrusted-file protocol; names remain host-side inspection labels, and one node identity is its ordinal.

Guest status 10 = malformed length/count; 11 = invalid output; 12 = target bounds; 13 = opcode; 14 = arity/dependency; 15 = payload/sign; 16 reserved; this byte-vector implementation instead lets VM bounds and checked arithmetic fail closed. Success prints an explicitly line-framed header, node count, output index, and each value/adjoint pair. Host requires exact successful guest footer (the locked CLI may report a guest nonzero exit without a nonzero host process exit).

## Preregistered acceptance (before native execution)

- G1: all 18 previous host tests, five positive and three negative native probes, sustained training and checkpoint restoration remain unchanged and pass.
- G2: 23 positive graph cases and exactly 1,204 integer node-value/adjoint comparisons with the independent generic fixed-point reference, including all 12 XOR seed/sample combinations, single leaf, repeated multiply/add edges, non-last output with disconnected paths, +/- sigmoid boundaries, max-capacity 64-node chain, and five seeded alternate DAGs. The separate complete-adjoint oracle is cross-checked with the existing parameter-gradient oracle; closed-form tests independently cover signed shared edges and disconnected adjoints.
- G3: all 17 malformed native inputs reject with their exact status and no result report, and a separate admitted graph intentionally overflows checked multiplication and must fail at runtime. No compile-time rejection substitutes for native input rejection. No weakening tests to pass.
- G4: inspect the exact native execution logs for every case. Each guest source is only the same kernel plus a main calling it with graph data. Each compile/run has 60-second cap within a 600-second step, job cap 20 minutes. Record elapsed time and process RSS separately from isolated VM memory, and do not infer physical device performance.
- G5: reference suite including five new tests passes locally and on CI. Local Rust/Aether toolchain unavailable, so the actual native product gate requires the pinned CI runner.

Reproduction:

```sh
cd reference
python3 -B -W error -m unittest -v
python3 -B -W error native_scalar_graph.py --cli /absolute/path/to/pinned/aether
```

This is a candidate until exact-commit CI evidence passes. Existing acceptance criteria and checkpoints are preserved. Source adoption/installed mirror verification and steward-owned constitutional evolution remain open, in addition to full M1.

## Failed native candidate and correction

[Run 48690991720](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48690991720) at 4afced18d72daafe2d812c62d419a3a756cf871d passed 22 reference tests and every inherited native gate, but could not compile the first new graph. AE-SEED-013 rejected yields inside ordinary truth-condition branches in the attempted arena-table implementation. The pinned [product preflight](https://github.com/MrWizard94-Compile/Aether/blob/a8ce09e46d1bcfec0347fb5538ee69edb408bc80/crates/aether-core/src/lib.rs#L3580-L3636) requires weave-root yields, and the M2/M6 resource choices impose terminal branch constraints.

The corrective candidate uses status accumulation with root-level yields, and two bounded native Bytes vectors using pack64, checked signed reconstruction from two unpack32 reads, and splice updates. This avoids terminal resource outcomes in traversal loops while preserving all original graph descriptors, fixed-point semantics, full-node comparisons, exact rejection statuses and all predecessor gates. The test count is expanded to 23. The original 23 graphs and 1,204 exact comparisons remain unchanged; add a twenty-fourth graph with intermediate values +10,000,000,000 and -10,000,000,000 to exercise the new signed byte-vector representation beyond 32 bits. Corrective acceptance requires 1,216 exact comparisons across 24 graphs and the same 18 negative cases. This is not a claim of successful arena-backed graph execution. Fresh exact-commit CI is required.

[Run 48691530916](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48691530916) on 7ec4cbbd453ed118d696d92fa5f5e75111a72bf4 passed all 23 reference tests and every inherited native gate. The new guest rejected declarations inside a truth-condition block (line 157). The correction hoists all mutable locals to weave roots; the root-only regression checks both binds and yields. It leaves computation inside the validated branch and changes neither corpus nor acceptance.

[Run 48691899423](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48691899423) on b5c755c08341b5b214cc675f76331708663137a2 passed the 23 reference tests and every inherited native gate. Compilation then rejected moving the target of revise while its replacement was reserved. The original seed compiler itself uses fuse borrow <target> borrow <fragment> in mutable byte-vector replacement; the correction follows that proven ownership pattern for both state vectors. The full corpus is unchanged. Move the new graph gate before the two longer inherited gates for quicker diagnostics; a successful workflow still requires all inherited checks.
