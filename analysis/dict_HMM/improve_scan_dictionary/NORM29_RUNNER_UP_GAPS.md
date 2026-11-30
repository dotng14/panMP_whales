# Runner-Up Gaps for the 29-Motif Normalized Dictionary (Iter 10)

For each of the **29 motifs** in the expanded normalized dictionary (`results/unnorm_vs_norm_10x/norm_expanded_20/atoms_10x_iter10/`), this table reports the **average and median gap to the runner-up motif** and the **most common runner-up motif** across all 14,732 accepted placements on the 10 2023 spans.

- **Gap definition:** `gap = unexplained(runner_up) - unexplained(winner) = explained_frac(winner) - explained_frac(runner_up)` at the placement's start column. A smaller gap means the runner-up fits nearly as well as the winner.
- Source CSV: `results/unnorm_vs_norm_10x/norm_expanded_20/runner_up_gaps.csv`.

## Per-Motif Runner-Up Table (Sorted by Increasing Mean Gap)

| motif | width | placements | mean unexp | mean gap | median gap | most common runner-up | runner-up % | 2nd runner-up (%) |
|---|---:|---:|---:|---:|---:|---|---:|---|
| **M106** | 10 | 1,683 | 0.253 | **0.029** | 0.004 | **M111** (916) | 54.4% | M008 (9.0%) |
| **M111** | 10 | 1,357 | 0.247 | **0.032** | 0.004 | **M106** (434) | 32.0% | M008 (16.4%) |
| M102 | 11 | 308 | 0.271 | 0.056 | 0.020 | M106 (121) | 39.3% | M116 (16.6%) |
| M113 | 10 | 539 | 0.254 | 0.062 | 0.013 | M111 (112) | 20.8% | M001 (16.1%) |
| M114 | 10 | 581 | 0.257 | 0.100 | 0.052 | M104 (238) | 41.0% | M110 (25.3%) |
| M008 | 10 | 2,679 | 0.229 | 0.108 | 0.047 | M106 (722) | 27.0% | M111 (17.3%) |
| M107 | 12 | 152 | 0.260 | 0.113 | 0.065 | M112 (87) | 57.2% | M111 (19.7%) |
| M116 | 10 | 633 | 0.256 | 0.117 | 0.048 | M111 (114) | 18.0% | M112 (16.4%) |
| M103 | 11 | 417 | 0.135 | 0.121 | 0.105 | M105 (405) | 97.1% | M106 (1.2%) |
| M104 | 11 | 337 | 0.275 | 0.127 | 0.095 | M114 (205) | 60.8% | M000 (15.1%) |
| M112 | 10 | 779 | 0.247 | 0.129 | 0.069 | M107 (363) | 46.6% | M111 (21.8%) |
| M108 | 11 | 325 | 0.248 | 0.130 | 0.092 | M001 (76) | 23.4% | M107 (17.2%) |
| M118 | 10 | 553 | 0.244 | 0.137 | 0.094 | M113 (173) | 31.3% | M019 (25.3%) |
| M019 | 12 | 381 | 0.222 | 0.144 | 0.115 | M118 (185) | 48.6% | M001 (32.8%) |
| M117 | 10 | 610 | 0.245 | 0.160 | 0.109 | M116 (165) | 27.0% | M102 (17.4%) |
| M001 | 10 | 715 | 0.259 | 0.163 | 0.120 | M019 (211) | 29.5% | M111 (12.2%) |
| M014 | 14 | 37 | 0.232 | 0.165 | 0.143 | M113 (13) | 35.1% | M114 (29.7%) |
| M101 | 14 | 192 | 0.233 | 0.169 | 0.153 | M106 (127) | 66.1% | M008 (4.7%) |
| M000 | 13 | 109 | 0.270 | 0.180 | 0.160 | M104 (54) | 49.5% | M109 (43.1%) |
| M109 | 10 | 459 | 0.260 | 0.191 | 0.125 | M000 (150) | 32.7% | M119 (18.3%) |
| M119 | 11 | 186 | 0.282 | 0.199 | 0.091 | M106 (59) | 31.7% | M109 (19.9%) |
| M110 | 10 | 654 | 0.241 | 0.200 | 0.148 | M114 (221) | 33.8% | M111 (30.0%) |
| M003 | 13 | 275 | 0.262 | 0.215 | 0.133 | M111 (142) | 51.6% | M008 (18.2%) |
| M017 | 18 | 5 | 0.201 | 0.251 | 0.259 | M001 (3) | 60.0% | M108 (20.0%) |
| M011 | 14 | 34 | 0.282 | 0.413 | 0.435 | M106 (32) | 94.1% | M109 (2.9%) |
| M013 | 12 | 146 | 0.284 | 0.419 | 0.470 | M106 (118) | 80.8% | M008 (6.2%) |
| M115 | 17 | 8 | 0.303 | 0.426 | 0.378 | M119 (4) | 50.0% | M106 (25.0%) |
| M105 | 10 | 183 | 0.061 | 0.439 | 0.582 | M103 (183) | 100.0% | — |
| **M100** | 16 | 395 | 0.175 | **0.790** | 0.802 | M117 (382) | 96.7% | M008 (2.0%) |

## Key Takeaways

- **Strongest merge candidate (near-duplicates):** `M106` ↔ `M111` are mutual top runner-ups with tiny gaps (`mean_gap = 0.029` / `0.032`, `median_gap = 0.004`).
- **Other mutual top runner-up pairs:**
  - `M114` ↔ `M104` (`mean_gap = 0.100` / `0.127`; 41.0% / 60.8%)
  - `M107` ↔ `M112` (`mean_gap = 0.113` / `0.129`; 57.2% / 46.6%)
  - `M103` ↔ `M105` (`mean_gap = 0.121` / `0.439`; 97.1% / 100.0% — distinct, sharp motifs that share the same neighborhood)
- **Most isolated / distinctive motifs:** `M100` (`mean_gap = 0.790`), `M105` (`0.439`), `M115` (`0.426`), `M013` (`0.419`), and `M011` (`0.413`).
- **Well-separated overall:** 25 of the 29 motifs have a mean runner-up gap `>= 0.10`.
