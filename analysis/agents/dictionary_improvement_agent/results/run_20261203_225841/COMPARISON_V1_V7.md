# Dictionary comparison: v1 vs v7

- **Run:** `analysis/agents/dictionary_improvement_agent/results/run_20261203_225841`
- **Store:** `/tmp/dict_improv_haiku_gate`
- **Model:** Claude Haiku 4.5 (`claude-haiku-4-5-20251001`)
- **Initial:** `v0001` (29 atoms)
- **Final:** `v0007` (21 atoms)
- **Eval (live):** 10 × 45-min spans from `analysis/dict_HMM/improve_scan_dictionary/selected_2023_spans.csv` (normalized placement)
- **Agent split:** year=2023, n_train=2, n_test=2, seed=0, dataset=`887b4f89bf8b`
- **Atoms dropped:** `[3, 17, 102, 103, 109, 110, 115, 118]`
- **Atoms added:** `none`
- **Atoms kept:** 21

## Verdict

**v7 is smaller and better balanced, but slightly weaker on coverage.**

On live GPU placement over the **10×2023 spans**:
- Dictionary size **29 → 21** (dropped `[3, 17, 102, 103, 109, 110, 115, 118]`)
- Coverage **0.705 → 0.692** (below the 0.7 hard floor on this broader eval)
- `max_min_coverage_ratio` **253.8 → 60.1** (much more even atom usage)
- `mean_unexplained` slightly worse (**0.242 → 0.245**)
- `min_hour_coverage` **0.649 → 0.629**

The agent’s own ScoreCards (2-span split used during the run) reported coverage **0.703 → 0.711** and accepted v2–v7 under the new gate. Re-scoring those same 2 spans with the full runner-up-gap scorer gives coverage **0.703 → 0.678**, so the accept-time coverage bump does not fully hold under this independent eval.

Note: store ScoreCards use a stand-in `median_runner_up_gap ≈ 1 − unexplained` (~0.76). Tables below labeled “live GPU” use the real placement runner-up gap (~0.02).

## Aggregate metrics (10 × 2023 spans, live GPU)

| metric | v1 | v7 | delta |
| --- | ---: | ---: | ---: |
| coverage | 0.7050 | 0.6923 | -0.0127 |
| mean_unexplained | 0.2419 | 0.2452 | +0.0032 |
| median_unexplained | 0.2324 | 0.2345 | +0.0021 |
| mean_runner_up_gap | 0.0577 | 0.0691 | +0.0114 |
| median_runner_up_gap | 0.0181 | 0.0150 | -0.0032 |
| effective_atoms | 27.0000 | 21.0000 | -6.0000 |
| min_hour_coverage | 0.6493 | 0.6293 | -0.0200 |
| max_min_coverage_ratio | 253.7815 | 60.0893 | -193.6922 |
| n_placements | 14638.0000 | 14598.0000 | -40.0000 |
| n_motifs | 29.0000 | 21.0000 | -8.0000 |

## Agent test-hour metrics (2 spans used by the loop, live GPU)

| metric | v1 | v7 | delta |
| --- | ---: | ---: | ---: |
| coverage | 0.7025 | 0.6777 | -0.0248 |
| mean_unexplained | 0.2318 | 0.2351 | +0.0033 |
| median_unexplained | 0.2233 | 0.2254 | +0.0022 |
| mean_runner_up_gap | 0.0672 | 0.0890 | +0.0219 |
| median_runner_up_gap | 0.0193 | 0.0219 | +0.0027 |
| effective_atoms | 24.0000 | 19.0000 | -5.0000 |
| min_hour_coverage | 0.6748 | 0.6408 | -0.0340 |
| max_min_coverage_ratio | 141.7857 | 88.9286 | -52.8571 |
| n_placements | 2868.0000 | 2832.0000 | -36.0000 |
| n_motifs | 29.0000 | 21.0000 | -8.0000 |

## Agent ScoreCards (from the run store)

| metric | v1 | v7 | delta |
| --- | ---: | ---: | ---: |
| coverage | 0.7025 | 0.7111 | +0.0086 |
| mean_unexplained | 0.2318 | 0.2429 | +0.0111 |
| median_runner_up_gap | 0.7767 | 0.7642 | -0.0125 |
| effective_atoms | 24.0000 | 18.0000 | -6.0000 |
| n_atoms | 29.0000 | 21.0000 | -8.0000 |
| min_window_coverage | 0.6748 | 0.7111 | +0.0363 |
| max_min_coverage_ratio | 11.7826 | 9.4089 | -2.3737 |

## Per-span coverage (10 × 2023)

| hour | v1 | v7 | delta |
| ---: | ---: | ---: | ---: |
| 0 | 0.7084 | 0.7067 | -0.0018 |
| 1 | 0.6761 | 0.6690 | -0.0070 |
| 2 | 0.6588 | 0.6478 | -0.0109 |
| 3 | 0.6748 | 0.6408 | -0.0340 |
| 4 | 0.7095 | 0.7111 | +0.0016 |
| 5 | 0.7302 | 0.7146 | -0.0156 |
| 6 | 0.7755 | 0.7627 | -0.0128 |
| 7 | 0.7271 | 0.7134 | -0.0137 |
| 8 | 0.6493 | 0.6293 | -0.0200 |
| 9 | 0.7402 | 0.7273 | -0.0130 |

## Coverage per atom

Overall: v1 coverage=0.7050 (14638 placements, 29 motifs) → v7 coverage=0.6923 (14598 placements, 21 motifs).

![Coverage per atom](coverage_per_atom_v1_v7.png)

## Per-motif table (2023)

| motif | in_v1 | in_v7 | v1 cov_frac | v7 cov_frac | v1 n_place | v7 n_place | v1 mean_gap | v7 mean_gap |
| ---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | Y | Y | 0.0072 | 0.0125 | 122 | 211 | 0.0711 | 0.2378 |
| 1 | Y | Y | 0.0408 | 0.0472 | 895 | 1034 | 0.0498 | 0.0755 |
| 3 | Y |  | 0.0170 | nan | 287 | 0 | 0.1987 | nan |
| 8 | Y | Y | 0.1377 | 0.1189 | 3020 | 2606 | 0.0634 | 0.0277 |
| 11 | Y | Y | 0.0023 | 0.0033 | 36 | 52 | 0.3785 | 0.2429 |
| 13 | Y | Y | 0.0080 | 0.0078 | 147 | 143 | 0.2361 | 0.3079 |
| 14 | Y | Y | 0.0040 | 0.0020 | 63 | 32 | 0.0744 | 0.0921 |
| 17 | Y |  | 0.0006 | nan | 7 | 0 | 0.1508 | nan |
| 19 | Y | Y | 0.0260 | 0.0152 | 475 | 278 | 0.0868 | 0.1075 |
| 100 | Y | Y | 0.0289 | 0.0224 | 396 | 307 | 0.1752 | 0.1377 |
| 101 | Y | Y | 0.0124 | 0.0126 | 194 | 197 | 0.1429 | 0.1462 |
| 102 | Y |  | 0.0170 | nan | 338 | 0 | 0.0146 | nan |
| 103 | Y |  | 0.0208 | nan | 415 | 0 | 0.0626 | nan |
| 104 | Y | Y | 0.0205 | 0.0251 | 409 | 500 | 0.0611 | 0.0880 |
| 105 | Y | Y | 0.0083 | 0.0286 | 183 | 627 | 0.0941 | 0.2932 |
| 106 | Y | Y | 0.0907 | 0.1228 | 1988 | 2692 | 0.0120 | 0.0389 |
| 107 | Y | Y | 0.0107 | 0.0077 | 196 | 141 | 0.0446 | 0.0639 |
| 108 | Y | Y | 0.0197 | 0.0161 | 393 | 321 | 0.0528 | 0.0631 |
| 109 | Y |  | 0.0227 | nan | 497 | 0 | 0.0633 | nan |
| 110 | Y |  | 0.0304 | nan | 666 | 0 | 0.0715 | nan |
| 111 | Y | Y | 0.0509 | 0.0470 | 1117 | 1030 | 0.0125 | 0.0195 |
| 112 | Y | Y | 0.0341 | 0.0364 | 748 | 799 | 0.0481 | 0.0635 |
| 113 | Y | Y | 0.0264 | 0.0423 | 578 | 927 | 0.0367 | 0.0432 |
| 114 | Y | Y | 0.0161 | 0.0302 | 354 | 662 | 0.0537 | 0.0806 |
| 115 | Y |  | 0.0005 | nan | 7 | 0 | 0.2830 | nan |
| 116 | Y | Y | 0.0147 | 0.0417 | 322 | 914 | 0.0400 | 0.0388 |
| 117 | Y | Y | 0.0237 | 0.0400 | 519 | 876 | 0.0343 | 0.0552 |
| 118 | Y |  | 0.0070 | nan | 153 | 0 | 0.0383 | nan |
| 119 | Y | Y | 0.0057 | 0.0125 | 113 | 249 | 0.1471 | 0.1516 |
