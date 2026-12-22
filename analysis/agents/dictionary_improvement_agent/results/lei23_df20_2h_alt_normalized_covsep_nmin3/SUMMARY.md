# Dictionary **covsep** — 4×1h alt + τ_bg=-0.08 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

Sweep A success bar: `n_learned` ≥ 15, train cov ≥ 0.60, train median diversity gap ≥ 0.05
(`gap=0.05` held fixed).

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| covsep baseline (`τ_bg=-0.08`) | 0.31 | 0.51 / 0.53 | 9 | stalled; birth filters non-binding |
| **This run (sweep A)** | **0.3472** | **0.5062 / 0.4875** | 15 | `n_min=3` raised motifs 9→15; div gap 0.24; see [sweep comparison](../COVSEP_KNOB_SWEEP_COMPARISON.md) |

## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.2480 | 0.2415 |
| test | 0.1220 | 0.1395 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 00:37:04 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_nmin3/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.05, tau_bg=-0.08); birth novelty+affinity filters; coverage-aware residual seeding ranked by novelty Δ; k=1; affinity_rho=0.85; max_empty_passes=10` |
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
| `gap` (diversity vs learned) / `tau_bg` (novelty vs bg) | **0.05** / **-0.08** |
| `affinity_rho` (birth) | **0.85** |
| `runner_shift` | 3 |
| `k` / `tau` / `n_components` | **1** / 0.6 / 5 |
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
| **build coverage** (learned only) | **0.3472** |
| motifs (total) | 46 |
| learned / background | 15 / 31 |
| placements | 602 |
| wall time | 2309.4s |
| **learned** motif ids | `[81, 76, 109, 100, 197, 201, 189, 223, 233, 550, 735, 797, 776, 1036, 1222]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 2 | 252 | 0.1235 |
| 2 | 60 | 2 | 95 | 0.1885 |
| 3 | 60 | 3 | 133 | 0.2731 |
| 4 | 60 | 2 | 64 | 0.3120 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 0 | 0 | 0.0000 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 1 | 4 | 0.3135 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 0 | 0 | 0.0000 |
| 12 | 60 | 1 | 3 | 0.3155 |
| 13 | 60 | 2 | 41 | 0.3423 |
| 14 | 60 | 0 | 0 | 0.0000 |
| 15 | 60 | 0 | 0 | 0.0000 |
| 16 | 60 | 0 | 0 | 0.0000 |
| 17 | 60 | 1 | 3 | 0.3432 |
| 18 | 60 | 0 | 0 | 0.0000 |
| 19 | 60 | 0 | 0 | 0.0000 |
| 20 | 60 | 1 | 7 | 0.3472 |
| 21 | 60 | 0 | 0 | 0.0000 |
| 22 | 60 | 0 | 0 | 0.0000 |
| 23 | 60 | 0 | 0 | 0.0000 |
| 24 | 60 | 0 | 0 | 0.0000 |
| 25 | 60 | 0 | 0 | 0.0000 |
| 26 | 60 | 0 | 0 | 0.0000 |
| 27 | 60 | 0 | 0 | 0.0000 |
| 28 | 60 | 0 | 0 | 0.0000 |
| 29 | 60 | 0 | 0 | 0.0000 |
| 30 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_nmin3/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.08` vs same-width background, keep unexplained ≤ `τ=0.6`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.5062** | 883 | 0.3367 | 0.3348 | 0.0000 | 0.2480 | 0.2415 |
| **test (pooled)** | **0.4875** | 851 | 0.3747 | 0.3769 | 0.0000 | 0.1220 | 0.1395 |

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
| 81 | 38 | 43 | 0.2441 | 0.3388 | 0.2820 |
| 76 | 27 | 286 | 0.0000 | 0.1953 | 0.2519 |
| 109 | 40 | 39 | 0.1851 | 0.5504 | 0.2473 |
| 100 | 40 | 29 | 0.1284 | 0.2957 | 0.1639 |
| 197 | 37 | 73 | 0.0000 | 0.2772 | 0.1448 |
| 201 | 35 | 62 | 0.0100 | 0.2289 | 0.3251 |
| 189 | 39 | 77 | 0.0000 | 0.1526 | 0.2523 |
| 223 | 33 | 130 | 0.0000 | 0.0631 | 0.1169 |
| 233 | 40 | 44 | 0.0349 | 0.3063 | 0.2041 |
| 550 | 22 | 5 | 0.8107 | 0.8432 | 1.0521 |
| 735 | 40 | 3 | 0.3506 | 0.9302 | 0.5339 |
| 797 | 16 | 7 | 0.5687 | 0.6555 | 0.5687 |
| 776 | 40 | 72 | 0.0872 | 0.2916 | 0.3680 |
| 1036 | 16 | 4 | 0.7357 | 0.8576 | 0.8760 |
| 1222 | 34 | 9 | 0.2048 | 0.8261 | 0.4156 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 14 | 0.0000 | 0.1086 | 0.1041 |
| 76 | 27 | 232 | 0.0000 | 0.0767 | 0.1558 |
| 109 | 40 | 20 | 0.0000 | 0.3495 | 0.1405 |
| 100 | 40 | 6 | 0.0172 | 0.2130 | 0.1093 |
| 197 | 37 | 101 | 0.0000 | 0.1343 | 0.0683 |
| 201 | 35 | 83 | 0.0000 | 0.1822 | 0.2558 |
| 189 | 39 | 75 | 0.0000 | 0.1084 | 0.2546 |
| 223 | 33 | 212 | 0.0000 | 0.0417 | 0.1028 |
| 233 | 40 | 40 | 0.0069 | 0.2590 | 0.1843 |
| 550 | 22 | 3 | 0.1795 | 0.2402 | 0.2506 |
| 735 | 40 | 4 | 0.0000 | 0.2680 | 0.0901 |
| 797 | 16 | 6 | 0.3412 | 0.4981 | 0.3574 |
| 776 | 40 | 52 | 0.0000 | 0.1404 | 0.2356 |
| 1036 | 16 | 0 | — | — | — |
| 1222 | 34 | 3 | 0.0000 | 0.2805 | -0.0042 |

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

#### Atom 109

![atom 109](plots/per_atom/mean_109_0_500Hz.png)

#### Atom 100

![atom 100](plots/per_atom/mean_100_0_500Hz.png)

#### Atom 197

![atom 197](plots/per_atom/mean_197_0_500Hz.png)

#### Atom 201

![atom 201](plots/per_atom/mean_201_0_500Hz.png)

#### Atom 189

![atom 189](plots/per_atom/mean_189_0_500Hz.png)

#### Atom 223

![atom 223](plots/per_atom/mean_223_0_500Hz.png)

#### Atom 233

![atom 233](plots/per_atom/mean_233_0_500Hz.png)

#### Atom 550

![atom 550](plots/per_atom/mean_550_0_500Hz.png)

#### Atom 735

![atom 735](plots/per_atom/mean_735_0_500Hz.png)

#### Atom 797

![atom 797](plots/per_atom/mean_797_0_500Hz.png)

#### Atom 776

![atom 776](plots/per_atom/mean_776_0_500Hz.png)

#### Atom 1036

![atom 1036](plots/per_atom/mean_1036_0_500Hz.png)

#### Atom 1222

![atom 1222](plots/per_atom/mean_1222_0_500Hz.png)

