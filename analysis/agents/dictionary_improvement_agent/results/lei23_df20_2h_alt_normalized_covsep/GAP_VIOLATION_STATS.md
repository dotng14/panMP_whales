# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep`
(`gap=0.05` diversity among learned, `tau_bg=-0.08` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **508896**.
Fails novelty (`e − e_bg_W < τ_bg=-0.08`): **471160**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **500162**.
Fails either gate: **500833** (novelty share 94.1%, diversity share 99.9%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 81 | 135916 |
| 914 | 116973 |
| 122 | 109100 |
| 73 | 34029 |
| 417 | 33029 |
| 371 | 30334 |
| 366 | 20582 |
| 143 | 15888 |
| 664 | 4311 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 73 | 56544 | 51359 | 55429 | 55536 |
| 81 | 56928 | 43449 | 54705 | 54755 |
| 122 | 57024 | 52578 | 56210 | 56213 |
| 143 | 56352 | 54258 | 55744 | 55757 |
| 366 | 54816 | 51000 | 54504 | 54530 |
| 371 | 56352 | 52635 | 55036 | 55229 |
| 417 | 57312 | 54753 | 55946 | 56115 |
| 664 | 56256 | 55493 | 56092 | 56092 |
| 914 | 57312 | 55635 | 56496 | 56606 |


### Test (pooled)

Finite **learned** explained-fraction scores: **508896**.
Fails novelty (`e − e_bg_W < τ_bg=-0.08`): **476130**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **502132**.
Fails either gate: **502595** (novelty share 94.7%, diversity share 99.9%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 81 | 129874 |
| 914 | 126192 |
| 122 | 123477 |
| 371 | 28577 |
| 417 | 28559 |
| 73 | 26392 |
| 366 | 21141 |
| 143 | 14589 |
| 664 | 3331 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 73 | 56544 | 53294 | 55684 | 55778 |
| 81 | 56928 | 45560 | 55420 | 55448 |
| 122 | 57024 | 52128 | 56433 | 56433 |
| 143 | 56352 | 54562 | 55841 | 55846 |
| 366 | 54816 | 50813 | 54574 | 54600 |
| 371 | 56352 | 52834 | 54950 | 55093 |
| 417 | 57312 | 55167 | 56194 | 56293 |
| 664 | 56256 | 55642 | 56147 | 56147 |
| 914 | 57312 | 56130 | 56889 | 56957 |

