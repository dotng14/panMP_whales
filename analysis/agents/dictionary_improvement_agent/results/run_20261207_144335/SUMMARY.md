# Run summary — `run_20261207_144335`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v262**)

This run: v259 → v262. Tool calls: build=6, expand_from_uncovered=0. Counts: {'select_smodel': 3, 'build': 6, 'refine': 10, 'score_and_store': 7, 'merge_dict': 8, 'prune_small_motifs': 5, 'list_smodels': 1}

Used `build` 6x. No `expand_from_uncovered` calls. Coverage 0.062 → 0.470, min gap 0.1418 → 0.1219, atoms 3 → 4.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 25 | 255 | select_smodel | 255 | 0.441 | 0.1288 | 3 |
| 25 | 255 | build | 255 | 0.107 | 0.0009 | 7 |
| 25 | 255 | refine | 255 | 0.097 | 0.1125 | 3 |
| 25 | 255 | score_and_store | 256 | 0.097 | 0.1125 | 3 |
| 25 | 256 | merge_dict | 256 | 0.462 | 0.0982 | 6 |
| 25 | 256 | refine | 256 | 0.467 | 0.1245 | 4 |
| 25 | 256 | score_and_store | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | build | 257 | 0.045 | 0.0153 | 6 |
| 25 | 257 | refine | 257 | 0.054 | 0.0000 | 1 |
| 25 | 257 | merge_dict | 257 | 0.054 | 0.0000 | 1 |
| 25 | 257 | score_and_store | 258 | 0.054 | 0.0000 | 1 |
| 25 | 258 | select_smodel | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | build | 257 | 0.060 | 0.0043 | 5 |
| 25 | 257 | refine | 257 | 0.062 | 0.1418 | 3 |
| 25 | 257 | merge_dict | 257 | 0.062 | 0.1418 | 3 |
| 25 | 257 | score_and_store | 259 | 0.062 | 0.1418 | 3 |
| 25 | 259 | select_smodel | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | merge_dict | 257 | 0.467 | 0.1245 | 7 |
| 25 | 257 | prune_small_motifs | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | refine | 257 | 0.460 | 0.1258 | 4 |
| 25 | 257 | list_smodels | 257 | 0.460 | 0.1258 | 4 |
| 25 | 257 | merge_dict | 257 | 0.467 | 0.1245 | 7 |
| 25 | 257 | prune_small_motifs | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | refine | 257 | 0.460 | 0.1258 | 4 |
| 25 | 257 | score_and_store | 260 | 0.460 | 0.1258 | 4 |
| 25 | 260 | build | 260 | 0.058 | 0.0057 | 7 |
| 25 | 260 | merge_dict | 260 | 0.478 | 0.0057 | 11 |
| 25 | 260 | prune_small_motifs | 260 | 0.477 | 0.0094 | 6 |
| 25 | 260 | refine | 260 | 0.465 | 0.1128 | 4 |
| 25 | 260 | score_and_store | 261 | 0.465 | 0.1128 | 4 |
| 25 | 261 | build | 261 | 0.096 | 0.0076 | 5 |
| 25 | 261 | refine | 261 | 0.113 | 0.0321 | 3 |
| 25 | 261 | merge_dict | 261 | 0.477 | 0.0179 | 7 |
| 25 | 261 | prune_small_motifs | 261 | 0.477 | 0.0179 | 5 |
| 25 | 261 | refine | 261 | 0.470 | 0.1219 | 4 |
| 25 | 261 | score_and_store | **262** | 0.470 | 0.1219 | 4 |
| 25 | 262 | build | 262 | 0.047 | 0.0246 | 5 |
| 25 | 262 | refine | 262 | 0.070 | 0.0104 | 4 |
| 25 | 262 | merge_dict | 262 | 0.469 | 0.0046 | 8 |
| 25 | 262 | prune_small_motifs | 262 | 0.470 | 0.1219 | 4 |
