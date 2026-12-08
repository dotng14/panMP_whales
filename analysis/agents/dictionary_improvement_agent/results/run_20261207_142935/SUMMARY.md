# Run summary — `run_20261207_142935`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v255**)

This run: v252 → v255. Tool calls: build=3, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'finish': 1, 'build': 3, 'refine_dictionary': 5, 'prune_small_motifs': 3, 'score_and_store': 3, 'select_smodel': 1, 'merge_dict': 2, 'merge_motifs': 1}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.469 → 0.441, min gap 0.1287 → 0.1288, atoms 4 → 3.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 24 | 252 | list_smodels | 252 | 0.469 | 0.1287 | 4 |
| 24 | 252 | finish | 252 | 0.469 | 0.1287 | 4 |
| 24 | 252 | build | 252 | 0.470 | 0.0228 | 7 |
| 24 | 252 | refine_dictionary | 252 | 0.470 | 0.0228 | 7 |
| 24 | 252 | prune_small_motifs | 252 | 0.469 | 0.1287 | 4 |
| 24 | 252 | build | 252 | 0.470 | 0.0273 | 7 |
| 24 | 252 | refine_dictionary | 252 | 0.470 | 0.0273 | 7 |
| 24 | 252 | score_and_store | 253 | 0.470 | 0.0273 | 7 |
| 24 | 253 | select_smodel | 252 | 0.469 | 0.1287 | 4 |
| 24 | 252 | merge_dict | 252 | 0.484 | 0.0171 | 6 |
| 24 | 252 | merge_motifs | 252 | 0.446 | 0.1264 | 5 |
| 24 | 252 | prune_small_motifs | 252 | 0.441 | 0.1288 | 3 |
| 24 | 252 | refine_dictionary | 252 | 0.441 | 0.1288 | 3 |
| 24 | 252 | score_and_store | 254 | 0.441 | 0.1288 | 3 |
| 24 | 254 | build | 254 | 0.059 | 0.1353 | 3 |
| 24 | 254 | refine_dictionary | 254 | 0.059 | 0.1353 | 3 |
| 24 | 254 | merge_dict | 254 | 0.442 | 0.1202 | 6 |
| 24 | 254 | prune_small_motifs | 254 | 0.441 | 0.1288 | 3 |
| 24 | 254 | refine_dictionary | 254 | 0.441 | 0.1288 | 3 |
| 24 | 254 | score_and_store | **255** | 0.441 | 0.1288 | 3 |
