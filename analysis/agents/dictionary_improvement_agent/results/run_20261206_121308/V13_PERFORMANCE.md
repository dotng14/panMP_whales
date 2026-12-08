# Dictionary v13 — performance detail

Run: `run_20261206_121308` · store `/tmp/dict_improv_haiku_20261206_121308`
Parent: **v12** · created `2026-12-06T17:23:24.714214+00:00`
Model path: `/tmp/dict_improv_haiku_20261206_121308/motif_dictionary/2023/v0013/model`

## ScoreCard (live GPU placement)

| Metric | v13 | seed v1 | Target |
| --- | ---: | ---: | --- |
| coverage | **0.4627** | 0.6761 | ~0.7 ↑ |
| median_runner_up_gap (minₚ) | **0.1472** | 0.002605 | ≥ 0.1 ↑ |
| n_atoms | **5** | 29 | smaller better |
| effective_atoms | **4** | 23 | — |
| mean_unexplained | **0.2611** | 0.2363 | ↓ |
| min_window_coverage | **0.4627** | 0.6761 | ↑ |
| max_min_coverage_ratio | **78.69** | 59.02 | ↓ |

Score source: `gpu_run_placement` · eval_dataset_id `eb9727ed53de` · n_placements=965

**Headline:** v13 is the best-gap checkpoint from this run (minₚ median gap **0.147**, above the 0.1 floor). Coverage is **0.463**, well below seed v1 (0.676) and the ~0.7 target — a classic gap-vs-coverage tradeoff after aggressive retraction.

## Rationale (from store manifest)

Exploration round: expanded 2 atoms (120, 121), merged 120←121, merged 8←121, refined 3 iters. IMPROVED median_gap to 0.147 (56× seed)! Coverage 46.3%. 5-atom stable dict: Atom 8 (35.5% coverage, 0.1472 gap leader), Atom 100 (5.0% coverage, 0.427 gap), Atom 103 (3.6% coverage, 0.178 gap), Atom 105 (1.6% coverage, 0.259 gap), Atom 119 (0.5% coverage, 0.302 gap). All atoms above 0.1 hard floor. Version 13 checkpoint.

## Per-atom table

| motif_id | width | n_placements | coverage_frac | median_gap | mean_gap | mean_unexplained | top_runner_up | top_runner_up_frac |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 10 | 779 | 0.3553 | 0.1472 | 0.2022 | 0.2840 | 119 | 0.996 |
| 100 | 16 | 69 | 0.0504 | 0.4273 | 0.3700 | 0.2142 | 8 | 0.986 |
| 103 | 11 | 72 | 0.0361 | 0.1777 | 0.1740 | 0.1483 | 105 | 0.903 |
| 105 | 10 | 36 | 0.0164 | 0.2593 | 0.2710 | 0.0627 | 103 | 1.000 |
| 119 | 11 | 9 | 0.0045 | 0.3020 | 0.3045 | 0.3371 | 8 | 1.000 |

Binding atom for the ScoreCard gap metric: **8** (`median_gap` = 0.1472 = overall minₚ).

## Figures

### Coverage per atom

![Coverage per atom](plots/v13_coverage_per_atom.png)

Atom **8** dominates (~35.5% of columns). The other four atoms are much smaller.

### Median leader–runner-up gap per atom

![Gap per atom](plots/v13_gap_per_atom.png)

All five atoms clear the 0.1 target (green). Atom 8 is the binding (lowest) gap.

### Placements per atom

![Placements per atom](plots/v13_placements_per_atom.png)

## Atoms on disk

```
mean_008.npy / template_008.npy
mean_100.npy / template_100.npy
mean_103.npy / template_103.npy
mean_105.npy / template_105.npy
mean_119.npy / template_119.npy
```

