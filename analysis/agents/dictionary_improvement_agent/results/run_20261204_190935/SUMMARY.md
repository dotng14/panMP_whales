# Run summary — `run_20261204_190935`

Haiku 4.5 · seed = best 29-atom `atoms_final`  
Store: `/tmp/dict_improv_haiku_20261204_190935` · n_train/n_test = 1/1

| Ver | n_atoms | cov | minₚ gap | notes |
| ---: | ---: | ---: | ---: | --- |
| 1 | 29 | 0.676 | 0.0026 | seed |
| 2 | 22 | 0.555 | 0.0117 | eliminate/prune + **expand**(n_new=8) |
| 3 | 23 | 0.564 | 0.0003 | merge tight pairs |
| 4 | 25 | 0.565 | 0.0010 | split atom 8 |

Used `build(method="expand")` (no pan). Seed still best on coverage.
