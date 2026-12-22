# Year chains at energy threshold 0.15

dict2023 was carried backward from 2022 to 2018 and forward from 2024 to 2026.
Hours were drawn at random from those whose hourly mean energy ratio is at least 0.15.
Two arms were run: 20 train + 20 test hours, and 10 train + 10 test hours.

## Contents

- [What was done](#what-was-done)
- [Main results](#main-results)
- [Hour pools](#hour-pools)
- [Coverage, 20-hour arm](#coverage-20-hour-arm)
- [Coverage, 10-hour arm](#coverage-10-hour-arm)
- [Coverage by motif, 20-hour arm](#coverage-by-motif-20-hour-arm)
- [Coverage by motif, 10-hour arm](#coverage-by-motif-10-hour-arm)
- [Motif change, 20-hour arm](#motif-change-20-hour-arm)
- [Motif change, 10-hour arm](#motif-change-10-hour-arm)
- [Templates across years](#templates-across-years)
- [Sources](#sources)

## What was done

- **Years:** 2018–2026. 2023 is the reference dictionary and is not refit.
- **Hour selection:** every hour whose mean minute `average_ratio` is ≥ 0.15.
  From that pool, hours are drawn without replacement with seed `[0, year, arm]`.
  The first half of the draw is train, the second half is test.
- **Arm 20:** 20 train hours and 20 test hours per year.
- **Arm 10:** 10 train hours and 10 test hours per year.
  The two arms use independent draws, so their hours can overlap.
- **Refit:** score the incoming dictionary unchanged, then 10 place-and-refine
  iterations on the train hours. A motif is rebuilt from its own placements
  (mean + 5 principal components) when it receives at least 3 placements.
  No motifs are added or removed.
- **Backward chain:** dict2023 → 2022 → 2021 → 2020 → 2019 → 2018.
- **Forward chain:** dict2023 → 2024 → 2025 → 2026.
- **Change measure:** 1 − cosine between a motif's mean template in two consecutive years.
  0 means the template is unchanged. A motif with fewer than 3 placements is left as it was.

## Main results

1. **Incoming dict2023 covers 2022 and 2024 well, then the first refit drops coverage.**
   In the 20-hour arm, 2022 test coverage goes from 0.632 to 0.362, and 2024 from 0.658 to 0.284.
   In the 10-hour arm the same two years fall from 0.634 to 0.274 and from 0.641 to 0.326.
2. **Later years in each chain start from a weaker dictionary, and the refit recovers a little.**
   After 2022 and 2024, test coverage after the refit stays between 0.302 and 0.442 in the 20-hour arm.
3. **Both arms show the same first-year drop.**
   With randomly chosen hours at threshold 0.15, the 2022 and 2024 refits lower test coverage.
   The earlier 0.2-threshold run used one contiguous high-energy 10-hour block, and there the
   2022 refit raised coverage.
4. **Motifs change most on the steps that leave dict2023.**
   Mean template change is largest for 2022→2023 and 2023→2024 in both arms.
5. **Several refit templates pick up a strong band below about 50 Hz.**
   Motifs 46, 52, 153 and 45 show this in more than one year. That inflates the change
   measure, so the template strips should be read with the numbers.

## Hour pools

Hours whose hourly mean energy ratio is at least 0.15. Every year has enough hours for both arms.

| year | pool hours | arm 20 train mean energy | arm 20 test mean energy | arm 10 train mean energy | arm 10 test mean energy |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2018 | 2560 | 0.339 | 0.308 | 0.338 | 0.289 |
| 2019 | 948 | 0.187 | 0.185 | 0.209 | 0.189 |
| 2020 | 1344 | 0.207 | 0.196 | 0.249 | 0.219 |
| 2021 | 1242 | 0.204 | 0.227 | 0.172 | 0.218 |
| 2022 | 1991 | 0.243 | 0.255 | 0.238 | 0.190 |
| 2023 | 2309 | 0.292 | 0.286 | 0.233 | 0.308 |
| 2024 | 1494 | 0.239 | 0.203 | 0.217 | 0.226 |
| 2025 | 1515 | 0.219 | 0.243 | 0.217 | 0.229 |
| 2026 | 1968 | 0.268 | 0.258 | 0.331 | 0.308 |

## Coverage, 20-hour arm

Coverage is the fraction of spectrogram columns explained after the pursuit.
Incoming is dict2023 on 2022 and 2024, and the previous year's refit otherwise.

| year | origin | pool hours | train hours | test hours | train incoming | test incoming | train after | test after |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2018 | backward, from 2019 | 2560 | 20 | 20 | 0.375 | 0.387 | 0.461 | **0.442** |
| 2019 | backward, from 2020 | 948 | 20 | 20 | 0.251 | 0.284 | 0.290 | **0.302** |
| 2020 | backward, from 2021 | 1344 | 20 | 20 | 0.323 | 0.292 | 0.401 | **0.331** |
| 2021 | backward, from 2022 | 1242 | 20 | 20 | 0.252 | 0.263 | 0.310 | **0.313** |
| 2022 | adapted from dict2023 | 1991 | 20 | 20 | 0.616 | 0.632 | 0.374 | **0.362** |
| 2023 | dict2023, trained on 2023 | 2309 | — | — | — | — | — | — |
| 2024 | forward, from dict2023 | 1494 | 20 | 20 | 0.641 | 0.658 | 0.367 | **0.284** |
| 2025 | forward, from 2024 | 1515 | 20 | 20 | 0.296 | 0.331 | 0.336 | **0.375** |
| 2026 | forward, from 2025 | 1968 | 20 | 20 | 0.342 | 0.333 | 0.381 | **0.353** |

The refit lowered test coverage in 2022, 2024 and raised it in 2018, 2019, 2020, 2021, 2025, 2026.

## Coverage, 10-hour arm

| year | origin | pool hours | train hours | test hours | train incoming | test incoming | train after | test after |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2018 | backward, from 2019 | 2560 | 10 | 10 | 0.336 | 0.341 | 0.434 | **0.384** |
| 2019 | backward, from 2020 | 948 | 10 | 10 | 0.278 | 0.310 | 0.317 | **0.322** |
| 2020 | backward, from 2021 | 1344 | 10 | 10 | 0.312 | 0.358 | 0.462 | **0.391** |
| 2021 | backward, from 2022 | 1242 | 10 | 10 | 0.211 | 0.279 | 0.268 | **0.315** |
| 2022 | adapted from dict2023 | 1991 | 10 | 10 | 0.593 | 0.634 | 0.384 | **0.274** |
| 2023 | dict2023, trained on 2023 | 2309 | — | — | — | — | — | — |
| 2024 | forward, from dict2023 | 1494 | 10 | 10 | 0.644 | 0.641 | 0.323 | **0.326** |
| 2025 | forward, from 2024 | 1515 | 10 | 10 | 0.309 | 0.312 | 0.390 | **0.361** |
| 2026 | forward, from 2025 | 1968 | 10 | 10 | 0.427 | 0.385 | 0.467 | **0.413** |

The refit lowered test coverage in 2022, 2024 and raised it in 2018, 2019, 2020, 2021, 2025, 2026.

## Coverage by motif, 20-hour arm

Test coverage of each motif after the refit, sorted by decreasing average
over the eight adapted years. Motif coverages overlap, so they do not add
up to the dictionary coverage.

| motif | width | 2018 | 2019 | 2020 | 2021 | 2022 | 2024 | 2025 | 2026 | average |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 153 | 11 | 0.0348 | 0.1029 | 0.1184 | 0.1045 | 0.0739 | 0.0832 | 0.1126 | 0.0644 | **0.0869** |
| 46 | 10 | 0.1710 | 0.0428 | 0.0514 | 0.0338 | 0.0234 | 0.0228 | 0.0433 | 0.0564 | **0.0556** |
| 52 | 10 | 0.0988 | 0.0252 | 0.0413 | 0.0358 | 0.0521 | 0.0389 | 0.0250 | 0.0360 | **0.0442** |
| 54 | 11 | 0.0997 | 0.0180 | 0.0213 | 0.0208 | 0.0596 | 0.0185 | 0.0225 | 0.0447 | **0.0381** |
| 53 | 24 | 0.0005 | 0.0206 | 0.0169 | 0.0336 | 0.0358 | 0.0410 | 0.0422 | 0.0206 | **0.0264** |
| 47 | 20 | 0.0056 | 0.0301 | 0.0170 | 0.0277 | 0.0191 | 0.0104 | 0.0299 | 0.0225 | **0.0203** |
| 45 | 31 | 0.0001 | 0.0050 | 0.0025 | 0.0119 | 0.0420 | 0.0372 | 0.0443 | 0.0153 | **0.0198** |
| 50 | 14 | 0.0036 | 0.0061 | 0.0118 | 0.0173 | 0.0258 | 0.0154 | 0.0181 | 0.0446 | **0.0178** |
| 41 | 38 | 0.0077 | 0.0138 | 0.0085 | 0.0237 | 0.0281 | 0.0077 | 0.0076 | 0.0090 | **0.0133** |
| 48 | 24 | 0.0079 | 0.0144 | 0.0257 | 0.0036 | 0.0012 | 0.0000 | 0.0144 | 0.0109 | **0.0098** |
| 51 | 17 | 0.0060 | 0.0081 | 0.0046 | 0.0000 | 0.0000 | 0.0058 | 0.0129 | 0.0258 | **0.0079** |
| 55 | 22 | 0.0057 | 0.0147 | 0.0116 | 0.0003 | 0.0006 | 0.0028 | 0.0019 | 0.0023 | **0.0050** |
| 43 | 36 | 0.0002 | 0.0001 | 0.0000 | 0.0001 | 0.0000 | 0.0001 | 0.0001 | 0.0001 | **0.0001** |
| 42 | 40 | 0.0000 | 0.0000 | 0.0001 | 0.0001 | 0.0001 | 0.0001 | 0.0000 | 0.0000 | **0.0000** |
| 184 | 40 | 0.0003 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |
| 457 | 39 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |
| 49 | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |

## Coverage by motif, 10-hour arm

Test coverage of each motif after the refit, sorted by decreasing average
over the eight adapted years. Motif coverages overlap, so they do not add
up to the dictionary coverage.

| motif | width | 2018 | 2019 | 2020 | 2021 | 2022 | 2024 | 2025 | 2026 | average |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 153 | 11 | 0.0747 | 0.0493 | 0.1416 | 0.0779 | 0.0404 | 0.0676 | 0.1126 | 0.0613 | **0.0782** |
| 46 | 10 | 0.1442 | 0.0430 | 0.0317 | 0.0315 | 0.0145 | 0.0128 | 0.0598 | 0.0848 | **0.0528** |
| 52 | 10 | 0.1134 | 0.0610 | 0.0654 | 0.0275 | 0.0106 | 0.0378 | 0.0331 | 0.0479 | **0.0496** |
| 45 | 31 | 0.0007 | 0.0000 | 0.0001 | 0.0443 | 0.1082 | 0.0397 | 0.0300 | 0.0195 | **0.0303** |
| 54 | 11 | 0.0372 | 0.0359 | 0.0256 | 0.0240 | 0.0228 | 0.0298 | 0.0196 | 0.0465 | **0.0302** |
| 41 | 38 | 0.0005 | 0.0611 | 0.0591 | 0.0515 | 0.0441 | 0.0000 | 0.0068 | 0.0091 | **0.0290** |
| 50 | 14 | 0.0054 | 0.0090 | 0.0202 | 0.0211 | 0.0035 | 0.0209 | 0.0352 | 0.0957 | **0.0264** |
| 53 | 24 | 0.0006 | 0.0040 | 0.0269 | 0.0150 | 0.0162 | 0.0732 | 0.0428 | 0.0187 | **0.0247** |
| 47 | 20 | 0.0050 | 0.0175 | 0.0101 | 0.0207 | 0.0138 | 0.0057 | 0.0112 | 0.0207 | **0.0131** |
| 55 | 22 | 0.0023 | 0.0306 | 0.0078 | 0.0005 | 0.0002 | 0.0376 | 0.0097 | 0.0051 | **0.0117** |
| 51 | 17 | 0.0000 | 0.0110 | 0.0026 | 0.0006 | 0.0001 | 0.0003 | 0.0001 | 0.0037 | **0.0023** |
| 43 | 36 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0007 | 0.0000 | 0.0000 | **0.0001** |
| 42 | 40 | 0.0001 | 0.0000 | 0.0001 | 0.0004 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.0001** |
| 48 | 24 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0001 | 0.0002 | 0.0000 | 0.0002 | **0.0001** |
| 49 | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | **0.0000** |
| 184 | 40 | 0.0001 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |
| 457 | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.0000 | **0.0000** |

## Motif change, 20-hour arm

![motif change heatmap](plots/arm20_motif_change_heatmap.png)

| motif | width | 2018→2019 | 2019→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 | total |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 48 | 24 | 0.140 | 0.184 | 0.270 | 0.219 | 0.525 | 0.151 | 0.535 | 0.029 | 2.054 |
| 41 | 38 | 0.078 | 0.056 | 0.027 | 0.013 | 0.412 | 0.579 | 0.282 | 0.029 | 1.475 |
| 55 | 22 | 0.035 | 0.030 | 0.494 | 0.074 | 0.252 | 0.083 | 0.074 | 0.093 | 1.134 |
| 50 | 14 | 0.137 | 0.126 | 0.053 | 0.019 | 0.385 | 0.293 | 0.063 | 0.052 | 1.128 |
| 51 | 17 | 0.046 | 0.090 | 0.417 | 0.000 | 0.000 | 0.466 | 0.079 | 0.024 | 1.124 |
| 47 | 20 | 0.202 | 0.014 | 0.019 | 0.065 | 0.284 | 0.419 | 0.051 | 0.029 | 1.084 |
| 46 | 10 | 0.159 | 0.067 | 0.040 | 0.097 | 0.275 | 0.288 | 0.042 | 0.031 | 1.001 |
| 45 | 31 | 0.071 | 0.051 | 0.141 | 0.144 | 0.234 | 0.195 | 0.061 | 0.064 | 0.962 |
| 153 | 11 | 0.068 | 0.034 | 0.052 | 0.060 | 0.345 | 0.345 | 0.008 | 0.008 | 0.920 |
| 52 | 10 | 0.160 | 0.014 | 0.012 | 0.028 | 0.355 | 0.207 | 0.042 | 0.032 | 0.851 |
| 54 | 11 | 0.252 | 0.027 | 0.017 | 0.010 | 0.205 | 0.181 | 0.039 | 0.024 | 0.755 |
| 42 | 40 | 0.000 | 0.000 | 0.355 | 0.000 | 0.118 | 0.148 | 0.109 | 0.000 | 0.730 |
| 53 | 24 | 0.192 | 0.029 | 0.026 | 0.022 | 0.191 | 0.186 | 0.008 | 0.033 | 0.687 |
| 43 | 36 | 0.000 | 0.000 | 0.000 | 0.000 | 0.192 | 0.260 | 0.000 | 0.103 | 0.556 |
| 184 | 40 | 0.000 | 0.000 | 0.000 | 0.000 | 0.238 | 0.135 | 0.000 | 0.000 | 0.372 |
| 49 | 26 | 0.000 | 0.000 | 0.000 | 0.000 | 0.183 | 0.000 | 0.000 | 0.000 | 0.183 |
| 457 | 39 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| **mean** | | **0.091** | **0.043** | **0.113** | **0.044** | **0.247** | **0.231** | **0.082** | **0.032** | |

Mean change per step: 2018→2019 0.091, 2019→2020 0.043, 2020→2021 0.113, 2021→2022 0.044, 2022→2023 0.247, 2023→2024 0.231, 2024→2025 0.082, 2025→2026 0.032.

### Component subspace

Mean squared cosine of principal angles between the two years' component subspaces
(1 = same subspace).

| motif | 2018→2019 | 2019→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 48 | 0.19 | 0.40 | 0.37 | 0.19 | 0.15 | 0.15 | 0.07 | 0.65 |
| 41 | 0.09 | 0.45 | 0.50 | 0.56 | 0.06 | 0.02 | 0.06 | 0.50 |
| 55 | 0.46 | 0.67 | 0.04 | 0.43 | 0.39 | 0.65 | 0.56 | 0.42 |
| 50 | 0.27 | 0.24 | 0.62 | 0.68 | 0.12 | 0.19 | 0.49 | 0.52 |
| 51 | 0.40 | 0.39 | 0.05 | 1.00 | 1.00 | 0.08 | 0.42 | 0.68 |
| 47 | 0.23 | 0.50 | 0.56 | 0.39 | 0.31 | 0.17 | 0.51 | 0.59 |
| 46 | 0.22 | 0.51 | 0.57 | 0.44 | 0.22 | 0.25 | 0.57 | 0.61 |
| 45 | 0.24 | 0.10 | 0.15 | 0.19 | 0.08 | 0.06 | 0.31 | 0.43 |
| 153 | 0.55 | 0.58 | 0.65 | 0.36 | 0.17 | 0.11 | 0.74 | 0.93 |
| 52 | 0.07 | 0.69 | 0.87 | 0.72 | 0.24 | 0.52 | 0.68 | 0.75 |
| 54 | 0.16 | 0.69 | 0.74 | 0.84 | 0.37 | 0.45 | 0.63 | 0.70 |
| 42 | 1.00 | 1.00 | 0.12 | 1.00 | 0.26 | 0.24 | 0.32 | 1.00 |
| 53 | 0.14 | 0.45 | 0.54 | 0.53 | 0.35 | 0.28 | 0.72 | 0.59 |
| 43 | 1.00 | 1.00 | 1.00 | 1.00 | 0.16 | 0.23 | 1.00 | 0.18 |
| 184 | 1.00 | 1.00 | 1.00 | 1.00 | 0.16 | 0.24 | 1.00 | 1.00 |
| 49 | 1.00 | 1.00 | 1.00 | 1.00 | 0.11 | 1.00 | 1.00 | 1.00 |
| 457 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

### Largest single steps

| change | motif | step |
| ---: | ---: | --- |
| 0.579 | 41 | 2023→2024 |
| 0.535 | 48 | 2024→2025 |
| 0.525 | 48 | 2022→2023 |
| 0.494 | 55 | 2020→2021 |
| 0.466 | 51 | 2023→2024 |
| 0.419 | 47 | 2023→2024 |
| 0.417 | 51 | 2020→2021 |
| 0.412 | 41 | 2022→2023 |

## Motif change, 10-hour arm

![motif change heatmap](plots/arm10_motif_change_heatmap.png)

| motif | width | 2018→2019 | 2019→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 | total |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 47 | 20 | 0.298 | 0.234 | 0.231 | 0.031 | 0.478 | 0.278 | 0.138 | 0.100 | 1.786 |
| 41 | 38 | 0.391 | 0.116 | 0.091 | 0.042 | 0.437 | 0.290 | 0.125 | 0.038 | 1.529 |
| 55 | 22 | 0.000 | 0.209 | 0.315 | 0.000 | 0.373 | 0.505 | 0.072 | 0.040 | 1.513 |
| 46 | 10 | 0.158 | 0.052 | 0.059 | 0.112 | 0.277 | 0.344 | 0.291 | 0.041 | 1.335 |
| 50 | 14 | 0.000 | 0.183 | 0.069 | 0.041 | 0.474 | 0.364 | 0.133 | 0.049 | 1.313 |
| 51 | 17 | 0.179 | 0.271 | 0.331 | 0.000 | 0.000 | 0.000 | 0.169 | 0.301 | 1.251 |
| 153 | 11 | 0.295 | 0.131 | 0.081 | 0.015 | 0.312 | 0.295 | 0.043 | 0.008 | 1.180 |
| 45 | 31 | 0.000 | 0.323 | 0.089 | 0.031 | 0.295 | 0.209 | 0.164 | 0.014 | 1.125 |
| 53 | 24 | 0.314 | 0.086 | 0.049 | 0.055 | 0.165 | 0.179 | 0.036 | 0.022 | 0.906 |
| 54 | 11 | 0.160 | 0.044 | 0.031 | 0.016 | 0.210 | 0.195 | 0.077 | 0.059 | 0.792 |
| 52 | 10 | 0.142 | 0.048 | 0.051 | 0.030 | 0.230 | 0.198 | 0.051 | 0.024 | 0.776 |
| 42 | 40 | 0.000 | 0.194 | 0.000 | 0.000 | 0.229 | 0.176 | 0.000 | 0.000 | 0.599 |
| 48 | 24 | 0.000 | 0.000 | 0.248 | 0.000 | 0.000 | 0.000 | 0.000 | 0.283 | 0.531 |
| 43 | 36 | 0.000 | 0.000 | 0.000 | 0.000 | 0.270 | 0.000 | 0.236 | 0.000 | 0.506 |
| 184 | 40 | 0.000 | 0.000 | 0.000 | 0.000 | 0.175 | 0.000 | 0.000 | 0.000 | 0.175 |
| 49 | 26 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| 457 | 39 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| **mean** | | **0.114** | **0.111** | **0.097** | **0.022** | **0.231** | **0.178** | **0.090** | **0.057** | |

Mean change per step: 2018→2019 0.114, 2019→2020 0.111, 2020→2021 0.097, 2021→2022 0.022, 2022→2023 0.231, 2023→2024 0.178, 2024→2025 0.090, 2025→2026 0.057.

### Component subspace

Mean squared cosine of principal angles between the two years' component subspaces
(1 = same subspace).

| motif | 2018→2019 | 2019→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 47 | 0.17 | 0.18 | 0.16 | 0.34 | 0.08 | 0.25 | 0.28 | 0.35 |
| 41 | 0.07 | 0.24 | 0.49 | 0.31 | 0.06 | 0.10 | 0.14 | 0.30 |
| 55 | 1.00 | 0.23 | 0.10 | 1.00 | 0.20 | 0.04 | 0.50 | 0.63 |
| 46 | 0.25 | 0.43 | 0.37 | 0.40 | 0.21 | 0.16 | 0.24 | 0.58 |
| 50 | 1.00 | 0.20 | 0.27 | 0.58 | 0.07 | 0.15 | 0.24 | 0.50 |
| 51 | 0.01 | 0.32 | 0.09 | 1.00 | 1.00 | 1.00 | 0.16 | 0.14 |
| 153 | 0.14 | 0.45 | 0.53 | 0.42 | 0.17 | 0.13 | 0.39 | 0.91 |
| 45 | 1.00 | 0.06 | 0.30 | 0.49 | 0.06 | 0.13 | 0.11 | 0.59 |
| 53 | 0.09 | 0.23 | 0.38 | 0.59 | 0.36 | 0.26 | 0.47 | 0.52 |
| 54 | 0.04 | 0.60 | 0.63 | 0.88 | 0.38 | 0.42 | 0.44 | 0.57 |
| 52 | 0.13 | 0.41 | 0.41 | 0.83 | 0.35 | 0.43 | 0.65 | 0.64 |
| 42 | 1.00 | 0.15 | 1.00 | 1.00 | 0.14 | 0.25 | 1.00 | 1.00 |
| 48 | 1.00 | 1.00 | 0.15 | 1.00 | 1.00 | 1.00 | 1.00 | 0.10 |
| 43 | 1.00 | 1.00 | 1.00 | 1.00 | 0.08 | 1.00 | 0.15 | 1.00 |
| 184 | 1.00 | 1.00 | 1.00 | 1.00 | 0.15 | 1.00 | 1.00 | 1.00 |
| 49 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 457 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

### Largest single steps

| change | motif | step |
| ---: | ---: | --- |
| 0.505 | 55 | 2023→2024 |
| 0.478 | 47 | 2022→2023 |
| 0.474 | 50 | 2022→2023 |
| 0.437 | 41 | 2022→2023 |
| 0.391 | 41 | 2018→2019 |
| 0.373 | 55 | 2022→2023 |
| 0.364 | 50 | 2023→2024 |
| 0.344 | 46 | 2023→2024 |

## Templates across years

Mean templates of every motif, sorted by decreasing average test coverage
after the refit. Jet colormap, each panel scaled to its own full range,
log frequency axis with ticks at 50, 500 and 5000 Hz. 2023 is dict2023.

Motif 54 keeps a tone near 200 Hz in most years. Motifs 46, 52 and 153 often
replace the dict2023 shape with a low-frequency band after the refit.
Motif 53 stays close to a short call near 150 Hz from 2019 onward.

### 20-hour arm

Motif 153 (width 11), average test coverage 0.0869.

![motif 153 arm 20](plots/arm20_motif_153_years.png)

Motif 46 (width 10), average test coverage 0.0556.

![motif 46 arm 20](plots/arm20_motif_046_years.png)

Motif 52 (width 10), average test coverage 0.0442.

![motif 52 arm 20](plots/arm20_motif_052_years.png)

Motif 54 (width 11), average test coverage 0.0381.

![motif 54 arm 20](plots/arm20_motif_054_years.png)

Motif 53 (width 24), average test coverage 0.0264.

![motif 53 arm 20](plots/arm20_motif_053_years.png)

Motif 47 (width 20), average test coverage 0.0203.

![motif 47 arm 20](plots/arm20_motif_047_years.png)

Motif 45 (width 31), average test coverage 0.0198.

![motif 45 arm 20](plots/arm20_motif_045_years.png)

Motif 50 (width 14), average test coverage 0.0178.

![motif 50 arm 20](plots/arm20_motif_050_years.png)

Motif 41 (width 38), average test coverage 0.0133.

![motif 41 arm 20](plots/arm20_motif_041_years.png)

Motif 48 (width 24), average test coverage 0.0098.

![motif 48 arm 20](plots/arm20_motif_048_years.png)

Motif 51 (width 17), average test coverage 0.0079.

![motif 51 arm 20](plots/arm20_motif_051_years.png)

Motif 55 (width 22), average test coverage 0.0050.

![motif 55 arm 20](plots/arm20_motif_055_years.png)

Motif 43 (width 36), average test coverage 0.0001.

![motif 43 arm 20](plots/arm20_motif_043_years.png)

Motif 42 (width 40), average test coverage 0.0000.

![motif 42 arm 20](plots/arm20_motif_042_years.png)

Motif 184 (width 40), average test coverage 0.0000.

![motif 184 arm 20](plots/arm20_motif_184_years.png)

Motif 457 (width 39), average test coverage 0.0000.

![motif 457 arm 20](plots/arm20_motif_457_years.png)

Motif 49 (width 26), average test coverage 0.0000.

![motif 49 arm 20](plots/arm20_motif_049_years.png)

### 10-hour arm

Motif 153 (width 11), average test coverage 0.0782.

![motif 153 arm 10](plots/arm10_motif_153_years.png)

Motif 46 (width 10), average test coverage 0.0528.

![motif 46 arm 10](plots/arm10_motif_046_years.png)

Motif 52 (width 10), average test coverage 0.0496.

![motif 52 arm 10](plots/arm10_motif_052_years.png)

Motif 45 (width 31), average test coverage 0.0303.

![motif 45 arm 10](plots/arm10_motif_045_years.png)

Motif 54 (width 11), average test coverage 0.0302.

![motif 54 arm 10](plots/arm10_motif_054_years.png)

Motif 41 (width 38), average test coverage 0.0290.

![motif 41 arm 10](plots/arm10_motif_041_years.png)

Motif 50 (width 14), average test coverage 0.0264.

![motif 50 arm 10](plots/arm10_motif_050_years.png)

Motif 53 (width 24), average test coverage 0.0247.

![motif 53 arm 10](plots/arm10_motif_053_years.png)

Motif 47 (width 20), average test coverage 0.0131.

![motif 47 arm 10](plots/arm10_motif_047_years.png)

Motif 55 (width 22), average test coverage 0.0117.

![motif 55 arm 10](plots/arm10_motif_055_years.png)

Motif 51 (width 17), average test coverage 0.0023.

![motif 51 arm 10](plots/arm10_motif_051_years.png)

Motif 43 (width 36), average test coverage 0.0001.

![motif 43 arm 10](plots/arm10_motif_043_years.png)

Motif 42 (width 40), average test coverage 0.0001.

![motif 42 arm 10](plots/arm10_motif_042_years.png)

Motif 48 (width 24), average test coverage 0.0001.

![motif 48 arm 10](plots/arm10_motif_048_years.png)

Motif 49 (width 26), average test coverage 0.0000.

![motif 49 arm 10](plots/arm10_motif_049_years.png)

Motif 184 (width 40), average test coverage 0.0000.

![motif 184 arm 10](plots/arm10_motif_184_years.png)

Motif 457 (width 39), average test coverage 0.0000.

![motif 457 arm 10](plots/arm10_motif_457_years.png)

## Sources

- Experiment script: [`experiment.py`](experiment.py)
- 20-hour chain: [`arm20/chain.json`](arm20/chain.json), atoms in `arm20/atoms/<year>/`
- 10-hour chain: [`arm10/chain.json`](arm10/chain.json), atoms in `arm10/atoms/<year>/`
- Sampled hours: `blocks/arm{20,10}_<year>.json`
- 2023 reference dictionary: `analysis/dictionaries/dict2023/`
- Earlier 0.2-threshold report: [`../year_chain_report/REPORT.md`](../year_chain_report/REPORT.md)

Generated by `build_report.py`. Raw change values are in `changes.json`.
