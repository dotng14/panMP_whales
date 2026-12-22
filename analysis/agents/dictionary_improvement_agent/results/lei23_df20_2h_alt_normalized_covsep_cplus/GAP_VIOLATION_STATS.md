# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_cplus`
(`gap=0.05` diversity among learned, `tau_bg=-0.12` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **720960**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **566413**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **715321**.
Fails either gate: **715513** (novelty share 79.2%, diversity share 100.0%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 130 | 457082 |
| 183 | 133893 |
| 72 | 36573 |
| 284 | 24976 |
| 171 | 17063 |
| 81 | 12002 |
| 226 | 8348 |
| 305 | 5376 |
| 85 | 5289 |
| 69 | 4985 |
| 180 | 4831 |
| 201 | 3173 |
| 363 | 1730 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 69 | 54720 | 54090 | 54609 | 54609 |
| 72 | 55584 | 15026 | 55234 | 55234 |
| 81 | 54912 | 53120 | 54870 | 54870 |
| 85 | 55104 | 52743 | 55016 | 55016 |
| 130 | 57408 | 10821 | 55563 | 55670 |
| 171 | 54720 | 51190 | 54342 | 54342 |
| 180 | 54720 | 53541 | 54633 | 54633 |
| 183 | 57312 | 14490 | 55469 | 55546 |
| 201 | 54816 | 54234 | 54751 | 54751 |
| 226 | 55680 | 53369 | 55453 | 55453 |
| 284 | 54720 | 46303 | 54197 | 54205 |
| 305 | 56352 | 53226 | 56298 | 56298 |
| 363 | 54912 | 54260 | 54886 | 54886 |


### Test (pooled)

Finite **learned** explained-fraction scores: **720960**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **564098**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **716388**.
Fails either gate: **716534** (novelty share 78.7%, diversity share 100.0%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 130 | 476333 |
| 183 | 138610 |
| 72 | 33653 |
| 284 | 24282 |
| 171 | 12030 |
| 81 | 9169 |
| 226 | 8019 |
| 180 | 4681 |
| 85 | 2773 |
| 69 | 2463 |
| 305 | 1829 |
| 201 | 1307 |
| 363 | 1239 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 69 | 54720 | 54296 | 54689 | 54689 |
| 72 | 55584 | 11939 | 55325 | 55326 |
| 81 | 54912 | 53621 | 54900 | 54900 |
| 85 | 55104 | 53443 | 55087 | 55087 |
| 130 | 57408 | 9068 | 55861 | 55979 |
| 171 | 54720 | 51772 | 54472 | 54472 |
| 180 | 54720 | 53819 | 54643 | 54643 |
| 183 | 57312 | 11777 | 55753 | 55776 |
| 201 | 54816 | 54553 | 54802 | 54802 |
| 226 | 55680 | 53425 | 55490 | 55490 |
| 284 | 54720 | 47630 | 54131 | 54135 |
| 305 | 56352 | 54273 | 56346 | 56346 |
| 363 | 54912 | 54482 | 54889 | 54889 |

