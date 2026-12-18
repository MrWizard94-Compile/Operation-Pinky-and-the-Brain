# OPB N0 and N1 · 97-neuron development trials

**Correction.** The historical index wrap misclassified 12 edges. The original reset mixed local and remote weights. See the [corrected channel trial](CHANNEL-TRIAL.md) for the ownership audit and separate controls.

The [roadmap](OPB-CAPABILITY-ROADMAP.md) begins with two archived score checks and two offline training trials. The combined change to hidden bias initialization and step size lowered mean squared error on all five development draws. The median paired reduction was **5.63%**. Resetting the trained cross weights to their initial values raised error by a median of only **0.0117%**. Fixed cross links remain available during that reset. The result leaves the usefulness of learning those links open.

## Reproduction

Use little-endian Linux, Python 3.12.16 and NumPy 2.3.5. From the project root run

```sh
timeout 60 python -B -W error -m experiments.conditioning > /tmp/opb-conditioning.json
cmp /tmp/opb-conditioning.json docs/CONDITIONING-RESULTS.json
python -B -W error -m unittest -v experiments.test_conditioning
```

[Kernel and registrations](../experiments/conditioning.py) · [Scalar verification](../experiments/test_conditioning.py) · [Per-seed evidence](CONDITIONING-RESULTS.json)

Two fresh processes returned the same JSON bytes, SHA-256
`66cdfc59884591e94c68e0b1b8b0936c010a424078319260042dc1c227b8f9e6`.
Elapsed times were 1.57 and 1.40 seconds. Maximum child RSS across the two was 27,724 KiB, below the 256 MiB observational ceiling. The first exploratory invocation ran under a 60-second timeout without RSS capture. Four tests passed, including independent scalar half-squared-error derivatives for all 385 parameters on five randomized batches and replay of both trials. The comparison checks the fixed-point implementation. A separate float64 central-difference test perturbed all 385 parameters on an eight-row fixture by plus and minus 2^-22. All activation masks stayed fixed and all derivatives agreed within 32 Q20 units. This is a fixture tolerance, with no global numerical error bound implied.

## What was measured

At OPB base 9673e080, the archived 96 teacher predictions per arm and seed reproduce the wider model's 2/3 wins and 0.5323% median relative improvement. On 128 archived product predictions per arm and seed the linked design lost 3/3 to the shallow design. The script checks both input file hashes and recomputes each score including the isolated arm. These checks do not retrain the archived models.

The new CPU reference uses signed integers with 20 fractional bits, truncation toward zero, full batches, no momentum, two groups of 24 encoders, 48 mixing neurons and one linear readout. Each mixing neuron has two local and two remote inputs. Each seed gets 12 training magnitude pairs and 32 disjoint development pairs with four signs per pair. Every arm uses the same 48 update steps and examples within a seed. The midpoint check serializes parameters and step remainders to a temporary archive and reloads them in the same process. It does not exercise process recovery.

1. Registration `025b3f6817aed0160b47e4d1434d6f3d8bb7bda7` compared truncation against retaining the discarded part of each step. All five gains were positive. Median error reduction of 0.002923% missed the 5% gate.
2. After seeing that result, registration `312f8170dc93195f8b3508c64b28ed1f9145745f` kept remainder carry enabled and crossed two bias settings with two step sizes. The preselected combined arm passed the exploratory five-win and 5% median gate. The first trial reproduced exactly. The same development data informed this second experiment.

| Initial hidden biases | Step | Median paired error reduction vs original carry | Median changed cross weights out of 96 |
| --- | --- | ---: | ---: |
| Random | 1/128 | baseline | 10 |
| Zero | 1/128 | 0.506% | 25 |
| Random | 1/16 | 2.121% | 22 |
| Zero | 1/16 | 5.631% | 53 |

The sign quartets are correlated. No primary holdout was used. The gains quantify this particular small model on a synthetic product task. A post hoc zero-prediction check gave MSE 0.057775, 0.061452, 0.066628, 0.061724 and 0.051346 in seed order, above the combined arm in all five cases. Recreate this check by squaring and averaging the development targets divided by Q. A matched shallow comparison remains essential before any scale increase. No Aether development, native equivalence claim, model promotion, online learning or checkpoint replacement occurred. The experiment is opt-in and removable without touching old evidence.

## Next decision

Freeze independent families and controls before any confirmatory scoring. Compare zero, shallow, isolated, fixed links, trainable links and post-training reset under identical inputs and update budgets. Extend derivative checks to trained checkpoints and compare the selected arithmetic with the pinned native path when available. Keep N0 and N1 open pending the rest of the baseline and numerical checks. No N2 or scaling acceptance follows from this pilot.

SEF main advanced from 043ccb35 to be573934 after all five staging runs passed. Staging Windows jobs 154485320687 and 154485321141 each reported 44 tests and native receipt success. The backend diff retains suspended launch and uses DETACHED_PROCESS. Actual Windows OPB graph qualification is separate. No OPB dependency pin changed. All five subsequent main runs passed (50196059051, 50196059222, 50196059660, 50196059183, 50196059103).

The GitHub connector provided the archived files because direct Git access failed TLS validation. Local testing covered the isolated experiment and those two files. Full project regressions, installed Constitution mirror verification, workflow and gate-integrity checks and Keeper evolution remain open. The canonical revision observed was 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6.
