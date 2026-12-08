# Run summary — `run_20261207_113911`

Haiku 4.5 · forced max_steps=20 · EXIT=143
Store: `/tmp/dict_improv_haiku_20261206_131542` (v1 seed → **v223**)

This run: v221 → v223. Tool calls: build=2, expand_from_uncovered=0. Counts: {'select_smodel': 1, 'build': 2, 'refine_dictionary': 2, 'score_and_store': 2}

Used `build` 2x. No `expand_from_uncovered` calls. Coverage 0.056 → 0.081, min gap 0.0042 → 0.0422, atoms 4 → 11.

One row per tool call. `ver` is the stored child for `score_and_store`, the selected version for `select_smodel`, the deleted version for `delete_smodel`, and the ancestor otherwise. Scores are the metrics that call returned, or the current version's scorecard when the call does not rescore.

| run | ancestor | tool | ver | cov | min_gap | n_atoms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 16 | 221 | select_smodel | 206 | 0.464 | 0.1575 | 4 |
| 16 | 206 | build | 206 | 0.092 | 0.0300 | 10 |
| 16 | 206 | refine_dictionary | 206 | 0.092 | 0.0300 | 10 |
| 16 | 206 | score_and_store | 222 | 0.092 | 0.0300 | 10 |
| 16 | 222 | build | 222 | 0.081 | 0.0422 | 11 |
| 16 | 222 | refine_dictionary | 222 | 0.081 | 0.0422 | 11 |
| 16 | 222 | score_and_store | **223** | 0.081 | 0.0422 | 11 |
