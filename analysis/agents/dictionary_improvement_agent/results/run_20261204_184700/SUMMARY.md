# Run summary — `run_20261204_184700`

Haiku 4.5 · 17 steps · ~3.2 min · seed = best 29-atom `atoms_final`
Store: `/tmp/dict_improv_haiku_20261204_184700` · n_train/n_test = 1/1 · seed=0

**Plan:** score baseline → merge tight pairs → refine/store.

## Outcome

**Best version: v1.** No mutation beat it on coverage.

| Ver | Parent | What happened | n_atoms | cov | minₚ gap | max/min cov |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| **1** | — | seed | **29** | **0.676** | **0.002605** | **59.0** |
| 2 | 1 | score_and_store baseline | 29 | 0.676 | 0.002605 | 59.0 |
| 3 | 2 | build(method="pan") — full replace | 3 | 0.202 | 0.3829 | 3.3 |
| 4 | 2 | merge + refine | 22 | 0.528 | 0.003271 | 181.2 |
| 5 | 2 | refine prune (min_placements=10) | 21 | 0.568 | 0.001879 | 115.3 |

Store `current` = **v5**; prefer **v1**.

## Takeaway

Not incremental: only build was pan (`{"method": "pan", "n_atoms": 28, "m_per_outer": 20, "seed": 42}` → **3** atoms). Merges hurt coverage; gap stayed ≪ 0.1. Seed remains best.

Artifacts: `TRACE.md`, `STEPS.md`, `prompt_used.py`.
