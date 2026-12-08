# Dictionary **D1** — from D0 (gap≥0.03), refine×3 (df20 whitened, normalized)

**Name: D1**

Derived from **D0** (`lei23_df20_2h_alt_normalized`) by removing atoms whose **train median gap < 0.03**,
then running **3** pursue → rebuild → τ-filter refine rounds on the same alternating
2-hour train blocks.

Dropped from D0: `[2, 17, 54, 90, 118, 123]`  
Kept from D0 (before refine): `[0, 1, 4, 7, 9, 10, 11, 12, 13, 15, 16, 20, 21, 24, 25, 26, 27, 28, 29, 31, 33, 34, 35, 37, 38, 39, 40, 41, 45, 47, 48, 56, 59, 61, 62, 65, 68, 72, 79, 82, 83, 89, 96, 114]`

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows | contains |
| --- | --- | --- | --- | ---: | --- |
| train | 49950–57150 | 2023-04-26 19:41:15 | 2023-04-26 21:41:15 | 96 | — |
| test | 57150–64350 | 2023-04-26 21:41:15 | 2023-04-26 23:41:15 | 96 | — |
| train | 64350–71550 | 2023-04-26 23:41:15 | 2023-04-27 01:41:15 | 96 | Lei2 |
| test | 71550–78750 | 2023-04-27 01:41:15 | 2023-04-27 03:41:15 | 96 | Lei3 |

Lei2 starts at 69750s; Lei3 at 72000s.

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`  
Whitening: `spectro.window_spectrogram` (736 rows).

## Build (filter + refine on pooled train, 192 windows)

| field | value |
| --- | --- |
| parent | D0 |
| filter | drop train median_gap < 0.03 |
| method | heap pursuit + `_rebuild` / `_rescore` / `_apply_tau` |
| `normalize_patches` | **True** |
| `k` / `tau` / `n_components` | 1 / 0.4 / 5 |
| `n_min` | 10 |
| refine rounds | 3 |
| **train coverage (after refine)** | **0.6875** |
| motifs | 42 |
| placements | 3948 |
| wall time | 121.3s |
| motif ids | `[0, 1, 4, 7, 9, 10, 11, 12, 13, 15, 16, 20, 21, 24, 25, 26, 27, 28, 29, 31, 33, 34, 35, 37, 38, 40, 41, 45, 48, 56, 59, 61, 62, 65, 68, 72, 79, 82, 83, 89, 96, 114]` |

| refine | motifs | placements | coverage |
| ---: | ---: | ---: | ---: |
| 1 | 43 | 3229 | 0.7268 |
| 2 | 42 | 3905 | 0.6861 |
| 3 | 42 | 3948 | 0.6875 |

Dictionary **D1**: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/D1_lei23_df20_2h_alt_normalized/dictionary`

## Evaluate (whitened df20, normalize=True, τ=0.4)

Gap = winner explained fraction − best nearby other atom (shift ±3).

| split | coverage | placements | median unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.6864** | 3967 | 0.2360 | 0.0119 |
| **test (pooled)** | **0.6241** | 4356 | 0.2447 | 0.0038 |
| test1 @ 57150s | 0.6157 | 2121 | 0.2606 | 0.0051 |
| test2 @ 71550s | 0.6325 | 2235 | 0.2309 | 0.0029 |

### Train coverage vs median gap (per atom, sorted by coverage)

Coverage per atom = `(placements × width) / n_bins_total` on the pooled train split.

![train per-atom coverage and median gap](plots/train_per_atom_coverage_gap.png)

### Per-motif — test (pooled)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 1 | 0.6519 |
| 1 | 27 | 2 | 0.0312 |
| 4 | 40 | 1 | 0.0155 |
| 7 | 34 | 11 | 0.0618 |
| 9 | 29 | 28 | 0.0996 |
| 10 | 38 | 13 | 0.0987 |
| 11 | 33 | 2 | 0.0198 |
| 12 | 27 | 55 | 0.1612 |
| 13 | 31 | 119 | 0.1682 |
| 15 | 38 | 1 | 0.4112 |
| 16 | 33 | 3 | 0.0698 |
| 20 | 38 | 0 | — |
| 21 | 32 | 1 | 0.1841 |
| 24 | 37 | 0 | — |
| 25 | 33 | 1 | 0.0168 |
| 26 | 31 | 5 | 0.0432 |
| 27 | 36 | 0 | — |
| 28 | 32 | 5 | 0.1603 |
| 29 | 39 | 14 | 0.0382 |
| 31 | 28 | 56 | 0.3245 |
| 33 | 35 | 0 | — |
| 34 | 32 | 0 | — |
| 35 | 40 | 0 | — |
| 37 | 34 | 0 | — |
| 38 | 37 | 0 | — |
| 40 | 32 | 2 | 0.2312 |
| 41 | 34 | 0 | — |
| 45 | 31 | 0 | — |
| 48 | 32 | 0 | — |
| 56 | 18 | 17 | 0.0947 |
| 59 | 29 | 20 | 0.2215 |
| 61 | 32 | 0 | — |
| 62 | 35 | 0 | — |
| 65 | 38 | 0 | — |
| 68 | 34 | 0 | — |
| 72 | 17 | 30 | 0.0519 |
| 79 | 15 | 1868 | 0.0039 |
| 82 | 22 | 18 | 0.0173 |
| 83 | 32 | 0 | — |
| 89 | 23 | 14 | 0.0024 |
| 96 | 16 | 2069 | 0.0029 |
| 114 | 31 | 0 | — |

### Per-motif — train (pooled)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 13 | 0.5337 |
| 1 | 27 | 21 | 0.0979 |
| 4 | 40 | 15 | 0.2811 |
| 7 | 34 | 31 | 0.1373 |
| 9 | 29 | 35 | 0.1827 |
| 10 | 38 | 37 | 0.1072 |
| 11 | 33 | 53 | 0.0237 |
| 12 | 27 | 104 | 0.1660 |
| 13 | 31 | 159 | 0.2103 |
| 15 | 38 | 31 | 0.2014 |
| 16 | 33 | 22 | 0.2653 |
| 20 | 38 | 14 | 0.1591 |
| 21 | 32 | 20 | 0.3285 |
| 24 | 37 | 10 | 0.2397 |
| 25 | 33 | 40 | 0.2098 |
| 26 | 31 | 22 | 0.1415 |
| 27 | 36 | 12 | 0.3680 |
| 28 | 32 | 19 | 0.3159 |
| 29 | 39 | 37 | 0.1535 |
| 31 | 28 | 143 | 0.3216 |
| 33 | 35 | 14 | 0.2744 |
| 34 | 32 | 10 | 0.2927 |
| 35 | 40 | 19 | 0.1669 |
| 37 | 34 | 19 | 0.2725 |
| 38 | 37 | 17 | 0.2331 |
| 40 | 32 | 20 | 0.2462 |
| 41 | 34 | 13 | 0.4935 |
| 45 | 31 | 10 | 0.3629 |
| 48 | 32 | 10 | 0.6857 |
| 56 | 18 | 29 | 0.1773 |
| 59 | 29 | 41 | 0.2633 |
| 61 | 32 | 15 | 0.4324 |
| 62 | 35 | 11 | 0.4169 |
| 65 | 38 | 10 | 0.3459 |
| 68 | 34 | 16 | 0.1840 |
| 72 | 17 | 24 | 0.1478 |
| 79 | 15 | 1046 | 0.0046 |
| 82 | 22 | 50 | 0.1346 |
| 83 | 32 | 11 | 0.3166 |
| 89 | 23 | 20 | 0.1642 |
| 96 | 16 | 1712 | 0.0043 |
| 114 | 31 | 12 | 0.2814 |

### Per-motif — test1

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 0 | — |
| 1 | 27 | 1 | 0.0180 |
| 4 | 40 | 1 | 0.0155 |
| 7 | 34 | 10 | 0.0612 |
| 9 | 29 | 10 | 0.1116 |
| 10 | 38 | 10 | 0.1027 |
| 11 | 33 | 0 | — |
| 12 | 27 | 30 | 0.1859 |
| 13 | 31 | 69 | 0.1881 |
| 15 | 38 | 1 | 0.4112 |
| 16 | 33 | 3 | 0.0698 |
| 20 | 38 | 0 | — |
| 21 | 32 | 1 | 0.1841 |
| 24 | 37 | 0 | — |
| 25 | 33 | 1 | 0.0168 |
| 26 | 31 | 1 | 0.0236 |
| 27 | 36 | 0 | — |
| 28 | 32 | 4 | 0.1625 |
| 29 | 39 | 3 | 0.1310 |
| 31 | 28 | 43 | 0.3452 |
| 33 | 35 | 0 | — |
| 34 | 32 | 0 | — |
| 35 | 40 | 0 | — |
| 37 | 34 | 0 | — |
| 38 | 37 | 0 | — |
| 40 | 32 | 2 | 0.2312 |
| 41 | 34 | 0 | — |
| 45 | 31 | 0 | — |
| 48 | 32 | 0 | — |
| 56 | 18 | 9 | 0.0215 |
| 59 | 29 | 11 | 0.2498 |
| 61 | 32 | 0 | — |
| 62 | 35 | 0 | — |
| 65 | 38 | 0 | — |
| 68 | 34 | 0 | — |
| 72 | 17 | 11 | 0.0479 |
| 79 | 15 | 962 | 0.0051 |
| 82 | 22 | 10 | 0.0227 |
| 83 | 32 | 0 | — |
| 89 | 23 | 8 | 0.0014 |
| 96 | 16 | 920 | 0.0036 |
| 114 | 31 | 0 | — |

### Per-motif — test2

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 1 | 0.6519 |
| 1 | 27 | 1 | 0.0445 |
| 4 | 40 | 0 | — |
| 7 | 34 | 1 | 0.2567 |
| 9 | 29 | 18 | 0.0737 |
| 10 | 38 | 3 | 0.0566 |
| 11 | 33 | 2 | 0.0198 |
| 12 | 27 | 25 | 0.1445 |
| 13 | 31 | 50 | 0.1204 |
| 15 | 38 | 0 | — |
| 16 | 33 | 0 | — |
| 20 | 38 | 0 | — |
| 21 | 32 | 0 | — |
| 24 | 37 | 0 | — |
| 25 | 33 | 0 | — |
| 26 | 31 | 4 | 0.0593 |
| 27 | 36 | 0 | — |
| 28 | 32 | 1 | 0.0078 |
| 29 | 39 | 11 | 0.0337 |
| 31 | 28 | 13 | 0.2789 |
| 33 | 35 | 0 | — |
| 34 | 32 | 0 | — |
| 35 | 40 | 0 | — |
| 37 | 34 | 0 | — |
| 38 | 37 | 0 | — |
| 40 | 32 | 0 | — |
| 41 | 34 | 0 | — |
| 45 | 31 | 0 | — |
| 48 | 32 | 0 | — |
| 56 | 18 | 8 | 0.1705 |
| 59 | 29 | 9 | 0.2015 |
| 61 | 32 | 0 | — |
| 62 | 35 | 0 | — |
| 65 | 38 | 0 | — |
| 68 | 34 | 0 | — |
| 72 | 17 | 19 | 0.0549 |
| 79 | 15 | 906 | 0.0026 |
| 82 | 22 | 8 | 0.0137 |
| 83 | 32 | 0 | — |
| 89 | 23 | 6 | 0.0184 |
| 96 | 16 | 1149 | 0.0025 |
| 114 | 31 | 0 | — |

## Atom spectrograms (means, 0–5000 Hz)

![all means full](plots/all_means_full.png)

![all means 0–5000 Hz](plots/all_means_0_5000Hz.png)

## Per-atom means (0–5000 Hz), sorted by train coverage

Figure title: coverage %, median gap, most common runner-up and its share of placements.

![atom 96](plots/per_atom/mean_096_0_5000Hz.png)

![atom 79](plots/per_atom/mean_079_0_5000Hz.png)

![atom 13](plots/per_atom/mean_013_0_5000Hz.png)

![atom 31](plots/per_atom/mean_031_0_5000Hz.png)

![atom 12](plots/per_atom/mean_012_0_5000Hz.png)

![atom 11](plots/per_atom/mean_011_0_5000Hz.png)

![atom 29](plots/per_atom/mean_029_0_5000Hz.png)

![atom 10](plots/per_atom/mean_010_0_5000Hz.png)

![atom 25](plots/per_atom/mean_025_0_5000Hz.png)

![atom 59](plots/per_atom/mean_059_0_5000Hz.png)

![atom 15](plots/per_atom/mean_015_0_5000Hz.png)

![atom 82](plots/per_atom/mean_082_0_5000Hz.png)

![atom 7](plots/per_atom/mean_007_0_5000Hz.png)

![atom 9](plots/per_atom/mean_009_0_5000Hz.png)

![atom 35](plots/per_atom/mean_035_0_5000Hz.png)

![atom 16](plots/per_atom/mean_016_0_5000Hz.png)

![atom 26](plots/per_atom/mean_026_0_5000Hz.png)

![atom 37](plots/per_atom/mean_037_0_5000Hz.png)

![atom 21](plots/per_atom/mean_021_0_5000Hz.png)

![atom 40](plots/per_atom/mean_040_0_5000Hz.png)

![atom 38](plots/per_atom/mean_038_0_5000Hz.png)

![atom 28](plots/per_atom/mean_028_0_5000Hz.png)

![atom 4](plots/per_atom/mean_004_0_5000Hz.png)

![atom 1](plots/per_atom/mean_001_0_5000Hz.png)

![atom 68](plots/per_atom/mean_068_0_5000Hz.png)

![atom 20](plots/per_atom/mean_020_0_5000Hz.png)

![atom 56](plots/per_atom/mean_056_0_5000Hz.png)

![atom 33](plots/per_atom/mean_033_0_5000Hz.png)

![atom 61](plots/per_atom/mean_061_0_5000Hz.png)

![atom 89](plots/per_atom/mean_089_0_5000Hz.png)

![atom 41](plots/per_atom/mean_041_0_5000Hz.png)

![atom 27](plots/per_atom/mean_027_0_5000Hz.png)

![atom 72](plots/per_atom/mean_072_0_5000Hz.png)

![atom 62](plots/per_atom/mean_062_0_5000Hz.png)

![atom 65](plots/per_atom/mean_065_0_5000Hz.png)

![atom 114](plots/per_atom/mean_114_0_5000Hz.png)

![atom 24](plots/per_atom/mean_024_0_5000Hz.png)

![atom 0](plots/per_atom/mean_000_0_5000Hz.png)

![atom 83](plots/per_atom/mean_083_0_5000Hz.png)

![atom 34](plots/per_atom/mean_034_0_5000Hz.png)

![atom 48](plots/per_atom/mean_048_0_5000Hz.png)

![atom 45](plots/per_atom/mean_045_0_5000Hz.png)

