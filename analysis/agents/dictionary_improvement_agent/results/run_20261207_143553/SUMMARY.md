# Run summary — `run_20261207_143553`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v259**)

This run: v255 → v259. Tool calls: build=3, expand_from_uncovered=0. Counts: {'select_smodel': 3, 'build': 3, 'refine': 5, 'score_and_store': 4, 'merge_dict': 4, 'prune_small_motifs': 1}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.441 → 0.062, min gap 0.1288 → 0.1418, atoms 3 → 3.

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
| 25 | 257 | score_and_store | **259** | 0.062 | 0.1418 | 3 |
| 25 | 259 | select_smodel | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | merge_dict | 257 | 0.467 | 0.1245 | 7 |
| 25 | 257 | prune_small_motifs | 257 | 0.467 | 0.1245 | 4 |
| 25 | 257 | refine | 257 | 0.460 | 0.1258 | 4 |
