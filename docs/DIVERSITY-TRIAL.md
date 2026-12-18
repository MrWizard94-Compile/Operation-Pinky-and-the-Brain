# OPB N2 · Training diversity at fixed example count

The linked network improved on 35 of 40 paired region comparisons. The two regions share each trained model, giving 20 seed pairs across two tasks. The requirement for improvement on all ten draws in each region failed. Keep N2 open.

[Registration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/blob/be3fbab5b885d0cfeb339175bcbc030104ce7e9a/experiments/diversity_trial.py) · [Raw results](DIVERSITY-RESULTS.json) · [Post hoc replay](../experiments/diversity_audit.py) · [Error components](DIVERSITY-AUDIT.json) · [Controls](../experiments/test_diversity_trial.py)

## Protocol

OPB base 8383969a. Each of linked, fixed-link and shallow used the [previously selected](OPTIMIZER-TRIAL.md) Adam rate 0.01 with Q20 computation and float64 moments. For each task and seed the two training sets share their first 12 magnitude pairs. The larger adds 84. Every pair appears with all four signs. Each run processes 192 batches of 48 rows. The larger condition cycles through eight batches per shuffle, so batch variability changes along with coverage. No model selection was performed.

For each draw, 64 new magnitude pairs follow the training distribution. A further 64 come from the withheld corner where both absolute inputs exceed 0.8. Each region has 256 signed examples. Seeds were 7101–7110 for product and 7201–7210 for signed minimum. All 4,480 magnitude pairs across the full draws were distinct. The same synthetic functions were used previously. This measures transfer to new inputs within those functions.

## Results

Each cell reports median paired MSE reduction and wins out of ten for linked with 96 pairs relative to the named control. Positive means lower error. Reset restores only the 96 remote weights to their initial values after training.

| Task and region | Linked 12 | Fixed 96 | Shallow 96 | Reset |
| --- | ---: | ---: | ---: | ---: |
| Product, fresh | 75.74% (9) | 2.64% (5) | −24.28% (3) | 99.04% (10) |
| Product, corner | 49.78% (10) | 9.55% (6) | 7.99% (6) | 97.02% (10) |
| Signed minimum, fresh | 69.39% (10) | 46.60% (10) | −751.51% (0) | 99.24% (10) |
| Signed minimum, corner | 43.21% (6) | 39.34% (10) | −2628.95% (0) | 97.73% (10) |

Signed-minimum corner median MSE was 0.000900 linked versus 0.0000262 shallow. The large negative percentage uses the small shallow error as denominator. Product corner median MSE was 0.001077 linked versus 0.001231 shallow. The product corner result missed the ten-win requirement despite its positive median.

## Failure analysis

Product seed 7104 regressed on fresh inputs. Signed-minimum seeds 7203, 7205, 7208 and 7210 regressed in the corner. Seed 7203 reached 5.41 times its earlier corner MSE. A post hoc replay reproduced every linked weight hash and all 80 region scores within 1e-14. Zero incorrect signs occurred across 10,240 linked corner predictions. Fresh sign errors fell from four to zero.

For each sign quartet, split the residual into its average, the two single-sign contrasts and the joint sign contrast, each normalized by four. Their mean squares sum to MSE. The last component measures error in the amplitude following the target sign pattern. At 96 pairs it accounted for a median 94.03% of product corner error and 92.80% of signed-minimum corner error. It increased in all four signed-minimum corner regressions. This describes the errors without identifying the cause. Next compare boundary-focused sampling against uniform sampling with equal distinct inputs and updates, keeping a new evaluation region separate.

## Reproduction

Linux CPU, Python 3.12.16, NumPy 2.3.5. From the repository root use

```sh
python -B -W error -m unittest experiments.test_diversity_trial experiments.test_optimizer_trial experiments.test_channel_trial experiments.test_conditioning
timeout 120 python -B -W error -m experiments.diversity_trial > /tmp/diversity.json
cmp /tmp/diversity.json docs/DIVERSITY-RESULTS.json
timeout 120 python -B -W error -m experiments.diversity_audit > /tmp/diversity-audit.json
cmp /tmp/diversity-audit.json docs/DIVERSITY-AUDIT.json
```

Two independent runs each trained 120 models in 8.89 and 8.90 seconds with peak child RSS at most 30,108 KiB. The result digest matched both times (SHA-256 99a48c32db88f052d9aa0eff926fe13752fe672a3f22c5e5ec0bfa5b8b6810a4). Namespace directory discovery failed before tests in the isolated checkout. Explicit module invocation passed all 16 tests including label isolation, budget checks and previous optimizer parity. Four separate pure contrast fixtures passed. All new files are optional. Earlier models and Aether remain unchanged. Full project regressions, installed mirrors, workflow and gate-integrity checkers and Keeper evolution remain open at Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6.
