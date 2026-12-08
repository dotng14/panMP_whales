# Run summary — `run_20261207_145500`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v265**)

This run: v262 → v265. Tool calls: build=2, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'select_smodel': 1, 'build': 2, 'refine_dictionary': 5, 'prune_small_motifs': 4, 'score_and_store': 3, 'merge_dict': 2, 'merge_motifs': 2}

Used `build` 2x. No `expand_from_uncovered` calls. Coverage 0.470 → 0.078, min gap 0.1219 → 0.3829, atoms 4 → 3.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 26 | 262 | list_smodels | 262 | 0.470 | 0.1219 | 4 |
| 26 | 262 | select_smodel | 262 | 0.470 | 0.1219 | 4 |
| 26 | 262 | build | 262 | 0.058 | 0.0057 | 7 |
| 26 | 262 | refine_dictionary | 262 | 0.058 | 0.0057 | 7 |
| 26 | 262 | prune_small_motifs | 262 | 0.057 | 0.0753 | 3 |
| 26 | 262 | score_and_store | 263 | 0.057 | 0.0753 | 3 |
| 26 | 263 | merge_dict | 263 | 0.470 | 0.0401 | 7 |
| 26 | 263 | prune_small_motifs | 263 | 0.470 | 0.0401 | 5 |
| 26 | 263 | refine_dictionary | 263 | 0.470 | 0.0401 | 5 |
| 26 | 263 | merge_motifs | 263 | 0.443 | 0.0026 | 4 |
| 26 | 263 | refine_dictionary | 263 | 0.443 | 0.0026 | 4 |
| 26 | 263 | merge_motifs | 263 | 0.438 | 0.1215 | 3 |
| 26 | 263 | refine_dictionary | 263 | 0.438 | 0.1215 | 3 |
| 26 | 263 | score_and_store | 264 | 0.438 | 0.1215 | 3 |
| 26 | 264 | build | 264 | 0.077 | 0.0000 | 9 |
| 26 | 264 | refine_dictionary | 264 | 0.077 | 0.0000 | 9 |
| 26 | 264 | prune_small_motifs | 264 | 0.078 | 0.3829 | 3 |
| 26 | 264 | score_and_store | **265** | 0.078 | 0.3829 | 3 |
| 26 | 265 | merge_dict | 265 | 0.469 | 0.1202 | 6 |
| 26 | 265 | prune_small_motifs | 265 | 0.468 | 0.1202 | 4 |
