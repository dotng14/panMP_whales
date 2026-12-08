# Run summary — `run_20261207_121003`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v228**)

This run: v223 → v228. Tool calls: build=3, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'inspect_motifs': 1, 'prune_small_motifs': 2, 'refine_dictionary': 5, 'score_and_store': 5, 'build': 3, 'merge_motifs': 3, 'merge_dict': 1}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.081 → 0.067, min gap 0.0422 → 0.0004, atoms 11 → 3.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 17 | 223 | list_smodels | 223 | 0.081 | 0.0422 | 11 |
| 17 | 223 | inspect_motifs | 223 | 0.081 | 0.0422 | 11 |
| 17 | 223 | prune_small_motifs | 223 | 0.081 | 0.3734 | 3 |
| 17 | 223 | refine_dictionary | 223 | 0.081 | 0.3734 | 3 |
| 17 | 223 | score_and_store | 224 | 0.081 | 0.3734 | 3 |
| 17 | 224 | build | 224 | 0.073 | 0.0137 | 6 |
| 17 | 224 | merge_motifs | 224 | 0.059 | 0.2246 | 5 |
| 17 | 224 | refine_dictionary | 224 | 0.059 | 0.2246 | 5 |
| 17 | 224 | score_and_store | 225 | 0.059 | 0.2246 | 5 |
| 17 | 225 | prune_small_motifs | 225 | 0.059 | 0.8130 | 2 |
| 17 | 225 | refine_dictionary | 225 | 0.059 | 0.8130 | 2 |
| 17 | 225 | score_and_store | 226 | 0.059 | 0.8130 | 2 |
| 17 | 226 | build | 226 | 0.100 | 0.0591 | 4 |
| 17 | 226 | merge_motifs | 226 | 0.052 | 0.0237 | 3 |
| 17 | 226 | refine_dictionary | 226 | 0.052 | 0.0237 | 3 |
| 17 | 226 | score_and_store | 227 | 0.052 | 0.0237 | 3 |
| 17 | 227 | build | 227 | 0.077 | 0.0054 | 4 |
| 17 | 227 | merge_motifs | 227 | 0.067 | 0.0004 | 3 |
| 17 | 227 | refine_dictionary | 227 | 0.067 | 0.0004 | 3 |
| 17 | 227 | score_and_store | **228** | 0.067 | 0.0004 | 3 |
| 17 | 228 | merge_dict | 228 | 0.074 | 0.0460 | 5 |
