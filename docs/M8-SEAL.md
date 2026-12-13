# M8 · Reducing the cost of SHA-256 receipts

## Registration · 2026-12-13

The [matched experiment](M8-COST.md) at
`700c7540151ff2f8d11bf60321aac349264120cf` identified sealing as the
largest measured source of extra VM instructions. Test a local opt-in
Aether implementation of the same digest. Keep the original M8 build as
the baseline and fallback. No upstream modification, change of hash,
learning, write grant or new authority. Freeze the executable before the
primary trial and retain adverse results.

1. **Exact digest.** Compare the standard empty, abc, 56 and 112 byte
   examples against fixed SHA-256 answers. Require agreement of both
   Aether paths with an independent host digest across lengths 0 through
   256 inclusive, covering padding boundaries, binary values and all M8
   material sizes. Verify every generated truth-table entry independently.
   Restrict the claim to these tests and public, synthetic inputs.
2. **Compatibility.** Run the existing 72-case M8 suite on the candidate,
   including negative controls, interrupted storage and replay. Require
   the same original wire outputs, launch shapes and journal results.
   Exercise both directions of cross-build replay for the two prefixes
   and terminal state. Recheck the original M8 and matched-cost workflows.
3. **Unseen workload.** Use three new deterministic seeds 881, 883 and
   887, each with the same 24-factor design as the matched trial. Exclude
   prior M8 and development cues, retain all 16 neural prefixes across
   the pool, check exact seed membership and compare every output to
   independent predictions. Use seed 103 only for development timing.
   Require all 72 fresh goal pairs twice, alternating stock/candidate
   order within each seed and reversing for round two. No filtering.
4. **Measured improvement.** Compare identical full executive calls on
   the stock C99 VM (137 in, 55 out, 152 bytes hashed). Use the separate
   M8 diagnostic meter on both builds for all 72 goals, demanding exact
   outputs. Target at least 25% fewer median paired VM instructions and
   15% lower median paired elapsed time, computed as the median per-goal
   percentage reduction. Average both rounds per goal before computing
   elapsed ratios. Require a positive lower endpoint of the descriptive
   95% goal bootstrap interval (5,000 draws, seed 907). Negative or
   inconclusive outcomes stay published. No automatic promotion.
5. **Bounds and tradeoffs.** Same Linux CPU, pinned Aether and serial
   private workspace boundary as M8. Record timed calls including process
   start and transport, counters, artifact size, build cost and RSS.
   Exclude compilation and SQLite from the latency endpoint. At most
   700 VM launches **per phase** (build, digest, compatibility, paired
   trial), 30 s per call, 90 s per build operation, 600 s evaluation
   and 512 MiB per host/child high-water, 768 MiB summed proxy. Stop on
   errors or mismatches. Preserve the original tests. Roll back by
   removing the opt-in study. No production cryptography claim.
