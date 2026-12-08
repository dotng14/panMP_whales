# Version table — `run_20261206_114301`

Store: `/tmp/dict_improv_haiku_20261206_114301` · **5 versions**

| Ver | Parent | Phase | n_atoms | coverage | min_gap | rationale |
| ---: | ---: | --- | ---: | ---: | ---: | --- |
| 1 | — | other | 29 | 0.6761 | 0.002605 | seed |
| 2 | 1 | retraction | 20 | 0.5624 | 0.003893 | Eliminated zero-coverage atom 17, merged near-duplicate motifs 106 and 101 to reduce gap,  |
| 3 | 1 | expansion | 25 | 0.5721 | 0.001352 | Expanded from seed v1 with 3 new atoms to capture uncovered regions, then refined with min |
| 4 | 1 | retraction+expansion | 25 | 0.6858 | 0.001701 | Merged high-gap pair (106, 111) on expanded dataset (n_train=2), then refined with min_pla |
| 5 | 4 | other | 26 | 0.6901 | 0 | Split high-coverage motif 106 into two children (106 and 120) with n_trials=20 to increase |
