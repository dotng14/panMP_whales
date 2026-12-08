# Run summary — `run_20261206_183121`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v155 → **v161**)

Tool calls (from STEPS): build=2, expand_from_uncovered=0
Counts: {'inspect_motifs': 1, 'merge_motifs': 2, 'refine_dictionary': 6, 'score_and_store': 6, 'select_smodel': 3, 'build': 2}

Used `build` 2x. No `expand_from_uncovered` calls. Coverage regressed vs start.

| Ver | cov | min_gap | n_atoms |
| ---: | ---: | ---: | ---: |
| 155 (start) | 0.515 | 0.0104 | 8 |
| 156 | 0.492 | 0.0759 | 7 |
| 157 | 0.455 | 0.0172 | 6 |
| 158 | 0.492 | 0.0759 | 7 |
| 159 | 0.492 | 0.0759 | 7 |
| 160 | 0.492 | 0.0759 | 7 |
| 161 **(current)** | 0.492 | 0.0759 | 7 |

Δ coverage: -0.022 · Δ gap: +0.0655 · Δ n_atoms: -1

