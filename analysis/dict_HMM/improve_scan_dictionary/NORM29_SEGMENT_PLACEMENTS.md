# Sample 35-Second Spectrograms with 29-Motif Normalized Placements (0–500 Hz)

This note shows **6 representative 35-second segments** from different 2023 dates (`selected_2023_spans.csv`), with the **29-motif expanded normalized dictionary (iter 10)** placements overlaid above each 0–500 Hz whitened spectrogram (`jet` colormap) and dotted vertical lines marking placement boundaries.

At 35 seconds per panel, full phrases and motif transitions are visible while individual call contours and harmonics remain sharp.

## Segment Summary

| # | segment | coverage | placements | distinct motifs |
|---:|---|---:|---:|---:|
| 1 | Span 1 (`2023-01-24`, w=14, 0–35 s) — previously lowest-coverage window | 0.744 | 19 | 13 |
| 2 | Span 0 (`2023-01-02`, w=22, 20–55 s) — where unnormalized had 0 motifs | 0.740 | 20 | 15 |
| 3 | Span 3 (`2023-03-03`, w=15, 10–45 s) — spring song phrases | 0.814 | 21 | 11 |
| 4 | Span 6 (`2023-09-29`, w=25, 0–35 s) — high-coverage fall song | 0.737 | 21 | 4 |
| 5 | Span 8 (`2023-12-04`, w=5, 10–45 s) — high 50–500 Hz energy ratio | 0.681 | 19 | 11 |
| 6 | Span 9 (`2023-12-28`, w=11, 20–55 s) — late-December song phrases | 0.628 | 18 | 8 |

---

## 1. Span 1 (`2023-01-24`, w=14, 0–35 s) — Previously Lowest-Coverage Window

![Span 1 Jan 24](results/unnorm_vs_norm_10x/norm29_segments/01_span1_jan24.png)

## 2. Span 0 (`2023-01-02`, w=22, 20–55 s) — Where Unnormalized Had 0 Motifs

![Span 0 Jan 02](results/unnorm_vs_norm_10x/norm29_segments/02_span0_jan02.png)

## 3. Span 3 (`2023-03-03`, w=15, 10–45 s) — Spring Song Phrases

![Span 3 Mar 03](results/unnorm_vs_norm_10x/norm29_segments/03_span3_mar03.png)

## 4. Span 6 (`2023-09-29`, w=25, 0–35 s) — High-Coverage Fall Song

![Span 6 Sep 29](results/unnorm_vs_norm_10x/norm29_segments/04_span6_sep29.png)

## 5. Span 8 (`2023-12-04`, w=5, 10–45 s) — High 50–500 Hz Energy Ratio

![Span 8 Dec 04](results/unnorm_vs_norm_10x/norm29_segments/05_span8_dec04.png)

## 6. Span 9 (`2023-12-28`, w=11, 20–55 s) — Late-December Song Phrases

![Span 9 Dec 28](results/unnorm_vs_norm_10x/norm29_segments/06_span9_dec28.png)
