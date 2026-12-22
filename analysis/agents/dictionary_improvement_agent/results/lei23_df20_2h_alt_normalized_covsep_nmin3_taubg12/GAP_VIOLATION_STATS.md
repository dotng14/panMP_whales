# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_nmin3_taubg12`
(`gap=0.05` diversity among learned, `tau_bg=-0.12` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **844800**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **737501**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **832948**.
Fails either gate: **835120** (novelty share 88.3%, diversity share 99.7%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 76 | 456872 |
| 503 | 101781 |
| 72 | 61980 |
| 974 | 44236 |
| 559 | 39717 |
| 1042 | 30395 |
| 1100 | 25098 |
| 917 | 24958 |
| 85 | 14003 |
| 81 | 12891 |
| 777 | 9640 |
| 69 | 5337 |
| 915 | 3201 |
| 667 | 1516 |
| 779 | 1323 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 69 | 54720 | 54090 | 54644 | 54644 |
| 72 | 55584 | 15026 | 55164 | 55164 |
| 76 | 55968 | 10770 | 52474 | 52479 |
| 81 | 54912 | 53120 | 54754 | 54754 |
| 85 | 55104 | 52743 | 54887 | 54887 |
| 503 | 57600 | 53175 | 54544 | 56637 |
| 559 | 56640 | 53903 | 55975 | 55986 |
| 667 | 56256 | 56067 | 56234 | 56234 |
| 777 | 57216 | 56317 | 56860 | 56860 |
| 779 | 56064 | 55893 | 56049 | 56049 |
| 915 | 56928 | 56720 | 56892 | 56892 |
| 917 | 57600 | 55929 | 57171 | 57175 |
| 974 | 56256 | 53187 | 54749 | 54786 |
| 1042 | 57504 | 55657 | 56629 | 56640 |
| 1100 | 56448 | 54904 | 55922 | 55933 |


### Test (pooled)

Finite **learned** explained-fraction scores: **844800**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **735728**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **834414**.
Fails either gate: **836313** (novelty share 88.0%, diversity share 99.8%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 76 | 514535 |
| 503 | 84089 |
| 72 | 59441 |
| 974 | 44209 |
| 559 | 34789 |
| 1100 | 25597 |
| 917 | 21348 |
| 1042 | 19989 |
| 85 | 10688 |
| 81 | 7346 |
| 777 | 5921 |
| 69 | 3111 |
| 915 | 2952 |
| 667 | 301 |
| 779 | 98 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 69 | 54720 | 54296 | 54694 | 54694 |
| 72 | 55584 | 11939 | 55343 | 55343 |
| 76 | 55968 | 7754 | 52131 | 52132 |
| 81 | 54912 | 53621 | 54821 | 54821 |
| 85 | 55104 | 53443 | 54980 | 54980 |
| 503 | 57600 | 53864 | 55158 | 56976 |
| 559 | 56640 | 54494 | 56145 | 56169 |
| 667 | 56256 | 56140 | 56254 | 56254 |
| 777 | 57216 | 56671 | 57048 | 57048 |
| 779 | 56064 | 56017 | 56064 | 56064 |
| 915 | 56928 | 56756 | 56878 | 56878 |
| 917 | 57600 | 56384 | 57216 | 57217 |
| 974 | 56256 | 53060 | 54709 | 54747 |
| 1042 | 57504 | 56346 | 57012 | 57019 |
| 1100 | 56448 | 54943 | 55961 | 55971 |

