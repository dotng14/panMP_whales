# dict2022 vs dict2023 — learned atoms

dict2022 was built by warm-starting `learn_limited_overlap` from dict2023's 17 learned atoms on 2 h train + 2 h test of 2022 SOCAL_H_73_HE (minute energy > 0.2), then letting the learner prune and add atoms. The warm-started atoms were **renumbered** (dict2023 learned atoms in order → ids 41…57), so the same id means different atoms in the two dictionaries. Matching below is by warm-start order and is checked by width.

Coverage columns are per-atom (`placements × width / bins`) on each dictionary's own eval hours: **2023** = dict2023 train/test (SOCAL_H_76, 2023-04-26), **2022** = dict2022 train/test (SOCAL_H_73_HE, Jan–Apr 2022). Template drift compares the stored atoms: `mean cos` is the cosine between mean templates, `subspace` the mean squared cosine of principal angles between the component subspaces (1 = identical).

## Summary

| | count |
| --- | ---: |
| dict2023 learned atoms | 17 |
| survived the warm start into dict2022 | **11** |
| pruned while training on 2022 | 6 |
| new atoms learned on 2022 | 11 |
| dict2022 learned atoms | 22 |

## Findings

- **Survivors are frozen copies.** All 11 surviving atoms are bit-for-bit the dict2023 atoms (mean cos and subspace overlap 1.000): the learner keeps or prunes warm-started atoms but does not re-fit them. What changed is only how often they win on 2022 data.
- **The dominant 2023 atom did not survive.** dict2023 45 (31 cols, 3.8 s) covered 0.38–0.45 of the 2023 eval hours and most of the 2023 year, but was pruned in the first learning pass on 2022 data. 2022 coverage is instead spread over short new atoms (11–19 cols, 1.4–2.3 s: 97, 91, 157, 212, 148).
- **Short survivors carry over best.** The 10–11 col survivors (dict2023 46, 52, 54 → 45, 51, 53) are used as much or more on 2022 (51 reaches 0.133 test coverage). The long ones (36–39 cols: 43, 457) and the rarely used 48–51 survive only nominally (≤0.002 coverage).
- **Pruned atoms partly reappear as shorter new atoms.** dict2023 42 and 184 (40 cols) have their closest dict2022 matches in new 14-col atoms 157 and 91 (best-shift mean cos 0.70, 0.74), consistent with 2022 units being shorter or less stereotyped. Best-shift cosines between non-negative whitened means are inflated (visibly different atoms still score 0.4–0.6), so only values ≳0.7 suggest a real relation.
- **The new short 2022 atoms are mostly steady tones.** 97, 91, 157, 148, 212, 264 and 102 are flat, constant-frequency bands at about 300–420 Hz that last the whole atom. Their closest dict2023 atoms (41, 42, 184) are short localized upsweeps in the same band. Either 2022 song units are held longer and steadier at that pitch, or these atoms model a tonal background (e.g. instrument or vessel tones) that passes the background-novelty gate — worth checking against the audio before treating them as song units.
- **New long 2022 atoms overfit.** 87, 90, 94, 98 (35–38 cols) cover 0.039 of the train hours but ≈0.002 of the test hours — about half of the train/test coverage drop (0.577 → 0.494); 212, 148 and 102 lose most of the rest.

## Lineage of every dict2023 atom

| dict2023 id | width (s) | comps | 2023 cov train / test | fate | dict2022 id | 2022 cov train / test |
| ---: | ---: | ---: | --- | --- | ---: | --- |
| 41 | 38 (4.7) | 5 | 0.006 / 0.001 | pruned (pass 1) | — | — |
| 42 | 40 (4.9) | 5 | 0.019 / 0.004 | pruned (pass 2) | — | — |
| 43 | 36 (4.4) | 5 | 0.006 / 0.004 | **survived** | 43 | 0.001 / 0.001 |
| 45 | 31 (3.8) | 5 | 0.384 / 0.449 | pruned (pass 1) | — | — |
| 46 | 10 (1.2) | 5 | 0.034 / 0.031 | **survived** | 45 | 0.045 / 0.056 |
| 47 | 20 (2.5) | 5 | 0.031 / 0.028 | **survived** | 46 | 0.028 / 0.011 |
| 48 | 24 (2.9) | 5 | 0.003 / 0.000 | **survived** | 47 | 0.001 / 0.000 |
| 49 | 26 (3.2) | 3 | 0.002 / 0.000 | **survived** | 48 | 0.000 / 0.000 |
| 50 | 14 (1.7) | 5 | 0.007 / 0.003 | **survived** | 49 | 0.000 / 0.002 |
| 51 | 17 (2.1) | 4 | 0.001 / 0.001 | **survived** | 50 | 0.000 / 0.000 |
| 52 | 10 (1.2) | 5 | 0.019 / 0.017 | **survived** | 51 | 0.035 / 0.133 |
| 53 | 24 (2.9) | 5 | 0.057 / 0.058 | **survived** | 52 | 0.023 / 0.019 |
| 54 | 11 (1.4) | 5 | 0.024 / 0.017 | **survived** | 53 | 0.048 / 0.037 |
| 55 | 22 (2.7) | 5 | 0.037 / 0.038 | pruned (pass 2) | — | — |
| 153 | 11 (1.4) | 5 | 0.027 / 0.025 | pruned (pass 1) | — | — |
| 184 | 40 (4.9) | 5 | 0.010 / 0.001 | pruned (pass 1) | — | — |
| 457 | 39 (4.8) | 3 | 0.004 / 0.004 | **survived** | 57 | 0.001 / 0.000 |

## Survivors — how much they changed and how they are used

| dict2023 → dict2022 | width | comps 23→22 | mean cos | subspace | 2023 test cov | 2022 train cov | 2022 test cov | 2022 test med. div gap |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 43 → 43 | 36 | 5→5 | 1.000 | 1.000 | 0.004 | 0.001 | 0.001 | 0.047 |
| 46 → 45 | 10 | 5→5 | 1.000 | 1.000 | 0.031 | 0.045 | 0.056 | 0.081 |
| 47 → 46 | 20 | 5→5 | 1.000 | 1.000 | 0.028 | 0.028 | 0.011 | 0.160 |
| 48 → 47 | 24 | 5→5 | 1.000 | 1.000 | 0.000 | 0.001 | 0.000 | — |
| 49 → 48 | 26 | 3→3 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | — |
| 50 → 49 | 14 | 5→5 | 1.000 | 1.000 | 0.003 | 0.000 | 0.002 | 0.101 |
| 51 → 50 | 17 | 4→4 | 1.000 | 1.000 | 0.001 | 0.000 | 0.000 | 0.284 |
| 52 → 51 | 10 | 5→5 | 1.000 | 1.000 | 0.017 | 0.035 | 0.133 | 0.145 |
| 53 → 52 | 24 | 5→5 | 1.000 | 1.000 | 0.058 | 0.023 | 0.019 | 0.210 |
| 54 → 53 | 11 | 5→5 | 1.000 | 1.000 | 0.017 | 0.048 | 0.037 | 0.258 |
| 457 → 57 | 39 | 3→3 | 1.000 | 1.000 | 0.004 | 0.001 | 0.000 | — |

## Pruned dict2023 atoms

| dict2023 id | width | 2023 train cov | 2023 test cov | pruned in pass | closest dict2022 atom (best-shift mean cos) |
| ---: | ---: | ---: | ---: | ---: | --- |
| 41 | 38 | 0.006 | 0.001 | 1 | 51 (w 10, 0.759) |
| 42 | 40 | 0.019 | 0.004 | 2 | 157 (w 14, 0.700) |
| 45 | 31 | 0.384 | 0.449 | 1 | 43 (w 36, 0.505) |
| 55 | 22 | 0.037 | 0.038 | 2 | 43 (w 36, 0.595) |
| 153 | 11 | 0.027 | 0.025 | 1 | 264 (w 11, 0.506) |
| 184 | 40 | 0.010 | 0.001 | 1 | 91 (w 14, 0.735) |

## New atoms learned on 2022

| dict2022 id | width (s) | comps | 2022 train cov | 2022 test cov | test med. div gap | closest dict2023 atom (best-shift mean cos) |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 97 | 18 (2.2) | 5 | 0.061 | 0.072 | 0.079 | 41 (w 38, 0.572) |
| 91 | 14 (1.7) | 5 | 0.080 | 0.053 | 0.095 | 184 (w 40, 0.735) |
| 157 | 14 (1.7) | 5 | 0.068 | 0.052 | 0.092 | 42 (w 40, 0.700) |
| 148 | 19 (2.3) | 5 | 0.042 | 0.021 | 0.056 | 184 (w 40, 0.583) |
| 212 | 11 (1.4) | 5 | 0.056 | 0.020 | 0.208 | 184 (w 40, 0.588) |
| 264 | 11 (1.4) | 5 | 0.023 | 0.008 | 0.167 | 42 (w 40, 0.634) |
| 102 | 22 (2.7) | 5 | 0.027 | 0.006 | 0.139 | 42 (w 40, 0.663) |
| 87 | 36 (4.4) | 5 | 0.010 | 0.001 | 0.309 | 45 (w 31, 0.407) |
| 90 | 35 (4.3) | 5 | 0.010 | 0.001 | 0.079 | 42 (w 40, 0.564) |
| 98 | 38 (4.7) | 5 | 0.016 | 0.000 | — | 45 (w 31, 0.389) |
| 94 | 38 (4.7) | 2 | 0.003 | 0.000 | — | 53 (w 24, 0.443) |

## Mean templates (jet, each panel scaled to its own range)

![survivors](compare_2022_2023/survivors.png)

![pruned](compare_2022_2023/pruned.png)

![new](compare_2022_2023/new_2022.png)

Generated by `compare_dict2022_dict2023.py`.
