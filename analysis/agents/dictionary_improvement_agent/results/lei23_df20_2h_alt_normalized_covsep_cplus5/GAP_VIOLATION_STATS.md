# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_covsep_cplus5`
(`gap=0.05` diversity among learned, `tau_bg=-0.12` novelty vs same-width background,
`runner_shift=±3`, birth `affinity_rho=0.85`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **955872**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **891174**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **928768**.
Fails either gate: **931374** (novelty share 95.7%, diversity share 99.7%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 45 | 425318 |
| 153 | 162614 |
| 46 | 80870 |
| 53 | 59434 |
| 47 | 49339 |
| 54 | 37146 |
| 55 | 29774 |
| 52 | 27745 |
| 41 | 14002 |
| 43 | 10835 |
| 50 | 9992 |
| 184 | 7198 |
| 42 | 6108 |
| 51 | 3046 |
| 457 | 2733 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 41 | 54912 | 53120 | 54778 | 54778 |
| 42 | 54720 | 54090 | 54646 | 54646 |
| 43 | 55104 | 52743 | 54976 | 54976 |
| 45 | 55584 | 15026 | 37722 | 37742 |
| 46 | 57600 | 53175 | 56404 | 56613 |
| 47 | 56640 | 53903 | 55682 | 55705 |
| 48 | 56256 | 56067 | 56241 | 56241 |
| 49 | 56064 | 55893 | 56054 | 56054 |
| 50 | 57216 | 56317 | 56869 | 56869 |
| 51 | 56928 | 56720 | 56903 | 56903 |
| 52 | 57600 | 55929 | 57177 | 57181 |
| 53 | 56256 | 53187 | 54395 | 54486 |
| 54 | 57504 | 55657 | 56542 | 56566 |
| 55 | 56448 | 54904 | 56083 | 56083 |
| 153 | 57504 | 55774 | 54888 | 57123 |
| 184 | 54720 | 54012 | 54619 | 54619 |
| 457 | 54816 | 54657 | 54789 | 54789 |


### Test (pooled)

Finite **learned** explained-fraction scores: **955872**.
Fails novelty (`e − e_bg_W < τ_bg=-0.12`): **892993**.
Fails diversity (`e − max nearby learned < gap=0.05`, ±3): **930626**.
Fails either gate: **932599** (novelty share 95.8%, diversity share 99.8%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 45 | 478879 |
| 153 | 165866 |
| 46 | 69305 |
| 53 | 59462 |
| 47 | 44149 |
| 55 | 29489 |
| 54 | 25619 |
| 52 | 23889 |
| 41 | 8460 |
| 43 | 7798 |
| 50 | 6268 |
| 457 | 3228 |
| 42 | 3012 |
| 51 | 3010 |
| 184 | 2022 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 41 | 54912 | 53621 | 54839 | 54839 |
| 42 | 54720 | 54296 | 54693 | 54693 |
| 43 | 55104 | 53443 | 55054 | 55054 |
| 45 | 55584 | 11939 | 37392 | 37418 |
| 46 | 57600 | 53864 | 56809 | 56981 |
| 47 | 56640 | 54494 | 55934 | 55944 |
| 48 | 56256 | 56140 | 56256 | 56256 |
| 49 | 56064 | 56017 | 56064 | 56064 |
| 50 | 57216 | 56671 | 57053 | 57053 |
| 51 | 56928 | 56756 | 56886 | 56886 |
| 52 | 57600 | 56384 | 57221 | 57221 |
| 53 | 56256 | 53060 | 54373 | 54474 |
| 54 | 57504 | 56346 | 56927 | 56941 |
| 55 | 56448 | 54943 | 56077 | 56078 |
| 153 | 57504 | 55963 | 55569 | 57218 |
| 184 | 54720 | 54422 | 54695 | 54695 |
| 457 | 54816 | 54634 | 54784 | 54784 |

