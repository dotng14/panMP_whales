# Placement-gate statistics — novelty vs diversity

Rebuild: `lei23_df20_2h_alt_normalized_bgap_m0p2`
(`gap=0.01` diversity among learned, `tau_bg=0.0` novelty vs same-width background,
`runner_shift=±3`).

Split tests (suggestion 1):

- **Novelty:** at each start, learned width-`W` score must beat the same-width
  background null: `e_learned − e_bg_W ≥ tau_bg`.
- **Diversity:** learned score must beat the best nearby *other learned* score
  in `±runner_shift` by at least `gap`.
- Background never places and is not a diversity runner-up.

### Train (pooled)

Finite **learned** explained-fraction scores: **1287168**.
Fails novelty (`e − e_bg_W < τ_bg=0.0`): **1271169**.
Fails diversity (`e − max nearby learned < gap=0.01`, ±3): **1260217**.
Fails either gate: **1279934** (novelty share 99.3%, diversity share 98.5%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 174 | 400493 |
| 434 | 211488 |
| 366 | 103064 |
| 425 | 69886 |
| 81 | 66563 |
| 351 | 64793 |
| 130 | 60446 |
| 179 | 58918 |
| 501 | 42570 |
| 135 | 35958 |
| 122 | 34508 |
| 196 | 23949 |
| 202 | 23435 |
| 200 | 14337 |
| 110 | 10082 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 47 | 55296 | 54827 | 55223 | 55231 |
| 81 | 56928 | 55657 | 55915 | 56399 |
| 108 | 55488 | 55063 | 55327 | 55338 |
| 110 | 54720 | 54295 | 54564 | 54592 |
| 122 | 55296 | 54398 | 54795 | 54882 |
| 125 | 54816 | 54662 | 54800 | 54800 |
| 130 | 56928 | 55682 | 55308 | 55834 |
| 135 | 55296 | 54462 | 54606 | 54718 |
| 144 | 54720 | 54379 | 54651 | 54683 |
| 174 | 55680 | 54534 | 43459 | 55049 |
| 179 | 56256 | 55422 | 55598 | 56057 |
| 185 | 56352 | 56216 | 56334 | 56334 |
| 196 | 56640 | 56003 | 56180 | 56309 |
| 200 | 54720 | 53975 | 54504 | 54554 |
| 202 | 56256 | 55161 | 55950 | 56053 |
| 303 | 57600 | 57479 | 57528 | 57534 |
| 351 | 56064 | 54911 | 55028 | 55467 |
| 366 | 56640 | 55607 | 55333 | 56194 |
| 383 | 55584 | 55008 | 55492 | 55497 |
| 425 | 57120 | 56181 | 56229 | 56554 |
| 428 | 55488 | 55464 | 55478 | 55478 |
| 434 | 57600 | 56552 | 53000 | 56996 |
| 501 | 55680 | 55231 | 54915 | 55381 |


### Test (pooled)

Finite **learned** explained-fraction scores: **1287168**.
Fails novelty (`e − e_bg_W < τ_bg=0.0`): **1275168**.
Fails diversity (`e − max nearby learned < gap=0.01`, ±3): **1263764**.
Fails either gate: **1281497** (novelty share 99.5%, diversity share 98.6%).

Top learned atoms blocking other learned candidates (diversity):

| learned motif_id | n_blocks |
| ---: | ---: |
| 174 | 423430 |
| 434 | 231805 |
| 366 | 145600 |
| 81 | 70350 |
| 179 | 57888 |
| 351 | 57845 |
| 130 | 54712 |
| 425 | 36564 |
| 135 | 32306 |
| 122 | 31930 |
| 202 | 30339 |
| 196 | 26734 |
| 501 | 20491 |
| 200 | 12412 |
| 144 | 6955 |

Per learned candidate:

| learned motif_id | n_finite | novelty_fail | diversity_fail | either |
| ---: | ---: | ---: | ---: | ---: |
| 47 | 55296 | 54968 | 55226 | 55233 |
| 81 | 56928 | 56018 | 55984 | 56571 |
| 108 | 55488 | 55264 | 55390 | 55399 |
| 110 | 54720 | 54544 | 54666 | 54676 |
| 122 | 55296 | 54600 | 54840 | 54919 |
| 125 | 54816 | 54755 | 54815 | 54815 |
| 130 | 56928 | 55960 | 55513 | 56030 |
| 135 | 55296 | 54671 | 54735 | 54853 |
| 144 | 54720 | 54505 | 54673 | 54707 |
| 174 | 55680 | 54415 | 45567 | 54939 |
| 179 | 56256 | 55722 | 55824 | 56141 |
| 185 | 56352 | 56223 | 56341 | 56341 |
| 196 | 56640 | 56085 | 56104 | 56315 |
| 200 | 54720 | 54187 | 54559 | 54576 |
| 202 | 56256 | 55353 | 55760 | 55976 |
| 303 | 57600 | 57513 | 57543 | 57555 |
| 351 | 56064 | 55087 | 55170 | 55586 |
| 366 | 56640 | 55695 | 54925 | 56218 |
| 383 | 55584 | 55127 | 55519 | 55520 |
| 425 | 57120 | 56665 | 56706 | 56898 |
| 428 | 55488 | 55481 | 55487 | 55487 |
| 434 | 57600 | 56763 | 53037 | 57129 |
| 501 | 55680 | 55567 | 55380 | 55613 |

