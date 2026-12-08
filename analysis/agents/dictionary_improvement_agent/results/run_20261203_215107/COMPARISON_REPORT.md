# Initial vs Final Dictionary Comparison

- **Run:** `analysis/agents/dictionary_improvement_agent/results/run_20261203_215107`
- **Store:** `/tmp/dict_improv_run3`
- **Initial:** `v0001` (29 atoms)
- **Final:** `v0004` (23 atoms)
- **Eval:** 10 × 45-min spans from `selected_2023_spans.csv` (normalized placement)
- **Agent split:** year=2023, n_train=2, n_test=2, seed=0, dataset=`887b4f89bf8b`
- **Atoms dropped:** `[0, 14, 17, 102, 107, 115]`
- **Atoms added:** `none`
- **Atoms kept:** 23

## Verdict

On live GPU placement over the 10×2023 spans, **initial (v1) is preferred**: coverage 0.7050 → 0.6773, mean_unexplained 0.2419 → 0.2497, min_hour_coverage 0.6493 → 0.6166. The agent accepted v2–v4 under heuristic ScoreCard bumps that did not match GPU scoring.

## Aggregate metrics (10 × 2023 spans)

| metric | initial (v1) | final (v4) | delta |
| --- | ---: | ---: | ---: |
| coverage | 0.7050 | 0.6773 | -0.0277 |
| mean_unexplained | 0.2419 | 0.2497 | +0.0078 |
| median_unexplained | 0.2324 | 0.2400 | +0.0077 |
| mean_runner_up_gap | 0.0577 | 0.0539 | -0.0039 |
| median_runner_up_gap | 0.0181 | 0.0123 | -0.0059 |
| effective_atoms | 27.0000 | 23.0000 | -4.0000 |
| min_hour_coverage | 0.6493 | 0.6166 | -0.0327 |

## Agent test-hour metrics (2 spans used by the loop)

| metric | initial (v1) | final (v4) | delta |
| --- | ---: | ---: | ---: |
| coverage | 0.7025 | 0.6505 | -0.0520 |
| mean_unexplained | 0.2318 | 0.2466 | +0.0148 |
| median_unexplained | 0.2233 | 0.2344 | +0.0111 |
| mean_runner_up_gap | 0.0672 | 0.0640 | -0.0032 |
| median_runner_up_gap | 0.0193 | 0.0121 | -0.0072 |
| effective_atoms | 24.0000 | 21.0000 | -3.0000 |
| min_hour_coverage | 0.6748 | 0.6169 | -0.0579 |

## Per-span coverage (10 × 2023)

| hour | initial | final | delta |
| ---: | ---: | ---: | ---: |
| 0 | 0.7084 | 0.7158 | +0.0074 |
| 1 | 0.6761 | 0.6751 | -0.0010 |
| 2 | 0.6588 | 0.6311 | -0.0276 |
| 3 | 0.6748 | 0.6169 | -0.0579 |
| 4 | 0.7095 | 0.6459 | -0.0636 |
| 5 | 0.7302 | 0.6842 | -0.0461 |
| 6 | 0.7755 | 0.7589 | -0.0166 |
| 7 | 0.7271 | 0.7066 | -0.0205 |
| 8 | 0.6493 | 0.6166 | -0.0327 |
| 9 | 0.7402 | 0.7217 | -0.0186 |

## Coverage per atom

Overall: initial coverage=0.7050 (14638 placements, 29 motifs) → final coverage=0.6773 (14459 placements, 23 motifs).

![Coverage per atom](coverage_per_atom.png)

## Runner-up gap analysis

Gap = `explained(winner) − explained(best other motif)` near each placement. Smaller gaps mean near-duplicate / poorly separated atoms.

![Mean runner-up gap per atom](runner_up_gap_per_atom.png)

- Mean of per-placement gaps: 0.0577 → 0.0539
- Median of per-placement gaps: 0.0181 → 0.0123
- Atoms with mean_gap < 0.05: **10** → **6**

### Tight pairs (mean_gap < 0.05)

| dict | motif | n_placements | cov_frac | mean_gap | median_gap | top_runner_up |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| initial | 106 | 1988 | 0.0907 | 0.0120 | 0.0019 | 8 |
| initial | 111 | 1117 | 0.0509 | 0.0125 | 0.0024 | 106 |
| initial | 102 | 338 | 0.0170 | 0.0146 | 0.0088 | 106 |
| initial | 117 | 519 | 0.0237 | 0.0343 | 0.0200 | 102 |
| initial | 113 | 578 | 0.0264 | 0.0367 | 0.0067 | 102 |
| initial | 118 | 153 | 0.0070 | 0.0383 | 0.0223 | 113 |
| initial | 116 | 322 | 0.0147 | 0.0400 | 0.0130 | 112 |
| initial | 107 | 196 | 0.0107 | 0.0446 | 0.0269 | 111 |
| initial | 112 | 748 | 0.0341 | 0.0481 | 0.0249 | 111 |
| initial | 1 | 895 | 0.0408 | 0.0498 | 0.0151 | 19 |
| final | 106 | 3519 | 0.1605 | 0.0111 | 0.0030 | 8 |
| final | 111 | 838 | 0.0382 | 0.0219 | 0.0052 | 106 |
| final | 8 | 2765 | 0.1261 | 0.0260 | 0.0109 | 106 |
| final | 118 | 511 | 0.0233 | 0.0341 | 0.0152 | 111 |
| final | 117 | 680 | 0.0310 | 0.0389 | 0.0179 | 106 |
| final | 116 | 452 | 0.0206 | 0.0468 | 0.0217 | 112 |

### Top atoms by coverage

| rank | motif_init | cov_init | motif_final | cov_final |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 0.1377 | 106 | 0.1605 |
| 2 | 106 | 0.0907 | 8 | 0.1261 |
| 3 | 111 | 0.0509 | 1 | 0.0454 |
| 4 | 1 | 0.0408 | 112 | 0.0418 |
| 5 | 112 | 0.0341 | 111 | 0.0382 |
| 6 | 110 | 0.0304 | 117 | 0.0310 |
| 7 | 100 | 0.0289 | 110 | 0.0251 |
| 8 | 113 | 0.0264 | 118 | 0.0233 |
| 9 | 19 | 0.0260 | 116 | 0.0206 |
| 10 | 117 | 0.0237 | 104 | 0.0200 |

## Per-motif coverage and runner-up gaps

Field meanings:

- **motif** — motif / atom id in the dictionary.
- **width** — template width in spectrogram time columns.
- **n_init / n_final** — number of accepted placements of that motif on the test hours (initial vs final dictionary).
- **cov_init / cov_final** — fraction of all test-hour time columns covered by that motif's placements (`n_placements × width / total_columns`).
- **mean_gap_init / mean_gap_final** — mean runner-up gap on that motif's placements: `explained(winner) − explained(best other motif)` near the placement column (higher = more distinctive).
- **med_gap_init / med_gap_final** — median of the same runner-up gap.
- **top_RU_init / top_RU_final** — motif id that is most often the runner-up (second-best) for this motif's placements.

| motif | width | n_init | n_final | cov_init | cov_final | mean_gap_init | mean_gap_final | med_gap_init | med_gap_final | top_RU_init | top_RU_final |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 13 | 122 | 0 | 0.0072 |  | 0.0711 |  | 0.0520 |  | 109 |  |
| 1 | 10 | 895 | 996 | 0.0408 | 0.0454 | 0.0498 | 0.0684 | 0.0151 | 0.0313 | 19 | 19 |
| 3 | 13 | 287 | 130 | 0.0170 | 0.0077 | 0.1987 | 0.2087 | 0.1103 | 0.1633 | 8 | 111 |
| 8 | 10 | 3020 | 2765 | 0.1377 | 0.1261 | 0.0634 | 0.0260 | 0.0203 | 0.0109 | 106 | 106 |
| 11 | 14 | 36 | 23 | 0.0023 | 0.0015 | 0.3785 | 0.2507 | 0.4036 | 0.2474 | 106 | 106 |
| 13 | 12 | 147 | 84 | 0.0080 | 0.0046 | 0.2361 | 0.3237 | 0.1406 | 0.2523 | 106 | 106 |
| 14 | 14 | 63 | 0 | 0.0040 |  | 0.0744 |  | 0.0585 |  | 1 |  |
| 17 | 18 | 7 | 0 | 0.0006 |  | 0.1508 |  | 0.1597 |  | 1 |  |
| 19 | 12 | 475 | 170 | 0.0260 | 0.0093 | 0.0868 | 0.0950 | 0.0599 | 0.0782 | 1 | 1 |
| 100 | 16 | 396 | 259 | 0.0289 | 0.0189 | 0.1752 | 0.1600 | 0.1396 | 0.1384 | 101 | 106 |
| 101 | 14 | 194 | 58 | 0.0124 | 0.0037 | 0.1429 | 0.0769 | 0.1279 | 0.0778 | 106 | 106 |
| 102 | 11 | 338 | 0 | 0.0170 |  | 0.0146 |  | 0.0088 |  | 106 |  |
| 103 | 11 | 415 | 345 | 0.0208 | 0.0173 | 0.0626 | 0.0610 | 0.0637 | 0.0620 | 105 | 105 |
| 104 | 11 | 409 | 398 | 0.0205 | 0.0200 | 0.0611 | 0.0949 | 0.0238 | 0.0609 | 114 | 114 |
| 105 | 10 | 183 | 274 | 0.0083 | 0.0125 | 0.0941 | 0.2274 | 0.1148 | 0.2555 | 103 | 103 |
| 106 | 10 | 1988 | 3519 | 0.0907 | 0.1605 | 0.0120 | 0.0111 | 0.0019 | 0.0030 | 8 | 8 |
| 107 | 12 | 196 | 0 | 0.0107 |  | 0.0446 |  | 0.0269 |  | 111 |  |
| 108 | 11 | 393 | 253 | 0.0197 | 0.0127 | 0.0528 | 0.0808 | 0.0220 | 0.0528 | 112 | 116 |
| 109 | 10 | 497 | 426 | 0.0227 | 0.0194 | 0.0633 | 0.1520 | 0.0188 | 0.0720 | 0 | 106 |
| 110 | 10 | 666 | 551 | 0.0304 | 0.0251 | 0.0715 | 0.0816 | 0.0361 | 0.0517 | 8 | 8 |
| 111 | 10 | 1117 | 838 | 0.0509 | 0.0382 | 0.0125 | 0.0219 | 0.0024 | 0.0052 | 106 | 106 |
| 112 | 10 | 748 | 917 | 0.0341 | 0.0418 | 0.0481 | 0.0813 | 0.0249 | 0.0385 | 111 | 111 |
| 113 | 10 | 578 | 275 | 0.0264 | 0.0125 | 0.0367 | 0.0887 | 0.0067 | 0.0414 | 102 | 118 |
| 114 | 10 | 354 | 412 | 0.0161 | 0.0188 | 0.0537 | 0.0694 | 0.0356 | 0.0298 | 110 | 104 |
| 115 | 17 | 7 | 0 | 0.0005 |  | 0.2830 |  | 0.2987 |  | 119 |  |
| 116 | 10 | 322 | 452 | 0.0147 | 0.0206 | 0.0400 | 0.0468 | 0.0130 | 0.0217 | 112 | 112 |
| 117 | 10 | 519 | 680 | 0.0237 | 0.0310 | 0.0343 | 0.0389 | 0.0200 | 0.0179 | 102 | 106 |
| 118 | 10 | 153 | 511 | 0.0070 | 0.0233 | 0.0383 | 0.0341 | 0.0223 | 0.0152 | 113 | 111 |
| 119 | 11 | 113 | 123 | 0.0057 | 0.0062 | 0.1471 | 0.1281 | 0.0876 | 0.0635 | 109 | 106 |

## Agent train / test hours

### Train

| span_id | file | start_sec | span_start_utc | n_songs |
| --- | --- | --- | --- | --- |
| 0 | SOCAL_H_75_HE_230102_190717_df20 | 10830.0 | 2023-01-02 22:07:47.000000000 | 2 |
| 1 | SOCAL_H_75_HE_230124_083102_df20 | 20070.0 | 2023-01-24 14:05:32.000000000 | 2 |

### Test

| span_id | file | start_sec | span_start_utc | n_songs |
| --- | --- | --- | --- | --- |
| 5 | SOCAL_H_75_HE_230417_073832_df20 | 9180.0 | 2023-04-17 10:11:32.000000000 | 2 |
| 3 | SOCAL_H_75_HE_230303_075832_df20 | 20662.41 | 2023-03-03 13:42:54.406550374 | 3 |

## Note on agent-loop metrics

During the agent run, tool-returned ScoreCards after Build used heuristic metric bumps (coverage rose by fixed increments). The numbers in this report are **live GPU placements** with `normalize=True` and are the authoritative comparison.
