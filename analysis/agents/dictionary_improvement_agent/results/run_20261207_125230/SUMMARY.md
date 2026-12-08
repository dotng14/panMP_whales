# Run summary — `run_20261207_125230`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v249**)

This run: v244 → v249. Tool calls: build=4, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'score_and_store': 6, 'build': 4, 'select_smodel': 1, 'refine_dictionary': 1, 'refine': 6, 'merge_dict': 3}

Used `build` 4x. No `expand_from_uncovered` calls. Coverage 0.455 → 0.080, min gap 0.1292 → 0.9597, atoms 5 → 2.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 22 | 244 | list_smodels | 244 | 0.455 | 0.1292 | 5 |
| 22 | 244 | score_and_store | 244 | 0.455 | 0.1292 | 5 |
| 22 | 244 | build | 244 | 0.068 | 0.0000 | 8 |
| 22 | 244 | select_smodel | 244 | 0.455 | 0.1292 | 5 |
| 22 | 244 | refine_dictionary | 244 | 0.455 | 0.1292 | 5 |
| 22 | 244 | build | 244 | 0.058 | 0.0107 | 9 |
| 22 | 244 | refine | 244 | 0.094 | 0.0686 | 4 |
| 22 | 244 | score_and_store | 245 | 0.094 | 0.0686 | 4 |
| 22 | 245 | merge_dict | 245 | 0.461 | 0.0029 | 9 |
| 22 | 245 | refine | 245 | 0.462 | 0.1174 | 6 |
| 22 | 245 | score_and_store | 246 | 0.462 | 0.1174 | 6 |
| 22 | 246 | build | 246 | 0.116 | 0.0058 | 6 |
| 22 | 246 | refine | 246 | 0.111 | 0.0950 | 3 |
| 22 | 246 | score_and_store | 247 | 0.111 | 0.0950 | 3 |
| 22 | 247 | merge_dict | 247 | 0.481 | 0.0058 | 9 |
| 22 | 247 | refine | 247 | 0.485 | 0.1298 | 5 |
| 22 | 247 | score_and_store | 248 | 0.485 | 0.1298 | 5 |
| 22 | 248 | build | 248 | 0.077 | 0.0790 | 6 |
| 22 | 248 | refine | 248 | 0.080 | 0.9597 | 2 |
| 22 | 248 | score_and_store | **249** | 0.080 | 0.9597 | 2 |
| 22 | 249 | merge_dict | 249 | 0.463 | 0.0222 | 7 |
| 22 | 249 | refine | 249 | 0.482 | 0.1212 | 5 |
