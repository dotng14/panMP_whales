# Run summary — `run_20261207_123601`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v240**)

This run: v235 → v240. Tool calls: build=3, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'build': 3, 'refine': 5, 'score_and_store': 5, 'merge_dict': 3, 'prune_small_motifs': 3}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.441 → 0.125, min gap 0.1202 → 1.1733, atoms 4 → 2.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 20 | 235 | list_smodels | 235 | 0.441 | 0.1202 | 4 |
| 20 | 235 | build | 235 | 0.044 | 0.3067 | 3 |
| 20 | 235 | refine | 235 | 0.044 | 0.6435 | 2 |
| 20 | 235 | score_and_store | 236 | 0.044 | 0.6435 | 2 |
| 20 | 236 | merge_dict | 236 | 0.447 | 0.0911 | 6 |
| 20 | 236 | refine | 236 | 0.444 | 0.1268 | 4 |
| 20 | 236 | score_and_store | 237 | 0.444 | 0.1268 | 4 |
| 20 | 237 | build | 237 | 0.046 | 0.1951 | 4 |
| 20 | 237 | refine | 237 | 0.046 | 0.3015 | 2 |
| 20 | 237 | score_and_store | 238 | 0.046 | 0.3015 | 2 |
| 20 | 238 | merge_dict | 238 | 0.444 | 0.1268 | 6 |
| 20 | 238 | prune_small_motifs | 238 | 0.444 | 0.1268 | 4 |
| 20 | 238 | refine | 238 | 0.441 | 0.1182 | 4 |
| 20 | 238 | score_and_store | 239 | 0.441 | 0.1182 | 4 |
| 20 | 239 | build | 239 | 0.123 | 0.2563 | 5 |
| 20 | 239 | prune_small_motifs | 239 | 0.123 | 0.2563 | 4 |
| 20 | 239 | refine | 239 | 0.125 | 1.1733 | 2 |
| 20 | 239 | score_and_store | **240** | 0.125 | 1.1733 | 2 |
| 20 | 240 | merge_dict | 240 | 0.471 | 0.0182 | 6 |
| 20 | 240 | prune_small_motifs | 240 | 0.471 | 0.1171 | 5 |
