# Run summary — `run_20261207_123034`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v235**)

This run: v233 → v235. Tool calls: build=4, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'select_smodel': 2, 'build': 4, 'refine': 5, 'merge_dict': 3, 'prune_small_motifs': 1, 'score_and_store': 2, 'merge_motifs': 2}

Used `build` 4x. No `expand_from_uncovered` calls. Coverage 0.125 → 0.441, min gap 0.4201 → 0.1202, atoms 4 → 4.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 19 | 233 | list_smodels | 233 | 0.125 | 0.4201 | 4 |
| 19 | 233 | select_smodel | 189 | 0.485 | 0.1399 | 5 |
| 19 | 189 | build | 189 | 0.049 | 0.1021 | 5 |
| 19 | 189 | refine | 189 | 0.046 | 0.0000 | 1 |
| 19 | 189 | merge_dict | 189 | 0.485 | 0.0000 | 10 |
| 19 | 189 | prune_small_motifs | 189 | 0.485 | 0.1399 | 5 |
| 19 | 189 | score_and_store | 234 | 0.485 | 0.1399 | 5 |
| 19 | 234 | build | 234 | 0.061 | 0.0089 | 6 |
| 19 | 234 | refine | 234 | 0.049 | 0.0000 | 1 |
| 19 | 234 | select_smodel | 234 | 0.485 | 0.1399 | 5 |
| 19 | 234 | build | 234 | 0.087 | 0.3246 | 4 |
| 19 | 234 | refine | 234 | 0.087 | 0.9321 | 2 |
| 19 | 234 | merge_dict | 234 | 0.485 | 0.0000 | 10 |
| 19 | 234 | merge_motifs | 234 | 0.485 | 0.0000 | 9 |
| 19 | 234 | merge_motifs | 234 | 0.445 | 0.0000 | 8 |
| 19 | 234 | refine | 234 | 0.441 | 0.1202 | 4 |
| 19 | 234 | score_and_store | **235** | 0.441 | 0.1202 | 4 |
| 19 | 235 | build | 235 | 0.105 | 0.2203 | 4 |
| 19 | 235 | refine | 235 | 0.099 | 1.1191 | 2 |
| 19 | 235 | merge_dict | 235 | 0.099 | 1.1191 | 2 |
