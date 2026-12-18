# OPB N2 development trial · channel ownership and learned weights

**The linked model missed the registered gate on both tasks.** Each outperformed its isolated counterpart in ten paired draws. Fixed random connections gave nearly the same benefit. The shallow control achieved the lowest error in all twenty draws.

## Correction to the first conditioning study

The original 48-row global wrap put 2 intended local edges on the other channel and 10 intended remote edges on the same channel. Consequently the earlier reset changed 86 remote and 10 local weights and left two remote weights untouched. The earlier 5.63% development gain is valid for that specific mixed graph. Its reset cannot measure the effect of resetting all and only remote links. The original source mapping and results remain available for exact replay.

The new mapping wraps each source ordinal inside its own 24-row group before assigning the channel. Every row has two local and two remote inputs in linked and fixed arms, four local inputs in isolation. Every source fans out four times. [Tests](../experiments/test_channel_trial.py) check channel membership for all 192 mixing edges and directly switch a remote-only signal through the first channel.

## Design and results

[Registration and implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/blob/46ea50f6aee173f58b6dccff8c68816ef6750b4b/experiments/channel_trial.py) · [All per-seed scores and state digests](CHANNEL-RESULTS.json)

Each arm has 97 neurons, 288 edges and 385 parameter slots. Fixed freezes 96 remote slots. Shallow gives all 96 hidden units both inputs. The two-layer arms share initial weights within each pair. Shallow uses a different initialization range from the first encoder layer. Equal batches and slot counts do not imply equal runtime or equally optimized hyperparameters.

The tasks predict 5xy/8 and 5 sign(xy) min(|x|,|y|)/8 in Q20. Each seed uses 12 training magnitude pairs and 32 separate evaluation pairs with four sign combinations each. Training uses 192 full batches, step 1/16, zero initial biases and fractional carry. Seeds 4201–4210 and 4301–4310 are development draws. These related functions do not establish transfer across independent problem families.

| Comparator | Product median paired error reduction | Signed minimum | Linked wins respectively |
| --- | ---: | ---: | ---: |
| Isolated | 11.531% | 17.800% | 10/10, 10/10 |
| Frozen remote weights | 0.151% | 0.553% | 10/10, 10/10 |
| Reset after training | 0.135% | 0.410% | 10/10, 10/10 |
| Shallow | −1682.983% | −11053.403% | 0/10, 0/10 |

Each gain is one minus linked MSE divided by comparator MSE before taking the median. The large negative percentages reflect very low shallow errors. Median product MSE was 0.061573 linked and 0.003770 shallow. Median signed-minimum MSE was 0.079744 linked and 0.000692 shallow. The frozen arm trains the rest of the network with fixed remote weights throughout. Reset changes only the final trained remote weights back to their initialization.

The gate required all ten wins and at least 5% median gain against every comparator for each task. Keep N2 open. Before scaling, compare conditioning of the two-layer model and the shallow model under equal development tuning budgets. Measure per-layer activation, incoming gradients and readout progress. Preserve the shallow learner as the incumbent for these tasks. No primary evaluation, native Aether changes, automatic promotion or continuous learning.

## Reproduce

Linux little-endian CPU, Python 3.12.16 and NumPy 2.3.5. Run from the OPB root.

```sh
python -B -W error -m unittest experiments.test_channel_trial experiments.test_conditioning
timeout 120 python -B -W error -m experiments.channel_trial > /tmp/opb-channels.json
cmp /tmp/opb-channels.json docs/CHANNEL-RESULTS.json
```

Eight tests passed locally. Two separate processes reproduced identical bytes in 5.26 and 5.38 seconds. Peak child RSS was 26,604 KiB. SHA-256 was ae8a88b67f01192b1dd4cb86ff2bb808bacc3d831d327634db5f8c837d6b17a3.
The public scripts are opt-in. The historical default remains available for rollback. Verification covered the isolated Python experiment and earlier conditioning replay. Full project tests, installed mirrors, workflow checker, gate integrity and Keeper evolution remain open against constitutional revision 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6.
