# Lei3→Lei2 limited-overlap **with normalization** (df20 whitened)

Training and evaluation both use **whitened spectrograms** from the Site‑H
`df20` file, on the time ranges that match Lei3 / Lei2.

## Data

| role | segment | `start_sec` in df20 | duration | spectrogram |
| --- | --- | ---: | ---: | --- |
| **train** | Lei3 | 72000 | 2250s (30×75s) | `spectro.window_spectrogram`, 736 rows |
| **test** | Lei2 | 69750 | 2250s (30×75s) | same |

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`

Whitening: 10 kHz → resample 5/4 → STFT → `spectro.whiten` (same as agent / `place.py` 10 kHz path).
Seed pool: energy top-40 crops per window (widths 10–40), not GPL CSV detections.

## Train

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
| **train coverage** | **0.7585** |
| motifs | 10 |
| placements | 428 |
| wall time | 36.5s |
| motif ids | `[2, 4, 6, 7, 10, 13, 14, 22, 30, 33]` |

| pass | sampled | kept | placements | coverage |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 32 | 9 | 418 | 0.7383 |
| 2 | 29 | 1 | 10 | 0.7585 |
| 3 | 13 | 0 | 0 | 0.0000 |

Dictionary: `analysis/agents/dictionary_improvement_agent/results/lei3_df20_limited_overlap_normalized/dictionary`

## Evaluate (same whitened df20 windows)

Pursuit: `k=1`, `eps=0.01`, `normalize_patches=True`, keep unexplained ≤ `τ=0.4`.

| split | coverage | placements | median unexplained | mean unexplained | median_runner_up_gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train)** | **0.7012** | 475 | 0.2460 | 0.2544 | 0.0495 |
| **Lei2 (test)** | **0.3654** | 284 | 0.2991 | 0.3046 | 0.0519 |

### Per-motif — Lei2

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 2 | 40 | 10 | 0.2561 |
| 4 | 22 | 238 | 0.0492 |
| 6 | 36 | 8 | 0.0177 |
| 7 | 23 | 20 | 0.1860 |
| 10 | 31 | 2 | 0.5592 |
| 13 | 29 | 1 | 0.1084 |
| 14 | 40 | 0 | — |
| 22 | 27 | 0 | — |
| 30 | 40 | 5 | 0.0079 |
| 33 | 37 | 0 | — |

Gap = winner explained fraction − best nearby other atom (shift ±3).

### Per-motif — Lei3

| atom | width | placements | median_gap |
| ---: | ---: | ---: | ---: |
| 2 | 40 | 14 | 0.4867 |
| 4 | 22 | 277 | 0.0457 |
| 6 | 36 | 31 | 0.0221 |
| 7 | 23 | 34 | 0.2188 |
| 10 | 31 | 11 | 0.2655 |
| 13 | 29 | 14 | 0.3834 |
| 14 | 40 | 14 | 0.1497 |
| 22 | 27 | 17 | 0.2043 |
| 30 | 40 | 54 | 0.0099 |
| 33 | 37 | 9 | 0.1782 |

## Atom spectrograms (means)

![all means full](plots/all_means_full.png)

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Atom 2

![atom 2](plots/per_atom/mean_002_0_500Hz.png)

### Atom 4

![atom 4](plots/per_atom/mean_004_0_500Hz.png)

### Atom 6

![atom 6](plots/per_atom/mean_006_0_500Hz.png)

### Atom 7

![atom 7](plots/per_atom/mean_007_0_500Hz.png)

### Atom 10

![atom 10](plots/per_atom/mean_010_0_500Hz.png)

### Atom 13

![atom 13](plots/per_atom/mean_013_0_500Hz.png)

### Atom 14

![atom 14](plots/per_atom/mean_014_0_500Hz.png)

### Atom 22

![atom 22](plots/per_atom/mean_022_0_500Hz.png)

### Atom 30

![atom 30](plots/per_atom/mean_030_0_500Hz.png)

### Atom 33

![atom 33](plots/per_atom/mean_033_0_500Hz.png)

