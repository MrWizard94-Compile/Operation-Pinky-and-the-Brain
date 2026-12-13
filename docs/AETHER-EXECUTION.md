# Aether execution study

## Registration

Continue from 1ff307612415527ad5ed62cf87979e59386debc9. Freeze Aether
a8ce09e46d1bcfec0347fb5538ee69edb408bc80 and compare its release CLI
with the same project's standalone C99 AETH-v11 verifier and interpreter.
The native executable compiler rejected the file-based tile entry with
AE-NATIVE-002. Test the pure byte-buffer interface first. Do not replace
the numerical kernels with host calculations. Preserve the existing CLI
route, independent oracles and Q12 and Q20 checkpoint formats.

Profile the original path before selecting optimizations. On a 96-block
radial seed 331 fixture, take one Q20 training step with 16 examples
and 64 evaluation rows. Measure native dispatch separately from host
verification, reduction and checkpoint handling. Compare three paired
runs of each viable route, with alternating order and identical input.
Use four workers and six blocks per tile for the primary comparison.
Include a single-worker control and an alternative partition. Require
identical predictions, errors, weights, velocities and checkpoint bytes.
Report failures, arithmetic controls and associated costs. Only call an
execution improvement if median end-to-end time falls at least 10% at
matched settings. Keep the alternative optional even if it wins.

At S4 repeat the published Q20 update from the exact ranked epoch-five
parent and require the epoch-six file to match SHA-256
4ad9cf74e44c0ac55b353ead8d619c3c58943132ab35c8fd9de9525c4bea7d9c.
Run one further update from a cold restore if the path qualifies for
numerical use. Record all changes, validation and held-out errors.
Treat these large runs as compatibility and sustained training checks.
Use at most eight workers per trial, 60 seconds per guest, 300 seconds
per fixture and 1,200 seconds per large update. Track peaks against
512 MiB host and 256 MiB individual child. Separate time to check results
from time to compute them. Continue to suspend experiential learning.
