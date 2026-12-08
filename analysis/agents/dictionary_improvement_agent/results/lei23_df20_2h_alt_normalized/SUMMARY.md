# Dictionary **D0** — alternating 2h train/test around Lei2–Lei3 (df20 whitened, normalized)

**Name: D0**

Same limited-overlap recipe as the Lei3/Lei2 df20 run, but with **four alternating
2-hour blocks**: train → test → train → test, placed at the end of
`SOCAL_H_76_230426_054845_df20` so they surround the Lei2/Lei3 time range
(file ends at 78750s).

## Block layout

| role | `start_sec`–end | UTC start | UTC end | windows | contains |
| --- | --- | --- | --- | ---: | --- |
| train | 49950–57150 | 2023-04-26 19:41:15 | 2023-04-26 21:41:15 | 96 | — |
| test | 57150–64350 | 2023-04-26 21:41:15 | 2023-04-26 23:41:15 | 96 | — |
| train | 64350–71550 | 2023-04-26 23:41:15 | 2023-04-27 01:41:15 | 96 | Lei2 |
| test | 71550–78750 | 2023-04-27 01:41:15 | 2023-04-27 03:41:15 | 96 | Lei3 |

Lei2 starts at 69750s; Lei3 at 72000s.

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`  
Whitening: `spectro.window_spectrogram` (736 rows). Seed pool: energy top-40 crops.

## Train (both train blocks pooled, 192 windows)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `k` / `tau` / `n_components` | 1 / 0.4 / 5 |
| `m` | 32 |
| `refine_iters` | 2 |
| `min_coverage` | 0.95 |
| seed | 0 |
| stop_reason | `no_survivors` |
| **train coverage** | **0.8082** |
| motifs | 50 |
| placements | 3420 |
| wall time | 1656.4s |
| motif ids | `[0, 1, 2, 4, 7, 9, 10, 11, 12, 13, 15, 16, 17, 20, 21, 24, 25, 26, 27, 28, 29, 31, 33, 34, 35, 37, 38, 39, 40, 41, 45, 47, 48, 54, 56, 59, 61, 62, 65, 68, 72, 79, 82, 83, 89, 90, 96, 114, 118, 123]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 32 | 22 | 2026 | 0.5972 |
| 2 | 32 | 16 | 582 | 0.7167 |
| 3 | 32 | 8 | 614 | 0.7873 |
| 4 | 32 | 4 | 198 | 0.8082 |
| 5 | 32 | 0 | 0 | 0.0000 |

Dictionary **D0**: `analysis/agents/dictionary_improvement_agent/results/lei23_df20_2h_alt_normalized/dictionary`

## Evaluate (whitened df20, normalize=True, τ=0.4)

Gap = winner explained fraction − best nearby other atom (shift ±3).

| split | coverage | placements | median unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: |
| **train (pooled)** | **0.6667** | 5656 | 0.2409 | 0.0043 |
| **test (pooled)** | **0.6419** | 6481 | 0.2440 | 0.0029 |
| test1 @ 57150s | 0.6248 | 3162 | 0.2563 | 0.0035 |
| test2 @ 71550s | 0.6591 | 3319 | 0.2333 | 0.0024 |

### Per-motif — test (pooled)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 0 | — |
| 1 | 27 | 0 | — |
| 2 | 37 | 1 | 0.0146 |
| 4 | 40 | 0 | — |
| 7 | 34 | 2 | 0.0261 |
| 9 | 29 | 8 | 0.0372 |
| 10 | 38 | 6 | 0.0206 |
| 11 | 33 | 0 | — |
| 12 | 27 | 40 | 0.1791 |
| 13 | 31 | 89 | 0.0820 |
| 15 | 38 | 1 | 0.3681 |
| 16 | 33 | 7 | 0.0605 |
| 17 | 38 | 1 | 0.0019 |
| 20 | 38 | 0 | — |
| 21 | 32 | 1 | 0.2282 |
| 24 | 37 | 0 | — |
| 25 | 33 | 3 | 0.0680 |
| 26 | 31 | 1 | 0.0459 |
| 27 | 36 | 0 | — |
| 28 | 32 | 4 | 0.1672 |
| 29 | 39 | 11 | 0.0350 |
| 31 | 28 | 32 | 0.1630 |
| 33 | 35 | 0 | — |
| 34 | 32 | 0 | — |
| 35 | 40 | 1 | 0.0042 |
| 37 | 34 | 0 | — |
| 38 | 37 | 0 | — |
| 39 | 36 | 0 | — |
| 40 | 32 | 0 | — |
| 41 | 34 | 0 | — |
| 45 | 31 | 0 | — |
| 47 | 38 | 0 | — |
| 48 | 32 | 0 | — |
| 54 | 18 | 210 | 0.0015 |
| 56 | 18 | 7 | 0.0385 |
| 59 | 29 | 1 | 0.2555 |
| 61 | 32 | 0 | — |
| 62 | 35 | 0 | — |
| 65 | 38 | 0 | — |
| 68 | 34 | 0 | — |
| 72 | 17 | 18 | 0.0478 |
| 79 | 15 | 55 | 0.0537 |
| 82 | 22 | 1 | 0.0947 |
| 83 | 32 | 0 | — |
| 89 | 23 | 0 | — |
| 90 | 11 | 3496 | 0.0031 |
| 96 | 16 | 25 | 0.0383 |
| 114 | 31 | 0 | — |
| 118 | 10 | 2310 | 0.0015 |
| 123 | 11 | 150 | 0.0033 |

### Train coverage vs median gap (per atom, sorted by coverage)

Coverage per atom = `(placements × width) / n_bins_total` on the pooled train split.

![train per-atom coverage and median gap](plots/train_per_atom_coverage_gap.png)

### Per-motif — train (pooled)

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 6 | 0.5901 |
| 1 | 27 | 5 | 0.0593 |
| 2 | 37 | 21 | 0.0212 |
| 4 | 40 | 10 | 0.2637 |
| 7 | 34 | 5 | 0.0473 |
| 9 | 29 | 23 | 0.1593 |
| 10 | 38 | 27 | 0.0908 |
| 11 | 33 | 1 | 0.1029 |
| 12 | 27 | 57 | 0.1763 |
| 13 | 31 | 140 | 0.1305 |
| 15 | 38 | 25 | 0.1697 |
| 16 | 33 | 23 | 0.1355 |
| 17 | 38 | 5 | 0.0040 |
| 20 | 38 | 4 | 0.0534 |
| 21 | 32 | 19 | 0.1943 |
| 24 | 37 | 10 | 0.1970 |
| 25 | 33 | 33 | 0.1275 |
| 26 | 31 | 4 | 0.2880 |
| 27 | 36 | 12 | 0.2338 |
| 28 | 32 | 19 | 0.2257 |
| 29 | 39 | 26 | 0.1562 |
| 31 | 28 | 73 | 0.1963 |
| 33 | 35 | 6 | 0.2127 |
| 34 | 32 | 7 | 0.2280 |
| 35 | 40 | 7 | 0.1644 |
| 37 | 34 | 13 | 0.1874 |
| 38 | 37 | 5 | 0.1495 |
| 39 | 36 | 4 | 0.3472 |
| 40 | 32 | 8 | 0.0938 |
| 41 | 34 | 12 | 0.1708 |
| 45 | 31 | 6 | 0.3017 |
| 47 | 38 | 4 | 0.2057 |
| 48 | 32 | 11 | 0.5123 |
| 54 | 18 | 163 | 0.0019 |
| 56 | 18 | 10 | 0.0683 |
| 59 | 29 | 21 | 0.1972 |
| 61 | 32 | 9 | 0.3995 |
| 62 | 35 | 11 | 0.3416 |
| 65 | 38 | 10 | 0.1517 |
| 68 | 34 | 11 | 0.2343 |
| 72 | 17 | 11 | 0.2302 |
| 79 | 15 | 57 | 0.0428 |
| 82 | 22 | 19 | 0.1416 |
| 83 | 32 | 8 | 0.2132 |
| 89 | 23 | 11 | 0.1541 |
| 90 | 11 | 2775 | 0.0032 |
| 96 | 16 | 46 | 0.0883 |
| 114 | 31 | 14 | 0.2249 |
| 118 | 10 | 1631 | 0.0029 |
| 123 | 11 | 218 | 0.0067 |

### Per-motif — test1

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 0 | — |
| 1 | 27 | 0 | — |
| 2 | 37 | 1 | 0.0146 |
| 4 | 40 | 0 | — |
| 7 | 34 | 1 | 0.0147 |
| 9 | 29 | 3 | 0.0636 |
| 10 | 38 | 1 | 0.1609 |
| 11 | 33 | 0 | — |
| 12 | 27 | 27 | 0.1815 |
| 13 | 31 | 52 | 0.0839 |
| 15 | 38 | 1 | 0.3681 |
| 16 | 33 | 3 | 0.0519 |
| 17 | 38 | 1 | 0.0019 |
| 20 | 38 | 0 | — |
| 21 | 32 | 1 | 0.2282 |
| 24 | 37 | 0 | — |
| 25 | 33 | 1 | 0.0841 |
| 26 | 31 | 0 | — |
| 27 | 36 | 0 | — |
| 28 | 32 | 1 | 0.3817 |
| 29 | 39 | 4 | 0.0654 |
| 31 | 28 | 27 | 0.1616 |
| 33 | 35 | 0 | — |
| 34 | 32 | 0 | — |
| 35 | 40 | 1 | 0.0042 |
| 37 | 34 | 0 | — |
| 38 | 37 | 0 | — |
| 39 | 36 | 0 | — |
| 40 | 32 | 0 | — |
| 41 | 34 | 0 | — |
| 45 | 31 | 0 | — |
| 47 | 38 | 0 | — |
| 48 | 32 | 0 | — |
| 54 | 18 | 61 | 0.0021 |
| 56 | 18 | 2 | 0.0568 |
| 59 | 29 | 1 | 0.2555 |
| 61 | 32 | 0 | — |
| 62 | 35 | 0 | — |
| 65 | 38 | 0 | — |
| 68 | 34 | 0 | — |
| 72 | 17 | 5 | 0.0765 |
| 79 | 15 | 23 | 0.0537 |
| 82 | 22 | 0 | — |
| 83 | 32 | 0 | — |
| 89 | 23 | 0 | — |
| 90 | 11 | 1568 | 0.0035 |
| 96 | 16 | 10 | 0.0458 |
| 114 | 31 | 0 | — |
| 118 | 10 | 1271 | 0.0026 |
| 123 | 11 | 96 | 0.0053 |

### Per-motif — test2

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 0 | 28 | 0 | — |
| 1 | 27 | 0 | — |
| 2 | 37 | 0 | — |
| 4 | 40 | 0 | — |
| 7 | 34 | 1 | 0.0375 |
| 9 | 29 | 5 | 0.0304 |
| 10 | 38 | 5 | 0.0199 |
| 11 | 33 | 0 | — |
| 12 | 27 | 13 | 0.1768 |
| 13 | 31 | 37 | 0.0769 |
| 15 | 38 | 0 | — |
| 16 | 33 | 4 | 0.1012 |
| 17 | 38 | 0 | — |
| 20 | 38 | 0 | — |
| 21 | 32 | 0 | — |
| 24 | 37 | 0 | — |
| 25 | 33 | 2 | 0.0379 |
| 26 | 31 | 1 | 0.0459 |
| 27 | 36 | 0 | — |
| 28 | 32 | 3 | 0.1630 |
| 29 | 39 | 7 | 0.0313 |
| 31 | 28 | 5 | 0.1685 |
| 33 | 35 | 0 | — |
| 34 | 32 | 0 | — |
| 35 | 40 | 0 | — |
| 37 | 34 | 0 | — |
| 38 | 37 | 0 | — |
| 39 | 36 | 0 | — |
| 40 | 32 | 0 | — |
| 41 | 34 | 0 | — |
| 45 | 31 | 0 | — |
| 47 | 38 | 0 | — |
| 48 | 32 | 0 | — |
| 54 | 18 | 149 | 0.0012 |
| 56 | 18 | 5 | 0.0302 |
| 59 | 29 | 0 | — |
| 61 | 32 | 0 | — |
| 62 | 35 | 0 | — |
| 65 | 38 | 0 | — |
| 68 | 34 | 0 | — |
| 72 | 17 | 13 | 0.0370 |
| 79 | 15 | 32 | 0.0513 |
| 82 | 22 | 1 | 0.0947 |
| 83 | 32 | 0 | — |
| 89 | 23 | 0 | — |
| 90 | 11 | 1928 | 0.0029 |
| 96 | 16 | 15 | 0.0165 |
| 114 | 31 | 0 | — |
| 118 | 10 | 1039 | 0.0002 |
| 123 | 11 | 54 | 0.0007 |

## Atom spectrograms (means, 0–5000 Hz)

![all means full](plots/all_means_full.png)

![all means 0–5000 Hz](plots/all_means_0_5000Hz.png)

## Per-atom means (0–5000 Hz), sorted by train coverage

Figure title: coverage %, median gap, most common runner-up and its share of placements.

![atom 90](plots/per_atom/mean_090_0_5000Hz.png)

![atom 118](plots/per_atom/mean_118_0_5000Hz.png)

![atom 13](plots/per_atom/mean_013_0_5000Hz.png)

![atom 54](plots/per_atom/mean_054_0_5000Hz.png)

![atom 123](plots/per_atom/mean_123_0_5000Hz.png)

![atom 31](plots/per_atom/mean_031_0_5000Hz.png)

![atom 12](plots/per_atom/mean_012_0_5000Hz.png)

![atom 25](plots/per_atom/mean_025_0_5000Hz.png)

![atom 10](plots/per_atom/mean_010_0_5000Hz.png)

![atom 29](plots/per_atom/mean_029_0_5000Hz.png)

![atom 15](plots/per_atom/mean_015_0_5000Hz.png)

![atom 79](plots/per_atom/mean_079_0_5000Hz.png)

![atom 2](plots/per_atom/mean_002_0_5000Hz.png)

![atom 16](plots/per_atom/mean_016_0_5000Hz.png)

![atom 96](plots/per_atom/mean_096_0_5000Hz.png)

![atom 9](plots/per_atom/mean_009_0_5000Hz.png)

![atom 59](plots/per_atom/mean_059_0_5000Hz.png)

![atom 21](plots/per_atom/mean_021_0_5000Hz.png)

![atom 28](plots/per_atom/mean_028_0_5000Hz.png)

![atom 37](plots/per_atom/mean_037_0_5000Hz.png)

![atom 114](plots/per_atom/mean_114_0_5000Hz.png)

![atom 27](plots/per_atom/mean_027_0_5000Hz.png)

![atom 82](plots/per_atom/mean_082_0_5000Hz.png)

![atom 41](plots/per_atom/mean_041_0_5000Hz.png)

![atom 4](plots/per_atom/mean_004_0_5000Hz.png)

![atom 62](plots/per_atom/mean_062_0_5000Hz.png)

![atom 65](plots/per_atom/mean_065_0_5000Hz.png)

![atom 68](plots/per_atom/mean_068_0_5000Hz.png)

![atom 24](plots/per_atom/mean_024_0_5000Hz.png)

![atom 48](plots/per_atom/mean_048_0_5000Hz.png)

![atom 61](plots/per_atom/mean_061_0_5000Hz.png)

![atom 35](plots/per_atom/mean_035_0_5000Hz.png)

![atom 40](plots/per_atom/mean_040_0_5000Hz.png)

![atom 83](plots/per_atom/mean_083_0_5000Hz.png)

![atom 89](plots/per_atom/mean_089_0_5000Hz.png)

![atom 34](plots/per_atom/mean_034_0_5000Hz.png)

![atom 33](plots/per_atom/mean_033_0_5000Hz.png)

![atom 17](plots/per_atom/mean_017_0_5000Hz.png)

![atom 72](plots/per_atom/mean_072_0_5000Hz.png)

![atom 45](plots/per_atom/mean_045_0_5000Hz.png)

![atom 38](plots/per_atom/mean_038_0_5000Hz.png)

![atom 56](plots/per_atom/mean_056_0_5000Hz.png)

![atom 7](plots/per_atom/mean_007_0_5000Hz.png)

![atom 0](plots/per_atom/mean_000_0_5000Hz.png)

![atom 20](plots/per_atom/mean_020_0_5000Hz.png)

![atom 47](plots/per_atom/mean_047_0_5000Hz.png)

![atom 39](plots/per_atom/mean_039_0_5000Hz.png)

![atom 1](plots/per_atom/mean_001_0_5000Hz.png)

![atom 26](plots/per_atom/mean_026_0_5000Hz.png)

![atom 11](plots/per_atom/mean_011_0_5000Hz.png)
