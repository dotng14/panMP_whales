# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_nmin3`
(`gap=0.05` diversity among learned, `tau_bg=-0.08` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **830688**.
Fails novelty (`e − e_bg_W < τ_bg=-0.08`): **806319**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **818306**.
Fails either gate: **821009** (novelty share 98.2%, diversity share 99.7%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 223 | 264431 |
| 76 | 167037 |
| 189 | 96941 |
| 81 | 59449 |
| 776 | 50998 |
| 201 | 38099 |
| 197 | 37677 |
| 233 | 34393 |
| 109 | 30601 |
| 100 | 19359 |
| 550 | 8204 |
| 1036 | 3214 |
| 1222 | 3181 |
| 797 | 3036 |
| 735 | 1686 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 76 | 55968 | 52044 | 52676 | 54034 |
| 81 | 54912 | 52464 | 54314 | 54338 |
| 100 | 54720 | 53159 | 54322 | 54326 |
| 109 | 54720 | 52792 | 54289 | 54294 |
| 189 | 54816 | 52787 | 53599 | 53737 |
| 197 | 55008 | 52384 | 54363 | 54365 |
| 201 | 55200 | 53483 | 54152 | 54193 |
| 223 | 55392 | 52585 | 53665 | 54058 |
| 233 | 54720 | 52004 | 54002 | 54047 |
| 550 | 56448 | 56231 | 56176 | 56305 |
| 735 | 54720 | 54655 | 54696 | 54696 |
| 776 | 54720 | 52877 | 53134 | 53390 |
| 797 | 57024 | 56832 | 56976 | 56976 |
| 1036 | 57024 | 56928 | 56693 | 57001 |
| 1222 | 55296 | 55094 | 55249 | 55249 |


### Test (pooled)

Finite **learned** explained-fraction scores: **830688**.
Fails novelty (`e − e_bg_W < τ_bg=-0.08`): **809517**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **820051**.
Fails either gate: **822549** (novelty share 98.4%, diversity share 99.7%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 223 | 292136 |
| 76 | 161201 |
| 189 | 120376 |
| 81 | 42923 |
| 776 | 42868 |
| 233 | 38842 |
| 197 | 34442 |
| 201 | 34424 |
| 109 | 30698 |
| 100 | 11216 |
| 550 | 5255 |
| 797 | 2276 |
| 1036 | 1796 |
| 1222 | 1116 |
| 735 | 482 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 76 | 55968 | 53015 | 53324 | 54509 |
| 81 | 54912 | 53104 | 54537 | 54583 |
| 100 | 54720 | 53689 | 54575 | 54576 |
| 109 | 54720 | 53102 | 54283 | 54295 |
| 189 | 54816 | 52825 | 53507 | 53654 |
| 197 | 55008 | 52914 | 54657 | 54657 |
| 201 | 55200 | 53641 | 54253 | 54274 |
| 223 | 55392 | 51913 | 53465 | 53922 |
| 233 | 54720 | 51822 | 53843 | 53884 |
| 550 | 56448 | 56327 | 56286 | 56381 |
| 735 | 54720 | 54675 | 54716 | 54716 |
| 776 | 54720 | 53403 | 53618 | 53822 |
| 797 | 57024 | 56898 | 56977 | 56981 |
| 1036 | 57024 | 56988 | 56727 | 57011 |
| 1222 | 55296 | 55201 | 55283 | 55284 |

