# dict2023 applied to 2023 df20

Pursuit identical to `learn._pursuit` with the dictionary's knobs (GPU float64 explain, OpenMP C per-window greedy). Coverage counts placements with `unexplained <= tau`.

## Overall

| field | value |
| --- | ---: |
| blocks (≤1 h) | 8341 |
| audio hours | 8288.3 |
| coverage | **0.7148** |
| placements (after tau / before) | 6090768 / 6469196 |
| median gap, learned | 0.0000 |
| median diversity gap, learned | 0.0939 |
| first / last block (UTC) | 2023-01-01 00:22:17 / 2023-12-31 23:41:15 |
| gap / tau_bg / k / eps / tau | `0.05` / `-0.12` / `1` / `0.01` / `0.7` |

Atom coverage = placements × width / total bins. Gap = winner − best other atom within ±3 columns; diversity gap = vs other learned atoms only.

## Learned atoms

| atom | width | placements | coverage | median gap | median diversity gap | median unexplained |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 45 | 31 | 5168445 | 0.6613 | 0.0000 | 0.0933 | 0.3141 |
| 47 | 20 | 173502 | 0.0143 | 0.0000 | 0.1069 | 0.3608 |
| 153 | 11 | 195616 | 0.0089 | 0.0000 | 0.0965 | 0.4192 |
| 46 | 10 | 188687 | 0.0078 | 0.0000 | 0.0963 | 0.5201 |
| 53 | 24 | 65677 | 0.0065 | 0.0220 | 0.1921 | 0.3983 |
| 54 | 11 | 139683 | 0.0063 | 0.0209 | 0.1870 | 0.3468 |
| 52 | 10 | 106636 | 0.0044 | 0.0089 | 0.1454 | 0.4205 |
| 55 | 22 | 31701 | 0.0029 | 0.0000 | 0.1098 | 0.3350 |
| 184 | 40 | 3972 | 0.0007 | 0.0000 | 0.0694 | 0.4210 |
| 42 | 40 | 2643 | 0.0004 | 0.0000 | 0.0886 | 0.4544 |
| 50 | 14 | 6671 | 0.0004 | 0.1323 | 0.2271 | 0.4674 |
| 41 | 38 | 2098 | 0.0003 | 0.0479 | 0.0962 | 0.5358 |
| 48 | 24 | 3234 | 0.0003 | 0.0000 | 0.0944 | 0.4375 |
| 43 | 36 | 1620 | 0.0002 | 0.0000 | 0.0916 | 0.4323 |
| 49 | 26 | 232 | 0.0000 | 0.0000 | 0.1332 | 0.3719 |
| 51 | 17 | 261 | 0.0000 | 0.1122 | 0.1569 | 0.5107 |
| 457 | 39 | 90 | 0.0000 | 0.0001 | 0.1473 | 0.3342 |

## By deployment

| deployment | audio hours | coverage |
| --- | ---: | ---: |
| SOCAL_H_75_HE | 2567.4 | 0.6588 |
| SOCAL_H_76 | 4256.3 | 0.7483 |
| SOCAL_H_77 | 1464.6 | 0.7159 |

## By month

| month | audio hours | coverage |
| --- | ---: | ---: |
| 2023-01 | 744.1 | 0.6679 |
| 2023-02 | 671.7 | 0.6537 |
| 2023-03 | 743.8 | 0.6478 |
| 2023-04 | 719.1 | 0.6989 |
| 2023-05 | 743.8 | 0.7409 |
| 2023-06 | 720.0 | 0.7460 |
| 2023-07 | 744.6 | 0.7542 |
| 2023-08 | 743.6 | 0.7541 |
| 2023-09 | 719.8 | 0.7504 |
| 2023-10 | 273.2 | 0.7509 |
| 2023-11 | 720.0 | 0.7325 |
| 2023-12 | 744.6 | 0.6999 |
