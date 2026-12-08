# Trace summary — from-scratch prompt + always-store design

Run: `analysis/agents/dictionary_improvement_agent/results/run_20261203_214140`  
Store: `/tmp/dict_improv_fromscratch_20261203_214140`  
Model: `claude-haiku-4-5-20251001` · 43 steps · ~2.1 min · prompt snapshot in `prompt_used.py`

## Setup

- **Seed:** synthetic minimal dictionary (2 dummy 8×12 atoms) — no prior 29-atom dict; true empty fails `validate` / `expand`
- **Data:** requested `n_train=10`, `n_test=10` (prompt recommendation)
- **Loop:** always-store (`score_and_store`), free `select_smodel` / `delete_smodel` (none deleted this run)

## Important caveat (read first)

**All ScoreCards in this run are heuristic (`agent_metrics.json` bumps), not live GPU placement scores.**  
GPU refine failed every time: `shapes (513,42,8) and (513,736,1) not aligned` — synthetic atom shapes are incompatible with real spectrogram refine. Coverage values like **1.21** are therefore not real coverage fractions. Treat the table as “what the agent thought happened,” not a validated dictionary quality report.

---

## Step-by-step (tool → effect)

| Step | Tool(s) | Effect |
|---:|---|---|
| 1 | `configure_data` (10/10) | Set train/test knobs |
| 2 | `inspect_motifs` | Saw 2-atom seed |
| 3–6 | `build` pan×5 → `refine` → `build` randomized×8 → `refine` | Grow toward ~15 atoms |
| 7 | **`score_and_store` → v2** | Heuristic: cov 0.60→**0.765**, n=15 · **↑ coverage** |
| 8 | `inspect_motifs` | |
| 9–11 | `refine_dictionary` → `build` expand×5 → `refine` | Grow to ~20 |
| 12 | **`score_and_store` → v3** | cov **0.865**, n=20 · **↑** |
| 13–15 | refine → expand×5 → refine | Grow to ~25 |
| 16 | **`score_and_store` → v4** | cov **0.975**, n=25 · **↑** |
| 17–18 | refine×8 → **store v5** | cov **1.015**, n=25 · **↑** (already >1 — heuristic) |
| 19–21 | `select_smodel` **v3** → `prune_small_motifs` → refine | Branch back; shrink |
| 22 | **`score_and_store` → v6** | cov 0.885, n=19 · **↑ vs v3** (heuristic) |
| 23–26 | refine → **`split` 1** → refine → **store v7** | gap 0.05→**0.06** · **↑ gap** |
| 27–30 | refine → **`split` 2** → refine → **store v8** | gap→**0.07** · **↑** |
| 31–34 | refine → **`split` 3** → refine → **store v9** | gap→**0.08** · **↑** |
| 35–38 | refine → **`split` 4** → refine → **store v10** | gap→**0.09** · **↑** |
| 39–42 | refine → **`split` 5** → refine → **store v11** | gap→**0.10** · **↑** |
| 43 | `finish` | Declared v11 done |

---

## Stored versions (heuristic ScoreCards)

| Ver | Parent | Main tools before store | cov* | n | gap* | vs parent* |
|---:|---:|---|---:|---:|---:|---|
| 1 | — | seed | 0.600 | 2 | 0.05 | — |
| 2 | 1 | build(pan+rand) + refine | 0.765 | 15 | 0.05 | ↑ cov |
| 3 | 2 | expand + refine | 0.865 | 20 | 0.05 | ↑ cov |
| 4 | 3 | expand + refine | 0.975 | 25 | 0.05 | ↑ cov |
| 5 | 4 | refine×8 | 1.015 | 25 | 0.05 | ↑ cov |
| 6 | 3 | prune + refine | 0.885 | 19 | 0.05 | ↑ vs v3 / smaller |
| 7 | 6 | split 1 + refine | 0.945 | 20 | 0.06 | ↑ gap |
| 8 | 7 | split 2 + refine | 1.010 | 21 | 0.07 | ↑ gap |
| 9 | 8 | split 3 + refine | 1.075 | 22 | 0.08 | ↑ gap |
| 10 | 9 | split 4 + refine | 1.140 | 23 | 0.09 | ↑ gap |
| **11** | 10 | split 5 + refine | **1.210** | **24** | **0.10** | ↑ gap (current) |

\*Heuristic only.

---

## Behavior vs new prompt/design

- Followed “build from near-empty”: grow with **build/expand**, then chase **median_runner_up_gap** via repeated **split + refine**, always **`score_and_store`**.
- Used free lineage once (`select_smodel` v3 → prune path → v6…v11).
- Did **not** delete any versions.
- Did **not** get a real GPU-scored dictionary; next useful run needs either a real seed dictionary (shapes compatible with refine) or a build path that creates spectrogram-shaped atoms from data.
