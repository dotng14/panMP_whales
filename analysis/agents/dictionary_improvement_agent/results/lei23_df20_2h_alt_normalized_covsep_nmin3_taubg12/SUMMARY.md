# Dictionary **covsep** — 4×1h alt + τ_bg=-0.12 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

Sweep C success bar: `n_learned` ≥ 15, train cov ≥ 0.60, train median diversity gap ≥ 0.05
(`gap=0.05` held fixed; `tau=0.7`, `tau_bg=-0.12`).

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| covsep baseline (`τ_bg=-0.08`) | 0.31 | 0.51 / 0.53 | 9 | stalled |
| sweep A | 0.35 | 0.51 / 0.49 | 15 | n_min=3; div gap 0.24 |
| sweep B | 0.32 | 0.52 / 0.52 | 9 | A + tau=0.7; div gap 0.19 |
| **This run (sweep C)** | **0.3842** | **0.5399 / 0.5530** | 15 | best cov in sweep; still &lt;0.60; see [sweep comparison](../COVSEP_KNOB_SWEEP_COMPARISON.md) |

## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.1421 | 0.1246 |
| test | 0.0366 | 0.0870 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 02:17:43 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_nmin3_taubg12/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.05, tau_bg=-0.12); birth novelty+affinity filters; coverage-aware residual seeding ranked by novelty Δ; k=1; affinity_rho=0.85; max_empty_passes=10` |
| git_head | `2be48f1ad4574a120a20ad8f6d11c43e9145ee98` |
| git_short | `2be48f1` |
| git_subject | `No-gap-based elimination` |
| git_date | `2026-12-08 14:39:33 -0500` |
| git_dirty | `yes` |

See also `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` and [`plan.md`](plan.md).

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows |
| --- | --- | --- | --- | ---: |
| train | 49950–53550 | 2023-04-26 19:41:15 | 2023-04-26 20:41:15 | 48 |
| test | 53550–57150 | 2023-04-26 20:41:15 | 2023-04-26 21:41:15 | 48 |
| train | 57150–60750 | 2023-04-26 21:41:15 | 2023-04-26 22:41:15 | 48 |
| test | 60750–64350 | 2023-04-26 22:41:15 | 2023-04-26 23:41:15 | 48 |

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten`.
Seed pool: energy detections + **coverage-aware residual** crops on **train** (widths 10–40),
birth novelty + affinity (`ρ=0.85`), ranked by novelty Δ.
Background: **per-width** PCA null at each width (stride `10`, cap `50000`); never marked. Summary displays the longest background atom only.

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` (diversity vs learned) / `tau_bg` (novelty vs bg) | **0.05** / **-0.12** |
| `affinity_rho` (birth) | **0.85** |
| `runner_shift` | 3 |
| `k` / `tau` / `n_components` | **1** / 0.7 / 5 |
| `m` | 30 |
| `n_min` | 3 |
| `refine_iters` | 2 |
| `max_learned` | 30 |
| `max_outer` / `max_empty_passes` | 80 / 10 |
| `min_coverage` | 0.95 |
| `bg_stride` / `bg_max_patches` / `bg_per_width` | 10 / 50000 / **True** |
| seeding | residual + birth novelty/affinity, ranked by novelty Δ |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** (learned only) | **0.3842** |
| motifs (total) | 46 |
| learned / background | 15 / 31 |
| placements | 870 |
| wall time | 2136.9s |
| **learned** motif ids | `[81, 69, 85, 76, 72, 503, 559, 667, 779, 777, 915, 917, 974, 1042, 1100]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 5 | 620 | 0.3123 |
| 2 | 60 | 0 | 0 | 0.0000 |
| 3 | 60 | 0 | 0 | 0.0000 |
| 4 | 60 | 0 | 0 | 0.0000 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 0 | 0 | 0.0000 |
| 8 | 60 | 1 | 59 | 0.3224 |
| 9 | 60 | 1 | 59 | 0.3426 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 1 | 6 | 0.3450 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 2 | 18 | 0.3501 |
| 14 | 60 | 0 | 0 | 0.0000 |
| 15 | 60 | 2 | 21 | 0.3542 |
| 16 | 60 | 1 | 34 | 0.3682 |
| 17 | 60 | 1 | 21 | 0.3721 |
| 18 | 60 | 1 | 32 | 0.3842 |
| 19 | 60 | 0 | 0 | 0.0000 |
| 20 | 60 | 0 | 0 | 0.0000 |
| 21 | 60 | 0 | 0 | 0.0000 |
| 22 | 60 | 0 | 0 | 0.0000 |
| 23 | 60 | 0 | 0 | 0.0000 |
| 24 | 60 | 0 | 0 | 0.0000 |
| 25 | 60 | 0 | 0 | 0.0000 |
| 26 | 60 | 0 | 0 | 0.0000 |
| 27 | 60 | 0 | 0 | 0.0000 |
| 28 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_nmin3_taubg12/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.12` vs same-width background, keep unexplained ≤ `τ=0.7`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.5399** | 1417 | 0.3020 | 0.3131 | 0.0000 | 0.1421 | 0.1246 |
| **test (pooled)** | **0.5530** | 1406 | 0.3241 | 0.3397 | 0.0000 | 0.0366 | 0.0870 |

Gap = winner explained fraction − best nearby other atom (shift ±3).

See **[GAP_VIOLATION_STATS.md](GAP_VIOLATION_STATS.md)** for counts of min-gap failures
classified by whether the blocking runner-up was a **background** atom or a **learned** atom.

### Learned atoms — coverage vs median gap

Coverage per learned atom = `(placements × width) / n_bins_total` (background atoms excluded).

![train learned coverage and median gap](plots/train_learned_coverage_gap.png)

![test learned coverage and median gap](plots/test_learned_coverage_gap.png)

### Train — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Train — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 15 | 0.1135 | 0.5004 | 0.1534 |
| 69 | 40 | 27 | 0.0742 | 0.6127 | 0.1814 |
| 85 | 36 | 12 | 0.0002 | 0.5531 | 0.2445 |
| 76 | 27 | 618 | 0.0000 | -0.0212 | 0.0668 |
| 72 | 31 | 66 | 0.0487 | 0.3440 | 0.1222 |
| 503 | 10 | 146 | 0.0000 | 0.2589 | 0.1592 |
| 559 | 20 | 57 | 0.0507 | 0.2119 | 0.2210 |
| 667 | 24 | 7 | 0.2165 | 0.9217 | 0.4737 |
| 779 | 26 | 6 | 0.2110 | 0.8608 | 0.4934 |
| 777 | 14 | 30 | 0.4003 | 0.4811 | 0.5036 |
| 915 | 17 | 4 | 0.5490 | 0.8423 | 0.6847 |
| 917 | 10 | 97 | 0.1257 | 0.3352 | 0.1853 |
| 974 | 24 | 127 | 0.1260 | 0.3092 | 0.3238 |
| 1042 | 11 | 108 | 0.1352 | 0.2091 | 0.3118 |
| 1100 | 22 | 97 | 0.0000 | 0.4497 | 0.2665 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 2 | 0.0262 | 0.2023 | 0.0493 |
| 69 | 40 | 6 | 0.0000 | 0.4551 | 0.1395 |
| 85 | 36 | 6 | 0.0000 | 0.1973 | 0.0820 |
| 76 | 27 | 784 | 0.0000 | -0.0262 | 0.0646 |
| 72 | 31 | 48 | 0.0521 | 0.3031 | 0.0970 |
| 503 | 10 | 121 | 0.0000 | 0.2064 | 0.1604 |
| 559 | 20 | 40 | 0.0000 | 0.1020 | 0.1573 |
| 667 | 24 | 1 | 0.0000 | 0.1743 | -0.0432 |
| 779 | 26 | 0 | — | — | — |
| 777 | 14 | 14 | 0.2493 | 0.3251 | 0.4112 |
| 915 | 17 | 2 | 0.0901 | 0.3541 | 0.2005 |
| 917 | 10 | 82 | 0.1132 | 0.2967 | 0.1895 |
| 974 | 24 | 126 | 0.1054 | 0.2898 | 0.2937 |
| 1042 | 11 | 72 | 0.0955 | 0.1874 | 0.2204 |
| 1100 | 22 | 102 | 0.0000 | 0.2884 | 0.1950 |

## Atom spectrograms (means)

Grids include the **longest background** atom (`W_max`) plus all learned atoms.

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Background (longest / W_max only)

#### Atom 40

![atom 40](plots/per_atom/mean_040_0_500Hz.png)


### Learned atoms

#### Atom 81

![atom 81](plots/per_atom/mean_081_0_500Hz.png)

#### Atom 69

![atom 69](plots/per_atom/mean_069_0_500Hz.png)

#### Atom 85

![atom 85](plots/per_atom/mean_085_0_500Hz.png)

#### Atom 76

![atom 76](plots/per_atom/mean_076_0_500Hz.png)

#### Atom 72

![atom 72](plots/per_atom/mean_072_0_500Hz.png)

#### Atom 503

![atom 503](plots/per_atom/mean_503_0_500Hz.png)

#### Atom 559

![atom 559](plots/per_atom/mean_559_0_500Hz.png)

#### Atom 667

![atom 667](plots/per_atom/mean_667_0_500Hz.png)

#### Atom 779

![atom 779](plots/per_atom/mean_779_0_500Hz.png)

#### Atom 777

![atom 777](plots/per_atom/mean_777_0_500Hz.png)

#### Atom 915

![atom 915](plots/per_atom/mean_915_0_500Hz.png)

#### Atom 917

![atom 917](plots/per_atom/mean_917_0_500Hz.png)

#### Atom 974

![atom 974](plots/per_atom/mean_974_0_500Hz.png)

#### Atom 1042

![atom 1042](plots/per_atom/mean_1042_0_500Hz.png)

#### Atom 1100

![atom 1100](plots/per_atom/mean_1100_0_500Hz.png)

