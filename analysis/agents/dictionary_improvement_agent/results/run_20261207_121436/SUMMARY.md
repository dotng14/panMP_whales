# Run summary — `run_20261207_121436`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v233**)

This run: v228 → v233. Tool calls: build=4, expand_from_uncovered=0. Counts: {'list_smodels': 1, 'merge_dict': 1, 'prune_small_motifs': 2, 'refine': 5, 'score_and_store': 5, 'build': 4, 'select_smodel': 1, 'merge_motifs': 1}

Used `build` 4x. No `expand_from_uncovered` calls. Coverage 0.067 → 0.125, min gap 0.0004 → 0.4201, atoms 3 → 4.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 18 | 228 | list_smodels | 228 | 0.067 | 0.0004 | 3 |
| 18 | 228 | merge_dict | 228 | 0.096 | 0.0004 | 6 |
| 18 | 228 | prune_small_motifs | 228 | 0.096 | 0.0004 | 5 |
| 18 | 228 | refine | 228 | 0.079 | 1.1331 | 2 |
| 18 | 228 | score_and_store | 229 | 0.079 | 1.1331 | 2 |
| 18 | 229 | build | 229 | 0.081 | 0.0970 | 5 |
| 18 | 229 | prune_small_motifs | 229 | 0.081 | 0.1140 | 3 |
| 18 | 229 | refine | 229 | 0.083 | 0.1451 | 3 |
| 18 | 229 | score_and_store | 230 | 0.083 | 0.1451 | 3 |
| 18 | 230 | build | 230 | 0.067 | 0.0244 | 3 |
| 18 | 230 | refine | 230 | 0.059 | 0.0009 | 3 |
| 18 | 230 | score_and_store | 231 | 0.059 | 0.0009 | 3 |
| 18 | 231 | build | 231 | 0.053 | 0.0720 | 3 |
| 18 | 231 | refine | 231 | 0.061 | 0.0212 | 3 |
| 18 | 231 | score_and_store | 232 | 0.061 | 0.0212 | 3 |
| 18 | 232 | select_smodel | 229 | 0.079 | 1.1331 | 2 |
| 18 | 229 | build | 229 | 0.125 | 0.3103 | 5 |
| 18 | 229 | merge_motifs | 229 | 0.121 | 0.6388 | 4 |
| 18 | 229 | refine | 229 | 0.125 | 0.4201 | 4 |
| 18 | 229 | score_and_store | **233** | 0.125 | 0.4201 | 4 |
