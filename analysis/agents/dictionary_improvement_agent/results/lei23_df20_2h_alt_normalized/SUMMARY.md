# Dictionary **D0** — 4×1h alternating train/test + GAP=0.01, **30 learned atoms** (no Lei2/Lei3)

Layout is **train → test → train → test**, each block **3600s (1 hour)**.
Blocks sit entirely before Lei2/Lei3 times and those segments are **not** used.

## Code version

| field | value |
| --- | --- |
| produced_utc | `2026-12-16 19:27:18 UTC` |
| driver | `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized/build_and_score.py` |
| learner | `analysis/dictionary_learning_limited_overlap/learn.py → learn_limited_overlap` |
| algorithm_doc | `analysis/dictionary_learning_limited_overlap/ALGORITHM.md` |
| features | `sliding-window W_max background (truncate to shorter W); background runner-up only; GAP pursuit; energy top-K seeds` |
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
Seed pool: energy top-40 crops on **train** windows only (widths 10–40).
Background: sliding-window model at `W_max=40` (stride `10`, cap `50000`), truncated to shorter widths; **runner-up only** (never marked).

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` / `runner_shift` | **0.01** / 3 |
| `k` / `tau` / `n_components` | 1 / 0.6 / 5 |
| `m` | 30 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 30 |
| `max_outer` | 80 |
| `min_coverage` | 0.95 |
| `bg_stride` / `bg_max_patches` | 10 / 50000 |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** (learned only) | **0.1040** |
| motifs (total) | 37 |
| learned / background | 6 / 31 |
| placements | 165 |
| wall time | 155.3s |
| **learned** motif ids | `[42, 61, 62, 66, 70, 99]` |
| **background** motif ids | `[10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 30 | 5 | 152 | 0.0956 |
| 2 | 30 | 1 | 13 | 0.1040 |
| 3 | 30 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized/dictionary`

## Evaluate (pooled train vs pooled test)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, `gap=0.01`, keep unexplained ≤ `τ=0.6`.
Background atoms compete as GAP runner-ups only and are **not** marked on the spectrogram.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.1882** | 304 | 0.3125 | 0.3304 | 0.2067 |
| **test (pooled)** | **0.1352** | 222 | 0.4079 | 0.4016 | 0.1255 |

Gap = winner explained fraction − best nearby other atom (shift ±3).

See **[GAP_VIOLATION_STATS.md](GAP_VIOLATION_STATS.md)** for counts of min-gap failures
classified by whether the blocking runner-up was a **background** atom or a **learned** atom.

### Learned atoms — coverage vs median gap

Coverage per learned atom = `(placements × width) / n_bins_total` (background atoms excluded).

![train learned coverage and median gap](plots/train_learned_coverage_gap.png)

![test learned coverage and median gap](plots/test_learned_coverage_gap.png)

### Train — background atoms (runner-up only; placements always 0)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 10 | 10 | 0 | — |
| 11 | 11 | 0 | — |
| 12 | 12 | 0 | — |
| 13 | 13 | 0 | — |
| 14 | 14 | 0 | — |
| 15 | 15 | 0 | — |
| 16 | 16 | 0 | — |
| 17 | 17 | 0 | — |
| 18 | 18 | 0 | — |
| 19 | 19 | 0 | — |
| 20 | 20 | 0 | — |
| 21 | 21 | 0 | — |
| 22 | 22 | 0 | — |
| 23 | 23 | 0 | — |
| 24 | 24 | 0 | — |
| 25 | 25 | 0 | — |
| 26 | 26 | 0 | — |
| 27 | 27 | 0 | — |
| 28 | 28 | 0 | — |
| 29 | 29 | 0 | — |
| 30 | 30 | 0 | — |
| 31 | 31 | 0 | — |
| 32 | 32 | 0 | — |
| 33 | 33 | 0 | — |
| 34 | 34 | 0 | — |
| 35 | 35 | 0 | — |
| 36 | 36 | 0 | — |
| 37 | 37 | 0 | — |
| 38 | 38 | 0 | — |
| 39 | 39 | 0 | — |
| 40 | 40 | 0 | — |

### Train — learned atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 42 | 37 | 27 | 0.3890 |
| 61 | 31 | 79 | 0.1456 |
| 62 | 39 | 38 | 0.1754 |
| 66 | 39 | 49 | 0.2580 |
| 70 | 37 | 56 | 0.1920 |
| 99 | 38 | 55 | 0.1220 |

### Test — background atoms (runner-up only; placements always 0)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 10 | 10 | 0 | — |
| 11 | 11 | 0 | — |
| 12 | 12 | 0 | — |
| 13 | 13 | 0 | — |
| 14 | 14 | 0 | — |
| 15 | 15 | 0 | — |
| 16 | 16 | 0 | — |
| 17 | 17 | 0 | — |
| 18 | 18 | 0 | — |
| 19 | 19 | 0 | — |
| 20 | 20 | 0 | — |
| 21 | 21 | 0 | — |
| 22 | 22 | 0 | — |
| 23 | 23 | 0 | — |
| 24 | 24 | 0 | — |
| 25 | 25 | 0 | — |
| 26 | 26 | 0 | — |
| 27 | 27 | 0 | — |
| 28 | 28 | 0 | — |
| 29 | 29 | 0 | — |
| 30 | 30 | 0 | — |
| 31 | 31 | 0 | — |
| 32 | 32 | 0 | — |
| 33 | 33 | 0 | — |
| 34 | 34 | 0 | — |
| 35 | 35 | 0 | — |
| 36 | 36 | 0 | — |
| 37 | 37 | 0 | — |
| 38 | 38 | 0 | — |
| 39 | 39 | 0 | — |
| 40 | 40 | 0 | — |

### Test — learned atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 42 | 37 | 20 | 0.2073 |
| 61 | 31 | 71 | 0.1351 |
| 62 | 39 | 15 | 0.0454 |
| 66 | 39 | 17 | 0.1850 |
| 70 | 37 | 45 | 0.1019 |
| 99 | 38 | 54 | 0.1404 |

## Atom spectrograms (means)

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Background (sliding-window truncate) atoms

#### Atom 10

![atom 10](plots/per_atom/mean_010_0_500Hz.png)

#### Atom 11

![atom 11](plots/per_atom/mean_011_0_500Hz.png)

#### Atom 12

![atom 12](plots/per_atom/mean_012_0_500Hz.png)

#### Atom 13

![atom 13](plots/per_atom/mean_013_0_500Hz.png)

#### Atom 14

![atom 14](plots/per_atom/mean_014_0_500Hz.png)

#### Atom 15

![atom 15](plots/per_atom/mean_015_0_500Hz.png)

#### Atom 16

![atom 16](plots/per_atom/mean_016_0_500Hz.png)

#### Atom 17

![atom 17](plots/per_atom/mean_017_0_500Hz.png)

#### Atom 18

![atom 18](plots/per_atom/mean_018_0_500Hz.png)

#### Atom 19

![atom 19](plots/per_atom/mean_019_0_500Hz.png)

#### Atom 20

![atom 20](plots/per_atom/mean_020_0_500Hz.png)

#### Atom 21

![atom 21](plots/per_atom/mean_021_0_500Hz.png)

#### Atom 22

![atom 22](plots/per_atom/mean_022_0_500Hz.png)

#### Atom 23

![atom 23](plots/per_atom/mean_023_0_500Hz.png)

#### Atom 24

![atom 24](plots/per_atom/mean_024_0_500Hz.png)

#### Atom 25

![atom 25](plots/per_atom/mean_025_0_500Hz.png)

#### Atom 26

![atom 26](plots/per_atom/mean_026_0_500Hz.png)

#### Atom 27

![atom 27](plots/per_atom/mean_027_0_500Hz.png)

#### Atom 28

![atom 28](plots/per_atom/mean_028_0_500Hz.png)

#### Atom 29

![atom 29](plots/per_atom/mean_029_0_500Hz.png)

#### Atom 30

![atom 30](plots/per_atom/mean_030_0_500Hz.png)

#### Atom 31

![atom 31](plots/per_atom/mean_031_0_500Hz.png)

#### Atom 32

![atom 32](plots/per_atom/mean_032_0_500Hz.png)

#### Atom 33

![atom 33](plots/per_atom/mean_033_0_500Hz.png)

#### Atom 34

![atom 34](plots/per_atom/mean_034_0_500Hz.png)

#### Atom 35

![atom 35](plots/per_atom/mean_035_0_500Hz.png)

#### Atom 36

![atom 36](plots/per_atom/mean_036_0_500Hz.png)

#### Atom 37

![atom 37](plots/per_atom/mean_037_0_500Hz.png)

#### Atom 38

![atom 38](plots/per_atom/mean_038_0_500Hz.png)

#### Atom 39

![atom 39](plots/per_atom/mean_039_0_500Hz.png)

#### Atom 40

![atom 40](plots/per_atom/mean_040_0_500Hz.png)


### Learned atoms

#### Atom 42

![atom 42](plots/per_atom/mean_042_0_500Hz.png)

#### Atom 61

![atom 61](plots/per_atom/mean_061_0_500Hz.png)

#### Atom 62

![atom 62](plots/per_atom/mean_062_0_500Hz.png)

#### Atom 66

![atom 66](plots/per_atom/mean_066_0_500Hz.png)

#### Atom 70

![atom 70](plots/per_atom/mean_070_0_500Hz.png)

#### Atom 99

![atom 99](plots/per_atom/mean_099_0_500Hz.png)

