# v262 vs warm expand (`build(fresh=false, n_new=5, m_per_outer=20)`)

Same train/test as the agent runs: year=2023, n_train=1, n_test=1, energy_threshold=0.15, seed=0.
Build seed=0. Existing atoms kept; new atoms sampled from the residual.

## Aggregate metrics

| dictionary | coverage | median_runner_up_gap | n_atoms | effective_atoms | mean_unexplained |
| --- | ---: | ---: | ---: | ---: | ---: |
| **v262** | 0.4696 | 0.1219 | 4 | 4 | 0.2621 |
| **after build** | 0.4719 | 0.0000 | 14 | 5 | 0.2625 |

Build report: `initial=4`, `added=10`, `motif_ids=[0, 8, 105, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130]`, `stop_reason=n_new`.

Kept atoms from v262: `[0, 8, 105, 120]`  
New atoms: `[121, 122, 123, 124, 125, 126, 127, 128, 129, 130]`

## Per-motif metrics — v262

| atom | width | placements | cov_frac | median_gap |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 11 | 71 | 0.0356 | 0.5127 |
| 8 | 10 | 785 | 0.3581 | 0.1219 |
| 105 | 10 | 108 | 0.0493 | 0.3797 |
| 120 | 13 | 45 | 0.0267 | 0.3791 |

## Per-motif metrics — after build

| atom | width | placements | cov_frac | median_gap |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 11 | 71 | 0.0356 | 0.1750 |
| 8 | 10 | 775 | 0.3535 | 0.0300 |
| 105 | 10 | 108 | 0.0493 | 0.3588 |
| 120 | 13 | 45 | 0.0267 | 0.2785 |
| 121 | 20 | 0 | 0.0000 | — |
| 122 | 20 | 0 | 0.0000 | — |
| 123 | 12 | 0 | 0.0000 | — |
| 124 | 10 | 14 | 0.0064 | 0.0274 |
| 125 | 10 | 1 | 0.0005 | 0.0000 |
| 126 | 16 | 0 | 0.0000 | — |
| 127 | 13 | 0 | 0.0000 | — |
| 128 | 20 | 0 | 0.0000 | — |
| 129 | 20 | 0 | 0.0000 | — |
| 130 | 13 | 0 | 0.0000 | — |

## Motif mean figures (averages)

### v262

![v262 means](plots/v262_means.png)

### After `build(fresh=false, n_new=5, m_per_outer=20)`

![after build means](plots/after_build_means.png)

### Newly added atoms only

![new atoms](plots/new_atoms_means.png)
