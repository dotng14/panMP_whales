# Dictionary **covsep** — 4×1h alt + τ_bg=-0.08 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

Sweep B success bar: `n_learned` ≥ 15, train cov ≥ 0.60, train median diversity gap ≥ 0.05
(`gap=0.05` held fixed; `tau=0.7`).

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| covsep baseline (`τ_bg=-0.08`) | 0.31 | 0.51 / 0.53 | 9 | stalled; birth filters non-binding |
| sweep A (`n_min=3`, stride=4, empty=10) | 0.35 | 0.51 / 0.49 | 15 | train div gap TBD in compare |
| **This run (sweep B)** | **0.3236** | **0.5188 / 0.5210** | 9 | `tau=0.7` did not help motif count; see [sweep comparison](../COVSEP_KNOB_SWEEP_COMPARISON.md) |

## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.2178 | 0.1942 |
| test | 0.1154 | 0.1333 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 01:10:24 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_nmin3_tau07/build_and_score.py` |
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
| **build coverage** (learned only) | **0.3236** |
| motifs (total) | 40 |
| learned / background | 9 / 31 |
| placements | 567 |
| wall time | 1159.8s |
| **learned** motif ids | `[81, 76, 109, 100, 197, 201, 189, 223, 233]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 2 | 268 | 0.1315 |
| 2 | 60 | 2 | 85 | 0.1896 |
| 3 | 60 | 3 | 152 | 0.2859 |
| 4 | 60 | 2 | 62 | 0.3236 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 0 | 0 | 0.0000 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 0 | 0 | 0.0000 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 0 | 0 | 0.0000 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 0 | 0 | 0.0000 |
| 14 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_nmin3_tau07/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.08` vs same-width background, keep unexplained ≤ `τ=0.7`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.5188** | 912 | 0.3513 | 0.3626 | 0.0000 | 0.2178 | 0.1942 |
| **test (pooled)** | **0.5210** | 910 | 0.3795 | 0.3899 | 0.0000 | 0.1154 | 0.1333 |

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
| 81 | 38 | 44 | 0.2268 | 0.3020 | 0.2871 |
| 76 | 27 | 320 | 0.0000 | 0.1779 | 0.2420 |
| 109 | 40 | 35 | 0.2084 | 0.5540 | 0.3292 |
| 100 | 40 | 28 | 0.1740 | 0.3383 | 0.1895 |
| 197 | 37 | 106 | 0.0000 | 0.3451 | 0.1361 |
| 201 | 35 | 113 | 0.0000 | 0.1363 | 0.1930 |
| 189 | 39 | 82 | 0.0005 | 0.1834 | 0.3093 |
| 223 | 33 | 134 | 0.0000 | 0.0648 | 0.1095 |
| 233 | 40 | 50 | 0.0104 | 0.2798 | 0.1723 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 20 | 0.0000 | 0.0091 | 0.1057 |
| 76 | 27 | 250 | 0.0000 | 0.0908 | 0.1744 |
| 109 | 40 | 18 | 0.0048 | 0.3518 | 0.1920 |
| 100 | 40 | 1 | 0.0917 | 0.2531 | 0.1351 |
| 197 | 37 | 123 | 0.0000 | 0.1527 | 0.0697 |
| 201 | 35 | 135 | 0.0000 | 0.1404 | 0.2031 |
| 189 | 39 | 92 | 0.0000 | 0.1235 | 0.2286 |
| 223 | 33 | 216 | 0.0000 | 0.0064 | 0.0925 |
| 233 | 40 | 55 | 0.0000 | 0.2106 | 0.1510 |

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

