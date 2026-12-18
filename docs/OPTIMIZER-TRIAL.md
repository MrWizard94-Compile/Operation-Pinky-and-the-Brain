# OPB N2 · How much does the training method matter?

The linked network improved on every fresh draw after switching optimizers. Its learned links helped most consistently on signed minimum. The tuned shallow network still won 17 of 20 comparisons. Keep N2 open and retain the shallow model as the benchmark.

[Previous experiment](CHANNEL-TRIAL.md) · [Frozen experiment](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/blob/e5e6e733981ad5b59f496a05eae41cf55b065779/experiments/optimizer_trial.py) · [All results](OPTIMIZER-RESULTS.json) · [Tests](../experiments/test_optimizer_trial.py)

## Error on new inputs

Median mean squared error across ten draws per task, lower is better.

| Architecture and method | Product | Signed minimum |
| --- | ---: | ---: |
| Linked, original fractional carry | 0.052664 | 0.071782 |
| Linked, selected Adam | 0.000204 | 0.000275 |
| Fixed cross weights, selected Adam | 0.000223 | 0.000577 |
| Isolated, selected carry | 0.063726 | 0.094200 |
| Shallow, selected Adam | 0.000151 | 0.0000265 |

The following percentages are medians of paired error reductions measured separately on each draw. Computing a ratio of the table medians answers a different question.

| Linked Adam compared with | Product gain and wins | Signed minimum gain and wins |
| --- | ---: | ---: |
| Original linked carry | 99.57% (10/10) | 99.67% (10/10) |
| Frozen cross weights | 24.00% (6/10) | 51.30% (10/10) |
| Isolated | 99.66% (10/10) | 99.72% (10/10) |
| Reset cross weights after training | 98.22% (10/10) | 97.85% (10/10) |
| Shallow | −35.82% (3/10) | −546.75% (0/10) |

Resetting only the learned cross weights disrupted the fitted network. Training from scratch with frozen links gave the other parameters time to compensate. The latter comparison gives a more direct estimate of how much training the links helps. The fixed arm selected the same optimizer as linked on both tasks, so its matched repeat supplies no additional independent observations.

## Where learning changed

All output weights start at zero. This blocks both hidden layers' gradients on the first update. The shallow control also starts with zero hidden gradients. The difference persists after the first step.

The trace measures the part of each activation that depends on both input signs. For every fixed pair of magnitudes compute (f++ − f+− − f−+ + f−−)/4 and report its root mean square across units and examples. Additive responses cancel. On product, the linked network started at 0.01378 against shallow 0.05798. After 16 updates the linked network reached 0.04896 with Adam and 0.01379 with carry. At that point the median mixing gradient RMS was 0.000435 with Adam and 0.0000694 with carry. Median active mixing units were similar at 41.5 and 41 of 48. This supports a change in how existing units combine inputs. The experiment cannot isolate the contributions of step size, momentum and adaptive scaling.

The two tasks have different remaining gaps. On product the linked model reached slightly lower median training error than shallow (0.0000176 vs 0.0000196) while losing on new inputs. On signed minimum it lost on both training and evaluation. A useful follow-up would vary training sample count at fixed update budget and compare development learning curves before enlarging the architecture.

## Protocol and checks

Base ddbbc3cf. Same corrected 97-neuron topology, 385 slots, zero biases, 48 training and 128 evaluation rows per draw, 192 full-batch updates. Each architecture receives the same four options, original Q20 carry at 1/16 and Adam at 0.001, 0.003 and 0.01. Adam uses float64 moments with bias correction and rounds each weight step to Q20. Forward and backward kernels remain Q20. Cost and optimizer storage differ. Pure integer runtime parity remains open.

Five validation seeds per task selected the lowest median MSE per architecture before scoring ten new seeds per task. All Adam selections were 0.01. All 1,320 input magnitude pairs were distinct across these draws. Each quartet stays together. The tasks and previous design decisions were known, so these are same-family development results. The registered screen requires ten wins and at least 5% median gain against every tuned control, matched frozen links and reset on both tasks. The screen failed. No generalization to new task families or larger networks is claimed.

Run from OPB on little-endian Linux, Python 3.12.16, NumPy 2.3.5.

```sh
python -B -W error -m unittest experiments.test_optimizer_trial experiments.test_channel_trial experiments.test_conditioning
timeout 120 python -B -W error -m experiments.optimizer_trial > /tmp/opb-opt.json
cmp /tmp/opb-opt.json docs/OPTIMIZER-RESULTS.json
```

Twelve local tests passed. Two runs took 23.73 and 23.68 seconds, peak child RSS 26,956 KiB. Both returned SHA-256 44b659bcff126eef6ee1a0b25f13d2bfe0437141549e4b5c7bb5f38915b13470. A separate calculation checked selections, matched-arm equality and all reported comparisons. The new files are opt-in and leave earlier experiments intact. No Aether change, deployment, online learning or model promotion. Full repository regression, installed mirrors, workflow checker, gate integrity and Keeper evolution remain open against Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6.
