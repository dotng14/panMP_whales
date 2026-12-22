# Dictionary **covsep** — 4×1h alt + τ_bg=-0.12 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

C+3 goal: beat sweep C eval coverage by raising `w_min=15` (discourage short
global blockers) with global diversity; `tau=0.6`, `tau_bg=-0.12`, `n_min=3`.

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| sweep C | 0.38 | 0.54 / 0.55 | 15 | prior best eval cov |
| C+ / C+2 local-div variants | ≤0.41 build | ≤0.38 eval | — | more motifs, eval cov fell |
| **This run (C+3)** | **0.3057** | **0.5258 / 0.5434** | 7 | `w_min=15`, global diversity |


## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.0267 | 0.1245 |
| test | -0.0192 | 0.0835 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 06:19:16 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus3/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `per-width background PCA null; novelty+diversity gates (gap=0.05, tau_bg=-0.12); birth novelty+affinity filters; coverage-aware residual seeding ranked by novelty Δ; k=1; affinity_rho=0.85; max_empty_passes=10; local_uncovered_diversity=True` |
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
Seed pool: energy detections + **coverage-aware residual** crops on **train** (widths 15–40),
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
| **build coverage** (learned only) | **0.3057** |
| motifs (total) | 33 |
| learned / background | 7 / 26 |
| placements | 614 |
| wall time | 1067.3s |
| **learned** motif ids | `[81, 69, 85, 76, 72, 123, 381]` |
| **background** motif ids | `[15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 5 | 578 | 0.2928 |
| 2 | 60 | 1 | 16 | 0.2999 |
| 3 | 60 | 0 | 0 | 0.0000 |
| 4 | 60 | 0 | 0 | 0.0000 |
| 5 | 60 | 0 | 0 | 0.0000 |
| 6 | 60 | 1 | 20 | 0.3057 |
| 7 | 60 | 0 | 0 | 0.0000 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 0 | 0 | 0.0000 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 0 | 0 | 0.0000 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 0 | 0 | 0.0000 |
| 14 | 60 | 0 | 0 | 0.0000 |
| 15 | 60 | 0 | 0 | 0.0000 |
| 16 | 60 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus3/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.12` vs same-width background, keep unexplained ≤ `τ=0.6`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.5258** | 1095 | 0.3211 | 0.3396 | 0.0000 | 0.0267 | 0.1245 |
| **test (pooled)** | **0.5434** | 1158 | 0.3384 | 0.3549 | 0.0000 | -0.0192 | 0.0835 |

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
| 81 | 38 | 45 | 0.3377 | 0.4156 | 0.5800 |
| 69 | 40 | 31 | 0.4473 | 0.5963 | 0.5354 |
| 85 | 36 | 38 | 0.2152 | 0.5635 | 0.6117 |
| 76 | 27 | 830 | 0.0000 | -0.0172 | 0.0950 |
| 72 | 31 | 86 | 0.0346 | 0.3063 | 0.1130 |
| 123 | 26 | 27 | 0.2674 | 0.5115 | 0.5121 |
| 381 | 17 | 38 | 0.2817 | 0.4747 | 0.4846 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 15 | 0.1853 | 0.2376 | 0.3820 |
| 69 | 40 | 16 | 0.1106 | 0.4348 | 0.3283 |
| 85 | 36 | 23 | 0.0000 | 0.3857 | 0.3632 |
| 76 | 27 | 1013 | 0.0000 | -0.0256 | 0.0763 |
| 72 | 31 | 57 | 0.0521 | 0.2846 | 0.1140 |
| 123 | 26 | 4 | 0.1205 | 0.3116 | 0.1783 |
| 381 | 17 | 30 | 0.1113 | 0.3059 | 0.2632 |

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

#### Atom 123

![atom 123](plots/per_atom/mean_123_0_500Hz.png)

#### Atom 381

![atom 381](plots/per_atom/mean_381_0_500Hz.png)

