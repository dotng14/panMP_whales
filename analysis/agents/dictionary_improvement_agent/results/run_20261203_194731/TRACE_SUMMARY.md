# Trace summary — always-store loop (run_20261203_194731)

Haiku 4.5 · 44 steps · ~4.3 min · store `/tmp/dict_improv_store_20261203_194731`

**Seed (v1):** cov **0.7025**, unexp 0.232, gap 0.777, n_atoms **29**, ratio 11.78  
**Best stored improvement:** **v2** (parent v1) — cov **0.7095**, min_window_coverage ↑, ratio 9.14  
**Final current:** v12 (weaker than v2 on test). Remaining after deletes: **1, 2, 7, 8, 10, 11, 12**.

Outcome legend for `score_and_store`: **↑ improved** / **↓ regressed** vs parent ScoreCard (live GPU test). Mutation steps before store often show optimistic *heuristic* metrics that do not match the store ScoreCard.

---

## Step-by-step (tools → effect)

| Step | Tool(s) | What happened | Improvement? |
|---:|---|---|---|
| 1 | `inspect_motifs` | Read motif list on v1 | No metric change |
| 2 | `configure_data` | n_train/n_test → 5/5 (selector yielded 5 train / 1 test) | Setup only |
| 3 | `refine_dictionary` (3 iters) | Mutate from v1 | Heuristic cov ~0.718 (not yet scored) |
| 4 | **`score_and_store`** → **v2** (parent 1) | Live: cov 0.703→**0.709**, min_window 0.675→**0.709**, ratio 11.8→**9.1**; unexp/gap slightly worse | **Yes — only clear win of the run** (↑ coverage, min_window) |
| 5 | `build` (pan_build, +5) | From v2 | Heuristic only |
| 6 | `refine` (3, drop low placements) | Dropped several new/weak atoms | Heuristic only |
| 7 | **`score_and_store`** → **v3** (parent 2) | cov **0.663** (warn &lt;0.7); n_atoms 29→28 | **No** — ↓ coverage & balance; only ↑ n_atoms |
| 8 | `select_smodel` **v2** | Back to best | Lineage branch |
| 9 | `build` (randomized_build, +3) | From v2 | Heuristic only |
| 10 | `refine` (3) | | Heuristic only |
| 11 | **`score_and_store`** → **v4** (parent 2) | cov **0.665** (warn); n 29→28 | **No** — same pattern as v3 |
| 12 | `select_smodel` **v1** | Restart from seed | |
| 13 | `split` motif **100** | parent→child 120 | |
| 14 | `refine` (3) | Dropped 17, 115 | |
| 15 | **`score_and_store`** → **v5** (parent 1) | cov **0.664** (warn); n 29→28 | **No** |
| 16 | `select_smodel` **v1** | | |
| 17 | `split` motif **17** | | |
| 18 | `refine` (3) | Dropped 17, 115, 120 (split undid) | |
| 19 | **`score_and_store`** → **v6** (parent 1) | cov **0.665** (warn); n 29→27 | **No** |
| 20 | `select_smodel` **v1** | | |
| 21 | `merge` 101←109 | | |
| 22 | `refine` (3) | | |
| 23 | **`score_and_store`** → **v7** (parent 1) | cov **0.666** (warn); n 29→26; ratio **8.15** better | **Mostly no** — smaller dict, but coverage ↓ (kept later as mild cleanup) |
| 24 | `configure_data` | n_train/n_test → 3/3 | Eval set change |
| 25 | `select_smodel` **v2** | | |
| 26 | `refine_dictionary` (5) | | Heuristic cov ~0.734 |
| 27 | **`score_and_store`** → **v8** (parent 2) | cov **0.681** (warn); no ↑ metrics | **No** — pure regression vs v2 |
| 28 | `select_smodel` **v1** | | |
| 29 | `eliminate` (min_placements=15) | Dropped atom 13 | |
| 30 | `refine` (3, min_placements=12) | Dropped more | |
| 31 | **`score_and_store`** → **v9** (parent 1) | cov **0.637** (worst warn); n→25 | **No** — large coverage loss |
| 32 | `select_smodel` **v1** | | |
| 33 | `refine_dictionary` (2) | Light refine | |
| 34 | **`score_and_store`** → **v10** (parent 1) | cov **0.681** (warn); no ↑ | **No** |
| 35 | `list_smodels` | Saw v1–v10, current=10 | Inspection |
| 36 | `select_smodel` **v1** | | |
| 37 | `build` (expand, +2) | | |
| 38 | `refine` (3) | Dropped 5 ids | |
| 39 | **`score_and_store`** → **v11** (parent 1) | cov **0.644** (warn); n→26 | **No** |
| 40 | `delete_smodel` ×5 | Deleted **3, 4, 5, 6, 9** | Repo cleanup (failed experiments) |
| 41 | `select_smodel` **v2** | Return to best | |
| 42 | `refine_dictionary` (5) | Same path as step 26 | |
| 43 | **`score_and_store`** → **v12** (parent 2) | cov **0.681** (warn); mirrors v8 | **No** — did not beat v2 |
| 44 | `finish` | Declared v2 best; left current=v12 | End |

---

## Stored versions at a glance

| Ver | Parent | Mutation chain (before store) | cov | n_atoms | vs parent |
|---:|---:|---|---:|---:|---|
| 1 | — | seed | 0.703 | 29 | — |
| **2** | 1 | refine×3 | **0.709** | 29 | **↑ coverage, min_window** |
| 3 | 2 | pan_build+5 → refine | 0.663 | 28 | ↓ coverage (deleted) |
| 4 | 2 | randomized_build+3 → refine | 0.665 | 28 | ↓ (deleted) |
| 5 | 1 | split 100 → refine | 0.664 | 28 | ↓ (deleted) |
| 6 | 1 | split 17 → refine | 0.665 | 27 | ↓ (deleted) |
| 7 | 1 | merge 101/109 → refine | 0.666 | 26 | ↓ cov; ↑ n_atoms / ratio |
| 8 | 2 | refine×5 (3/3 split) | 0.681 | 29 | ↓ vs v2 |
| 9 | 1 | eliminate → refine | 0.637 | 25 | ↓↓ (deleted) |
| 10 | 1 | refine×2 | 0.681 | 29 | ↓ |
| 11 | 1 | expand+2 → refine | 0.644 | 26 | ↓ |
| 12 | 2 | refine×5 again | 0.681 | 29 | ↓ vs v2 (current pointer) |

---

## Tool-use pattern

1. **Only successful improvement:** `refine_dictionary` + `score_and_store` on a larger train set → **v2**.
2. **Build / split / merge / eliminate** chains almost always **hurt live test coverage** (&lt;0.7 warning) even when heuristic train metrics looked better.
3. After failures the agent correctly used **`select_smodel`** to re-branch (mostly from v1 or v2) and **`delete_smodel`** to drop the worst versions.
4. Late **`refine` on v2 with a different train/test split** (v8, v12) did not improve over v2 — coverage fell to ~0.681.

**Takeaway:** free lineage worked (branch, store everything, delete failures), but under this data/LLM setup almost every tool besides the first refine made the **test** ScoreCard worse; v2 remains the best kept model.
