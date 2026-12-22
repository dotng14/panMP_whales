# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_cplus3`
(`gap=0.05` diversity among learned, `tau_bg=-0.12` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **389280**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **295949**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **376012**.
Fails either gate: **378548** (novelty share 78.2%, diversity share 99.3%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 76 | 250326 |
| 72 | 57420 |
| 381 | 24460 |
| 81 | 17896 |
| 85 | 13953 |
| 123 | 7222 |
| 69 | 4735 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 69 | 54720 | 54090 | 54469 | 54470 |
| 72 | 55584 | 15026 | 54922 | 54928 |
| 76 | 55968 | 10770 | 48163 | 48730 |
| 81 | 54912 | 53120 | 53665 | 54026 |
| 85 | 55104 | 52743 | 54061 | 54078 |
| 123 | 56064 | 54943 | 55808 | 55825 |
| 381 | 56928 | 55257 | 54924 | 56491 |


### Test (pooled)

Finite **learned** explained-fraction scores: **389280**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **292047**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **377816**.
Fails either gate: **379708** (novelty share 76.9%, diversity share 99.5%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 76 | 269630 |
| 72 | 58783 |
| 381 | 17667 |
| 81 | 13459 |
| 85 | 10277 |
| 123 | 4715 |
| 69 | 3285 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 69 | 54720 | 54296 | 54566 | 54566 |
| 72 | 55584 | 11939 | 55062 | 55074 |
| 76 | 55968 | 7754 | 48331 | 48802 |
| 81 | 54912 | 53621 | 54151 | 54328 |
| 85 | 55104 | 53443 | 54371 | 54381 |
| 123 | 56064 | 55260 | 55952 | 55954 |
| 381 | 56928 | 55734 | 55383 | 56603 |

