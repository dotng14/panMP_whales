# Run summary — `run_20261204_190059`

Haiku 4.5 · 20 steps · ~1.8 min · seed = best 29-atom `atoms_final`  
Store: `/tmp/dict_improv_haiku_20261204_190059` · n_train/n_test = 1/1 · seed=0

**Plan:** expand-first prompt · merge tight pairs · refine/store.

## Outcome

**Best version: seed / v2** (coverage 0.676, gap 0.0026). No mutation beat it.

| Ver | Parent | What happened | cov | n | minₚ gap | max/min cov |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | — | seed | 0.676 | 29 | 0.0026 | 59.0 |
| **2** | 1 | eliminate 17 + expand/prune path → store | **0.676** | **28** | **0.0026** | **59.0** |
| 3 | 2 | merge×3 + refine | 0.663 | 25 | 0.0027 | 77.1 |
| 4 | 2 | split atom 8 + refine | 0.675 | 29 | 0.0009 | 37.6 |

Store `current` ended on **v4**; prefer **v2** (or seed) for quality.

## What the agent did

- Used `build(method="expand")` (no pan wipe). Also eliminate, merge×4, split, refine, prune, score_and_store×3.
- Expand did not raise coverage; merges hurt coverage; split improved balance (ratio 59→37.6) but **worsened** min median gap.
- Finished citing 1-hour train/test limits; gap floor still unmet (≪ 0.1).

## Takeaway

Expand-first avoids the pan catastrophe from the prior run, but still does not move the binding gap. Seed remains best on this split.

Artifacts: `TRACE.md`, `STEPS.md`, `prompt_used.py`.
