# High Energy Ratio Segments with Few Detected Motifs

This note examines all **360 windows** (75 s each, 450 minutes total) across the 10 song-rich 2023 spans in `selected_2023_spans.csv`, comparing each window's **50–500 Hz whitened energy ratio** against the number of motifs detected by:

1. **Normalized 29-motif dictionary (expanded + 10x refined)** — `results/unnorm_vs_norm_10x/norm_expanded_20/placements_10x_iter10.json`
2. **Normalized 9-motif dictionary (10x refined)** — `results/unnorm_vs_norm_10x/placements_iter10.json`
3. **Unnormalized 9-motif dictionary (10x refined)** — `results/unnorm_vs_norm_10x/placements_iter10.json`

Source data: `results/unnorm_vs_norm_10x/window_energy_vs_motifs.csv`.

## Summary Finding

- **Normalized 29-motif dictionary (new):** **No high-energy / low-motif segments remain.** Every single one of the 360 windows has at least **29 detected motifs** and at least **51.2% column coverage** (mean **40.9 motifs/window**, mean coverage **0.707**, std **0.071**).
- **Normalized 9-motif dictionary (previous):** Minimum was **15 motifs** (28.2% coverage), with 5 high-ratio windows (`>= 0.35`) having 24–26 motifs.
- **Unnormalized 9-motif dictionary:** **36 windows** (all of Span 0 on `2023-01-02`) had high 50–500 Hz energy ratios (mean 0.300, up to 0.410) yet almost no detected motifs (**mean 0.83 motifs/window**, mostly 0).

## Distribution Across All 360 Windows

| dictionary | mean motifs | min motifs | max motifs | mean coverage | min coverage | std coverage |
|---|---:|---:|---:|---:|---:|---:|
| **Normalized 29-motif (iter 10)** | **40.9** | **29** | **51** | **0.707** | **0.512** | **0.071** |
| Normalized 9-motif (iter 10) | 34.5 | 15 | 50 | 0.603 | 0.282 | 0.121 |
| Unnormalized 9-motif (iter 10) | 30.2 | 0 | 50 | 0.526 | 0.000 | 0.213 |

## Per-Span Overview

| span_id | date | mean 50–500 Hz ratio | max ratio | norm-29 motifs (mean / min) | norm-29 mean cov | norm-9 mean motifs | unnorm-9 mean motifs |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | 2023-01-02 | 0.300 | 0.410 | **40.9 / 32** | **0.711** | 34.8 | 0.8 |
| 1 | 2023-01-24 | 0.173 | 0.211 | **38.7 / 29** | **0.682** | 27.8 | 26.8 |
| 2 | 2023-02-09 | 0.126 | 0.175 | **37.4 / 32** | **0.662** | 28.6 | 27.4 |
| 3 | 2023-03-03 | 0.278 | 0.348 | **38.0 / 31** | **0.671** | 27.5 | 26.9 |
| 4 | 2023-03-27 | 0.211 | 0.287 | **40.4 / 30** | **0.716** | 29.5 | 28.7 |
| 5 | 2023-04-17 | 0.196 | 0.234 | **41.5 / 35** | **0.726** | 36.7 | 36.3 |
| 6 | 2023-09-29 | 0.117 | 0.203 | **46.4 / 40** | **0.776** | 44.6 | 42.4 |
| 7 | 2023-11-17 | 0.244 | 0.724 | **43.4 / 30** | **0.724** | 42.3 | 41.1 |
| 8 | 2023-12-04 | 0.598 | 0.820 | **38.1 / 30** | **0.654** | 31.6 | 31.1 |
| 9 | 2023-12-28 | 0.370 | 0.702 | **44.4 / 35** | **0.745** | 41.1 | 40.6 |

## Lowest-Motif Windows Under the New 29-Motif Dictionary

Among windows with high 50–500 Hz energy ratio (`>= 0.35`), only **2 windows** have `<= 30` motifs, and both still have **30 motifs** and **> 51% coverage**:

| span_id | date | w_idx | offset (min) | 50–500 Hz ratio | norm-29 motifs | norm-29 coverage | norm-9 motifs |
|---:|---|---:|---:|---:|---:|---:|---:|
| 8 | 2023-12-04 | 11 | 13.75 | 0.624 | 30 | 0.512 | 28 |
| 7 | 2023-11-17 | 33 | 41.25 | 0.521 | 30 | 0.539 | 28 |

Across all 360 windows regardless of energy ratio, the lowest motif count is **29** (Span 1, `2023-01-24`, w_idx 17, coverage **0.517**, up from 22 motifs under the 9-motif normalized dictionary).
