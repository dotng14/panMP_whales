# Run summary — `run_20261204_193809`

Haiku 4.5 · 15 steps · latest `prompt.py`
Store: `/tmp/dict_improv_haiku_20261204_193809` · n_train/n_test = 1/1 · seed=0

**Best version: v1.** Highest coverage among stored versions.

| Ver | Parent | What happened | n_atoms | cov | minₚ gap | max/min cov |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| **1** | — | seed | **29** | **0.676** | **0.002605** | **59.0** |
| 2 | 1 | merge / eliminate / refine | 17 | 0.550 | 0.004384 | 160.7 |
| 3 | 2 | expand + refine | 18 | 0.560 | 0.002335 | 172.5 |
| 4 | 1 | split high-cov atoms | 27 | 0.574 | 0.0008248 | 357.3 |
| 5 | 1 | merge / eliminate / refine | 19 | 0.560 | 0 | 163.6 |

Store `current` = **v5**; prefer **v1**.

Build: `{"method": "expand", "n_new": 12, "seed": 1}` (no pan).

Artifacts: `TRACE.md`, `STEPS.md`, `prompt_used.py`.
