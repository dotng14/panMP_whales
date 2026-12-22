# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_nmin3_tau07`
(`gap=0.05` diversity among learned, `tau_bg=-0.08` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **495456**.
Fails novelty (`e − e_bg_W < τ_bg=-0.08`): **473016**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **484109**.
Fails either gate: **486927** (novelty share 97.1%, diversity share 99.4%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 223 | 121304 |
| 76 | 101531 |
| 189 | 90142 |
| 81 | 49661 |
| 201 | 45094 |
| 197 | 26154 |
| 233 | 23152 |
| 109 | 17371 |
| 100 | 9700 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 76 | 55968 | 52044 | 52352 | 53998 |
| 81 | 54912 | 52464 | 53382 | 54185 |
| 100 | 54720 | 53415 | 54463 | 54468 |
| 109 | 54720 | 52920 | 54256 | 54257 |
| 189 | 54816 | 52699 | 53602 | 53720 |
| 197 | 55008 | 52359 | 54319 | 54333 |
| 201 | 55200 | 52671 | 53783 | 53854 |
| 223 | 55392 | 52558 | 53950 | 54074 |
| 233 | 54720 | 51886 | 54002 | 54038 |


### Test (pooled)

Finite **learned** explained-fraction scores: **495456**.
Fails novelty (`e − e_bg_W < τ_bg=-0.08`): **475560**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **485941**.
Fails either gate: **488054** (novelty share 97.4%, diversity share 99.6%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 223 | 135298 |
| 189 | 100157 |
| 76 | 91964 |
| 201 | 53280 |
| 81 | 34902 |
| 233 | 25330 |
| 197 | 22952 |
| 109 | 17321 |
| 100 | 4737 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 76 | 55968 | 53015 | 53170 | 54480 |
| 81 | 54912 | 53104 | 53974 | 54427 |
| 100 | 54720 | 53915 | 54670 | 54670 |
| 109 | 54720 | 53307 | 54274 | 54280 |
| 189 | 54816 | 52815 | 53544 | 53668 |
| 197 | 55008 | 52890 | 54636 | 54637 |
| 201 | 55200 | 52913 | 54012 | 54050 |
| 223 | 55392 | 51883 | 53813 | 53964 |
| 233 | 54720 | 51718 | 53848 | 53878 |

