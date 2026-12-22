# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_cplus4`
(`gap=0.05` diversity among learned, `tau_bg=-0.16` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **393792**.
Fails novelty (`e − e_bg_W < τ_bg=-0.16`): **197520**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **381083**.
Fails either gate: **385515** (novelty share 51.2%, diversity share 98.9%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 76 | 192220 |
| 143 | 81104 |
| 81 | 55126 |
| 67 | 28316 |
| 72 | 18907 |
| 186 | 2776 |
| 179 | 2634 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 67 | 55968 | 8362 | 55210 | 55210 |
| 72 | 55584 | 12752 | 55296 | 55296 |
| 76 | 55968 | 6678 | 53155 | 53211 |
| 81 | 54912 | 8731 | 53143 | 53155 |
| 143 | 57504 | 48548 | 50630 | 54994 |
| 179 | 57504 | 57053 | 57383 | 57383 |
| 186 | 56352 | 55396 | 56266 | 56266 |


### Test (pooled)

Finite **learned** explained-fraction scores: **393792**.
Fails novelty (`e − e_bg_W < τ_bg=-0.16`): **187730**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **382502**.
Fails either gate: **386159** (novelty share 48.6%, diversity share 99.1%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 76 | 215215 |
| 143 | 65569 |
| 81 | 57316 |
| 67 | 23054 |
| 72 | 17403 |
| 179 | 1990 |
| 186 | 1955 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 67 | 55968 | 6187 | 55503 | 55503 |
| 72 | 55584 | 9339 | 55374 | 55374 |
| 76 | 55968 | 4359 | 52487 | 52514 |
| 81 | 54912 | 6228 | 53240 | 53242 |
| 143 | 57504 | 48689 | 52158 | 55786 |
| 179 | 57504 | 57203 | 57424 | 57424 |
| 186 | 56352 | 55725 | 56316 | 56316 |

