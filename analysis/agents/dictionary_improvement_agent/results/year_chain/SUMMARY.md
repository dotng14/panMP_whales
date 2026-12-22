# Backward adaptation chain: 2022 → 2021 → 2020 → 2018 → 2017

Each year starts from the previous year's adapted atoms (2022 = the dict2023 atoms after the 10 place-and-refine iterations of `dict2022_adapt`) and repeats that procedure: evaluate as-is on the year's 10 h range, then 10 place-and-refine iterations on its 5 train hours.

Ranges are the 10 consecutive hours with the highest minimum hourly mean minute-energy `average_ratio` in that calendar year; every hour is ≥ 0.2. **2019 is skipped**: no 10 h range in 2019 clears 0.2 (peak energetic month is January, 14% of hours ≥ 0.2). 2016 never reaches the threshold either, so 2017 is the end of the chain.

## Coverage

| year | range (UTC) | min hourly energy | train before → after | test before → after |
| ---: | --- | ---: | --- | --- |
| 2021 | 2021-03-12 02:56:14 → 2021-03-12 11h | 0.303 | 0.4726 → **0.4827** | 0.4667 → **0.4476** |
| 2020 | 2020-12-20 01:19:59 → 2020-12-20 10h | 0.289 | 0.4731 → **0.5041** | 0.4651 → **0.4800** |
| 2018 | 2018-05-27 10:47:30 → 2018-05-27 19h | 0.560 | 0.2376 → **0.5248** | 0.2464 → **0.5208** |
| 2017 | 2017-04-08 05:28:45 → 2017-04-08 14h | 0.205 | 0.6061 → **0.3880** | 0.5781 → **0.4108** |

"Before" = previous year's atoms unchanged; "after" = 10 refit iterations on this year's train hours. Test hours alternate with train hours inside the range.

## Per-atom drift (mean-template cosine vs the incoming atom)

Cosine 1.000 means the atom was not refit (fewer than `n_min=3` placements).

| atom | width | 2021 cos (test cov before→after) | 2020 cos (test cov before→after) | 2018 cos (test cov before→after) | 2017 cos (test cov before→after) |
| ---: | ---: | --- | --- | --- | --- |
| 41 | 38 | 0.809 (0.001→0.001) | 0.882 (0.002→0.000) | 1.000 (0.000→0.000) | 0.886 (0.002→0.054) |
| 42 | 40 | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 0.429 (0.001→0.021) |
| 43 | 36 | 1.000 (0.000→0.000) | 0.507 (0.000→0.001) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 45 | 31 | 0.857 (0.017→0.039) | 0.897 (0.015→0.015) | 0.827 (0.049→0.000) | 1.000 (0.000→0.001) |
| 46 | 10 | 0.977 (0.286→0.166) | 0.969 (0.251→0.187) | 0.793 (0.036→0.113) | 0.715 (0.002→0.032) |
| 47 | 20 | 0.827 (0.016→0.041) | 0.972 (0.013→0.022) | 0.709 (0.032→0.000) | 1.000 (0.000→0.000) |
| 48 | 24 | 1.000 (0.000→0.000) | 0.597 (0.000→0.008) | 1.000 (0.000→0.000) | 0.888 (0.011→0.094) |
| 49 | 26 | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |
| 50 | 14 | 0.644 (0.008→0.023) | 0.962 (0.036→0.060) | 0.714 (0.005→0.001) | 1.000 (0.000→0.000) |
| 51 | 17 | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 0.300 (0.000→0.015) |
| 52 | 10 | 0.915 (0.054→0.081) | 0.987 (0.057→0.056) | 0.764 (0.003→0.164) | 0.766 (0.001→0.113) |
| 53 | 24 | 0.832 (0.010→0.022) | 0.951 (0.014→0.019) | 0.801 (0.002→0.000) | 1.000 (0.000→0.000) |
| 54 | 11 | 0.949 (0.065→0.051) | 0.977 (0.051→0.053) | 0.774 (0.002→0.086) | 0.785 (0.558→0.042) |
| 55 | 22 | 0.798 (0.002→0.001) | 0.813 (0.000→0.003) | 1.000 (0.000→0.000) | 0.796 (0.000→0.000) |
| 153 | 11 | 0.715 (0.008→0.022) | 0.931 (0.023→0.056) | 0.801 (0.118→0.156) | 0.799 (0.003→0.039) |
| 184 | 40 | 1.000 (0.000→0.000) | 1.000 (0.001→0.000) | 1.000 (0.000→0.000) | 0.888 (0.001→0.000) |
| 457 | 39 | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) | 1.000 (0.000→0.000) |

Adapted atoms per year: `atoms/<year>/`. Full numbers: `chain.json`.

