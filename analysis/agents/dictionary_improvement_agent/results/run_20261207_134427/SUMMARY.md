# Run summary — `run_20261207_134427`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v252**)

This run: v249 → v252. Tool calls: build=3, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'configure_data': 1, 'merge_dict': 2, 'merge_motifs': 3, 'prune_small_motifs': 2, 'refine': 4, 'score_and_store': 3, 'build': 3, 'select_smodel': 2}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.080 → 0.469, min gap 0.9597 → 0.1287, atoms 2 → 4.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 23 | 249 | list_smodels | 249 | 0.080 | 0.9597 | 2 |
| 23 | 249 | configure_data | 249 | 0.080 | 0.9597 | 2 |
| 23 | 249 | merge_dict | 249 | 0.463 | 0.0222 | 7 |
| 23 | 249 | merge_motifs | 249 | 0.446 | 0.0484 | 6 |
| 23 | 249 | prune_small_motifs | 249 | 0.446 | 0.1023 | 5 |
| 23 | 249 | refine | 249 | 0.441 | 0.1200 | 4 |
| 23 | 249 | score_and_store | 250 | 0.441 | 0.1200 | 4 |
| 23 | 250 | build | 250 | 0.048 | 0.1261 | 4 |
| 23 | 250 | refine | 250 | 0.039 | 0.0000 | 1 |
| 23 | 250 | select_smodel | 250 | 0.441 | 0.1200 | 4 |
| 23 | 250 | build | 250 | 0.119 | 0.0277 | 6 |
| 23 | 250 | refine | 250 | 0.115 | 0.0195 | 3 |
| 23 | 250 | score_and_store | 251 | 0.115 | 0.0195 | 3 |
| 23 | 251 | select_smodel | 250 | 0.441 | 0.1200 | 4 |
| 23 | 250 | merge_dict | 250 | 0.467 | 0.0184 | 7 |
| 23 | 250 | merge_motifs | 250 | 0.463 | 0.0158 | 6 |
| 23 | 250 | prune_small_motifs | 250 | 0.463 | 0.1187 | 4 |
| 23 | 250 | refine | 250 | 0.469 | 0.1287 | 4 |
| 23 | 250 | score_and_store | **252** | 0.469 | 0.1287 | 4 |
| 23 | 252 | build | 252 | 0.316 | 0.0099 | 8 |
| 23 | 252 | merge_motifs | 252 | 0.276 | 0.2794 | 7 |
