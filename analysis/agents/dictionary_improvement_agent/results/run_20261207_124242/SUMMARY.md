# Run summary — `run_20261207_124242`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v244**)

This run: v240 → v244. Tool calls: build=4, expand_from_uncovered=0. Counts: {'select_smodel': 1, 'merge_dict': 5, 'merge_motifs': 1, 'refine': 4, 'score_and_store': 4, 'build': 4, 'prune_small_motifs': 3}

Used `build` 4x. No `expand_from_uncovered` calls. Coverage 0.125 → 0.455, min gap 1.1733 → 0.1292, atoms 2 → 5.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 21 | 240 | select_smodel | 189 | 0.485 | 0.1399 | 5 |
| 21 | 189 | merge_dict | 189 | 0.492 | 0.0131 | 7 |
| 21 | 189 | merge_motifs | 189 | 0.448 | 0.1370 | 6 |
| 21 | 189 | refine | 189 | 0.441 | 0.1200 | 4 |
| 21 | 189 | score_and_store | 241 | 0.441 | 0.1200 | 4 |
| 21 | 241 | build | 241 | 0.061 | 0.4038 | 3 |
| 21 | 241 | merge_dict | 241 | 0.441 | 0.1200 | 7 |
| 21 | 241 | prune_small_motifs | 241 | 0.441 | 0.1200 | 4 |
| 21 | 241 | refine | 241 | 0.446 | 0.1265 | 4 |
| 21 | 241 | score_and_store | 242 | 0.446 | 0.1265 | 4 |
| 21 | 242 | build | 242 | 0.087 | 0.3246 | 4 |
| 21 | 242 | merge_dict | 242 | 0.457 | 0.1246 | 8 |
| 21 | 242 | prune_small_motifs | 242 | 0.456 | 0.1265 | 5 |
| 21 | 242 | refine | 242 | 0.459 | 0.1190 | 5 |
| 21 | 242 | score_and_store | 243 | 0.459 | 0.1190 | 5 |
| 21 | 243 | build | 243 | 0.052 | 0.0812 | 5 |
| 21 | 243 | merge_dict | 243 | 0.460 | 0.0227 | 10 |
| 21 | 243 | prune_small_motifs | 243 | 0.459 | 0.1190 | 5 |
| 21 | 243 | refine | 243 | 0.455 | 0.1292 | 5 |
| 21 | 243 | score_and_store | **244** | 0.455 | 0.1292 | 5 |
| 21 | 244 | build | 244 | 0.071 | 0.1176 | 6 |
| 21 | 244 | merge_dict | 244 | 0.455 | 0.0418 | 11 |
