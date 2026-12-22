# Lei3→Lei2 limited-overlap **with normalization + GAP=0.01** (df20 whitened)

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
| `gap` / `runner_shift` | **0.01** / 3 |
| `k` / `tau` / `n_components` | 1 / 0.4 / 5 |
| `m` | 30 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 20 |
| `min_coverage` | 0.95 |
| seed | 0 |
| stop_reason | `max_learned` |
| **build coverage** | **0.2684** |
| motifs (total) | 47 |
| learned / background | 20 / 27 |
| placements | 825 |
| wall time | 2058.6s |
| **learned** motif ids | `[43, 45, 47, 52, 53, 56, 60, 64, 68, 70, 71, 72, 74, 83, 97, 98, 101, 102, 112, 139]` |
| **background** motif ids | `[14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 30 | 10 | 359 | 0.1438 |
| 2 | 30 | 6 | 215 | 0.2041 |
| 3 | 30 | 3 | 69 | 0.2252 |
| 4 | 30 | 5 | 143 | 0.2684 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei3_df20_gap001_m30_20atoms/dictionary`

## Evaluate (same whitened df20 windows)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, `gap=0.01`, keep unexplained ≤ `τ=0.4`.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train)** | **0.2426** | 130 | 0.3065 | 0.3015 | 0.2314 |
| **Lei2 (test)** | **0.3085** | 162 | 0.2578 | 0.2563 | 0.3192 |

Gap = winner explained fraction − best nearby other atom (shift ±3).

### Lei2 — background (length-stats) atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 14 | 14 | 6 | 0.0525 |
| 15 | 15 | 0 | — |
| 16 | 16 | 0 | — |
| 17 | 17 | 0 | — |
| 18 | 18 | 1 | 0.0121 |
| 19 | 19 | 0 | — |
| 20 | 20 | 0 | — |
| 21 | 21 | 0 | — |
| 22 | 22 | 0 | — |
| 23 | 23 | 0 | — |
| 24 | 24 | 0 | — |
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
| 43 | 35 | 5 | 0.4298 |
| 45 | 34 | 2 | 0.3853 |
| 47 | 35 | 12 | 0.3653 |
| 52 | 37 | 9 | 0.3113 |
| 53 | 37 | 2 | 0.9453 |
| 56 | 35 | 10 | 0.2366 |
| 60 | 31 | 4 | 0.5224 |
| 64 | 40 | 9 | 0.2896 |
| 68 | 40 | 8 | 0.5117 |
| 70 | 33 | 6 | 0.3262 |
| 71 | 34 | 14 | 0.3287 |
| 72 | 37 | 10 | 0.4066 |
| 74 | 28 | 13 | 0.3604 |
| 83 | 35 | 0 | — |
| 97 | 33 | 12 | 0.3520 |
| 98 | 39 | 10 | 0.2949 |
| 101 | 39 | 9 | 0.1504 |
| 102 | 30 | 2 | 0.4923 |
| 112 | 31 | 0 | — |
| 139 | 40 | 17 | 0.2400 |

### Lei3 — background (length-stats) atoms

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 14 | 14 | 3 | 0.0323 |
| 15 | 15 | 0 | — |
| 16 | 16 | 1 | 0.0181 |
| 17 | 17 | 0 | — |
| 18 | 18 | 0 | — |
| 19 | 19 | 0 | — |
| 20 | 20 | 0 | — |
| 21 | 21 | 0 | — |
| 22 | 22 | 0 | — |
| 23 | 23 | 0 | — |
| 24 | 24 | 1 | 0.0495 |
| 25 | 25 | 3 | 0.0464 |
| 26 | 26 | 0 | — |
| 27 | 27 | 0 | — |
| 28 | 28 | 1 | 0.0141 |
| 29 | 29 | 0 | — |
| 30 | 30 | 2 | 0.0184 |
| 31 | 31 | 0 | — |
| 32 | 32 | 0 | — |
| 33 | 33 | 2 | 0.0103 |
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
| 43 | 35 | 3 | 0.1394 |
| 45 | 34 | 0 | — |
| 47 | 35 | 10 | 0.3021 |
| 52 | 37 | 11 | 0.2322 |
| 53 | 37 | 1 | 0.4913 |
| 56 | 35 | 5 | 0.0860 |
| 60 | 31 | 10 | 0.3500 |
| 64 | 40 | 4 | 0.3058 |
| 68 | 40 | 7 | 0.3071 |
| 70 | 33 | 2 | 0.0594 |
| 71 | 34 | 11 | 0.2664 |
| 72 | 37 | 17 | 0.2638 |
| 74 | 28 | 16 | 0.1877 |
| 83 | 35 | 0 | — |
| 97 | 33 | 1 | 0.2619 |
| 98 | 39 | 5 | 0.1510 |
| 101 | 39 | 8 | 0.1926 |
| 102 | 30 | 0 | — |
| 112 | 31 | 0 | — |
| 139 | 40 | 6 | 0.2221 |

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

#### Atom 43

![atom 43](plots/per_atom/mean_043_0_500Hz.png)

#### Atom 45

![atom 45](plots/per_atom/mean_045_0_500Hz.png)

#### Atom 47

![atom 47](plots/per_atom/mean_047_0_500Hz.png)

#### Atom 52

![atom 52](plots/per_atom/mean_052_0_500Hz.png)

#### Atom 53

![atom 53](plots/per_atom/mean_053_0_500Hz.png)

#### Atom 56

![atom 56](plots/per_atom/mean_056_0_500Hz.png)

#### Atom 60

![atom 60](plots/per_atom/mean_060_0_500Hz.png)

#### Atom 64

![atom 64](plots/per_atom/mean_064_0_500Hz.png)

#### Atom 68

![atom 68](plots/per_atom/mean_068_0_500Hz.png)

#### Atom 70

![atom 70](plots/per_atom/mean_070_0_500Hz.png)

#### Atom 71

![atom 71](plots/per_atom/mean_071_0_500Hz.png)

#### Atom 72

![atom 72](plots/per_atom/mean_072_0_500Hz.png)

#### Atom 74

![atom 74](plots/per_atom/mean_074_0_500Hz.png)

#### Atom 83

![atom 83](plots/per_atom/mean_083_0_500Hz.png)

#### Atom 97

![atom 97](plots/per_atom/mean_097_0_500Hz.png)

#### Atom 98

![atom 98](plots/per_atom/mean_098_0_500Hz.png)

#### Atom 101

![atom 101](plots/per_atom/mean_101_0_500Hz.png)

#### Atom 102

![atom 102](plots/per_atom/mean_102_0_500Hz.png)

#### Atom 112

![atom 112](plots/per_atom/mean_112_0_500Hz.png)

#### Atom 139

![atom 139](plots/per_atom/mean_139_0_500Hz.png)

