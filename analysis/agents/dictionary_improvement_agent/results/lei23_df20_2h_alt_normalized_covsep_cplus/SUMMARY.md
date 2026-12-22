# Dictionary **covsep** — 4×1h alt + τ_bg=-0.12 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

C+ goal: beat sweep C on train cov / n_learned while keeping train median diversity gap ≥ 0.05
(`gap=0.05` fixed; local uncovered diversity on).

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| sweep C (`tau_bg=-0.12`) | 0.38 | 0.54 / 0.55 | 15 | best prior cov; gap ok |
| **This run (C+ always-on local div)** | **0.3227** | **0.3759 / 0.3069** | 13 | **regression** vs C — always-on local diversity hurt |


## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.1485 | 0.1218 |
| test | 0.0912 | 0.0947 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 03:22:42 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus/build_and_score.py` |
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
| **build coverage** (learned only) | **0.3227** |
| motifs (total) | 44 |
| learned / background | 13 / 31 |
| placements | 853 |
| wall time | 1584.9s |
| **learned** motif ids | `[81, 69, 85, 72, 130, 201, 183, 180, 171, 226, 305, 284, 363]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 5 | 620 | 0.3123 |
| 2 | 60 | 1 | 240 | 0.1731 |
| 3 | 60 | 4 | 302 | 0.2637 |
| 4 | 60 | 1 | 16 | 0.2719 |
| 5 | 60 | 2 | 77 | 0.3188 |
| 6 | 60 | 1 | 6 | 0.3227 |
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

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.12` vs same-width background, keep unexplained ≤ `τ=0.7`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.3759** | 1212 | 0.3127 | 0.3311 | 0.0520 | 0.1485 | 0.1218 |
| **test (pooled)** | **0.3069** | 1126 | 0.3326 | 0.3540 | 0.0133 | 0.0912 | 0.0947 |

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
| 81 | 38 | 22 | 0.1975 | 0.4858 | 0.2014 |
| 69 | 40 | 28 | 0.1628 | 0.6162 | 0.3209 |
| 85 | 36 | 20 | 0.0552 | 0.6029 | 0.2171 |
| 72 | 31 | 78 | 0.0096 | 0.2184 | 0.0847 |
| 130 | 12 | 563 | 0.0137 | 0.0666 | 0.0941 |
| 201 | 39 | 7 | 0.4077 | 0.8022 | 0.4193 |
| 183 | 13 | 342 | 0.0839 | 0.1866 | 0.1624 |
| 180 | 40 | 12 | 0.3494 | 0.6701 | 0.4327 |
| 171 | 40 | 32 | 0.1080 | 0.3795 | 0.2552 |
| 226 | 30 | 31 | 0.1544 | 0.2686 | 0.1630 |
| 305 | 23 | 20 | 0.0388 | 0.5095 | 0.1229 |
| 284 | 40 | 47 | 0.0092 | 0.2411 | 0.1647 |
| 363 | 38 | 10 | 0.2862 | 0.7421 | 0.2906 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 5 | 0.0772 | 0.2230 | 0.0840 |
| 69 | 40 | 3 | 0.0500 | 0.4596 | 0.1402 |
| 85 | 36 | 5 | 0.0000 | 0.4581 | 0.0906 |
| 72 | 31 | 62 | 0.0043 | 0.1707 | 0.0889 |
| 130 | 12 | 606 | 0.0000 | 0.0378 | 0.0718 |
| 201 | 39 | 0 | — | — | — |
| 183 | 13 | 339 | 0.0813 | 0.2005 | 0.1695 |
| 180 | 40 | 0 | — | — | — |
| 171 | 40 | 12 | 0.0649 | 0.2464 | 0.1536 |
| 226 | 30 | 34 | 0.0899 | 0.1587 | 0.1146 |
| 305 | 23 | 2 | 0.0136 | 0.2794 | 0.0898 |
| 284 | 40 | 50 | 0.0000 | 0.1363 | 0.1280 |
| 363 | 38 | 8 | 0.0221 | 0.4536 | 0.1255 |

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

#### Atom 72

![atom 72](plots/per_atom/mean_072_0_500Hz.png)

#### Atom 130

![atom 130](plots/per_atom/mean_130_0_500Hz.png)

#### Atom 201

![atom 201](plots/per_atom/mean_201_0_500Hz.png)

#### Atom 183

![atom 183](plots/per_atom/mean_183_0_500Hz.png)

#### Atom 180

![atom 180](plots/per_atom/mean_180_0_500Hz.png)

#### Atom 171

![atom 171](plots/per_atom/mean_171_0_500Hz.png)

#### Atom 226

![atom 226](plots/per_atom/mean_226_0_500Hz.png)

#### Atom 305

![atom 305](plots/per_atom/mean_305_0_500Hz.png)

#### Atom 284

![atom 284](plots/per_atom/mean_284_0_500Hz.png)

#### Atom 363

![atom 363](plots/per_atom/mean_363_0_500Hz.png)

