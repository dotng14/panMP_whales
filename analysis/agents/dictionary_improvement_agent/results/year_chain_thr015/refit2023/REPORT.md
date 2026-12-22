# Motif spectrograms, 20-hour arm, 2023 refit first

dict2023 was refit on 2023 hours before any other year. Each later year
starts from the previous year's refit dictionary. Motifs are sorted by
decreasing average test coverage. The number above each spectrogram is
that motif's test coverage in that year, after the refit.

## Motif 153

Width 11. Average test coverage 0.0869.

![motif 153](plots/motif_153_years.png)

## Motif 52

Width 10. Average test coverage 0.0550.

![motif 52](plots/motif_052_years.png)

## Motif 46

Width 10. Average test coverage 0.0504.

![motif 46](plots/motif_046_years.png)

## Motif 53

Width 24. Average test coverage 0.0312.

![motif 53](plots/motif_053_years.png)

## Motif 54

Width 11. Average test coverage 0.0302.

![motif 54](plots/motif_054_years.png)

## Motif 47

Width 20. Average test coverage 0.0227.

![motif 47](plots/motif_047_years.png)

## Motif 43

Width 36. Average test coverage 0.0221.

![motif 43](plots/motif_043_years.png)

## Motif 51

Width 17. Average test coverage 0.0126.

![motif 51](plots/motif_051_years.png)

## Motif 50

Width 14. Average test coverage 0.0124.

![motif 50](plots/motif_050_years.png)

## Motif 48

Width 24. Average test coverage 0.0112.

![motif 48](plots/motif_048_years.png)

## Motif 41

Width 38. Average test coverage 0.0107.

![motif 41](plots/motif_041_years.png)

## Motif 45

Width 31. Average test coverage 0.0035.

![motif 45](plots/motif_045_years.png)

## Motif 55

Width 22. Average test coverage 0.0020.

![motif 55](plots/motif_055_years.png)

## Motif 42

Width 40. Average test coverage 0.0000.

![motif 42](plots/motif_042_years.png)

## Motif 49

Width 26. Average test coverage 0.0000.

![motif 49](plots/motif_049_years.png)

## Motif 184

Width 40. Average test coverage 0.0000.

![motif 184](plots/motif_184_years.png)

## Motif 457

Width 39. Average test coverage 0.0000.

![motif 457](plots/motif_457_years.png)

## Contents

- [Motif spectrograms](#motif-spectrograms-20-hour-arm-2023-refit-first)
- [What was done](#what-was-done)
- [Coverage by year](#coverage-by-year)
- [Coverage by motif](#coverage-by-motif)
- [Motif change](#motif-change)
- [Sources](#sources)

## What was done

- **Years:** 2018–2026. 2023 is refit first, from dict2023.
- **Hours:** random hours whose hourly mean energy ratio is at least 0.15.
  20 train hours and 20 test hours per year, seed `[0, year, 20]`.
- **Refit:** score the incoming dictionary, then 10 place-and-refine iterations
  on the train hours. A motif is rebuilt when it has at least 3 placements.
- **Backward:** refit 2023 → 2022 → 2021 → 2020 → 2019 → 2018.
- **Forward:** refit 2023 → 2024 → 2025 → 2026.
- **Coverage above each spectrogram:** test coverage of that motif after the refit.

## Coverage by year

| year | origin | train incoming | test incoming | train after | test after |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2018 | backward, from 2019 | 0.375 | 0.387 | 0.456 | **0.441** |
| 2019 | backward, from 2020 | 0.248 | 0.277 | 0.298 | **0.302** |
| 2020 | backward, from 2021 | 0.318 | 0.282 | 0.391 | **0.313** |
| 2021 | backward, from 2022 | 0.273 | 0.296 | 0.310 | **0.311** |
| 2022 | from refit 2023 | 0.347 | 0.377 | 0.391 | **0.397** |
| 2023 | refit of dict2023 | 0.598 | 0.611 | 0.429 | **0.354** |
| 2024 | from refit 2023 | 0.325 | 0.271 | 0.375 | **0.298** |
| 2025 | forward, from 2024 | 0.316 | 0.384 | 0.339 | **0.388** |
| 2026 | forward, from 2025 | 0.351 | 0.343 | 0.386 | **0.354** |

## Coverage by motif

Test coverage after the refit, sorted by decreasing average.
Motif coverages overlap, so they do not add up to the dictionary coverage.

| motif | width | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | average |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 153 | 11 | 0.0574 | 0.0770 | 0.1119 | 0.0986 | 0.0741 | 0.0776 | 0.0834 | 0.1320 | 0.0705 | **0.0869** |
| 52 | 10 | 0.1411 | 0.0382 | 0.0454 | 0.0324 | 0.0593 | 0.0668 | 0.0404 | 0.0288 | 0.0426 | **0.0550** |
| 46 | 10 | 0.1903 | 0.0428 | 0.0511 | 0.0290 | 0.0112 | 0.0233 | 0.0126 | 0.0293 | 0.0635 | **0.0504** |
| 53 | 24 | 0.0025 | 0.0200 | 0.0168 | 0.0364 | 0.0344 | 0.0468 | 0.0510 | 0.0467 | 0.0261 | **0.0312** |
| 54 | 11 | 0.0169 | 0.0158 | 0.0181 | 0.0224 | 0.0634 | 0.0509 | 0.0193 | 0.0215 | 0.0435 | **0.0302** |
| 47 | 20 | 0.0059 | 0.0256 | 0.0119 | 0.0301 | 0.0278 | 0.0223 | 0.0185 | 0.0366 | 0.0257 | **0.0227** |
| 43 | 36 | 0.0091 | 0.0233 | 0.0034 | 0.0099 | 0.0648 | 0.0137 | 0.0213 | 0.0457 | 0.0081 | **0.0221** |
| 51 | 17 | 0.0089 | 0.0217 | 0.0169 | 0.0065 | 0.0118 | 0.0048 | 0.0111 | 0.0113 | 0.0205 | **0.0126** |
| 50 | 14 | 0.0025 | 0.0033 | 0.0095 | 0.0168 | 0.0211 | 0.0114 | 0.0187 | 0.0098 | 0.0182 | **0.0124** |
| 48 | 24 | 0.0044 | 0.0147 | 0.0124 | 0.0131 | 0.0142 | 0.0135 | 0.0086 | 0.0124 | 0.0078 | **0.0112** |
| 41 | 38 | 0.0006 | 0.0178 | 0.0129 | 0.0136 | 0.0136 | 0.0113 | 0.0095 | 0.0052 | 0.0114 | **0.0107** |
| 45 | 31 | 0.0010 | 0.0013 | 0.0019 | 0.0018 | 0.0014 | 0.0098 | 0.0003 | 0.0065 | 0.0072 | **0.0035** |
| 55 | 22 | 0.0006 | 0.0000 | 0.0004 | 0.0008 | 0.0003 | 0.0016 | 0.0029 | 0.0020 | 0.0088 | **0.0020** |
| 42 | 40 | 0.0000 | 0.0001 | 0.0000 | 0.0001 | 0.0000 | 0.0002 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |
| 49 | 26 | 0.0001 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |
| 184 | 40 | 0.0001 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | **0.0000** |
| 457 | 39 | 0.0000 | 0.0000 | 0.0001 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.0000** |

## Motif change

Change = 1 − cosine between consecutive years' mean templates.

| motif | 2018→2019 | 2019→2020 | 2020→2021 | 2021→2022 | 2022→2023 | 2023→2024 | 2024→2025 | 2025→2026 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 45 | 0.526 | 0.153 | 0.092 | 0.208 | 0.270 | 0.301 | 0.358 | 0.154 |
| 55 | 0.000 | 0.245 | 0.430 | 0.255 | 0.183 | 0.148 | 0.081 | 0.336 |
| 46 | 0.160 | 0.067 | 0.042 | 0.102 | 0.065 | 0.064 | 0.104 | 0.026 |
| 51 | 0.050 | 0.067 | 0.083 | 0.048 | 0.213 | 0.045 | 0.041 | 0.025 |
| 43 | 0.046 | 0.043 | 0.102 | 0.131 | 0.079 | 0.090 | 0.037 | 0.022 |
| 153 | 0.157 | 0.044 | 0.070 | 0.075 | 0.048 | 0.060 | 0.009 | 0.004 |
| 50 | 0.099 | 0.088 | 0.022 | 0.026 | 0.036 | 0.063 | 0.078 | 0.052 |
| 47 | 0.140 | 0.023 | 0.038 | 0.025 | 0.032 | 0.045 | 0.035 | 0.075 |
| 48 | 0.040 | 0.093 | 0.067 | 0.021 | 0.016 | 0.019 | 0.117 | 0.029 |
| 52 | 0.151 | 0.007 | 0.019 | 0.016 | 0.029 | 0.025 | 0.029 | 0.052 |
| 53 | 0.161 | 0.024 | 0.026 | 0.024 | 0.012 | 0.011 | 0.007 | 0.048 |
| 41 | 0.052 | 0.022 | 0.021 | 0.010 | 0.022 | 0.030 | 0.064 | 0.042 |
| 54 | 0.135 | 0.026 | 0.012 | 0.008 | 0.013 | 0.013 | 0.026 | 0.021 |
| 184 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.208 | 0.000 |
| 42 | 0.000 | 0.000 | 0.000 | 0.000 | 0.096 | 0.000 | 0.110 | 0.000 |
| 49 | 0.000 | 0.000 | 0.000 | 0.144 | 0.000 | 0.000 | 0.000 | 0.000 |
| 457 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| **mean** | **0.101** | **0.053** | **0.060** | **0.064** | **0.065** | **0.054** | **0.077** | **0.052** |

## Sources

- Chain: [`arm20/chain.json`](arm20/chain.json), atoms in `arm20/atoms/<year>/`
- Sampled hours: [`../blocks/`](../blocks/)
- Starting dictionary: `analysis/dictionaries/dict2023/`
- Previous run, without a 2023 refit: [`../REPORT.md`](../REPORT.md)

Generated by `build_report.py`.
