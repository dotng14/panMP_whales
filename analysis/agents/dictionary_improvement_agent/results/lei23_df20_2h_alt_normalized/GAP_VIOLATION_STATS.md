# GAP violation statistics — background vs learned runner-up

Rebuild: `lei23_df20_2h_alt_normalized` (`gap=0.01`, `runner_shift=±3`).

A **GAP violation** is a finite explained-fraction score at `(motif, window, t)` where the
best nearby *other* motif in `±runner_shift` is within `gap` of the candidate
(`score − runner_up < gap`). Those starts are masked and cannot be placed.

This report classifies each violation by:

- **candidate**: background atom vs learned atom
- **runner-up**: whether the blocking nearby score came from a **background** model
  or from a **learned** model

Learned-candidate rows answer: when a learned atom fails the min-gap test, is it
losing to the background family or to another learned atom?

### Train (pooled)

Finite explained-fraction scores inspected: **2071104**.
Scores failing `score − runner_up < gap` (**gap=0.01**, ±3): **2068113**.

| candidate \ runner-up | background | learned | total |
| --- | ---: | ---: | ---: |
| **learned** | 309450 (94.1%) | 19244 (5.9%) | 328694 |
| **background** | 1624209 (93.4%) | 115210 (6.6%) | 1739419 |

Among **learned-candidate** GAP failures, share blocked by background runner-up: **94.1%**; by another learned atom: **5.9%**.

Top background atoms blocking learned candidates:

| background motif_id | n_blocks |
| ---: | ---: |
| 10 | 197818 |
| 40 | 15235 |
| 11 | 10162 |
| 12 | 7578 |
| 13 | 6120 |
| 14 | 5184 |
| 15 | 4522 |
| 16 | 4318 |
| 18 | 3748 |
| 17 | 3596 |
| 19 | 3232 |
| 20 | 3035 |
| 26 | 2901 |
| 21 | 2898 |
| 27 | 2848 |

Top learned atoms blocking other learned candidates:

| learned motif_id | n_blocks |
| ---: | ---: |
| 61 | 5147 |
| 99 | 3907 |
| 70 | 3405 |
| 66 | 3108 |
| 62 | 2374 |
| 42 | 1303 |

Per learned candidate (how often its finite starts fail GAP):

| learned motif_id | n_finite | blocked_by_background | blocked_by_learned | bg_share |
| ---: | ---: | ---: | ---: | ---: |
| 42 | 55008 | 51393 | 3504 | 93.6% |
| 61 | 55584 | 52313 | 2795 | 94.9% |
| 62 | 54816 | 51264 | 3447 | 93.7% |
| 66 | 54816 | 51293 | 3287 | 94.0% |
| 70 | 55008 | 51545 | 3210 | 94.1% |
| 99 | 54912 | 51642 | 3001 | 94.5% |


### Test (pooled)

Finite explained-fraction scores inspected: **2071104**.
Scores failing `score − runner_up < gap` (**gap=0.01**, ±3): **2068446**.

| candidate \ runner-up | background | learned | total |
| --- | ---: | ---: | ---: |
| **learned** | 314548 (95.6%) | 14474 (4.4%) | 329022 |
| **background** | 1652206 (95.0%) | 87218 (5.0%) | 1739424 |

Among **learned-candidate** GAP failures, share blocked by background runner-up: **95.6%**; by another learned atom: **4.4%**.

Top background atoms blocking learned candidates:

| background motif_id | n_blocks |
| ---: | ---: |
| 10 | 201762 |
| 40 | 17312 |
| 11 | 11785 |
| 12 | 8509 |
| 13 | 7147 |
| 14 | 5225 |
| 15 | 4788 |
| 16 | 4096 |
| 17 | 3607 |
| 18 | 3392 |
| 19 | 2997 |
| 22 | 2819 |
| 26 | 2788 |
| 23 | 2677 |
| 20 | 2665 |

Top learned atoms blocking other learned candidates:

| learned motif_id | n_blocks |
| ---: | ---: |
| 99 | 4561 |
| 61 | 3890 |
| 70 | 2493 |
| 66 | 1478 |
| 62 | 1182 |
| 42 | 870 |

Per learned candidate (how often its finite starts fail GAP):

| learned motif_id | n_finite | blocked_by_background | blocked_by_learned | bg_share |
| ---: | ---: | ---: | ---: | ---: |
| 42 | 55008 | 52252 | 2690 | 95.1% |
| 61 | 55584 | 53094 | 2131 | 96.1% |
| 62 | 54816 | 52108 | 2667 | 95.1% |
| 66 | 54816 | 52099 | 2610 | 95.2% |
| 70 | 55008 | 52390 | 2410 | 95.6% |
| 99 | 54912 | 52605 | 1966 | 96.4% |

