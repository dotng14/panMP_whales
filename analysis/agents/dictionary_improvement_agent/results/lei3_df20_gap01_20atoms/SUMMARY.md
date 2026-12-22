# Lei3→Lei2 limited-overlap **with normalization + GAP=0.1** (df20 whitened)

From-scratch build targeting **20 learned atoms** (plus frozen per-width length-stats).
Dictionary is trained on the same alternating **2h×2 train blocks** as D0 (enough data under GAP=0.1),
then **scored on Lei3 / Lei2** exactly like [`lei3_df20_limited_overlap_normalized/SUMMARY.md`](../lei3_df20_limited_overlap_normalized/SUMMARY.md).

## Data

| role | segment | `start_sec` in df20 | duration | spectrogram |
| --- | --- | ---: | ---: | --- |
| **build train** | 2h + 2h | 49950, 64350 | 2×7200s | `spectro.window_spectrogram`, 736 rows |
| **score (train table)** | Lei3 | 72000 | 2250s (30×75s) | same |
| **score (test table)** | Lei2 | 69750 | 2250s (30×75s) | same |

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten` (same as agent / `place.py` 10 kHz path).
Seed pool: energy top-40 crops per window (widths 10–40), not GPL CSV detections.

## Train (build)

| field | value |
| --- | --- |
| method | `learn_limited_overlap` |
| `normalize_patches` | **True** |
| `gap` / `runner_shift` | **0.1** / 3 |
| `k` / `tau` / `n_components` | 1 / 0.4 / 5 |
| `m` | 32 |
| `n_min` | 5 |
| `refine_iters` | 2 |
| `max_learned` | 20 |
| `min_coverage` | 0.95 |
| seed | 0 |
| stop_reason | `no_survivors` |
| **build coverage** | **0.1485** |
| motifs (total) | 42 |
| learned / length-stats | 15 / 27 |
| placements | 523 |
| wall time | 1974.8s |
| learned motif ids | `[42, 47, 49, 51, 55, 63, 70, 84, 87, 93, 94, 97, 100, 101, 104]` |
| length-stats ids | `[14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 32 | 7 | 241 | 0.0738 |
| 2 | 32 | 8 | 269 | 0.1485 |
| 3 | 32 | 0 | 0 | 0.0000 |

Dictionary: `/home/yfreund/projects/panMP_whales/analysis/agents/dictionary_improvement_agent/results/lei3_df20_gap01_20atoms/dictionary`

## Evaluate (same whitened df20 windows)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, `gap=0.1`, keep unexplained ≤ `τ=0.4`.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train)** | **0.1678** | 96 | 0.2892 | 0.2792 | 0.3319 |
| **Lei2 (test)** | **0.2529** | 140 | 0.2373 | 0.2330 | 0.4056 |

### Per-motif — Lei2

| atom | width | placements | median_gap | length_stats |
| ---: | ---: | ---: | ---: | --- |
| 14 | 14 | 0 | — | yes |
| 15 | 15 | 0 | — | yes |
| 16 | 16 | 0 | — | yes |
| 17 | 17 | 0 | — | yes |
| 18 | 18 | 0 | — | yes |
| 19 | 19 | 0 | — | yes |
| 20 | 20 | 0 | — | yes |
| 21 | 21 | 0 | — | yes |
| 22 | 22 | 0 | — | yes |
| 23 | 23 | 0 | — | yes |
| 24 | 24 | 0 | — | yes |
| 25 | 25 | 1 | 0.2194 | yes |
| 26 | 26 | 0 | — | yes |
| 27 | 27 | 0 | — | yes |
| 28 | 28 | 0 | — | yes |
| 29 | 29 | 0 | — | yes |
| 30 | 30 | 0 | — | yes |
| 31 | 31 | 0 | — | yes |
| 32 | 32 | 0 | — | yes |
| 33 | 33 | 0 | — | yes |
| 34 | 34 | 0 | — | yes |
| 35 | 35 | 0 | — | yes |
| 36 | 36 | 0 | — | yes |
| 37 | 37 | 0 | — | yes |
| 38 | 38 | 0 | — | yes |
| 39 | 39 | 0 | — | yes |
| 40 | 40 | 0 | — | yes |
| 42 | 31 | 10 | 0.5176 |  |
| 47 | 34 | 18 | 0.5057 |  |
| 49 | 40 | 9 | 0.5160 |  |
| 51 | 29 | 2 | 0.7235 |  |
| 55 | 34 | 3 | 0.2717 |  |
| 63 | 38 | 8 | 0.5006 |  |
| 70 | 35 | 7 | 0.4005 |  |
| 84 | 39 | 0 | — |  |
| 87 | 35 | 8 | 0.3780 |  |
| 93 | 29 | 27 | 0.3785 |  |
| 94 | 34 | 4 | 0.5906 |  |
| 97 | 33 | 0 | — |  |
| 100 | 31 | 35 | 0.2833 |  |
| 101 | 40 | 8 | 0.3730 |  |
| 104 | 29 | 0 | — |  |

Gap = winner explained fraction − best nearby other atom (shift ±3).

### Per-motif — Lei3

| atom | width | placements | median_gap | length_stats |
| ---: | ---: | ---: | ---: | --- |
| 14 | 14 | 0 | — | yes |
| 15 | 15 | 0 | — | yes |
| 16 | 16 | 0 | — | yes |
| 17 | 17 | 0 | — | yes |
| 18 | 18 | 0 | — | yes |
| 19 | 19 | 0 | — | yes |
| 20 | 20 | 0 | — | yes |
| 21 | 21 | 0 | — | yes |
| 22 | 22 | 0 | — | yes |
| 23 | 23 | 0 | — | yes |
| 24 | 24 | 0 | — | yes |
| 25 | 25 | 0 | — | yes |
| 26 | 26 | 0 | — | yes |
| 27 | 27 | 0 | — | yes |
| 28 | 28 | 0 | — | yes |
| 29 | 29 | 0 | — | yes |
| 30 | 30 | 0 | — | yes |
| 31 | 31 | 0 | — | yes |
| 32 | 32 | 0 | — | yes |
| 33 | 33 | 0 | — | yes |
| 34 | 34 | 0 | — | yes |
| 35 | 35 | 0 | — | yes |
| 36 | 36 | 0 | — | yes |
| 37 | 37 | 0 | — | yes |
| 38 | 38 | 0 | — | yes |
| 39 | 39 | 0 | — | yes |
| 40 | 40 | 0 | — | yes |
| 42 | 31 | 7 | 0.3478 |  |
| 47 | 34 | 3 | 0.5244 |  |
| 49 | 40 | 2 | 0.3096 |  |
| 51 | 29 | 0 | — |  |
| 55 | 34 | 1 | 0.2758 |  |
| 63 | 38 | 4 | 0.2904 |  |
| 70 | 35 | 5 | 0.2794 |  |
| 84 | 39 | 0 | — |  |
| 87 | 35 | 9 | 0.3337 |  |
| 93 | 29 | 40 | 0.3110 |  |
| 94 | 34 | 7 | 0.2795 |  |
| 97 | 33 | 0 | — |  |
| 100 | 31 | 13 | 0.3506 |  |
| 101 | 40 | 4 | 0.3794 |  |
| 104 | 29 | 1 | 0.2023 |  |

## Atom spectrograms (means)

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Atom 14

![atom 14](plots/per_atom/mean_014_0_500Hz.png)

### Atom 15

![atom 15](plots/per_atom/mean_015_0_500Hz.png)

### Atom 16

![atom 16](plots/per_atom/mean_016_0_500Hz.png)

### Atom 17

![atom 17](plots/per_atom/mean_017_0_500Hz.png)

### Atom 18

![atom 18](plots/per_atom/mean_018_0_500Hz.png)

### Atom 19

![atom 19](plots/per_atom/mean_019_0_500Hz.png)

### Atom 20

![atom 20](plots/per_atom/mean_020_0_500Hz.png)

### Atom 21

![atom 21](plots/per_atom/mean_021_0_500Hz.png)

### Atom 22

![atom 22](plots/per_atom/mean_022_0_500Hz.png)

### Atom 23

![atom 23](plots/per_atom/mean_023_0_500Hz.png)

### Atom 24

![atom 24](plots/per_atom/mean_024_0_500Hz.png)

### Atom 25

![atom 25](plots/per_atom/mean_025_0_500Hz.png)

### Atom 26

![atom 26](plots/per_atom/mean_026_0_500Hz.png)

### Atom 27

![atom 27](plots/per_atom/mean_027_0_500Hz.png)

### Atom 28

![atom 28](plots/per_atom/mean_028_0_500Hz.png)

### Atom 29

![atom 29](plots/per_atom/mean_029_0_500Hz.png)

### Atom 30

![atom 30](plots/per_atom/mean_030_0_500Hz.png)

### Atom 31

![atom 31](plots/per_atom/mean_031_0_500Hz.png)

### Atom 32

![atom 32](plots/per_atom/mean_032_0_500Hz.png)

### Atom 33

![atom 33](plots/per_atom/mean_033_0_500Hz.png)

### Atom 34

![atom 34](plots/per_atom/mean_034_0_500Hz.png)

### Atom 35

![atom 35](plots/per_atom/mean_035_0_500Hz.png)

### Atom 36

![atom 36](plots/per_atom/mean_036_0_500Hz.png)

### Atom 37

![atom 37](plots/per_atom/mean_037_0_500Hz.png)

### Atom 38

![atom 38](plots/per_atom/mean_038_0_500Hz.png)

### Atom 39

![atom 39](plots/per_atom/mean_039_0_500Hz.png)

### Atom 40

![atom 40](plots/per_atom/mean_040_0_500Hz.png)

### Atom 42

![atom 42](plots/per_atom/mean_042_0_500Hz.png)

### Atom 47

![atom 47](plots/per_atom/mean_047_0_500Hz.png)

### Atom 49

![atom 49](plots/per_atom/mean_049_0_500Hz.png)

### Atom 51

![atom 51](plots/per_atom/mean_051_0_500Hz.png)

### Atom 55

![atom 55](plots/per_atom/mean_055_0_500Hz.png)

### Atom 63

![atom 63](plots/per_atom/mean_063_0_500Hz.png)

### Atom 70

![atom 70](plots/per_atom/mean_070_0_500Hz.png)

### Atom 84

![atom 84](plots/per_atom/mean_084_0_500Hz.png)

### Atom 87

![atom 87](plots/per_atom/mean_087_0_500Hz.png)

### Atom 93

![atom 93](plots/per_atom/mean_093_0_500Hz.png)

### Atom 94

![atom 94](plots/per_atom/mean_094_0_500Hz.png)

### Atom 97

![atom 97](plots/per_atom/mean_097_0_500Hz.png)

### Atom 100

![atom 100](plots/per_atom/mean_100_0_500Hz.png)

### Atom 101

![atom 101](plots/per_atom/mean_101_0_500Hz.png)

### Atom 104

![atom 104](plots/per_atom/mean_104_0_500Hz.png)

