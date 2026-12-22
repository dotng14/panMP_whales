# Forward adaptation chain: dict2023 → 2024 → 2025 → 2026

Each year starts from the previous year's adapted atoms (2024 starts from the original dict2023 atoms) and repeats the `dict2022_adapt` procedure: evaluate as-is on the year's 10 h range, then 10 place-and-refine iterations on its 5 train hours.

Ranges are the 10 consecutive hours with the highest minimum hourly mean minute-energy `average_ratio` in that calendar year; every hour is ≥ 0.2.

## Coverage

| year | range (UTC) | min hourly energy | train before → after | test before → after |
| ---: | --- | ---: | --- | --- |
| 2024 | 2024-02-18 00:36:15 → 2024-02-18 09h | 0.326 | 0.6233 → **0.4836** | 0.6136 → **0.4780** |
| 2025 | 2025-01-25 22:43:15 → 2025-01-26 07h | 0.332 | 0.4752 → **0.5599** | 0.4671 → **0.5331** |
| 2026 | 2026-03-23 16:28:52 → 2026-03-24 01h | 0.399 | 0.5262 → **0.5662** | 0.5231 → **0.5478** |

"Before" = previous year's atoms unchanged; "after" = 10 refit iterations on this year's train hours. Test hours alternate with train hours inside the range.

## Per-atom drift (mean-template cosine vs the incoming atom)

Cosine 1.000 means the atom was not refit (fewer than `n_min=3` placements).

| atom | width | 2024 cos (test cov before→after) | 2025 cos (test cov before→after) | 2026 cos (test cov before→after) |
| ---: | ---: | --- | --- | --- |
| 41 | 38 | 0.647 (0.001→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 42 | 40 | 0.767 (0.004→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 43 | 36 | 0.708 (0.007→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 45 | 31 | 0.828 (0.253→0.039) | 0.866 (0.032→0.013) | 0.785 (0.007→0.003) |
| 46 | 10 | 0.738 (0.069→0.089) | 0.851 (0.125→0.216) | 0.899 (0.080→0.150) |
| 47 | 20 | 0.543 (0.064→0.050) | 0.956 (0.101→0.078) | 0.893 (0.020→0.001) |
| 48 | 24 | 0.884 (0.001→0.000) | 1.000 (0.000→0.000) | 0.856 (0.001→0.000) |
| 49 | 26 | 0.896 (0.001→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 50 | 14 | 0.728 (0.008→0.022) | 0.858 (0.004→0.030) | 0.895 (0.099→0.069) |
| 51 | 17 | 0.694 (0.002→0.008) | 0.747 (0.002→0.001) | 0.705 (0.004→0.005) |
| 52 | 10 | 0.808 (0.043→0.102) | 0.888 (0.031→0.078) | 0.900 (0.104→0.083) |
| 53 | 24 | 0.843 (0.074→0.076) | 0.853 (0.124→0.034) | 0.812 (0.023→0.026) |
| 54 | 11 | 0.833 (0.038→0.061) | 0.969 (0.026→0.031) | 0.942 (0.109→0.102) |
| 55 | 22 | 0.946 (0.023→0.006) | 0.904 (0.006→0.001) | 0.950 (0.005→0.004) |
| 153 | 11 | 0.836 (0.023→0.024) | 0.763 (0.016→0.050) | 0.884 (0.072→0.105) |
| 184 | 40 | 0.829 (0.002→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 457 | 39 | 0.905 (0.001→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |

Adapted atoms per year: `atoms/<year>/`. Full numbers: `chain.json`.

