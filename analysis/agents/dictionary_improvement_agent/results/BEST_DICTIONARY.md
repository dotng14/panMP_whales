# Best dictionary so far

## Limited-overlap covsep (4×1h alt) — **dict2023**

Canonical forever copy: [`analysis/dictionaries/dict2023/`](../../dictionaries/dict2023/) (legacy alias `CPLUS5/` → symlink).  
Train/test coverage **0.672 / 0.680**, 17 learned atoms. Formerly called C+5 / CPLUS5. See that README / `MANIFEST.json`.

---

## Older 10×2023 GPU line

**Winner:** 29-atom 2023 seed (agent store **v1**), sourced from the normalized expand/refine pipeline.

Live GPU placement on the **10 × 2023** eval spans still prefers this dictionary over every agent mutation that has been independently re-scored. From-scratch Haiku/Sonnet builds have not exceeded ~0.34 coverage.

## Location

| | |
|---|---|
| **Canonical atoms** | `analysis/dict_HMM/improve_scan_dictionary/results/unnorm_vs_norm_10x/norm_expanded_20/atoms_final` |
| **Agent store copy** | `/tmp/dict_improv_store_20261203_194731/motif_dictionary/2023/v0001/model` (also `…/dict_improv_haiku_gate/…/v0001/model`) |
| **Season** | 2023 |
| **Motif ids (29)** | `0, 1, 3, 8, 11, 13, 14, 17, 19, 100–119` |

## Per-atom plots (10 × 2023 live GPU)

Source: `run_20261203_215107/comparison_metrics.json` → `initial.score_10spans.per_motif`.

### Coverage per atom

![Coverage per atom](BEST_DICTIONARY_coverage_per_atom.png)

Atom **8** dominates (`coverage_frac` ≈ 0.138); several atoms are near-zero (e.g. 17, 115).

### Leader–runner-up gap per atom

![Gap per atom](BEST_DICTIONARY_gap_per_atom.png)

Most atoms sit below the 0.1 target. Binding atom **106** has `median_gap` ≈ 0.0019 (top runner-up 8).

## Scores vs goals

Prompt targets: coverage ~0.7 · n_atoms ~25 · `max_min_coverage_ratio` ~10 · `median_runner_up_gap` ≥ 0.1.

| Metric | Live GPU (10 × 2023) | Agent ScoreCard (2-span store) | Target |
|---|---:|---:|---|
| coverage | **0.7050** | 0.7025 | ~0.7 ✓ |
| n_atoms / effective_atoms | 29 / 27 | 29 / 24 | ~25 (slightly large) |
| mean_unexplained | 0.2419 | 0.2318 | lower better |
| min_hour / min_window coverage | 0.6493 | 0.6748 | — |
| max_min_coverage_ratio | **253.8** | 11.78 | ~10 ✗ on broad eval |
| minₚ median leader–runner-up gap | **0.00187** (atom 106) | 0.777\* | ≥0.1 ✗ |
| global median placement gap | 0.0181 | — | (not the prompt metric) |

\*Store ScoreCards historically used a stand-in gap (~`1 − unexplained`), not live placement gaps.

### Min over atoms of median leader–runner-up gap

Definition (matches the prompt): for each atom, take the **median** of `explained(leader) − explained(runner-up)` on that atom’s placements; then take the **minimum** of those per-atom medians over atoms with ≥1 placement.

On the 10 × 2023 live GPU eval (`run_20261203_215107/comparison_metrics.json`):

| | |
|---|---|
| **minₚ median_gap** | **0.00187** |
| Binding atom | **106** (top runner-up **8**, n=1988, cov_frac=0.091) |
| Target | ≥ 0.1 |

Worst atoms by median gap (same eval):

| motif | median_gap | mean_gap | n_placements | top_RU |
| ---: | ---: | ---: | ---: | ---: |
| 106 | 0.00187 | 0.0120 | 1988 | 8 |
| 111 | 0.00238 | 0.0125 | 1117 | 106 |
| 113 | 0.00666 | 0.0367 | 578 | 102 |
| 102 | 0.00875 | 0.0146 | 338 | 106 |
| 116 | 0.01300 | 0.0400 | 322 | 112 |

## Why this one

1. **Highest validated coverage** among dictionaries with a full 10-span live GPU re-score (`run_20261203_215107`, `run_20261203_225841`).
2. Agent prune/merge paths that look better on store cards (**gate v7**: 21 atoms, store cov 0.711) **lose** on the same 10-span eval (cov **0.692**, min_hour 0.629).
3. The only clear stored live win over the seed was **v2** in `run_20261203_194731` (refine×3 → store cov **0.7095**, ratio 9.14) — but that ScoreCard is a **1-span** eval and was never re-run on the 10-span set. Later mutations from that run regressed.
4. From-scratch randomized/pan runs (`run_20261204_163529` etc.) top out around **cov 0.34 / 3 atoms** — not competitive.

## Close runners-up

| Dictionary | Path | Note |
|---|---|---|
| **v2 refine** | `/tmp/dict_improv_store_20261203_194731/…/v0002` | Only agent mutation that beat seed on its own live ScoreCard; needs 10-span confirm |
| **gate v7** | `/tmp/dict_improv_haiku_gate/…/v0007` | Smaller (21), better balance (ratio 60 on 10-span) but weaker coverage |

## Gaps still open

- Coverage balance is poor on 10-span (`max_min_coverage_ratio` ≫ 10); a few atoms dominate (e.g. 8, 106).
- `minₚ median_gap` is **0.00187** (atom 106 vs 8) — far below the 0.1 target; several high-coverage atoms are near-duplicates.
- Size is 29 vs target ~25; aggressive shrinking so far has traded away coverage.

## References

- `run_20261203_225841/COMPARISON_V1_V7.md` — v1 vs pruned v7 (10-span)
- `run_20261203_215107/COMPARISON_REPORT.md` — v1 vs agent final v4
- `run_20261203_194731/TRACE_SUMMARY.md` — v2 as best stored improvement in that loop
- `run_20261204_163529/COVERAGE_N_ATOMS_PLOT.md` — from-scratch ceiling ~0.34
