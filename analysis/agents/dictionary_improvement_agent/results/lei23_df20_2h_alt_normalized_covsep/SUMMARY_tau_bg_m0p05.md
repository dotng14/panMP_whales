# Dictionary **covsep** — 4×1h alt + τ_bg=-0.05 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

Success bar: train coverage ≥ 0.50 and median diversity gap of kept atoms ≥ 0.05
(if train cov still &lt; 0.45 after this run, only then nudge `tau_bg` to `-0.08`).

## Comparison vs recent runs

| Run | Build cov | Train / test cov | Notes |
| --- | ---: | --- | --- |
| Asymmetric `gap_bg=-0.2` (`bgap_m0p2` ancestor) | 0.74 | 0.77 / 0.75 | High cov; weak separation |
| Split gates `τ_bg=0` | 0.36 | 0.45 / 0.40 | Novelty kills ~99% of starts |
| + residual seeds, per-width bg, `k=2` (`bgap_m0p2`) | 0.27 | 0.36 / 0.30 | Stricter null + stacking |
| **This run (covsep)** | **0.2802** | **0.4102 / 0.3549** | `τ_bg=-0.05`, `gap=0.05`, `k=1`, birth filters |

## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.1973 | 0.1456 |
| test | 0.1294 | 0.1145 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-16 22:43:53 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.05, tau_bg=-0.05); birth novelty+affinity filters; coverage-aware residual seeding ranked by novelty Δ; k=1; affinity_rho=0.85; max_empty_passes=5` |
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
| `gap` (diversity vs learned) / `tau_bg` (novelty vs bg) | **0.05** / **-0.05** |
| `affinity_rho` (birth) | **0.85** |
| `runner_shift` | 3 |
| `k` / `tau` / `n_components` | **1** / 0.6 / 5 |
| `m` | 30 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 30 |
| `max_outer` / `max_empty_passes` | 80 / 5 |
| `min_coverage` | 0.95 |
| `bg_stride` / `bg_max_patches` / `bg_per_width` | 10 / 50000 / **True** |
| seeding | residual + birth novelty/affinity, ranked by novelty Δ |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** (learned only) | **0.2802** |
| motifs (total) | 40 |
| learned / background | 9 / 31 |
| placements | 783 |
| wall time | 800.3s |
| **learned** motif ids | `[73, 81, 136, 130, 199, 185, 186, 201, 237]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 2 | 385 | 0.1228 |
| 2 | 60 | 2 | 118 | 0.1930 |
| 3 | 60 | 4 | 174 | 0.2367 |
| 4 | 60 | 1 | 106 | 0.2802 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 0 | 0 | 0.0000 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.05` vs same-width background, keep unexplained ≤ `τ=0.6`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.4102** | 1308 | 0.3211 | 0.3286 | 0.0127 | 0.1973 | 0.1456 |
| **test (pooled)** | **0.3549** | 1104 | 0.3489 | 0.3535 | 0.0000 | 0.1294 | 0.1145 |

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
| 73 | 21 | 130 | 0.2360 | 0.3777 | 0.2890 |
| 81 | 17 | 274 | 0.0280 | 0.1099 | 0.1433 |
| 136 | 25 | 37 | 0.1099 | 0.3610 | 0.1402 |
| 130 | 40 | 50 | 0.0265 | 0.4092 | 0.1476 |
| 199 | 16 | 178 | 0.0000 | 0.0578 | 0.0658 |
| 185 | 35 | 22 | 0.0560 | 0.3708 | 0.1742 |
| 186 | 10 | 204 | 0.0498 | 0.2307 | 0.1723 |
| 201 | 13 | 173 | 0.0569 | 0.1120 | 0.1633 |
| 237 | 24 | 240 | 0.0000 | 0.1963 | 0.1268 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 73 | 21 | 82 | 0.1319 | 0.2438 | 0.2082 |
| 81 | 17 | 183 | 0.0000 | 0.0263 | 0.1048 |
| 136 | 25 | 20 | 0.1172 | 0.3426 | 0.1409 |
| 130 | 40 | 40 | 0.0000 | 0.2709 | 0.1215 |
| 199 | 16 | 133 | 0.0000 | 0.0301 | 0.0495 |
| 185 | 35 | 34 | 0.0000 | 0.0869 | -0.0059 |
| 186 | 10 | 187 | 0.0097 | 0.1804 | 0.1646 |
| 201 | 13 | 143 | 0.0775 | 0.1635 | 0.1619 |
| 237 | 24 | 282 | 0.0000 | 0.1312 | 0.0982 |

## Atom spectrograms (means)

Grids include the **longest background** atom (`W_max`) plus all learned atoms.

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Background (longest / W_max only)

#### Atom 40

![atom 40](plots/per_atom/mean_040_0_500Hz.png)


### Learned atoms

#### Atom 73

![atom 73](plots/per_atom/mean_073_0_500Hz.png)

#### Atom 81

![atom 81](plots/per_atom/mean_081_0_500Hz.png)

#### Atom 136

![atom 136](plots/per_atom/mean_136_0_500Hz.png)

#### Atom 130

![atom 130](plots/per_atom/mean_130_0_500Hz.png)

#### Atom 199

![atom 199](plots/per_atom/mean_199_0_500Hz.png)

#### Atom 185

![atom 185](plots/per_atom/mean_185_0_500Hz.png)

#### Atom 186

![atom 186](plots/per_atom/mean_186_0_500Hz.png)

#### Atom 201

![atom 201](plots/per_atom/mean_201_0_500Hz.png)

#### Atom 237

![atom 237](plots/per_atom/mean_237_0_500Hz.png)

