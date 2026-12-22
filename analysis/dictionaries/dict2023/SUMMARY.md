# Dictionary **covsep** — 4×1h alt + τ_bg=-0.12 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

C+5: warm-start from sweep C’s 15 learned atoms and continue learning (global diversity,
`max_learned=45`). Goal: train cov > 0.54 with more motifs; gap ≥ 0.05.

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| sweep C | 0.38 | 0.54 / 0.55 | 15 | prior best eval cov |
| C+ local / w_min / softer τ_bg | — | ≤0.53 | — | did not beat C on eval |
| **This run (C+5 warm-start)** | **0.2684** | **0.6722 / 0.6803** | 17 | **beats C** on eval cov; train med div gap 0.11; see [comparison](../COVSEP_KNOB_SWEEP_COMPARISON.md) |


## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.0408 | 0.1143 |
| test | -0.0237 | 0.1009 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 07:49:34 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus5/build_and_score.py` |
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
| `max_learned` | 45 |
| `max_outer` / `max_empty_passes` | 80 / 10 |
| `min_coverage` | 0.95 |
| `bg_stride` / `bg_max_patches` / `bg_per_width` | 10 / 50000 / **True** |
| seeding | residual + birth novelty/affinity, ranked by novelty Δ |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** (learned only) | **0.2684** |
| motifs (total) | 48 |
| learned / background | 17 / 31 |
| placements | 831 |
| wall time | 1633.9s |
| **learned** motif ids | `[41, 42, 43, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 153, 184, 457]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 15 | 1417 | 0.5399 |
| 1 | 45 | 0 | 0 | 0.0000 |
| 2 | 60 | 1 | 16 | 0.2575 |
| 3 | 60 | 1 | 12 | 0.2657 |
| 4 | 60 | 0 | 0 | 0.0000 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 1 | 4 | 0.2684 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 0 | 0 | 0.0000 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 0 | 0 | 0.0000 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 0 | 0 | 0.0000 |
| 14 | 60 | 0 | 0 | 0.0000 |
| 15 | 60 | 0 | 0 | 0.0000 |
| 16 | 60 | 0 | 0 | 0.0000 |
| 17 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus5/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.12` vs same-width background, keep unexplained ≤ `τ=0.7`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.6722** | 1749 | 0.3209 | 0.3294 | 0.0000 | 0.0408 | 0.1143 |
| **test (pooled)** | **0.6803** | 1712 | 0.3489 | 0.3618 | 0.0000 | -0.0237 | 0.1009 |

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
| 41 | 38 | 10 | 0.1054 | 0.6171 | 0.1218 |
| 42 | 40 | 28 | 0.0726 | 0.6045 | 0.1726 |
| 43 | 36 | 9 | 0.0005 | 0.5814 | 0.1217 |
| 45 | 31 | 725 | 0.0000 | -0.0706 | 0.0952 |
| 46 | 10 | 198 | 0.0000 | 0.1508 | 0.1166 |
| 47 | 20 | 91 | 0.0000 | 0.0848 | 0.1730 |
| 48 | 24 | 7 | 0.2165 | 0.9217 | 0.4061 |
| 49 | 26 | 4 | 0.2147 | 0.9237 | 0.3891 |
| 50 | 14 | 31 | 0.3868 | 0.4567 | 0.4928 |
| 51 | 17 | 4 | 0.4104 | 0.8423 | 0.4104 |
| 52 | 10 | 111 | 0.1132 | 0.3191 | 0.1829 |
| 53 | 24 | 139 | 0.0935 | 0.2474 | 0.3207 |
| 54 | 11 | 129 | 0.1029 | 0.1879 | 0.2774 |
| 55 | 22 | 97 | 0.0000 | 0.4493 | 0.1683 |
| 153 | 11 | 145 | 0.0000 | 0.0931 | 0.1452 |
| 184 | 40 | 15 | 0.1468 | 0.5039 | 0.3231 |
| 457 | 39 | 6 | 0.2348 | 0.7828 | 0.3561 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 41 | 38 | 1 | 0.0524 | 0.3968 | 0.0524 |
| 42 | 40 | 6 | 0.0000 | 0.4551 | 0.0897 |
| 43 | 36 | 6 | 0.0000 | 0.2810 | 0.0480 |
| 45 | 31 | 847 | 0.0000 | -0.0702 | 0.0888 |
| 46 | 10 | 183 | 0.0000 | 0.1059 | 0.0925 |
| 47 | 20 | 82 | 0.0000 | 0.0775 | 0.1284 |
| 48 | 24 | 0 | — | — | — |
| 49 | 26 | 0 | — | — | — |
| 50 | 14 | 14 | 0.0980 | 0.3208 | 0.2022 |
| 51 | 17 | 2 | 0.0192 | 0.2948 | 0.1329 |
| 52 | 10 | 102 | 0.1118 | 0.2849 | 0.1891 |
| 53 | 24 | 142 | 0.0888 | 0.2635 | 0.3010 |
| 54 | 11 | 89 | 0.0756 | 0.1699 | 0.2283 |
| 55 | 22 | 100 | 0.0000 | 0.3073 | 0.1474 |
| 153 | 11 | 131 | 0.0000 | 0.0130 | 0.1175 |
| 184 | 40 | 1 | 0.0000 | 0.2044 | -0.0186 |
| 457 | 39 | 6 | 0.0000 | 0.4277 | 0.1271 |

## Atom spectrograms (means)

Grids include the **longest background** atom (`W_max`) plus all learned atoms.

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Background (longest / W_max only)

#### Atom 40

![atom 40](plots/per_atom/mean_040_0_500Hz.png)


### Learned atoms

#### Atom 41

![atom 41](plots/per_atom/mean_041_0_500Hz.png)

#### Atom 42

![atom 42](plots/per_atom/mean_042_0_500Hz.png)

#### Atom 43

![atom 43](plots/per_atom/mean_043_0_500Hz.png)

#### Atom 45

![atom 45](plots/per_atom/mean_045_0_500Hz.png)

#### Atom 46

![atom 46](plots/per_atom/mean_046_0_500Hz.png)

#### Atom 47

![atom 47](plots/per_atom/mean_047_0_500Hz.png)

#### Atom 48

![atom 48](plots/per_atom/mean_048_0_500Hz.png)

#### Atom 49

![atom 49](plots/per_atom/mean_049_0_500Hz.png)

#### Atom 50

![atom 50](plots/per_atom/mean_050_0_500Hz.png)

#### Atom 51

![atom 51](plots/per_atom/mean_051_0_500Hz.png)

#### Atom 52

![atom 52](plots/per_atom/mean_052_0_500Hz.png)

#### Atom 53

![atom 53](plots/per_atom/mean_053_0_500Hz.png)

#### Atom 54

![atom 54](plots/per_atom/mean_054_0_500Hz.png)

#### Atom 55

![atom 55](plots/per_atom/mean_055_0_500Hz.png)

#### Atom 153

![atom 153](plots/per_atom/mean_153_0_500Hz.png)

#### Atom 184

![atom 184](plots/per_atom/mean_184_0_500Hz.png)

#### Atom 457

![atom 457](plots/per_atom/mean_457_0_500Hz.png)

