# Run summary — `run_20261206_202428`

Haiku 4.5 · forced max_steps=1000 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v206**)

This run: v203 → v206. Tool calls: build=2, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'build': 2, 'eliminate': 6, 'refine_dictionary': 3, 'score_and_store': 3, 'prune_small_motifs': 2, 'select_smodel': 1, 'merge_dict': 1}

Used `build` 2x. No `expand_from_uncovered` calls. Coverage 0.064 → 0.464, min gap 0.0494 → 0.1575, atoms 6 → 4.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 12 | 203 | list_smodels | 203 | 0.064 | 0.0494 | 6 |
| 12 | 203 | build | 203 | 0.043 | 0.0034 | 6 |
| 12 | 203 | eliminate | 203 | 0.043 | 0.0034 | 5 |
| 12 | 203 | refine_dictionary | 203 | 0.043 | 0.0034 | 5 |
| 12 | 203 | score_and_store | 204 | 0.043 | 0.0034 | 5 |
| 12 | 204 | build | 204 | 0.066 | 0.0124 | 8 |
| 12 | 204 | prune_small_motifs | 204 | 0.066 | 0.0124 | 7 |
| 12 | 204 | eliminate | 204 | 0.066 | 0.0124 | 6 |
| 12 | 204 | eliminate | 204 | 0.066 | 0.0124 | 5 |
| 12 | 204 | refine_dictionary | 204 | 0.066 | 0.0124 | 5 |
| 12 | 204 | score_and_store | 205 | 0.066 | 0.0124 | 5 |
| 12 | 205 | select_smodel | 189 | 0.485 | 0.1399 | 5 |
| 12 | 189 | merge_dict | 189 | 0.485 | 0.1224 | 8 |
| 12 | 189 | prune_small_motifs | 189 | 0.464 | 0.1224 | 7 |
| 12 | 189 | eliminate | 189 | 0.464 | 0.1575 | 6 |
| 12 | 189 | eliminate | 189 | 0.464 | 0.1575 | 5 |
| 12 | 189 | eliminate | 189 | 0.464 | 0.1575 | 4 |
| 12 | 189 | refine_dictionary | 189 | 0.464 | 0.1575 | 4 |
| 12 | 189 | score_and_store | **206** | 0.464 | 0.1575 | 4 |
