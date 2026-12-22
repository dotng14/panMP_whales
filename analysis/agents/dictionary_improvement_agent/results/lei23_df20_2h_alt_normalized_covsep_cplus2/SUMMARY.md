# Dictionary **covsep** — 4×1h alt + τ_bg=-0.12 / gap=0.05 / k=1 / birth filters, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

C+2 goal: beat sweep C on train cov / n_learned; keep train median diversity gap ≥ 0.05.
Knobs: C’s `n_min=3` / `tau_bg=-0.12` / stride=4 / empty=10, but `tau=0.6` and
`local_uncovered_diversity='on_empty'` (only after a failed outer pass).

## Comparison vs recent runs

| Run | Build cov | Train / test cov | n_learned | Notes |
| --- | ---: | --- | ---: | --- |
| sweep C | 0.38 | 0.54 / 0.55 | 15 | prior best cov |
| C+ always-on local | 0.32 | 0.38 / 0.31 | 13 | regression |
| **This run (C+2)** | **0.4073** | **0.3655 / 0.2684** | 30 | more motifs / build cov; **eval cov regressed** vs C |


## Quality (learned placements)

| split | median novelty Δ | median diversity gap |
| --- | ---: | ---: |
| train | 0.2716 | 0.1153 |
| test | 0.1679 | 0.0930 |

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-17 05:03:11 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus2/build_and_score.py` |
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
| stop_reason | `max_learned` |
| **build coverage** (learned only) | **0.4073** |
| motifs (total) | 61 |
| learned / background | 30 / 31 |
| placements | 1043 |
| wall time | 2639.3s |
| **learned** motif ids | `[81, 69, 72, 250, 261, 244, 315, 316, 436, 407, 443, 440, 441, 415, 548, 557, 558, 555, 683, 672, 664, 636, 792, 803, 899, 963, 1044, 1088, 1219, 1201]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` (family; summary shows longest only: `[40]`) |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45 | 5 | 578 | 0.2928 |
| 2 | 60 | 0 | 0 | 0.0000 |
| 3 | 60 | 0 | 0 | 0.0000 |
| 4 | 60 | 3 | 123 | 0.3305 |
| 5 | 60 | 2 | 75 | 0.3475 |
| 6 | 60 | 0 | 0 | 0.0000 |
| 7 | 60 | 6 | 183 | 0.2091 |
| 8 | 60 | 0 | 0 | 0.0000 |
| 9 | 60 | 4 | 293 | 0.3072 |
| 10 | 60 | 0 | 0 | 0.0000 |
| 11 | 60 | 4 | 122 | 0.3610 |
| 12 | 60 | 0 | 0 | 0.0000 |
| 13 | 60 | 2 | 13 | 0.3643 |
| 14 | 60 | 0 | 0 | 0.0000 |
| 15 | 60 | 1 | 20 | 0.3681 |
| 16 | 60 | 1 | 13 | 0.3703 |
| 17 | 60 | 1 | 4 | 0.3724 |
| 18 | 60 | 1 | 11 | 0.3743 |
| 19 | 60 | 0 | 0 | 0.0000 |
| 20 | 60 | 4 | 126 | 0.4073 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized_covsep_cplus2/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, diversity `gap=0.05` among learned /
novelty `tau_bg=-0.12` vs same-width background, keep unexplained ≤ `τ=0.6`.
Background is a same-width null model only and is **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap | median novelty Δ | median diversity gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.3655** | 1288 | 0.2650 | 0.2686 | 0.0673 | 0.2716 | 0.1153 |
| **test (pooled)** | **0.2684** | 1115 | 0.2939 | 0.3081 | 0.0408 | 0.1679 | 0.0930 |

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
| 81 | 38 | 22 | 0.1594 | 0.4620 | 0.1635 |
| 69 | 40 | 20 | 0.1340 | 0.6209 | 0.1348 |
| 72 | 31 | 44 | 0.0429 | 0.3698 | 0.1052 |
| 250 | 22 | 10 | 0.1063 | 0.6800 | 0.1775 |
| 261 | 22 | 37 | 0.0501 | 0.4091 | 0.1048 |
| 244 | 15 | 79 | 0.0557 | 0.2261 | 0.1004 |
| 315 | 36 | 4 | 0.2174 | 0.7230 | 0.2679 |
| 316 | 12 | 120 | 0.1367 | 0.2299 | 0.1792 |
| 436 | 11 | 50 | 0.0322 | 0.2848 | 0.1450 |
| 407 | 32 | 10 | 0.0868 | 0.6474 | 0.1118 |
| 443 | 11 | 180 | 0.0000 | -0.0414 | 0.0738 |
| 440 | 18 | 7 | 0.2316 | 0.7456 | 0.2316 |
| 441 | 14 | 37 | 0.1150 | 0.3718 | 0.1519 |
| 415 | 40 | 17 | 0.0290 | 0.3163 | 0.0817 |
| 548 | 17 | 33 | 0.0585 | 0.3840 | 0.1467 |
| 557 | 13 | 182 | 0.0247 | 0.1065 | 0.0860 |
| 558 | 22 | 35 | 0.0706 | 0.4639 | 0.1110 |
| 555 | 37 | 26 | 0.0656 | 0.5457 | 0.1106 |
| 683 | 18 | 14 | 0.1580 | 0.7054 | 0.2029 |
| 672 | 10 | 78 | 0.1217 | 0.4528 | 0.1804 |
| 664 | 38 | 17 | 0.0344 | 0.3106 | 0.0871 |
| 636 | 40 | 28 | 0.0734 | 0.3104 | 0.1091 |
| 792 | 11 | 6 | 0.2907 | 0.7326 | 0.3158 |
| 803 | 17 | 13 | 0.1543 | 0.4333 | 0.1974 |
| 899 | 11 | 23 | 0.1234 | 0.4311 | 0.1500 |
| 963 | 10 | 106 | 0.1000 | 0.2191 | 0.1576 |
| 1044 | 31 | 6 | 0.4328 | 0.7589 | 0.4328 |
| 1088 | 10 | 44 | 0.0984 | 0.2066 | 0.1795 |
| 1219 | 25 | 11 | 0.1987 | 0.7237 | 0.2448 |
| 1201 | 15 | 29 | 0.0831 | 0.4474 | 0.1455 |

### Test — background atom (longest / `W_max` only; runner-up only)

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 40 | 0 | — | — | — |

### Test — learned atoms

| atom | width | placements | median_gap | median_novelty_Δ | median_diversity_gap |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 81 | 38 | 7 | 0.0783 | 0.1888 | 0.0883 |
| 69 | 40 | 1 | 0.0500 | 0.4596 | 0.0542 |
| 72 | 31 | 39 | 0.0275 | 0.2208 | 0.0923 |
| 250 | 22 | 1 | 0.0154 | 0.6324 | 0.0627 |
| 261 | 22 | 33 | 0.0093 | 0.2694 | 0.1538 |
| 244 | 15 | 12 | 0.0801 | 0.2550 | 0.1236 |
| 315 | 36 | 0 | — | — | — |
| 316 | 12 | 118 | 0.0951 | 0.1996 | 0.1341 |
| 436 | 11 | 39 | 0.0521 | 0.2985 | 0.1450 |
| 407 | 32 | 0 | — | — | — |
| 443 | 11 | 249 | 0.0000 | -0.0158 | 0.0680 |
| 440 | 18 | 0 | — | — | — |
| 441 | 14 | 12 | 0.0833 | 0.2505 | 0.0923 |
| 415 | 40 | 7 | 0.0064 | 0.2434 | 0.0736 |
| 548 | 17 | 16 | 0.0168 | 0.4660 | 0.1450 |
| 557 | 13 | 214 | 0.0257 | 0.1087 | 0.0800 |
| 558 | 22 | 18 | 0.0514 | 0.4074 | 0.0902 |
| 555 | 37 | 6 | 0.0137 | 0.4698 | 0.0875 |
| 683 | 18 | 11 | 0.0656 | 0.7293 | 0.1203 |
| 672 | 10 | 84 | 0.0798 | 0.3665 | 0.1180 |
| 664 | 38 | 7 | 0.0025 | 0.2537 | 0.0684 |
| 636 | 40 | 17 | 0.0327 | 0.0799 | 0.0702 |
| 792 | 11 | 0 | — | — | — |
| 803 | 17 | 3 | 0.0865 | 0.2731 | 0.1545 |
| 899 | 11 | 7 | 0.1183 | 0.4946 | 0.1310 |
| 963 | 10 | 125 | 0.0907 | 0.1914 | 0.1596 |
| 1044 | 31 | 7 | 0.2354 | 0.4476 | 0.2354 |
| 1088 | 10 | 61 | 0.0593 | 0.2043 | 0.1166 |
| 1219 | 25 | 4 | 0.0537 | 0.6537 | 0.0874 |
| 1201 | 15 | 17 | 0.0172 | 0.3010 | 0.0796 |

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

#### Atom 72

![atom 72](plots/per_atom/mean_072_0_500Hz.png)

#### Atom 250

![atom 250](plots/per_atom/mean_250_0_500Hz.png)

#### Atom 261

![atom 261](plots/per_atom/mean_261_0_500Hz.png)

#### Atom 244

![atom 244](plots/per_atom/mean_244_0_500Hz.png)

#### Atom 315

![atom 315](plots/per_atom/mean_315_0_500Hz.png)

#### Atom 316

![atom 316](plots/per_atom/mean_316_0_500Hz.png)

#### Atom 436

![atom 436](plots/per_atom/mean_436_0_500Hz.png)

#### Atom 407

![atom 407](plots/per_atom/mean_407_0_500Hz.png)

#### Atom 443

![atom 443](plots/per_atom/mean_443_0_500Hz.png)

#### Atom 440

![atom 440](plots/per_atom/mean_440_0_500Hz.png)

#### Atom 441

![atom 441](plots/per_atom/mean_441_0_500Hz.png)

#### Atom 415

![atom 415](plots/per_atom/mean_415_0_500Hz.png)

#### Atom 548

![atom 548](plots/per_atom/mean_548_0_500Hz.png)

#### Atom 557

![atom 557](plots/per_atom/mean_557_0_500Hz.png)

#### Atom 558

![atom 558](plots/per_atom/mean_558_0_500Hz.png)

#### Atom 555

![atom 555](plots/per_atom/mean_555_0_500Hz.png)

#### Atom 683

![atom 683](plots/per_atom/mean_683_0_500Hz.png)

#### Atom 672

![atom 672](plots/per_atom/mean_672_0_500Hz.png)

#### Atom 664

![atom 664](plots/per_atom/mean_664_0_500Hz.png)

#### Atom 636

![atom 636](plots/per_atom/mean_636_0_500Hz.png)

#### Atom 792

![atom 792](plots/per_atom/mean_792_0_500Hz.png)

#### Atom 803

![atom 803](plots/per_atom/mean_803_0_500Hz.png)

#### Atom 899

![atom 899](plots/per_atom/mean_899_0_500Hz.png)

#### Atom 963

![atom 963](plots/per_atom/mean_963_0_500Hz.png)

#### Atom 1044

![atom 1044](plots/per_atom/mean_1044_0_500Hz.png)

#### Atom 1088

![atom 1088](plots/per_atom/mean_1088_0_500Hz.png)

#### Atom 1219

![atom 1219](plots/per_atom/mean_1219_0_500Hz.png)

#### Atom 1201

![atom 1201](plots/per_atom/mean_1201_0_500Hz.png)

