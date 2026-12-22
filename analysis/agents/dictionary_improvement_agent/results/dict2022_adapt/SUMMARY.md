# dict2022 by adaptation of dict2023

10 consecutive hours of `SOCAL_H_73_HE_220110_021000_df20.x.wav` (every hourly mean minute-energy `average_ratio` ≥ 0.2), alternating train / test (5 h + 5 h). The 17 dict2023 learned atoms were copied as the starting dictionary and put through **10 place-and-refine iterations** on the train hours: place all atoms with the dictionary's pursuit (novelty and diversity gates, k=1), then refit each atom with at least `n_min=3` placements from its placements (mean + 5 PCA components of the unit-normalized patches, as in the learner's refine). New atoms are added only if train coverage stays below 50%.

## Blocks

| role | UTC start | start_sec in file | mean energy |
| --- | --- | ---: | ---: |
| train | 2022-01-10 03:45:00 | 5700 | 0.370 |
| test | 2022-01-10 04:45:00 | 9300 | 0.408 |
| train | 2022-01-10 05:45:00 | 12900 | 0.404 |
| test | 2022-01-10 06:45:00 | 16500 | 0.340 |
| train | 2022-01-10 07:45:00 | 20100 | 0.348 |
| test | 2022-01-10 08:45:00 | 23700 | 0.349 |
| train | 2022-01-10 09:45:00 | 27300 | 0.378 |
| test | 2022-01-10 10:45:00 | 30900 | 0.389 |
| train | 2022-01-10 11:45:00 | 34500 | 0.376 |
| test | 2022-01-10 12:45:00 | 38100 | 0.408 |

## Performance

| dictionary | split | coverage | placements | median unexplained | median gap | median diversity gap | median novelty Δ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dict2023 as-is | train | **0.4170** | 4167 | 0.5162 | 0.0000 | 0.1403 | 0.0705 |
| dict2023 as-is | test | **0.4387** | 4237 | 0.5053 | 0.0000 | 0.1390 | 0.0763 |
| adapted (10 iters) | train | **0.5898** | 7130 | 0.3325 | 0.0899 | 0.1657 | 0.1849 |
| adapted (10 iters) | test | **0.5612** | 7100 | 0.3311 | 0.0731 | 0.1382 | 0.1601 |

Coverage = fraction of spectrogram columns covered by placements with unexplained ≤ `tau=0.7`. Gates: `gap=0.05`, `tau_bg=-0.12`, `k=1`, `eps=0.01`.

## Adaptation iterations (train)

| iter | placements used | atoms refit | train coverage after refit | min / median step mean-cos | not refit (< n_min placements) |
| ---: | ---: | ---: | ---: | --- | --- |
| 1 | 5862 | 15 | 0.4615 | 0.6928 / 0.8535 | 49, 51 |
| 2 | 5503 | 15 | 0.5031 | 0.9162 / 0.9675 | 49, 51 |
| 3 | 5800 | 15 | 0.5312 | 0.9669 / 0.9954 | 49, 51 |
| 4 | 6227 | 15 | 0.5467 | 0.9854 / 0.9982 | 49, 51 |
| 5 | 6588 | 15 | 0.5647 | 0.9912 / 0.9992 | 49, 51 |
| 6 | 6957 | 15 | 0.5755 | 0.9905 / 0.9996 | 49, 51 |
| 7 | 7183 | 15 | 0.5771 | 0.9879 / 0.9997 | 49, 51 |
| 8 | 7193 | 15 | 0.5810 | 0.9903 / 0.9999 | 49, 51 |
| 9 | 7241 | 15 | 0.5856 | 0.9764 / 0.9999 | 49, 51 |
| 10 | 7311 | 15 | 0.5898 | 0.9918 / 0.9999 | 49, 51 |

Step mean-cos = cosine between an atom's mean template before and after that iteration (1 = no change).

## The 17 dict2023 atoms after adaptation

| atom | width | comps 2023→adapted | mean cos vs 2023 | subspace vs 2023 | train cov as-is → adapted | test cov as-is → adapted | test median div gap (adapted) |
| ---: | ---: | --- | ---: | ---: | --- | --- | ---: |
| 46 | 10 | 5→5 | 0.700 | 0.194 | 0.0785 → 0.2149 | 0.0782 → 0.2277 | 0.0719 |
| 52 | 10 | 5→5 | 0.804 | 0.378 | 0.0521 → 0.0801 | 0.0534 → 0.0818 | 0.2188 |
| 54 | 11 | 5→5 | 0.905 | 0.406 | 0.0443 → 0.0643 | 0.0483 → 0.0720 | 0.2901 |
| 47 | 20 | 5→5 | 0.563 | 0.132 | 0.0239 → 0.0616 | 0.0183 → 0.0498 | 0.3105 |
| 50 | 14 | 5→5 | 0.475 | 0.073 | 0.0101 → 0.0546 | 0.0083 → 0.0452 | 0.2691 |
| 153 | 11 | 5→5 | 0.737 | 0.223 | 0.0412 → 0.0421 | 0.0345 → 0.0400 | 0.3008 |
| 53 | 24 | 5→5 | 0.881 | 0.319 | 0.0328 → 0.0268 | 0.0291 → 0.0204 | 0.3833 |
| 45 | 31 | 5→5 | 0.732 | 0.146 | 0.1133 → 0.0140 | 0.1417 → 0.0115 | 0.2971 |
| 48 | 24 | 5→5 | 0.531 | 0.077 | 0.0016 → 0.0072 | 0.0011 → 0.0064 | 0.2122 |
| 55 | 22 | 5→5 | 0.746 | 0.336 | 0.0090 → 0.0069 | 0.0152 → 0.0038 | 0.1221 |
| 41 | 38 | 5→5 | 0.655 | 0.099 | 0.0021 → 0.0062 | 0.0023 → 0.0013 | 0.1491 |
| 42 | 40 | 5→5 | 0.672 | 0.120 | 0.0016 → 0.0041 | 0.0019 → 0.0011 | 0.1156 |
| 457 | 39 | 3→5 | 0.766 | 0.095 | 0.0016 → 0.0019 | 0.0008 → 0.0003 | 0.0740 |
| 51 | 17 | 4→4 | 1.000 | 1.000 | 0.0000 → 0.0000 | 0.0001 → 0.0001 | 0.1655 |
| 43 | 36 | 5→5 | 0.695 | 0.069 | 0.0007 → 0.0012 | 0.0005 → 0.0000 | — |
| 49 | 26 | 3→3 | 1.000 | 1.000 | 0.0002 → 0.0000 | 0.0000 → 0.0000 | — |
| 184 | 40 | 5→5 | 0.813 | 0.200 | 0.0038 → 0.0038 | 0.0049 → 0.0000 | — |

Train coverage after adaptation ≥ 50%, so no new atoms were added.

## Templates

![adapted vs dict2023](plots/adapted_vs_dict2023.png)

Dictionary: `dictionary/` (17 learned atoms; new atoms have ids ≥ 1000). Scores: `score_df20_whitened.json`. Wall time 3.9 min. Driver: `build_and_score.py`.
