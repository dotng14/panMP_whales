# Lei3→Lei2 limited-overlap **with normalization + GAP=0.05** (df20 whitened)

From-scratch build targeting **20 learned atoms** plus frozen per-width **background (length-stats)** atoms
(`motif_id == width`). Dictionary is trained on the same alternating **2h×2 train blocks** as D0,
then scored on Lei3 / Lei2.

## Data

| role | segment | `start_sec` in df20 | duration | spectrogram |
| --- | --- | ---: | ---: | --- |
| **build train** | 2h + 2h | 49950, 64350 | 2×7200s | `spectro.window_spectrogram`, 736 rows |
| **score (train table)** | Lei3 | 72000 | 2250s (30×75s) | same |
| **score (test table)** | Lei2 | 69750 | 2250s (30×75s) | same |

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten`.
Seed pool: energy top-40 crops per window (widths 10–40).

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` / `runner_shift` | **0.05** / 3 |
| `k` / `tau` / `n_components` | 1 / 0.4 / 5 |
| `m` | 30 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 20 |
| `min_coverage` | 0.95 |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** | **0.2143** |
| motifs (total) | 45 |
| learned / background | 18 / 27 |
| placements | 736 |
| wall time | 952.2s |
| **learned** motif ids | `[44, 45, 46, 47, 51, 52, 55, 56, 58, 59, 60, 61, 66, 83, 89, 95, 102, 121]` |
| **background** motif ids | `[14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 30 | 13 | 597 | 0.1859 |
| 2 | 30 | 3 | 74 | 0.2076 |
| 3 | 30 | 2 | 24 | 0.2143 |
| 4 | 30 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei3_df20_gap005_m30_20atoms/dictionary`

## Evaluate (same whitened df20 windows)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, `gap=0.05`, keep unexplained ≤ `τ=0.4`.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train)** | **0.2061** | 108 | 0.3060 | 0.2912 | 0.2293 |
| **Lei2 (test)** | **0.2603** | 139 | 0.2565 | 0.2495 | 0.3112 |

Gap = winner explained fraction − best nearby other atom (shift ±3).

### Lei2 — background (length-stats) atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 14 | 14 | 4 | 0.0551 |
| 15 | 15 | 0 | — |
| 16 | 16 | 0 | — |
| 17 | 17 | 0 | — |
| 18 | 18 | 0 | — |
| 19 | 19 | 0 | — |
| 20 | 20 | 0 | — |
| 21 | 21 | 0 | — |
| 22 | 22 | 0 | — |
| 23 | 23 | 0 | — |
| 24 | 24 | 1 | 0.0889 |
| 25 | 25 | 1 | 0.2194 |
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

### Lei2 — learned atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 44 | 39 | 4 | 0.4219 |
| 45 | 34 | 0 | — |
| 46 | 33 | 18 | 0.1813 |
| 47 | 36 | 15 | 0.3247 |
| 51 | 35 | 7 | 0.5778 |
| 52 | 35 | 27 | 0.3028 |
| 55 | 40 | 12 | 0.3387 |
| 56 | 32 | 3 | 0.3484 |
| 58 | 31 | 12 | 0.2371 |
| 59 | 34 | 8 | 0.4526 |
| 60 | 38 | 5 | 0.3503 |
| 61 | 33 | 13 | 0.2948 |
| 66 | 39 | 4 | 0.3949 |
| 83 | 40 | 2 | 0.5881 |
| 89 | 32 | 3 | 0.4653 |
| 95 | 39 | 0 | — |
| 102 | 29 | 0 | — |
| 121 | 40 | 0 | — |

### Lei3 — background (length-stats) atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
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

### Lei3 — learned atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 44 | 39 | 1 | 0.4509 |
| 45 | 34 | 0 | — |
| 46 | 33 | 18 | 0.2061 |
| 47 | 36 | 15 | 0.2845 |
| 51 | 35 | 1 | 0.3456 |
| 52 | 35 | 18 | 0.2205 |
| 55 | 40 | 8 | 0.3484 |
| 56 | 32 | 4 | 0.1872 |
| 58 | 31 | 2 | 0.1746 |
| 59 | 34 | 8 | 0.2029 |
| 60 | 38 | 5 | 0.1162 |
| 61 | 33 | 13 | 0.2733 |
| 66 | 39 | 2 | 0.3179 |
| 83 | 40 | 2 | 0.4059 |
| 89 | 32 | 9 | 0.2034 |
| 95 | 39 | 0 | — |
| 102 | 29 | 0 | — |
| 121 | 40 | 2 | 0.1174 |

## Atom spectrograms (means)

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Background (length-stats) atoms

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

#### Atom 44

![atom 44](plots/per_atom/mean_044_0_500Hz.png)

#### Atom 45

![atom 45](plots/per_atom/mean_045_0_500Hz.png)

#### Atom 46

![atom 46](plots/per_atom/mean_046_0_500Hz.png)

#### Atom 47

![atom 47](plots/per_atom/mean_047_0_500Hz.png)

#### Atom 51

![atom 51](plots/per_atom/mean_051_0_500Hz.png)

#### Atom 52

![atom 52](plots/per_atom/mean_052_0_500Hz.png)

#### Atom 55

![atom 55](plots/per_atom/mean_055_0_500Hz.png)

#### Atom 56

![atom 56](plots/per_atom/mean_056_0_500Hz.png)

#### Atom 58

![atom 58](plots/per_atom/mean_058_0_500Hz.png)

#### Atom 59

![atom 59](plots/per_atom/mean_059_0_500Hz.png)

#### Atom 60

![atom 60](plots/per_atom/mean_060_0_500Hz.png)

#### Atom 61

![atom 61](plots/per_atom/mean_061_0_500Hz.png)

#### Atom 66

![atom 66](plots/per_atom/mean_066_0_500Hz.png)

#### Atom 83

![atom 83](plots/per_atom/mean_083_0_500Hz.png)

#### Atom 89

![atom 89](plots/per_atom/mean_089_0_500Hz.png)

#### Atom 95

![atom 95](plots/per_atom/mean_095_0_500Hz.png)

#### Atom 102

![atom 102](plots/per_atom/mean_102_0_500Hz.png)

#### Atom 121

![atom 121](plots/per_atom/mean_121_0_500Hz.png)

