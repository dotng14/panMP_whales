# Controlled retrain: unnormalized vs normalized patches

This note compares three dictionaries evaluated on the same 10 held-out 2023 spans:

1. **scan_dictionary (saved)**: the 35-motif dictionary used by the 12 TB scan. It was produced by an earlier learner version (Nov 7).
2. **controlled_wav23_unnorm_mc095**: retrained from scratch with the current learner, patches not normalized.
3. **controlled_wav23_norm_mc095**: retrained from scratch with the current learner, each patch divided by its norm in training and in inference.

Both controlled runs use identical settings. Only the `normalize` flag differs.

## Training setup

| setting | value |
|---|---|
| training data | GPL windows from wav 2 and wav 3 (pooled, prefixed IDs) |
| evaluation data | 10 held-out 2023 spans in `selected_2023_spans.csv` |
| k (cover count) | 1 |
| eps | 0.01 |
| w_min / w_max | 10 / 40 |
| m | 10 |
| n_min | 10 |
| refine_iters | 2 |
| tau | 0.4 |
| min_coverage | 0.95 |
| max_outer | 4 |
| n_components | 5 |
| seed | 0 |

Both runs stopped with `no_survivors`.

## Training passes

Motifs are counted per pass (new motifs added in that pass).

| run | pass | motifs added | placements | coverage |
|---|---|---|---|---|
| unnormalized | 1 | 8 | 1,251 | 0.706 |
| unnormalized | 2 | 0 | 0 | — |
| normalized | 1 | 8 | 1,265 | 0.718 |
| normalized | 2 | 6 | 267 | 0.803 |
| normalized | 3 | 6 | 79 | 0.831 |
| normalized | 4 | 0 | 0 | — |

The unnormalized run has no second-pass survivors. The normalized run keeps finding motifs in passes 2 and 3, with fewer placements per pass.

## Evaluation on 2023 spans

Evaluated with `retrain_controlled.py evaluate` (tau gate, cached per-window scores).

| dictionary | normalized scoring | motifs | placements | coverage | mean unexplained | median unexplained | motifs with placements | median placements per motif |
|---|---|---|---|---|---|---|---|---|
| scan_dictionary (saved) | no | 35 | 11,299 | 0.518 | 0.282 | 0.271 | 35 | 283 |
| controlled unnormalized | no | 8 | 5,452 | 0.461 | 0.304 | 0.304 | 6 | 369 |
| controlled normalized | yes | 20 | 9,162 | 0.501 | 0.304 | 0.296 | 17 | 53 |

Source: `results/controlled_retrain_eval.csv`.

## Findings

- **Normalized vs unnormalized (same learner, same settings):** normalization gives more motifs (20 vs 8), more placements (9,162 vs 5,452), and higher coverage (0.501 vs 0.461). Mean unexplained fraction is essentially the same (0.304 in both).
- **Motif size:** the normalized dictionary has many more small motifs. Its median placements per motif is 53, against 369 for the unnormalized one.
- **Against the saved scan dictionary:** the saved 35-motif dictionary still has the highest coverage (0.518) and the lowest mean unexplained fraction (0.282). This comparison is confounded by the learner version, because the saved dictionary came from the Nov 7 learner, which I could not reproduce with the current code (5 to 9 motifs instead of 35).

## Caveats

- The controlled runs use `min_coverage` 0.95. The learner stops once the second pass finds no survivors, so it does not reach 35 motifs.
- The unnormalized run found only 8 motifs in total. The learner stopped after pass 2 with no survivors.
- Training placements and evaluation placements are counted on different data (training windows vs held-out 2023 spans), so the placement numbers are not directly comparable across the two tables.

## Files

- Retrain script: `retrain_controlled.py`
- Training outputs (not in git): `/home/yfreund/whale_processing/result/LeiData/controlled_wav23_unnorm_mc095/` and `controlled_wav23_norm_mc095/` (each with `train_summary.json`)
- Evaluation CSV: `results/controlled_retrain_eval.csv`
