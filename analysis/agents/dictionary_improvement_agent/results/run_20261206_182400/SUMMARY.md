# Run summary — `run_20261206_182400`

Haiku 4.5 · forced max_steps=20 · EXIT=0
Store: `/tmp/dict_improv_haiku_20261206_131542` (v150 → **v155**)

| Ver | cov | min_gap | n_atoms |
| ---: | ---: | ---: | ---: |
| 150 (start) | 0.511 | 0.0789 | 7 |
| 151 | 0.504 | 0.0816 | 7 |
| 152 | 0.484 | 0.0921 | 6 |
| 153 | 0.447 | 0.0172 | 5 |
| 154 | 0.504 | 0.0816 | 7 |
| **155 (current)** | **0.515** | **0.0104** | **8** |

Agent used `expand_from_uncovered` (legacy) rather than `build(n_new=…)`, then merge/refine cycles. Coverage edged up slightly; gap crashed vs v150.
