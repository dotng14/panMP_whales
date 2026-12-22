# How the dict2023 motifs change from year to year

The 17 learned motifs of **dict2023** were carried backward to 2017 and forward to 2026.
Each year the incoming dictionary was scored unchanged on that year's data, then refit
with 10 place-and-refine iterations. This report compares the resulting motif templates
between consecutive years.

## What was done

- **Data per year:** the 10 consecutive hours with the highest minimum hourly mean
  energy ratio, requiring every hour ≥ 0.2. The 10 hours alternate train, test, train, …
  (5 h train + 5 h test).
- **Refit:** place all motifs with the dictionary's pursuit (novelty and diversity gates,
  `k=1`, `tau=0.7`), then rebuild every motif that received at least 3 placements from its
  own placements (mean + 5 principal components). Repeat 10 times. No new motifs are added
  and none are removed, so motif ids are comparable across all years.
- **Backward chain:** dict2023 → 2022 → 2021 → 2020 → 2018 → 2017. 2019 is missing because
  no 10 h range in 2019 clears the 0.2 threshold.
- **Forward chain:** dict2023 → 2024 → 2025 → 2026.
- **Change measure:** 1 − cosine between a motif's mean template in two consecutive years.
  0 means the template is unchanged. A motif that received fewer than 3 placements is not
  refit and shows exactly 0.

## Main results

1. **The motifs change most when leaving 2023.** Mean change per step is 0.25 for
   2022→2023 and 0.21 for 2023→2024, against 0.08–0.16 for every other step. dict2023 is
   the only dictionary actually trained on 2023 data, so both neighbours start from it.
2. **Within a chain, consecutive years are close.** From 2020 to 2022 and from 2024 to
   2026 the mean change per step is 0.08–0.10, and several motifs do not move at all.
3. **A few motifs carry the coverage in every year.** Motifs 46, 54, 52 and 153 (widths
   10–11) and motif 45 (width 31) account for most placements. Motifs 49, 184 and 457 are
   almost never placed and are usually passed through unchanged.
4. **Refitting does not reliably help.** Test coverage fell after the refit in 2017
   (0.578 → 0.411), 2021 (0.467 → 0.448) and 2024 (0.614 → 0.478). In those years the
   incoming dictionary was the better one, and the template changes recorded for that step
   come from a refit that moved away from the data.
5. **Large template changes are not always changes in song shape.** Several refit
   templates pick up a strong band below about 50 Hz that the dict2023 template does not
   have (motif 45 in 2017–2018, motif 54 in 2018). That inflates the change measure, so the
   template strips below should be read together with the numbers.

## Coverage by year

| year | dictionary origin | range start (UTC) | test coverage, incoming | test coverage, after refit |
| ---: | --- | --- | ---: | ---: |
| 2017 | backward, from 2018 | 2017-04-08 05:28:45 | 0.5781 | 0.4108 |
| 2018 | backward, from 2020 | 2018-05-27 10:47:30 | 0.2464 | 0.5208 |
| 2020 | backward, from 2021 | 2020-12-20 01:19:59 | 0.4651 | 0.4800 |
| 2021 | backward, from 2022 | 2021-03-12 02:56:14 | 0.4667 | 0.4476 |
| 2022 | adapted from dict2023 | 2022-01-10 03:45:00 | 0.4387 | 0.5612 |
| 2023 | dict2023, trained on 2023 | — | — | — |
| 2024 | forward, from dict2023 | 2024-02-18 00:36:15 | 0.6136 | 0.4780 |
| 2025 | forward, from 2024 | 2025-01-25 22:43:15 | 0.4671 | 0.5331 |
| 2026 | forward, from 2025 | 2026-03-23 16:28:52 | 0.5231 | 0.5478 |

2018 is the one year where the incoming dictionary clearly fails (0.25) and the refit
recovers it (0.52). 2022, 2025 and 2026 also gain from the refit. 2020 barely changes.

## Change per motif

![motif change heatmap](plots/motif_change_heatmap.png)

Rows are sorted by total change across the eight steps. A 0.000 entry means the motif was
not refit that year.

| motif | width | 2017→2018 | 2018→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 | total |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 14 | 0.000 | 0.286 | 0.038 | 0.356 | 0.525 | 0.272 | 0.142 | 0.105 | 1.724 |
| 51 | 17 | 0.700 | 0.000 | 0.000 | 0.000 | 0.000 | 0.306 | 0.253 | 0.295 | 1.553 |
| 47 | 20 | 0.000 | 0.291 | 0.028 | 0.173 | 0.437 | 0.457 | 0.044 | 0.107 | 1.537 |
| 153 | 11 | 0.201 | 0.199 | 0.069 | 0.285 | 0.263 | 0.164 | 0.237 | 0.116 | 1.535 |
| 46 | 10 | 0.285 | 0.207 | 0.031 | 0.023 | 0.300 | 0.262 | 0.149 | 0.101 | 1.358 |
| 48 | 24 | 0.112 | 0.000 | 0.403 | 0.000 | 0.469 | 0.116 | 0.000 | 0.144 | 1.243 |
| 45 | 31 | 0.000 | 0.173 | 0.103 | 0.143 | 0.268 | 0.172 | 0.134 | 0.215 | 1.208 |
| 52 | 10 | 0.234 | 0.236 | 0.013 | 0.085 | 0.196 | 0.192 | 0.112 | 0.100 | 1.167 |
| 42 | 40 | 0.571 | 0.000 | 0.000 | 0.000 | 0.328 | 0.233 | 0.000 | 0.000 | 1.133 |
| 41 | 38 | 0.114 | 0.000 | 0.118 | 0.191 | 0.345 | 0.353 | 0.000 | 0.000 | 1.121 |
| 43 | 36 | 0.000 | 0.000 | 0.493 | 0.000 | 0.305 | 0.292 | 0.000 | 0.000 | 1.090 |
| 55 | 22 | 0.204 | 0.000 | 0.187 | 0.202 | 0.254 | 0.054 | 0.096 | 0.050 | 1.045 |
| 53 | 24 | 0.000 | 0.199 | 0.049 | 0.168 | 0.119 | 0.157 | 0.147 | 0.188 | 1.027 |
| 54 | 11 | 0.215 | 0.226 | 0.023 | 0.051 | 0.095 | 0.167 | 0.031 | 0.058 | 0.866 |
| 184 | 40 | 0.112 | 0.000 | 0.000 | 0.000 | 0.187 | 0.171 | 0.000 | 0.000 | 0.470 |
| 457 | 39 | 0.000 | 0.000 | 0.000 | 0.000 | 0.234 | 0.095 | 0.000 | 0.000 | 0.329 |
| 49 | 26 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.104 | 0.000 | 0.000 | 0.104 |
| **mean** | | **0.162** | **0.107** | **0.092** | **0.099** | **0.254** | **0.210** | **0.079** | **0.087** | |

### Largest single steps

| change | motif | step |
| ---: | ---: | --- |
| 0.700 | 51 | 2017→2018 |
| 0.571 | 42 | 2017→2018 |
| 0.525 | 50 | 2022→2023 |
| 0.493 | 43 | 2020→2021 |
| 0.469 | 48 | 2022→2023 |
| 0.457 | 47 | 2023→2024 |
| 0.437 | 47 | 2022→2023 |
| 0.403 | 48 | 2020→2021 |

The two 2017→2018 entries belong to the step where the refit lowered coverage, so they
describe a template that moved away from the 2018 data rather than toward it.

### Component subspace

Mean squared cosine of principal angles between the two years' component subspaces
(1 = same subspace). The mean template can stay similar while the subspace moves, and the
reverse also happens: motif 51 keeps subspace overlap 1.00 through 2018→2023 only because
it was never refit in those years.

| motif | 2017→2018 | 2018→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 1.00 | 0.02 | 0.37 | 0.30 | 0.07 | 0.26 | 0.09 | 0.36 |
| 51 | 0.02 | 1.00 | 1.00 | 1.00 | 1.00 | 0.21 | 0.25 | 0.18 |
| 47 | 1.00 | 0.04 | 0.49 | 0.45 | 0.13 | 0.20 | 0.42 | 0.37 |
| 153 | 0.03 | 0.09 | 0.39 | 0.31 | 0.22 | 0.25 | 0.29 | 0.43 |
| 46 | 0.06 | 0.12 | 0.73 | 0.40 | 0.19 | 0.24 | 0.24 | 0.45 |
| 48 | 0.24 | 1.00 | 0.08 | 1.00 | 0.08 | 0.18 | 1.00 | 0.23 |
| 45 | 1.00 | 0.03 | 0.28 | 0.25 | 0.15 | 0.12 | 0.24 | 0.13 |
| 52 | 0.08 | 0.03 | 0.80 | 0.60 | 0.38 | 0.42 | 0.38 | 0.52 |
| 42 | 0.07 | 1.00 | 1.00 | 1.00 | 0.12 | 0.10 | 1.00 | 1.00 |
| 41 | 0.16 | 1.00 | 0.22 | 0.17 | 0.10 | 0.02 | 1.00 | 1.00 |
| 43 | 1.00 | 1.00 | 0.01 | 1.00 | 0.07 | 0.14 | 1.00 | 1.00 |
| 55 | 0.16 | 1.00 | 0.12 | 0.15 | 0.34 | 0.59 | 0.48 | 0.40 |
| 53 | 1.00 | 0.04 | 0.39 | 0.37 | 0.32 | 0.34 | 0.44 | 0.21 |
| 54 | 0.06 | 0.08 | 0.72 | 0.77 | 0.41 | 0.42 | 0.62 | 0.52 |
| 184 | 0.32 | 1.00 | 1.00 | 1.00 | 0.20 | 0.12 | 1.00 | 1.00 |
| 457 | 1.00 | 1.00 | 1.00 | 1.00 | 0.09 | 0.08 | 1.00 | 1.00 |
| 49 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.15 | 1.00 | 1.00 |

## Templates across years

Mean templates of the motifs that carry most of the coverage. Jet colormap, each panel
scaled to its own full range, log frequency axis with ticks at 50, 500 and 5000 Hz.

Motif 46 (width 10) is the most-used motif in most years. Its upsweep stays recognisable
from 2020 onward, while 2018 and 2026 add a strong low-frequency band.

![motif 46](plots/motif_046_years.png)

Motif 45 (width 31) dominates 2023 coverage but is used far less in other years; its
refit templates in 2017 and 2018 are dominated by low-frequency energy.

![motif 45](plots/motif_045_years.png)

Motif 54 (width 11) holds a steady tone in most years; 2018 is the outlier.

![motif 54](plots/motif_054_years.png)

Motif 52 (width 10).

![motif 52](plots/motif_052_years.png)

Motif 47 (width 20).

![motif 47](plots/motif_047_years.png)

Motif 153 (width 11) changes at almost every step (0.07–0.29) and is one of the most
mobile motifs.

![motif 153](plots/motif_153_years.png)

## Sources

- Backward chain: [`../year_chain/SUMMARY.md`](../year_chain/SUMMARY.md), atoms in `../year_chain/atoms/<year>/`
- Forward chain: [`../year_chain_forward/SUMMARY.md`](../year_chain_forward/SUMMARY.md), atoms in `../year_chain_forward/atoms/<year>/`
- 2022 adaptation: [`../dict2022_adapt/SUMMARY.md`](../dict2022_adapt/SUMMARY.md)
- 2023 reference dictionary: `analysis/dictionaries/dict2023/`
- Numbers and plots regenerated by `build_report.py`; raw values in `changes.json`
