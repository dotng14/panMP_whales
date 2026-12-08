# Run summary — `run_20261207_110314`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v216**)

This run: v211 → v216. Tool calls: build=3, expand_from_uncovered=0. Counts: {'select_smodel': 2, 'list_smodels': 1, 'build': 3, 'refine': 5, 'score_and_store': 5, 'merge_dict': 1, 'merge_motifs': 2, 'eliminate': 1}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.066 → 0.447, min gap 0.5982 → 0.1125, atoms 3 → 10.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 14 | 211 | select_smodel | 189 | 0.485 | 0.1399 | 5 |
| 14 | 189 | list_smodels | 189 | 0.485 | 0.1399 | 5 |
| 14 | 189 | build | 189 | 0.072 | 0.0000 | 10 |
| 14 | 189 | refine | 189 | 0.087 | 0.0439 | 10 |
| 14 | 189 | score_and_store | 212 | 0.087 | 0.0439 | 10 |
| 14 | 212 | build | 212 | 0.093 | 0.0124 | 11 |
| 14 | 212 | refine | 212 | 0.088 | 0.0112 | 11 |
| 14 | 212 | score_and_store | 213 | 0.088 | 0.0112 | 11 |
| 14 | 213 | build | 213 | 0.051 | 0.0179 | 8 |
| 14 | 213 | refine | 213 | 0.082 | 0.1902 | 8 |
| 14 | 213 | score_and_store | 214 | 0.082 | 0.1902 | 8 |
| 14 | 214 | select_smodel | 189 | 0.485 | 0.1399 | 5 |
| 14 | 189 | merge_dict | 189 | 0.483 | 0.0106 | 13 |
| 14 | 189 | merge_motifs | 189 | 0.450 | 0.0249 | 12 |
| 14 | 189 | eliminate | 189 | 0.427 | 0.0249 | 11 |
| 14 | 189 | refine | 189 | 0.461 | 0.0375 | 11 |
| 14 | 189 | score_and_store | 215 | 0.461 | 0.0375 | 11 |
| 14 | 215 | merge_motifs | 215 | 0.446 | 0.0369 | 10 |
| 14 | 215 | refine | 215 | 0.447 | 0.1125 | 10 |
| 14 | 215 | score_and_store | **216** | 0.447 | 0.1125 | 10 |
