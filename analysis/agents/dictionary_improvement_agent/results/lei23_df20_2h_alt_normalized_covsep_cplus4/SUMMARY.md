# Dictionary **covsep** — 4×1h alt + τ_bg=-0.16 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

C+4: same as sweep C but `tau_bg=-0.16` (do not loosen gap). Goal: train cov > 0.54.

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| sweep C (`tau_bg=-0.12`) | 0.38 | 0.54 / 0.55 | 15 | prior best |
| C+3 `w_min=15` | 0.31 | 0.53 / 0.54 | 7 | similar cov, fewer motifs |
| **This run (C+4)** | **0.4411** | **0.4846 / 0.5077** | 7 | `tau_bg=-0.16` |


## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.0696 | 0.1048 |
| test | -0.0027 | 0.0742 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 06:59:00 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus4/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.05, tau_bg=-0.16); birth novelty+affinity filters; coverage-aware residual seeding ranked by novelty Δ; k=1; affinity_rho=0.85; max_empty_passes=10` |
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
| `gap` (diversity vs learned) / `tau_bg` (novelty vs bg) | **0.05** / **-0.16** |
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
| **build coverage** (learned only) | **0.4411** |
| motifs (total) | 38 |
| learned / background | 7 / 31 |
| placements | 947 |
| wall time | 1047.4s |
| **learned** motif ids | `[81, 76, 72, 67, 143, 186, 179]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 4 | 846 | 0.4192 |
| 2 | 60 | 1 | 80 | 0.4343 |
| 3 | 60 | 2 | 21 | 0.4411 |
| 4 | 60 | 0 | 0 | 0.0000 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 0 | 0 | 0.0000 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 0 | 0 | 0.0000 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 0 | 0 | 0.0000 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus4/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.16` vs same-width background, keep unexplained ≤ `τ=0.7`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.4846** | 1240 | 0.3229 | 0.3389 | 0.0000 | 0.0696 | 0.1048 |
| **test (pooled)** | **0.5077** | 1240 | 0.3209 | 0.3468 | 0.0000 | -0.0027 | 0.0742 |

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
| 81 | 38 | 87 | 0.1570 | 0.2695 | 0.3857 |
| 76 | 27 | 564 | 0.0000 | -0.0067 | 0.0625 |
| 72 | 31 | 49 | 0.0284 | 0.2765 | 0.1653 |
| 67 | 27 | 122 | 0.0000 | 0.2445 | 0.0997 |
| 143 | 11 | 376 | 0.0000 | 0.0993 | 0.2711 |
| 186 | 23 | 32 | 0.0006 | 0.5859 | 0.2428 |
| 179 | 11 | 10 | 0.7495 | 0.8541 | 0.7929 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 97 | 0.1329 | 0.2107 | 0.3613 |
| 76 | 27 | 703 | 0.0000 | -0.0132 | 0.0618 |
| 72 | 31 | 29 | 0.0000 | 0.1402 | 0.0959 |
| 67 | 27 | 81 | 0.0000 | 0.2128 | 0.1062 |
| 143 | 11 | 294 | 0.0000 | 0.0091 | 0.2057 |
| 186 | 23 | 25 | 0.0000 | 0.3979 | 0.0515 |
| 179 | 11 | 11 | 0.2227 | 0.3848 | 0.2227 |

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

#### Atom 76

![atom 76](plots/per_atom/mean_076_0_500Hz.png)

#### Atom 72

![atom 72](plots/per_atom/mean_072_0_500Hz.png)

#### Atom 67

![atom 67](plots/per_atom/mean_067_0_500Hz.png)

#### Atom 143

![atom 143](plots/per_atom/mean_143_0_500Hz.png)

#### Atom 186

![atom 186](plots/per_atom/mean_186_0_500Hz.png)

#### Atom 179

![atom 179](plots/per_atom/mean_179_0_500Hz.png)

