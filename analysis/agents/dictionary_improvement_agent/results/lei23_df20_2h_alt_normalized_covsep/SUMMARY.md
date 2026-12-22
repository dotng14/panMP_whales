# Dictionary **covsep** — 4×1h alt + τ_bg=-0.08 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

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
| covsep first (`τ_bg=-0.05`) | 0.28 | 0.41 / 0.35 | Below 0.45 bar → nudge |
| **This run (covsep, `τ_bg=-0.08`)** | **0.3057** | **0.5122 / 0.5321** | `gap=0.05`, `k=1`, birth filters; **meets train cov ≥ 0.50 and median diversity gap ≥ 0.05** |

## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.0811 | 0.0884 |
| test | -0.0141 | 0.0471 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-16 23:40:59 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.05, tau_bg=-0.08); birth novelty+affinity filters; coverage-aware residual seeding ranked by novelty Δ; k=1; affinity_rho=0.85; max_empty_passes=5` |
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
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 30 |
| `max_outer` / `max_empty_passes` | 80 / 5 |
| `min_coverage` | 0.95 |
| `bg_stride` / `bg_max_patches` / `bg_per_width` | 10 / 50000 / **True** |
| seeding | residual + birth novelty/affinity, ranked by novelty Δ |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** (learned only) | **0.3057** |
| motifs (total) | 40 |
| learned / background | 9 / 31 |
| placements | 903 |
| wall time | 1486.8s |
| **learned** motif ids | `[73, 81, 122, 143, 366, 371, 417, 664, 914]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 2 | 459 | 0.1436 |
| 2 | 60 | 2 | 239 | 0.2250 |
| 3 | 60 | 0 | 0 | 0.0000 |
| 4 | 60 | 0 | 0 | 0.0000 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 2 | 123 | 0.2841 |
| 7 | 60 | 1 | 29 | 0.2906 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 0 | 0 | 0.0000 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 1 | 18 | 0.2979 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 0 | 0 | 0.0000 |
| 14 | 60 | 0 | 0 | 0.0000 |
| 15 | 60 | 1 | 35 | 0.3057 |
| 16 | 60 | 0 | 0 | 0.0000 |
| 17 | 60 | 0 | 0 | 0.0000 |
| 18 | 60 | 0 | 0 | 0.0000 |
| 19 | 60 | 0 | 0 | 0.0000 |
| 20 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.08` vs same-width background, keep unexplained ≤ `τ=0.6`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.5122** | 1646 | 0.3305 | 0.3384 | 0.0000 | 0.0811 | 0.0884 |
| **test (pooled)** | **0.5321** | 1688 | 0.3543 | 0.3599 | 0.0000 | -0.0141 | 0.0471 |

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
| 73 | 21 | 116 | 0.1585 | 0.3330 | 0.3249 |
| 81 | 17 | 582 | 0.0000 | -0.0286 | 0.0550 |
| 122 | 16 | 322 | 0.0000 | 0.0111 | 0.0483 |
| 143 | 23 | 111 | 0.0489 | 0.3531 | 0.2467 |
| 366 | 39 | 64 | 0.0000 | 0.2403 | 0.0775 |
| 371 | 23 | 129 | 0.0000 | 0.2663 | 0.1377 |
| 417 | 13 | 128 | 0.0694 | 0.1867 | 0.2213 |
| 664 | 24 | 24 | 0.0350 | 0.5577 | 0.3666 |
| 914 | 13 | 170 | 0.0000 | 0.0214 | 0.1079 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 73 | 21 | 83 | 0.0513 | 0.1613 | 0.1845 |
| 81 | 17 | 627 | 0.0000 | -0.0536 | 0.0268 |
| 122 | 16 | 354 | 0.0000 | -0.0462 | 0.0336 |
| 143 | 23 | 105 | 0.0088 | 0.3366 | 0.1420 |
| 366 | 39 | 85 | 0.0000 | -0.0069 | -0.0019 |
| 371 | 23 | 142 | 0.0000 | 0.2220 | 0.1334 |
| 417 | 13 | 120 | 0.0759 | 0.1806 | 0.2548 |
| 664 | 24 | 23 | 0.0000 | 0.2108 | 0.0401 |
| 914 | 13 | 149 | 0.0000 | -0.0420 | 0.0565 |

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

#### Atom 122

![atom 122](plots/per_atom/mean_122_0_500Hz.png)

#### Atom 143

![atom 143](plots/per_atom/mean_143_0_500Hz.png)

#### Atom 366

![atom 366](plots/per_atom/mean_366_0_500Hz.png)

#### Atom 371

![atom 371](plots/per_atom/mean_371_0_500Hz.png)

#### Atom 417

![atom 417](plots/per_atom/mean_417_0_500Hz.png)

#### Atom 664

![atom 664](plots/per_atom/mean_664_0_500Hz.png)

#### Atom 914

![atom 914](plots/per_atom/mean_914_0_500Hz.png)

