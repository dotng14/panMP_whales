# Dictionary **D0** — 4×1h alt + novelty τ_bg=0.0 / diversity gap=0.01 / k=2 / residual seeds, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-16 21:04:36 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_bgap_m0p2/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.01, tau_bg=0.0); coverage-aware residual seeding; k=2; max_empty_passes=5` |
| git_head | `2be48f1ad4574a120a20ad8f6d11c43e9145ee98` |
| git_short | `2be48f1` |
| git_subject | `No-gap-based elimination` |
| git_date | `2026-12-08 14:39:33 -0500` |
| git_dirty | `yes` |

See also `analysis/dictionary_learning_limited_overlap/ALGORITHM.md`.

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows |
| --- | --- | --- | --- | ---: |
| train | 49950–53550 | 2023-04-26 19:41:15 | 2023-04-26 20:41:15 | 48 |
| test | 53550–57150 | 2023-04-26 20:41:15 | 2023-04-26 21:41:15 | 48 |
| train | 57150–60750 | 2023-04-26 21:41:15 | 2023-04-26 22:41:15 | 48 |
| test | 60750–64350 | 2023-04-26 22:41:15 | 2023-04-26 23:41:15 | 48 |

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten`.
Seed pool: energy detections + **coverage-aware residual** crops on **train** (widths 10–40).
Background: **per-width** PCA null at each width (stride `10`, cap `50000`); never marked. Summary displays the longest background atom only.

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` (diversity vs learned) / `tau_bg` (novelty vs bg) | **0.01** / **0.0** |
| `runner_shift` | 3 |
| `k` / `tau` / `n_components` | **2** / 0.6 / 5 |
| `m` | 30 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 30 |
| `max_outer` / `max_empty_passes` | 80 / 5 |
| `min_coverage` | 0.95 |
| `bg_stride` / `bg_max_patches` / `bg_per_width` | 10 / 50000 / **True** |
| seeding | coverage-aware residual energy |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** (learned only) | **0.2723** |
| motifs (total) | 54 |
| learned / background | 23 / 31 |
| placements | 1314 |
| wall time | 1147.5s |
| **learned** motif ids | `[47, 81, 108, 110, 122, 125, 130, 135, 144, 174, 179, 185, 196, 200, 202, 303, 351, 366, 383, 425, 428, 434, 501]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 2 | 276 | 0.0445 |
| 2 | 60 | 7 | 430 | 0.1519 |
| 3 | 60 | 6 | 240 | 0.2080 |
| 4 | 60 | 0 | 0 | 0.0000 |
| 5 | 60 | 1 | 20 | 0.2097 |
| 6 | 60 | 3 | 180 | 0.2478 |
| 7 | 60 | 3 | 136 | 0.2641 |
| 8 | 60 | 1 | 32 | 0.2723 |
| 9 | 60 | 0 | 0 | 0.0000 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 0 | 0 | 0.0000 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_bgap_m0p2/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=2`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.01` among learned /
novelty `tau_bg=0.0` vs same-width background, keep unexplained ≤ `τ=0.6`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.3564** | 1848 | 0.2550 | 0.2764 | 0.0772 |
| **test (pooled)** | **0.3049** | 1650 | 0.3374 | 0.3477 | 0.0000 |

Gap = winner explained fraction − best nearby other atom (shift ±3).

See **[GAP_VIOLATION_STATS.md](GAP_VIOLATION_STATS.md)** for counts of min-gap failures
classified by whether the blocking runner-up was a **background** atom or a **learned** atom.

### Learned atoms — coverage vs median gap

Coverage per learned atom = `(placements × width) / n_bins_total` (background atoms excluded).

![train learned coverage and median gap](plots/train_learned_coverage_gap.png)

![test learned coverage and median gap](plots/test_learned_coverage_gap.png)

### Train — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — |

### Train — learned atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 47 | 34 | 30 | 0.3746 |
| 81 | 17 | 218 | 0.1942 |
| 108 | 32 | 22 | 0.5659 |
| 110 | 40 | 32 | 0.3784 |
| 122 | 34 | 54 | 0.0668 |
| 125 | 39 | 8 | 0.4262 |
| 130 | 17 | 196 | 0.1442 |
| 135 | 34 | 138 | 0.0774 |
| 144 | 40 | 16 | 0.4014 |
| 174 | 30 | 134 | 0.0058 |
| 179 | 24 | 88 | 0.0000 |
| 185 | 23 | 6 | 0.3967 |
| 196 | 20 | 64 | 0.1803 |
| 200 | 40 | 34 | 0.1035 |
| 202 | 24 | 68 | 0.0000 |
| 303 | 10 | 26 | 0.4687 |
| 351 | 26 | 160 | 0.0042 |
| 366 | 20 | 68 | 0.0000 |
| 383 | 31 | 18 | 0.1813 |
| 425 | 15 | 210 | 0.0258 |
| 428 | 32 | 8 | 0.3023 |
| 434 | 10 | 182 | 0.0692 |
| 501 | 30 | 68 | 0.0305 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — |

### Test — learned atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 47 | 34 | 12 | 0.0649 |
| 81 | 17 | 130 | 0.0694 |
| 108 | 32 | 0 | — |
| 110 | 40 | 2 | 0.3576 |
| 122 | 34 | 62 | 0.0000 |
| 125 | 39 | 0 | — |
| 130 | 17 | 236 | 0.0779 |
| 135 | 34 | 104 | 0.0240 |
| 144 | 40 | 0 | — |
| 174 | 30 | 190 | 0.0000 |
| 179 | 24 | 92 | 0.0000 |
| 185 | 23 | 2 | 0.0000 |
| 196 | 20 | 86 | 0.0000 |
| 200 | 40 | 18 | 0.0000 |
| 202 | 24 | 114 | 0.0000 |
| 303 | 10 | 24 | 0.1357 |
| 351 | 26 | 130 | 0.0000 |
| 366 | 20 | 92 | 0.0000 |
| 383 | 31 | 10 | 0.0000 |
| 425 | 15 | 116 | 0.0000 |
| 428 | 32 | 0 | — |
| 434 | 10 | 212 | 0.0350 |
| 501 | 30 | 18 | 0.0000 |

## Atom spectrograms (means)

Grids include the **longest background** atom (`W_max`) plus all learned atoms.
Jet colormap, each panel scaled to its own full range; log frequency axis
(ticks at 50, 500, 5000 Hz; data band 9–4501 Hz).

![all means, log Hz](plots/all_means_logHz.png)

## Per-atom means (log Hz)

### Background (longest / W_max only)

#### Atom 40

![atom 40](plots/per_atom/mean_040_logHz.png)


### Learned atoms

#### Atom 47

![atom 47](plots/per_atom/mean_047_logHz.png)

#### Atom 81

![atom 81](plots/per_atom/mean_081_logHz.png)

#### Atom 108

![atom 108](plots/per_atom/mean_108_logHz.png)

#### Atom 110

![atom 110](plots/per_atom/mean_110_logHz.png)

#### Atom 122

![atom 122](plots/per_atom/mean_122_logHz.png)

#### Atom 125

![atom 125](plots/per_atom/mean_125_logHz.png)

#### Atom 130

![atom 130](plots/per_atom/mean_130_logHz.png)

#### Atom 135

![atom 135](plots/per_atom/mean_135_logHz.png)

#### Atom 144

![atom 144](plots/per_atom/mean_144_logHz.png)

#### Atom 174

![atom 174](plots/per_atom/mean_174_logHz.png)

#### Atom 179

![atom 179](plots/per_atom/mean_179_logHz.png)

#### Atom 185

![atom 185](plots/per_atom/mean_185_logHz.png)

#### Atom 196

![atom 196](plots/per_atom/mean_196_logHz.png)

#### Atom 200

![atom 200](plots/per_atom/mean_200_logHz.png)

#### Atom 202

![atom 202](plots/per_atom/mean_202_logHz.png)

#### Atom 303

![atom 303](plots/per_atom/mean_303_logHz.png)

#### Atom 351

![atom 351](plots/per_atom/mean_351_logHz.png)

#### Atom 366

![atom 366](plots/per_atom/mean_366_logHz.png)

#### Atom 383

![atom 383](plots/per_atom/mean_383_logHz.png)

#### Atom 425

![atom 425](plots/per_atom/mean_425_logHz.png)

#### Atom 428

![atom 428](plots/per_atom/mean_428_logHz.png)

#### Atom 434

![atom 434](plots/per_atom/mean_434_logHz.png)

#### Atom 501

![atom 501](plots/per_atom/mean_501_logHz.png)

