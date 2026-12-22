Can you # Lei3 build (30 atoms) → score on Lei2

Cold-start `run_randomized_build` (agent `build`) on the **full Lei3 scan segment**,
GPU-refined on Lei3 without dropping atoms, then scored on **Lei2**.

## Data

| role | label | wav | UTC start | `start_sec` in df20 | duration |
| --- | --- | --- | --- | ---: | ---: |
| **train / build** | Lei3 | `SOCAL_H_76_230426_054845_df20` | 2023-04-27 01:48:45 | 72000 | 2250s (30×75s) |
| **test / score** | Lei2 | `SOCAL_H_76_230426_054845_df20` | 2023-04-27 01:11:15 | 69750 | 2250s (30×75s) |

WAV: `/mnt/sdb/SiteH/SOCAL_H_76/SOCAL_H_76_disk01_df20/SOCAL_H_76_230426_054845_df20.x.wav`

## Build

| field | value |
| --- | --- |
| method | randomized residual expand, limited overlap |
| `n_new` | 30 |
| `m_per_outer` | 20 |
| seed | 0 |
| `n_components` | **1** (see note) |
| `n_min` | 1 |
| atoms produced | 39 |
| atoms kept | 30 (ids 0–29) |
| stop_reason | `n_new` |
| outer passes | 2 |
| DL matchings | 446 |
| DL time coverage (Lei3) | 0.3890 |

**Note:** Default `n_components=5` forces `min_keep = max(n_min, 5)` in `dict_learning`
refine; Lei3 cold start then returned `no_survivors`. Build used `n_components=1`.

## GPU refine (Lei3)

| field | value |
| --- | --- |
| n_iters | 5 |
| min_placements | 0 (keep all atoms) |
| normalize | True |
| wall time | 9.0s |

| iter | placements | coverage | mean_unexp | n_atoms |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 9 | 0.0062 | 0.3247 | 30 |
| 1 | 20 | 0.0128 | 0.2934 | 30 |
| 2 | 15 | 0.0098 | 0.2679 | 30 |
| 3 | 28 | 0.0176 | 0.2902 | 30 |
| 4 | 23 | 0.0146 | 0.2855 | 30 |
| 5 | 65 | 0.0399 | 0.2991 | 30 |

## Aggregate scores (GPU place, τ=0.4)

| split | normalize | coverage | median_runner_up_gap | effective_atoms (≥10) | n_placements | mean_unexplained |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 train** | True | 0.0399 | 0.4653 | 1 | 65 | 0.2991 |
| **Lei2 test** | True | 0.0186 | 0.4607 | 1 | 30 | 0.3034 |
| Lei3 train | False | 0.0032 | 0.4456 | 0 | 4 | 0.3115 |
| Lei2 test | False | 0.0017 | 0.4845 | 0 | 2 | 0.3186 |

Dictionary: `analysis/agents/dictionary_improvement_agent/results/lei3_build30_score_lei2/dictionary`

## Per-motif — Lei2 test (`normalize=True`)

| atom | width | placements | cov_frac | median_gap | mean_unexp |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 13 | 0 | 0.0000 | — | — |
| 1 | 16 | 0 | 0.0000 | — | — |
| 2 | 16 | 0 | 0.0000 | — | — |
| 3 | 18 | 0 | 0.0000 | — | — |
| 4 | 20 | 0 | 0.0000 | — | — |
| 5 | 19 | 0 | 0.0000 | — | — |
| 6 | 19 | 0 | 0.0000 | — | — |
| 7 | 20 | 0 | 0.0000 | — | — |
| 8 | 11 | 0 | 0.0000 | — | — |
| 9 | 14 | 0 | 0.0000 | — | — |
| 10 | 15 | 0 | 0.0000 | — | — |
| 11 | 14 | 0 | 0.0000 | — | — |
| 12 | 14 | 0 | 0.0000 | — | — |
| 13 | 11 | 28 | 0.0169 | 0.4673 | 0.3023 |
| 14 | 20 | 0 | 0.0000 | — | — |
| 15 | 20 | 0 | 0.0000 | — | — |
| 16 | 16 | 0 | 0.0000 | — | — |
| 17 | 20 | 0 | 0.0000 | — | — |
| 18 | 20 | 0 | 0.0000 | — | — |
| 19 | 14 | 1 | 0.0008 | 0.3826 | 0.3305 |
| 20 | 17 | 1 | 0.0009 | 0.4581 | 0.3066 |
| 21 | 15 | 0 | 0.0000 | — | — |
| 22 | 20 | 0 | 0.0000 | — | — |
| 23 | 20 | 0 | 0.0000 | — | — |
| 24 | 19 | 0 | 0.0000 | — | — |
| 25 | 19 | 0 | 0.0000 | — | — |
| 26 | 20 | 0 | 0.0000 | — | — |
| 27 | 12 | 0 | 0.0000 | — | — |
| 28 | 19 | 0 | 0.0000 | — | — |
| 29 | 18 | 0 | 0.0000 | — | — |

## Per-motif — Lei3 train (`normalize=True`)

| atom | width | placements | cov_frac | median_gap | mean_unexp |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 13 | 0 | 0.0000 | — | — |
| 1 | 16 | 1 | 0.0009 | 0.3543 | 0.2354 |
| 2 | 16 | 0 | 0.0000 | — | — |
| 3 | 18 | 0 | 0.0000 | — | — |
| 4 | 20 | 0 | 0.0000 | — | — |
| 5 | 19 | 0 | 0.0000 | — | — |
| 6 | 19 | 0 | 0.0000 | — | — |
| 7 | 20 | 0 | 0.0000 | — | — |
| 8 | 11 | 1 | 0.0006 | 0.4618 | 0.3639 |
| 9 | 14 | 1 | 0.0008 | 0.3516 | 0.3421 |
| 10 | 15 | 0 | 0.0000 | — | — |
| 11 | 14 | 0 | 0.0000 | — | — |
| 12 | 14 | 0 | 0.0000 | — | — |
| 13 | 11 | 61 | 0.0367 | 0.4699 | 0.2983 |
| 14 | 20 | 0 | 0.0000 | — | — |
| 15 | 20 | 0 | 0.0000 | — | — |
| 16 | 16 | 0 | 0.0000 | — | — |
| 17 | 20 | 0 | 0.0000 | — | — |
| 18 | 20 | 0 | 0.0000 | — | — |
| 19 | 14 | 0 | 0.0000 | — | — |
| 20 | 17 | 1 | 0.0009 | 0.5617 | 0.3046 |
| 21 | 15 | 0 | 0.0000 | — | — |
| 22 | 20 | 0 | 0.0000 | — | — |
| 23 | 20 | 0 | 0.0000 | — | — |
| 24 | 19 | 0 | 0.0000 | — | — |
| 25 | 19 | 0 | 0.0000 | — | — |
| 26 | 20 | 0 | 0.0000 | — | — |
| 27 | 12 | 0 | 0.0000 | — | — |
| 28 | 19 | 0 | 0.0000 | — | — |
| 29 | 18 | 0 | 0.0000 | — | — |

## Atom spectrograms (means)

Full band (736 rows ≈ 12.2–4504 Hz):

![all means full](plots/all_means_full.png)

Cropped to **0–500 Hz** (≈12.2–500.5 Hz):

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Atom 0

![atom 0](plots/per_atom/mean_000_0_500Hz.png)

### Atom 1

![atom 1](plots/per_atom/mean_001_0_500Hz.png)

### Atom 2

![atom 2](plots/per_atom/mean_002_0_500Hz.png)

### Atom 3

![atom 3](plots/per_atom/mean_003_0_500Hz.png)

### Atom 4

![atom 4](plots/per_atom/mean_004_0_500Hz.png)

### Atom 5

![atom 5](plots/per_atom/mean_005_0_500Hz.png)

### Atom 6

![atom 6](plots/per_atom/mean_006_0_500Hz.png)

### Atom 7

![atom 7](plots/per_atom/mean_007_0_500Hz.png)

### Atom 8

![atom 8](plots/per_atom/mean_008_0_500Hz.png)

### Atom 9

![atom 9](plots/per_atom/mean_009_0_500Hz.png)

### Atom 10

![atom 10](plots/per_atom/mean_010_0_500Hz.png)

### Atom 11

![atom 11](plots/per_atom/mean_011_0_500Hz.png)

### Atom 12

![atom 12](plots/per_atom/mean_012_0_500Hz.png)

### Atom 13

![atom 13](plots/per_atom/mean_013_0_500Hz.png)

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

