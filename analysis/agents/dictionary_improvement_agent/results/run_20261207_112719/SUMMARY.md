# Run summary — `run_20261207_112719`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v221**)

This run: v216 → v221. Tool calls: build=3, expand_from_uncovered=0. Counts: {'inspect_motifs': 1, 'eliminate': 3, 'refine_dictionary': 6, 'score_and_store': 5, 'build': 3, 'select_smodel': 1, 'merge_dict': 1}

Used `build` 3x. No `expand_from_uncovered` calls. Coverage 0.447 → 0.056, min gap 0.1125 → 0.0042, atoms 10 → 4.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 15 | 216 | inspect_motifs | 216 | 0.447 | 0.1125 | 10 |
| 15 | 216 | eliminate | 216 | 0.251 | 0.1562 | 9 |
| 15 | 216 | eliminate | 216 | 0.109 | 0.3897 | 8 |
| 15 | 216 | refine_dictionary | 216 | 0.109 | 0.3897 | 8 |
| 15 | 216 | score_and_store | 217 | 0.109 | 0.3897 | 8 |
| 15 | 217 | build | 217 | 0.058 | 0.2553 | 3 |
| 15 | 217 | refine_dictionary | 217 | 0.058 | 0.2553 | 3 |
| 15 | 217 | score_and_store | 218 | 0.058 | 0.2553 | 3 |
| 15 | 218 | select_smodel | 216 | 0.447 | 0.1125 | 10 |
| 15 | 216 | eliminate | 216 | 0.251 | 0.1562 | 9 |
| 15 | 216 | refine_dictionary | 216 | 0.251 | 0.1562 | 9 |
| 15 | 216 | score_and_store | 219 | 0.251 | 0.1562 | 9 |
| 15 | 219 | build | 219 | 0.056 | 0.0649 | 3 |
| 15 | 219 | refine_dictionary | 219 | 0.056 | 0.0649 | 3 |
| 15 | 219 | score_and_store | 220 | 0.056 | 0.0649 | 3 |
| 15 | 220 | build | 220 | 0.056 | 0.0042 | 4 |
| 15 | 220 | refine_dictionary | 220 | 0.056 | 0.0042 | 4 |
| 15 | 220 | score_and_store | **221** | 0.056 | 0.0042 | 4 |
| 15 | 221 | merge_dict | 221 | 0.251 | 0.1126 | 12 |
| 15 | 221 | refine_dictionary | 221 | 0.251 | 0.1126 | 12 |
