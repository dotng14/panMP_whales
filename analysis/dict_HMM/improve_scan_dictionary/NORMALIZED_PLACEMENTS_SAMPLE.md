# Sample Spectrograms with Normalized Motif Placements (0–500 Hz)

This note shows **6 representative 75-second windows** from the 10 2023 spans (`selected_2023_spans.csv`), with the **10x-refined normalized 9-motif dictionary** placements overlaid on top of each 0–500 Hz whitened spectrogram (`jet` colormap).

The goal is to see whether the ~40% uncovered columns are mostly background/silence, or whether there are **real whale calls that need additional motifs**.

## Key Observation

In 4 of the 6 sample windows, the **uncovered columns have far higher 50–500 Hz energy than the covered columns** (3× to 795× higher mean column energy):

| sample | window | norm coverage | norm motifs | 50–500 Hz ratio | mean 50–500 Hz col energy (covered) | mean 50–500 Hz col energy (uncovered) | uncov / cov |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Span 1 (`2023-01-24`, w=14) — lowest cov | 0.282 | 15 | 0.146 | 481.2 | 69,269.1 | **143.9×** |
| 2 | Span 8 (`2023-12-04`, w=5) — high ratio | 0.458 | 24 | 0.770 | 540.1 | 1,641.5 | **3.0×** |
| 3 | Span 0 (`2023-01-02`, w=22) — unnorm had 0 | 0.617 | 36 | 0.386 | 68.0 | 54,069.5 | **795.5×** |
| 4 | Span 3 (`2023-03-03`, w=15) — median cov | 0.591 | 33 | 0.251 | 115.6 | 42,722.8 | **369.7×** |
| 5 | Span 6 (`2023-09-29`, w=25) — high cov | 0.833 | 49 | 0.123 | 69.9 | 70.5 | 1.0× |
| 6 | Span 9 (`2023-12-28`, w=11) — high cov | 0.808 | 49 | 0.193 | 63.8 | 100.6 | 1.6× |

**Interpretation:** Yes — **more motifs are needed** (and/or `M008` is absorbing too much low-energy background while distinct high-energy call shapes remain uncovered).

---

## 1. Lowest Coverage Window (Span 1, `2023-01-24`, cov = 0.282)

![Lowest coverage window](results/unnorm_vs_norm_10x/sample_spectrograms/01_low_cov.png)

## 2. High 50–500 Hz Energy Ratio, Moderate Coverage (Span 8, `2023-12-04`, ratio = 0.770, cov = 0.458)

![High energy ratio window](results/unnorm_vs_norm_10x/sample_spectrograms/02_high_ratio_span8.png)

## 3. Span 0 (`2023-01-02`, cov = 0.617 — where Unnormalized had 0 Motifs)

![Span 0 window](results/unnorm_vs_norm_10x/sample_spectrograms/03_span0_unnorm_zero.png)

## 4. Typical Median-Coverage Window (Span 3, `2023-03-03`, cov = 0.591)

![Median coverage window](results/unnorm_vs_norm_10x/sample_spectrograms/04_median_cov_span3.png)

## 5. High-Coverage Window (Span 6, `2023-09-29`, cov = 0.833)

![High coverage Span 6](results/unnorm_vs_norm_10x/sample_spectrograms/05_high_cov_span6.png)

## 6. High-Coverage Window (Span 9, `2023-12-28`, cov = 0.808)

![High coverage Span 9](results/unnorm_vs_norm_10x/sample_spectrograms/06_high_cov_span9.png)
