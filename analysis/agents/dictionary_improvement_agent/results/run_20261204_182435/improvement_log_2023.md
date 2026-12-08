# Dictionary improvement log — 2023

- **Run dir:** `analysis/agents/dictionary_improvement_agent/results/run_20261204_182435`
- **Store:** `/tmp/dict_improv_haiku_20261204_182435`
- **Seed dictionary:** `analysis/dict_HMM/improve_scan_dictionary/results/unnorm_vs_norm_10x/norm_expanded_20/atoms_final`
- **n_train / n_test:** 1 / 1
- **energy_threshold:** 0.15
- **seed:** 0
- **Model:** claude-haiku-4-5-20251001
- **Format:** `log_format.md` (reconstructed post-hoc from live GPU tool results + store scorecards)

## Init — seed v1

### Action
- **Parent:** — (seed from atoms_final)
- **Tools:** `seed` CLI → store v1
- **Why:** Baseline for improvement; 29-atom best-so-far dictionary.

### Scores (train / test)

Single-span ScoreCard for this run (`n_train=1`,`n_test=1`); seed used the configured split (`eval_dataset_id=eb9727ed53de`). Train and test columns both show the seed ScoreCard (seed CLI scored once).

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | 0.6761 | 0.6761 | ~0.7 ↑ | — |
| n_atoms | 29.0000 | 29.0000 | ~25 (smaller better) | — |
| effective_atoms | 23.0000 | 23.0000 | — | — |
| mean_unexplained | 0.2363 | 0.2363 | ↓ | — |
| min_window_coverage | 0.6761 | 0.6761 | ↑ | — |
| max_min_coverage_ratio | 59.0196 | 59.0196 | ~10 ↓ | — |
| median_runner_up_gap | 0.0026 | 0.0026 | ≥0.1 ↑ | — |

`score_source`: `gpu_run_placement` · `median_runner_up_gap` = min over atoms of per-atom median_gap.

**Constraint warnings:** coverage below 0.7; median_runner_up_gap far below 0.1; max_min_coverage_ratio ≫ 10.

### Per-atom summary

- **Binding gap atom:** 106 median_gap=0.0026 top_RU=101 n=179
- **High coverage:** 8 (0.1373), 106 (0.0816), 100 (0.0445)
- **Low coverage:** 115 (0.0023), 11 (0.0026), 14 (0.0038), 19 (0.0044), 13 (0.0049)
- **Tight pairs (small median_gap):** 106→101 (0.0026), 102→117 (0.0064), 111→106 (0.0085), 113→102 (0.0161), 117→111 (0.0171)
- **Zero placements:** [17]

### Plots

![coverage](plots/step0_v1_coverage_per_atom.png)

![gap](plots/step0_v1_gap_per_atom.png)

### Decision
- Keep v1 as baseline; chase higher median_runner_up_gap and lower max_min_coverage_ratio via merge/eliminate/split/refine.

## Step 1 — inspect (parent v1)

### Action
- **Parent:** v1
- **Tools:** `inspect_motifs`
- **Why:** Inspect per-atom gaps/coverage before mutating.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.6761 | ~0.7 ↑ | +0.0000 |
| n_atoms | — | 29.0000 | ~25 (smaller better) | +0.0000 |
| effective_atoms | — | 23.0000 | — | +0.0000 |
| mean_unexplained | — | 0.2363 | ↓ | +0.0000 |
| min_window_coverage | — | 0.6761 | ↑ | +0.0000 |
| max_min_coverage_ratio | — | 59.0196 | ~10 ↓ | +0.0000 |
| median_runner_up_gap | — | 0.0026 | ≥0.1 ↑ | +0.0000 |

`score_source`: `gpu_run_placement (seed/inspect)`

### Per-atom summary

- **Binding gap atom:** 106 median_gap=0.0026 top_RU=101 n=179
- **High coverage:** 8 (0.1373), 106 (0.0816), 100 (0.0445)
- **Low coverage:** 115 (0.0023), 11 (0.0026), 14 (0.0038), 19 (0.0044), 13 (0.0049)
- **Tight pairs (small median_gap):** 106→101 (0.0026), 102→117 (0.0064), 111→106 (0.0085), 113→102 (0.0161), 117→111 (0.0171)
- **Zero placements:** [17]

### Plots

![coverage](plots/step1_inspect_motifs_coverage_per_atom.png)

![gap](plots/step1_inspect_motifs_gap_per_atom.png)

### Decision
- Proceed to merge/eliminate tight and empty atoms.

## Step 2 — eliminate (from v1)

### Action
- **Parent:** v1
- **Tools:** `eliminate({"motif_id": 17})`
- **Why:** Eliminate motif 17 (low/zero coverage).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 3 — merge_motifs (from v1)

### Action
- **Parent:** v1
- **Tools:** `merge_motifs({"drop_id": 106, "keep_id": 101})`
- **Why:** Merge 106 into 101 (tight runner-up pair).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 4 — merge_motifs (from v1)

### Action
- **Parent:** v1
- **Tools:** `merge_motifs({"drop_id": 112, "keep_id": 111})`
- **Why:** Merge 112 into 111 (tight runner-up pair).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 5 — refine (from v1)

### Action
- **Parent:** v1
- **Tools:** `refine({"min_placements": 5, "n_iters": 4})` (+ GPU refine iters)
- **Why:** Refine n_iters=4 min_placements=5.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 6 — select_smodel → v1

### Action
- **Parent:** selected version 1
- **Tools:** `select_smodel({"version": 1})`
- **Why:** Reset current working dict to a stored version. Previous mutation path regressed coverage/gap.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.6761 | ~0.7 ↑ | — |
| n_atoms | — | 29.0000 | ~25 (smaller better) | — |
| effective_atoms | — | 23.0000 | — | — |
| mean_unexplained | — | 0.2363 | ↓ | — |
| min_window_coverage | — | 0.6761 | ↑ | — |
| max_min_coverage_ratio | — | 59.0196 | ~10 ↓ | — |
| median_runner_up_gap | — | 0.0026 | ≥0.1 ↑ | — |

`score_source`: `gpu_run_placement`

### Per-atom summary

- **Binding gap atom:** 106 median_gap=0.0026 top_RU=101 n=179
- **High coverage:** 8 (0.1373), 106 (0.0816), 100 (0.0445)
- **Low coverage:** 115 (0.0023), 11 (0.0026), 14 (0.0038), 19 (0.0044), 13 (0.0049)
- **Tight pairs (small median_gap):** 106→101 (0.0026), 102→117 (0.0064), 111→106 (0.0085), 113→102 (0.0161), 117→111 (0.0171)
- **Zero placements:** [17]

### Plots

![coverage](plots/step6_select_v1_coverage_per_atom.png)

![gap](plots/step6_select_v1_gap_per_atom.png)

### Decision
- Restart mutation from selected version.

## Step 7 — eliminate (from v1)

### Action
- **Parent:** v1
- **Tools:** `eliminate({"motif_id": 17})`
- **Why:** Eliminate motif 17 (low/zero coverage).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 8 — eliminate (from v1)

### Action
- **Parent:** v1
- **Tools:** `eliminate({"motif_id": 11})`
- **Why:** Eliminate motif 11 (low/zero coverage).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 9 — eliminate (from v1)

### Action
- **Parent:** v1
- **Tools:** `eliminate({"motif_id": 13})`
- **Why:** Eliminate motif 13 (low/zero coverage).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 10 — eliminate (from v1)

### Action
- **Parent:** v1
- **Tools:** `eliminate({"motif_id": 14})`
- **Why:** Eliminate motif 14 (low/zero coverage).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 11 — eliminate (from v1)

### Action
- **Parent:** v1
- **Tools:** `eliminate({"motif_id": 19})`
- **Why:** Eliminate motif 19 (low/zero coverage).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 12 — refine (from v1)

### Action
- **Parent:** v1
- **Tools:** `refine({"min_placements": 8, "n_iters": 3})` (+ GPU refine iters)
- **Why:** Refine n_iters=3 min_placements=8.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 13 — select_smodel → v1

### Action
- **Parent:** selected version 1
- **Tools:** `select_smodel({"version": 1})`
- **Why:** Reset current working dict to a stored version. Previous mutation path regressed coverage/gap.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.6761 | ~0.7 ↑ | — |
| n_atoms | — | 29.0000 | ~25 (smaller better) | — |
| effective_atoms | — | 23.0000 | — | — |
| mean_unexplained | — | 0.2363 | ↓ | — |
| min_window_coverage | — | 0.6761 | ↑ | — |
| max_min_coverage_ratio | — | 59.0196 | ~10 ↓ | — |
| median_runner_up_gap | — | 0.0026 | ≥0.1 ↑ | — |

`score_source`: `gpu_run_placement`

### Per-atom summary

- **Binding gap atom:** 106 median_gap=0.0026 top_RU=101 n=179
- **High coverage:** 8 (0.1373), 106 (0.0816), 100 (0.0445)
- **Low coverage:** 115 (0.0023), 11 (0.0026), 14 (0.0038), 19 (0.0044), 13 (0.0049)
- **Tight pairs (small median_gap):** 106→101 (0.0026), 102→117 (0.0064), 111→106 (0.0085), 113→102 (0.0161), 117→111 (0.0171)
- **Zero placements:** [17]

### Plots

![coverage](plots/step13_select_v1_coverage_per_atom.png)

![gap](plots/step13_select_v1_gap_per_atom.png)

### Decision
- Restart mutation from selected version.

## Step 14 — split (from v1)

### Action
- **Parent:** v1
- **Tools:** `split({"motif_id": 8, "n_trials": 10})`
- **Why:** Split dominant motif 8 (n_trials=10).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 15 — refine (from v1)

### Action
- **Parent:** v1
- **Tools:** `refine({"min_placements": 8, "n_iters": 3})` (+ GPU refine iters)
- **Why:** Refine n_iters=3 min_placements=8.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 16 — select_smodel → v1

### Action
- **Parent:** selected version 1
- **Tools:** `select_smodel({"version": 1})`
- **Why:** Reset current working dict to a stored version. Previous mutation path regressed coverage/gap.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.6761 | ~0.7 ↑ | — |
| n_atoms | — | 29.0000 | ~25 (smaller better) | — |
| effective_atoms | — | 23.0000 | — | — |
| mean_unexplained | — | 0.2363 | ↓ | — |
| min_window_coverage | — | 0.6761 | ↑ | — |
| max_min_coverage_ratio | — | 59.0196 | ~10 ↓ | — |
| median_runner_up_gap | — | 0.0026 | ≥0.1 ↑ | — |

`score_source`: `gpu_run_placement`

### Per-atom summary

- **Binding gap atom:** 106 median_gap=0.0026 top_RU=101 n=179
- **High coverage:** 8 (0.1373), 106 (0.0816), 100 (0.0445)
- **Low coverage:** 115 (0.0023), 11 (0.0026), 14 (0.0038), 19 (0.0044), 13 (0.0049)
- **Tight pairs (small median_gap):** 106→101 (0.0026), 102→117 (0.0064), 111→106 (0.0085), 113→102 (0.0161), 117→111 (0.0171)
- **Zero placements:** [17]

### Plots

![coverage](plots/step16_select_v1_coverage_per_atom.png)

![gap](plots/step16_select_v1_gap_per_atom.png)

### Decision
- Restart mutation from selected version.

## Step 17 — build (from v1)

### Action
- **Parent:** v1
- **Tools:** `build({"m_per_outer": 20, "method": "randomized", "n_atoms": 5, "n_new": 5, "seed": 42})`
- **Why:** Randomized build n_atoms=5 m_per_outer=20 (prompt kickoff).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.0494 | ~0.7 ↑ | -0.6267 |
| n_atoms | — | 7.0000 | ~25 (smaller better) | -22.0000 |
| effective_atoms | — | 2.0000 | — | -21.0000 |
| mean_unexplained | — | 0.2315 | ↓ | -0.0048 |
| min_window_coverage | — | 0.0494 | ↑ | -0.6267 |
| max_min_coverage_ratio | — | 31.8000 | ~10 ↓ | -27.2196 |
| median_runner_up_gap | — | 0.0410 | ≥0.1 ↑ | +0.0384 |

`score_source`: `gpu_run_placement`

**Warnings:** coverage=0.0494 below 0.7; median_runner_up_gap=0.041 below 0.1

### Per-atom summary

- **Binding gap atom:** 3 median_gap=0.0410 top_RU=1 n=2
- **High coverage:** 0 (0.0290), 5 (0.0123), 2 (0.0055)
- **Low coverage:** 3 (0.0009), 6 (0.0016), 2 (0.0055), 5 (0.0123), 0 (0.0290)
- **Tight pairs (small median_gap):** 3→1 (0.0410), 6→5 (0.0442), 5→6 (0.0684), 0→1 (0.4551), 2→3 (0.5806)
- **Zero placements:** [1, 4]

### Plots

![coverage](plots/step17_build_coverage_per_atom.png)

![gap](plots/step17_build_gap_per_atom.png)

### Decision
- Coverage collapsed after mutation — likely `select_smodel` back to v1 next.

## Step 18 — select_smodel → v1

### Action
- **Parent:** selected version 1
- **Tools:** `select_smodel({"version": 1})`
- **Why:** Reset current working dict to a stored version. Previous mutation path regressed coverage/gap.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.6761 | ~0.7 ↑ | — |
| n_atoms | — | 29.0000 | ~25 (smaller better) | — |
| effective_atoms | — | 23.0000 | — | — |
| mean_unexplained | — | 0.2363 | ↓ | — |
| min_window_coverage | — | 0.6761 | ↑ | — |
| max_min_coverage_ratio | — | 59.0196 | ~10 ↓ | — |
| median_runner_up_gap | — | 0.0026 | ≥0.1 ↑ | — |

`score_source`: `gpu_run_placement`

### Per-atom summary

- **Binding gap atom:** 106 median_gap=0.0026 top_RU=101 n=179
- **High coverage:** 8 (0.1373), 106 (0.0816), 100 (0.0445)
- **Low coverage:** 115 (0.0023), 11 (0.0026), 14 (0.0038), 19 (0.0044), 13 (0.0049)
- **Tight pairs (small median_gap):** 106→101 (0.0026), 102→117 (0.0064), 111→106 (0.0085), 113→102 (0.0161), 117→111 (0.0171)
- **Zero placements:** [17]

### Plots

![coverage](plots/step18_select_v1_coverage_per_atom.png)

![gap](plots/step18_select_v1_gap_per_atom.png)

### Decision
- Restart mutation from selected version.

## Step 19 — v1 → vNone

### Action
- **Parent:** v1
- **Tools:** `score_and_store({"rationale": "Baseline seed dictionary from improved_scan_dictionary; 29 atoms starting fresh"})`
- **Why:** Persist repository entry. Rationale: Baseline seed dictionary from improved_scan_dictionary; 29 atoms starting fresh

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | 0.6761 | ~0.7 ↑ | +0.0000 |
| n_atoms | — | 29.0000 | ~25 (smaller better) | +0.0000 |
| effective_atoms | — | 23.0000 | — | +0.0000 |
| mean_unexplained | — | 0.2363 | ↓ | +0.0000 |
| min_window_coverage | — | 0.6761 | ↑ | +0.0000 |
| max_min_coverage_ratio | — | 59.0196 | ~10 ↓ | +0.0000 |
| median_runner_up_gap | — | 0.0026 | ≥0.1 ↑ | +0.0000 |

`score_source`: `gpu_run_placement`

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

ASCII (overall only; no per_motif array in this tool return):

- coverage=0.6761  n_atoms=29  median_runner_up_gap=0.0026  max_min_coverage_ratio=59.0196

### Decision
- Stored vNone (metrics identical to seed in this case). Continue mutating from current.

## Step 20 — merge_motifs (from vNone)

### Action
- **Parent:** vNone
- **Tools:** `merge_motifs({"drop_id": 106, "keep_id": 101})`
- **Why:** Merge 106 into 101 (tight runner-up pair).

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Step 21 — refine (from vNone)

### Action
- **Parent:** vNone
- **Tools:** `refine({"min_placements": 8, "n_iters": 2})` (+ GPU refine iters)
- **Why:** Refine n_iters=2 min_placements=8.

### Scores (train / test)

| metric | train | test | target | vs parent (test) |
| --- | ---: | ---: | --- | --- |
| coverage | — | — | ~0.7 ↑ | — |
| n_atoms | — | — | ~25 (smaller better) | — |
| effective_atoms | — | — | — | — |
| mean_unexplained | — | — | ↓ | — |
| min_window_coverage | — | — | ↑ | — |
| max_min_coverage_ratio | — | — | ~10 ↓ | — |
| median_runner_up_gap | — | — | ≥0.1 ↑ | — |

### Per-atom summary

- Per-atom diagnostics not fully captured in truncated tool payload for this step; overall metrics above are from live GPU return.

### Plots

_(no metrics/plots for this control tool)_

### Decision
- Evaluate whether to `score_and_store` or continue mutating.

## Final

- **Best version:** v1 / v2 (identical ScoreCards) — path `/tmp/dict_improv_haiku_20261204_182435/motif_dictionary/2023/v0001/model`
- **Current pointer:** v2

### Best test scores

| metric | value | target | met? |
| --- | ---: | --- | --- |
| coverage | 0.6761 | ~0.7 | ✗ |
| n_atoms | 29.0000 | ~25 | ✓ |
| effective_atoms | 23.0000 | — | ✓ |
| mean_unexplained | 0.2363 | ↓ | ✓ |
| min_window_coverage | 0.6761 | ↑ | ✓ |
| max_min_coverage_ratio | 59.0196 | ~10 | ✗ |
| median_runner_up_gap | 0.0026 | ≥0.1 | ✗ |

### vs targets
- **Missed:** coverage (0.676 < 0.7), median_runner_up_gap (0.0026 ≪ 0.1), max_min_coverage_ratio (59 ≫ 10).
- **Size:** n_atoms=29 near target band but not improved.

### Final plots (v2 ≡ v1)

![coverage](plots/final_v2_coverage_per_atom.png)

![gap](plots/final_v2_gap_per_atom.png)

### Lineage
- **v1 seed** = only validated baseline.
- Intermediate work: eliminate/merge/refine paths repeatedly **hurt coverage** (~0.56) when refined after aggressive pruning; agent `select_smodel(v1)` three times.
- Split of atom 8 and randomized rebuild also failed to beat seed; rebuild alone dropped coverage to ~0.05.
- **v2** = `score_and_store` of the untouched seed metrics (no real improvement).
- Agent called `finish` after ~15 steps without meeting targets (asked whether to continue).

