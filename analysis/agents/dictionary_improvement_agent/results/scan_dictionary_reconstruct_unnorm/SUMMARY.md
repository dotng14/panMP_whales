# Reconstructed `scan_dictionary` (unnormalized)

The dictionary used for the 20-year Site H scan, adapted for 10 kHz `df20` the same way
`place.load_dictionary` does: truncate to **736 rows** (~12 Hz–4.5 kHz) and
**QR-reorthonormalize** components. Placement uses **`normalize=False`**.

## Source

Original (200 kHz / 1637-row GPL atoms):

`/home/yfreund/whale_processing/result/LeiData/SOCAL_H_76_230427_014845.x.limited_overlap_k1_w40_pc5_tau04_m8x32_refine2`

- Limited-overlap DL on Lei3 (`SOCAL_H_76_230427_014845.x`): `k=1`, `w_max=40`,
  `n_components=5`, `tau=0.4`, `refine_iters=2`, seed 0
- Training coverage (GPL hi-rate): **0.7609**,
  35 motifs, 1336 placements
- **No per-patch normalization** (classic unnormalized atoms)

10 kHz reconstruction: `analysis/agents/dictionary_improvement_agent/results/scan_dictionary_reconstruct_unnorm/dictionary_10kHz`  
Motif ids: `[0, 1, 3, 10, 11, 13, 14, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 35, 36, 38, 39, 40, 41, 42, 43, 44, 46, 49]`

### Re-learn attempt

Current `python -m analysis.dictionary_learning_limited_overlap` with
`--no-normalize-patches --m 32` and the documented knobs stopped at **9 motifs /
coverage 0.705** in one pass — it does **not** reproduce the saved 35-motif run.
Artifacts from that attempt are under `analysis/agents/dictionary_improvement_agent/results/scan_dictionary_reconstruct_unnorm/dictionary`. This report uses the
**original saved atoms**.

## Scores on Lei scan segments (`df20`)

| split | normalize | coverage | median_runner_up_gap | effective_atoms | n_placements | mean_unexplained |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **Lei3 (train / learn file)** | **False** | 0.6345 | 0.0012 | 28 | 1137 | 0.2522 |
| **Lei2 (test)** | **False** | 0.4513 | 0.0020 | 24 | 815 | 0.2773 |
| Lei3 | True | 0.0000 | nan | 0 | 0 | nan |
| Lei2 | True | 0.0000 | nan | 0 | 0 | nan |

Lei2 = `start_sec=69750` (01:11:15 UTC); Lei3 = `72000` (01:48:45 UTC); each 2250 s.

`normalize=True` collapses coverage (as in the Jan 2023 hour note): these atoms were
trained and scanned **without** patch normalization.

## Per-motif — Lei2 (`normalize=False`)

| atom | width | placements | cov_frac | median_gap | mean_unexp |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 21 | 10 | 121 | 0.0662 | 0.0011 | 0.2285 |
| 32 | 10 | 72 | 0.0394 | 0.0046 | 0.2850 |
| 20 | 10 | 49 | 0.0268 | 0.0006 | 0.2237 |
| 24 | 10 | 49 | 0.0268 | 0.0014 | 0.2279 |
| 46 | 10 | 47 | 0.0257 | 0.0035 | 0.3184 |
| 49 | 10 | 41 | 0.0224 | 0.0285 | 0.3377 |
| 43 | 10 | 38 | 0.0208 | 0.0354 | 0.3204 |
| 40 | 10 | 36 | 0.0197 | 0.0016 | 0.2979 |
| 19 | 10 | 33 | 0.0181 | 0.0010 | 0.2376 |
| 27 | 10 | 30 | 0.0164 | 0.0018 | 0.2585 |
| 33 | 10 | 30 | 0.0164 | 0.0066 | 0.3071 |
| 26 | 10 | 26 | 0.0142 | 0.0006 | 0.2837 |
| 44 | 10 | 25 | 0.0137 | 0.0604 | 0.3344 |
| 28 | 10 | 22 | 0.0120 | 0.0014 | 0.2564 |
| 22 | 10 | 21 | 0.0115 | 0.0015 | 0.2641 |
| 31 | 10 | 21 | 0.0115 | 0.0049 | 0.3108 |
| 25 | 10 | 17 | 0.0093 | 0.0003 | 0.2464 |
| 3 | 13 | 13 | 0.0093 | 0.0236 | 0.3081 |
| 38 | 10 | 16 | 0.0088 | 0.0048 | 0.3132 |
| 35 | 10 | 15 | 0.0082 | 0.0108 | 0.3062 |
| 42 | 10 | 13 | 0.0071 | 0.0022 | 0.3070 |
| 39 | 10 | 12 | 0.0066 | 0.0241 | 0.3262 |
| 18 | 10 | 11 | 0.0060 | 0.0021 | 0.2538 |
| 36 | 10 | 10 | 0.0055 | 0.0138 | 0.2957 |
| 30 | 10 | 8 | 0.0044 | 0.0008 | 0.2741 |
| 14 | 11 | 7 | 0.0042 | 0.3467 | 0.3318 |
| 17 | 18 | 4 | 0.0039 | 0.1243 | 0.3481 |
| 29 | 10 | 7 | 0.0038 | 0.0005 | 0.2576 |
| 1 | 10 | 6 | 0.0033 | 0.3190 | 0.3410 |
| 23 | 10 | 6 | 0.0033 | 0.0009 | 0.2864 |
| 0 | 13 | 4 | 0.0028 | 0.1352 | 0.3183 |
| 41 | 10 | 4 | 0.0022 | 0.0015 | 0.2962 |
| 10 | 15 | 1 | 0.0008 | 0.0341 | 0.3701 |
| 11 | 14 | 0 | 0.0000 | — | — |
| 13 | 16 | 0 | 0.0000 | — | — |

## Per-motif — Lei3 (`normalize=False`)

| atom | width | placements | cov_frac | median_gap | mean_unexp |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 21 | 10 | 174 | 0.0952 | 0.0009 | 0.2230 |
| 20 | 10 | 96 | 0.0525 | 0.0010 | 0.2202 |
| 33 | 10 | 62 | 0.0339 | 0.0072 | 0.2796 |
| 19 | 10 | 58 | 0.0317 | 0.0003 | 0.2313 |
| 46 | 10 | 56 | 0.0307 | 0.0024 | 0.2908 |
| 24 | 10 | 51 | 0.0279 | 0.0012 | 0.2299 |
| 27 | 10 | 50 | 0.0274 | 0.0006 | 0.2395 |
| 18 | 10 | 40 | 0.0219 | 0.0009 | 0.2247 |
| 32 | 10 | 40 | 0.0219 | 0.0014 | 0.2727 |
| 40 | 10 | 40 | 0.0219 | 0.0007 | 0.2629 |
| 22 | 10 | 38 | 0.0208 | 0.0009 | 0.2306 |
| 25 | 10 | 36 | 0.0197 | 0.0010 | 0.2399 |
| 26 | 10 | 36 | 0.0197 | 0.0010 | 0.2591 |
| 36 | 10 | 33 | 0.0181 | 0.0016 | 0.2483 |
| 49 | 10 | 31 | 0.0170 | 0.0126 | 0.3151 |
| 31 | 10 | 30 | 0.0164 | 0.0026 | 0.2765 |
| 17 | 18 | 15 | 0.0148 | 0.2404 | 0.1910 |
| 30 | 10 | 27 | 0.0148 | 0.0005 | 0.2495 |
| 35 | 10 | 27 | 0.0148 | 0.0023 | 0.2781 |
| 28 | 10 | 26 | 0.0142 | 0.0007 | 0.2488 |
| 3 | 13 | 18 | 0.0128 | 0.0254 | 0.2679 |
| 41 | 10 | 23 | 0.0126 | 0.0021 | 0.2943 |
| 29 | 10 | 22 | 0.0120 | 0.0009 | 0.2372 |
| 43 | 10 | 19 | 0.0104 | 0.0414 | 0.3085 |
| 39 | 10 | 17 | 0.0093 | 0.0012 | 0.3008 |
| 38 | 10 | 14 | 0.0077 | 0.0003 | 0.2961 |
| 42 | 10 | 14 | 0.0077 | 0.0017 | 0.2681 |
| 1 | 10 | 11 | 0.0060 | 0.0605 | 0.3200 |
| 44 | 10 | 9 | 0.0049 | 0.0253 | 0.3156 |
| 14 | 11 | 8 | 0.0048 | 0.3252 | 0.3029 |
| 0 | 13 | 5 | 0.0036 | 0.0998 | 0.2934 |
| 10 | 15 | 4 | 0.0033 | 0.0284 | 0.2904 |
| 23 | 10 | 6 | 0.0033 | 0.0012 | 0.2842 |
| 13 | 16 | 1 | 0.0009 | 0.3699 | 0.2890 |
| 11 | 14 | 0 | 0.0000 | — | — |

## Atom spectrograms (10 kHz means)

Full band (736 rows ≈ 12.2–4504 Hz):

![all means full](plots/all_means_full.png)

0–500 Hz:

![all means 0–500 Hz](plots/all_means_0_500Hz.png)

## Per-atom means (0–500 Hz)

### Atom 0

![atom 0](plots/per_atom/mean_000_0_500Hz.png)

### Atom 1

![atom 1](plots/per_atom/mean_001_0_500Hz.png)

### Atom 3

![atom 3](plots/per_atom/mean_003_0_500Hz.png)

### Atom 10

![atom 10](plots/per_atom/mean_010_0_500Hz.png)

### Atom 11

![atom 11](plots/per_atom/mean_011_0_500Hz.png)

### Atom 13

![atom 13](plots/per_atom/mean_013_0_500Hz.png)

### Atom 14

![atom 14](plots/per_atom/mean_014_0_500Hz.png)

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

### Atom 35

![atom 35](plots/per_atom/mean_035_0_500Hz.png)

### Atom 36

![atom 36](plots/per_atom/mean_036_0_500Hz.png)

### Atom 38

![atom 38](plots/per_atom/mean_038_0_500Hz.png)

### Atom 39

![atom 39](plots/per_atom/mean_039_0_500Hz.png)

### Atom 40

![atom 40](plots/per_atom/mean_040_0_500Hz.png)

### Atom 41

![atom 41](plots/per_atom/mean_041_0_500Hz.png)

### Atom 42

![atom 42](plots/per_atom/mean_042_0_500Hz.png)

### Atom 43

![atom 43](plots/per_atom/mean_043_0_500Hz.png)

### Atom 44

![atom 44](plots/per_atom/mean_044_0_500Hz.png)

### Atom 46

![atom 46](plots/per_atom/mean_046_0_500Hz.png)

### Atom 49

![atom 49](plots/per_atom/mean_049_0_500Hz.png)

