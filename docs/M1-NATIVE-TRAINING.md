# M1 sustained native XOR training candidate

Baseline ce5750f3bc631cad64f8fbfc692359600b73a89d; Aether source pin a8ce09e46d1bcfec0347fb5538ee69edb408bc80. Constitution accepted main observed 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6 (v7.18.0).

## Accepted predecessor

[Run 48685285111](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48685285111): both jobs passed. Reference regression 12 groups; Aether 0.37.0 product test five positive probes passed, including all 207 exact comparisons for the 13-parameter XOR network. The three negative controls were executed and rejected as intended. This verifies native single-batch training, not sustained native convergence.

## Candidate acceptance contract

Keep original topology, initial vectors, scale 100000000, checked Whole arithmetic, surrogate sigmoid gradient, full-batch mean half-squared error, learning rate 2 and original threshold: negative <=0.1, positive >=0.9. Each of three seeds must terminate at its first accepted epoch, no more than 20000. The guest performs all updates, with no grants or host calculation. Compare exact epoch, pass flag, four output integers and all thirteen final parameters. Additional seed 11 limits 0, 1, 100 verify budget boundary and intermediate state without changing the training rule. Six cases, 114 field comparisons. The same sample and batch kernel is retained verbatim from the accepted standalone probe; a reference test checks this and independently recomputes all fixtures using the generic fixed-point graph. The separate single-file probe duplicates the accepted kernel only to isolate compiler and runtime behavior; this is not the intended long-term module arrangement.

The new fixture was generated with checked BigInt arithmetic from the previously accepted seed vectors. Its convergence epochs and outputs match the previously published fixed-result.json exactly. Expected sustained results are NOT yet native observations.

CI uses the pinned product CLI and a separate bounded training step (600 second timeout, job 20 minutes); /usr/bin/time reports process elapsed time and maximum RSS including compiler/test harness overhead, not isolated VM memory. No API calls, GPU or external guest capabilities. The local environment lacks the Aether toolchain; neither new native probe nor new Python regression was executed locally. Observe actual CI logs and fix any language/verification issues before claiming success. Record mutable record replacement in a loop is a new capability candidate. Prior tests remain unchanged.

Full M1, general graph executor, persistence, SEF, CGP, full constitutional adoption, byte-exact source validation, Section 0, workflow record, evolution and independent review remain open. No upstream mutations or purchases.
